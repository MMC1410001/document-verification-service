from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.schemas import (
    DocumentCreate, DocumentResponse, DocumentUploadResponse,
    VerificationDocumentResponse, BusinessDocument
)
from app.services.gemini import extract_text_from_file
from app.services.mongodb import save_document, get_documents, get_business_by_cr_number
from app.services.verification_service import verification_service
from app.services.twilio_service import twilio_service
from app.utils import get_settings
from typing import List, Optional
import logging
import traceback
import base64
import asyncio
from concurrent.futures import ThreadPoolExecutor
import uvicorn
import json

app = FastAPI(title="Commercial Registration Verification API", version="1.0.0")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Thread pool for CPU-bound tasks
executor = ThreadPoolExecutor(max_workers=4)

# Get settings
settings = get_settings()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

async def process_file_async(file_bytes: bytes, filename: str) -> str:
    """Process file in a separate thread to avoid blocking"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(executor, extract_text_from_file, file_bytes, filename)

@app.post("/upload/", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """Handle CR document uploads with text extraction and verification"""
    try:
        logger.info(f"Received file: {file.filename}")
        
        if not file:
            raise HTTPException(status_code=400, detail="No file uploaded")

        file_ext = file.filename.split(".")[-1].lower() if "." in file.filename else ""
        logger.info(f"File extension: {file_ext}")
        
        allowed_types = ["jpg", "jpeg", "png", "pdf"]
        if file_ext not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Allowed: {', '.join(allowed_types)}"
            )

        file_bytes = await file.read()
        logger.info(f"File size: {len(file_bytes)} bytes")
        
        max_size = 25 * 1024 * 1024 if file_ext == "pdf" else 10 * 1024 * 1024
        if len(file_bytes) > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size is {max_size//(1024*1024)}MB."
            )
        
        timeout = 180.0 if file_ext == "pdf" else 90.0
        
        logger.info("Starting text extraction...")
        try:
            extracted_text = await asyncio.wait_for(
                process_file_async(file_bytes, file.filename),
                timeout=timeout
            )
            logger.debug(f"Raw extracted text: {extracted_text[:500]}...")
            
            # Check for error response from Gemini
            if extracted_text.startswith('{"error":'):
                logger.error(f"Text extraction failed: {extracted_text}")
                raise HTTPException(
                    status_code=400,
                    detail="Failed to extract text from the document. Please ensure the document is clear and contains readable text."
                )
        except asyncio.TimeoutError:
            logger.error("Text extraction timed out")
            raise HTTPException(
                status_code=408,
                detail="Text extraction timed out. Please try with a smaller or simpler file."
            )
                
        logger.info("Text extraction completed successfully")
        
        # Parse the extracted text to get CR number
        try:
            document_data = json.loads(extracted_text)
            logger.debug(f"Parsed document data: {document_data}")
            
            cr_number = document_data.get("commercial_registration_no")
            if not cr_number:
                logger.error("No commercial registration number found in document")
                logger.error(f"Full document data: {document_data}")
                raise ValueError("No commercial registration number found in document")
                
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse extracted text: {str(e)}")
            logger.error(f"Raw extracted text that failed to parse: {extracted_text[:500]}...")
            raise HTTPException(
                status_code=400,
                detail="The document could not be parsed. Please upload a valid Commercial Registration document."
            )
        except Exception as e:
            logger.error(f"Error processing extracted data: {str(e)}")
            raise HTTPException(
                status_code=400,
                detail=f"Document processing error: {str(e)}"
            )
        
        # Save the document with additional metadata
        content_b64 = base64.b64encode(file_bytes).decode('utf-8')
        document_data = DocumentCreate(
            filename=file.filename,
            content=content_b64,
            extracted_text=extracted_text,
            document_id=cr_number
        )
        
        logger.info("Saving document to database...")
        saved_doc = save_document(document_data)
        logger.info("Document saved successfully")
        
        # Perform verification
        logger.info("Starting document verification...")
        verification_result = verification_service.verify_document(extracted_text)
        logger.info(f"Verification result: {verification_result}")
        
        # Send WhatsApp message based on verification result
        try:
            to_number = settings.whatsapp_number
            if not to_number:
                logger.warning(f"No WhatsApp number configured in settings")
            else:
                if verification_result["verified"] and verification_result["is_valid"]:
                    message = f"Document with CR {cr_number} has been successfully verified."
                elif verification_result["verified"] and not verification_result["is_valid"]:
                    message = f"Document with CR {cr_number} is verified but has expired."
                else:
                    mismatched_fields = [
                        field for field, details in verification_result["details"].items()
                        if not details["match"]
                    ]
                    message = f"Document with CR {cr_number} verification failed. Mismatched fields: {', '.join(mismatched_fields)}."
                
                success = twilio_service.send_whatsapp_message(to_number, message)
                if not success:
                    logger.error(f"Failed to send WhatsApp notification for CR {cr_number}")
        except Exception as e:
            logger.error(f"Error sending WhatsApp message for CR {cr_number}: {str(e)}")
        
        return DocumentUploadResponse(
            document=saved_doc,
            verification_result=verification_result
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"Value error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/documents/", response_model=List[DocumentResponse])
async def list_documents():
    """Get all uploaded CR documents"""
    try:
        return get_documents()
    except ValueError as e:
        logger.error(f"Value error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/verify/{cr_number}", response_model=VerificationDocumentResponse)
async def verify_document(cr_number: str):
    """Verify a previously uploaded CR document by commercial registration number"""
    try:
        # Get the document from database
        documents = get_documents()
        document = next((doc for doc in documents if doc.document_id == cr_number), None)
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Perform verification
        verification_result = verification_service.verify_document(document.extracted_text)
        
        # Send WhatsApp message based on verification result
        try:
            to_number = settings.whatsapp_number
            if not to_number:
                logger.warning(f"No WhatsApp number configured in settings")
            else:
                if verification_result["verified"] and verification_result["is_valid"]:
                    message = f"Document with CR {cr_number} has been successfully verified."
                elif verification_result["verified"] and not verification_result["is_valid"]:
                    message = f"Document with CR {cr_number} is verified but has expired."
                else:
                    mismatched_fields = [
                        field for field, details in verification_result["details"].items()
                        if not details["match"]
                    ]
                    message = f"Document with CR {cr_number} verification failed. Mismatched fields: {', '.join(mismatched_fields)}."
                
                success = twilio_service.send_whatsapp_message(to_number, message)
                if not success:
                    logger.error(f"Failed to send WhatsApp notification for CR {cr_number}")
        except Exception as e:
            logger.error(f"Error sending WhatsApp message for CR {cr_number}: {str(e)}")
        
        return VerificationDocumentResponse(
            verified=verification_result["verified"],
            message=verification_result["message"],
            details=verification_result["details"],
            cr_number=cr_number
        )
    except Exception as e:
        logger.error(f"Verification error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/business/{cr_number}", response_model=Optional[BusinessDocument])
async def get_business(cr_number: str):
    """Get business details by commercial registration number"""
    try:
        business = get_business_by_cr_number(cr_number)
        if not business:
            raise HTTPException(status_code=404, detail="Business not found")
        return business
    except Exception as e:
        logger.error(f"Error fetching business: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.get("/")
async def root():
    return {
        "status": "Commercial Registration Verification API is running",
        "endpoints": {
            "upload": "/upload/ (POST)",
            "documents": "/documents/ (GET)",
            "verify": "/verify/{cr_number} (GET)",
            "business": "/business/{cr_number} (GET)",
            "health": "/health (GET)"
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8011)
