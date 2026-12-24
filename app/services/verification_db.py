from datetime import datetime
from app.models import VerificationDocumentModel  
from app.schemas import VerificationDocument, VerificationDocumentResponse
from pymongo.errors import PyMongoError
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

def save_verification_document(doc_data: VerificationDocument) -> VerificationDocumentResponse:
    """Save a verification document to the reference database"""
    try:
        # Add timestamp
        doc_dict = doc_data.dict()
        doc_dict["created_at"] = datetime.utcnow()
        
        # Insert document
        result = VerificationDocumentModel.collection.insert_one(doc_dict)
        
        # Retrieve the saved document
        saved_doc = VerificationDocumentModel.collection.find_one({"_id": result.inserted_id})
        
        if not saved_doc:
            raise ValueError("Failed to retrieve saved verification document")
        
        # Convert ObjectId to string for response
        saved_doc["id"] = str(saved_doc["_id"])
        del saved_doc["_id"]
        
        return VerificationDocumentResponse(**saved_doc)
        
    except PyMongoError as e:
        logger.error(f"MongoDB error: {str(e)}")
        raise ValueError(f"Database error: {str(e)}")
    except Exception as e:
        logger.error(f"Error saving verification document: {str(e)}")
        raise ValueError(f"Failed to save verification document: {str(e)}")

def get_verification_documents(document_type: str = None) -> List[VerificationDocument]:
    """Get verification documents from the reference database"""
    try:
        query = {}
        if document_type:
            query["document_type"] = document_type
        
        documents = list(VerificationDocumentModel.collection.find(query))
        
        result = []
        for doc in documents:
            doc["id"] = str(doc["_id"])
            del doc["_id"]
            result.append(VerificationDocument(**doc))
        
        return result
        
    except PyMongoError as e:
        logger.error(f"MongoDB error: {str(e)}")
        raise ValueError(f"Database error: {str(e)}")
    except Exception as e:
        logger.error(f"Error retrieving verification documents: {str(e)}")
        raise ValueError(f"Failed to retrieve verification documents: {str(e)}")

def get_verification_document_by_id(doc_id: str) -> Optional[VerificationDocument]:
    """Get a specific verification document by ID"""
    try:
        from bson import ObjectId
        
        doc = VerificationDocumentModel.collection.find_one({"_id": ObjectId(doc_id)})
        
        if not doc:
            return None
        
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        
        return VerificationDocument(**doc)
        
    except PyMongoError as e:
        logger.error(f"MongoDB error: {str(e)}")
        raise ValueError(f"Database error: {str(e)}")
    except Exception as e:
        logger.error(f"Error retrieving verification document: {str(e)}")
        raise ValueError(f"Failed to retrieve verification document: {str(e)}")

def delete_verification_document(doc_id: str) -> bool:
    """Delete a verification document by ID"""
    try:
        from bson import ObjectId
        
        result = VerificationDocumentModel.collection.delete_one({"_id": ObjectId(doc_id)})
        
        return result.deleted_count > 0
        
    except PyMongoError as e:
        logger.error(f"MongoDB error: {str(e)}")
        raise ValueError(f"Database error: {str(e)}")
    except Exception as e:
        logger.error(f"Error deleting verification document: {str(e)}")
        raise ValueError(f"Failed to delete verification document: {str(e)}")

def get_all_verification_documents() -> List[VerificationDocumentResponse]:
    """Get all verification documents"""
    try:
        documents = list(VerificationDocumentModel.collection.find().sort("created_at", -1))
        
        result = []
        for doc in documents:
            doc["id"] = str(doc["_id"])
            del doc["_id"]
            result.append(VerificationDocumentResponse(**doc))
        
        return result
        
    except PyMongoError as e:
        logger.error(f"MongoDB error: {str(e)}")
        raise ValueError(f"Database error: {str(e)}")
    except Exception as e:
        logger.error(f"Error retrieving all verification documents: {str(e)}")
        raise ValueError(f"Failed to retrieve verification documents: {str(e)}")
