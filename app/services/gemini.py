import google.generativeai as genai
from app.utils import get_settings
from PIL import Image
import io
import logging
import json 
from pdf2image import convert_from_bytes

logger = logging.getLogger(__name__)
settings = get_settings()
genai.configure(api_key=settings.gemini_api_key)

def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    """Extract text from document using Gemini with improved JSON formatting"""
    try:
        if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            return _process_image_file(file_bytes, filename)
        elif filename.lower().endswith('.txt'):
            return _process_text_file(file_bytes, filename)
        elif filename.lower().endswith('.pdf'):
            return _process_pdf_file(file_bytes, filename)
        else:
            raise ValueError(f"Unsupported file format: {filename}")
    except Exception as e:
        logger.error(f"Error in extract_text_from_file: {str(e)}")
        raise

def _process_image_file(file_bytes: bytes, filename: str) -> str:
    try:
        logger.info(f"Processing image file: {filename}")
        image = Image.open(io.BytesIO(file_bytes))
        max_size = (1024, 1024)
        if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
            logger.info(f"Resizing image from {image.size} to fit {max_size}")
            image.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        model = genai.GenerativeModel('gemini-2.0-flash')
        generation_config = genai.types.GenerationConfig(
            temperature=0.1,
            max_output_tokens=8192,
        )
        
        prompt = """
        Extract all text and data from this Saudi Arabian commercial registration certificate. 
        Return the data in a clean JSON format with this structure:
        {
            "document_type": "commercial_registration",
            "commercial_registration_no": "registration number",
            "issue_date": "date of issue (YYYY-MM-DD)",
            "expiry_date": "expiry date (YYYY-MM-DD)",
            "registration_type": "type of registration",
            "business_name": "official business name",
            "legal_form": "legal structure",
            "commercial_name": "commercial name",
            "head_office_location": "head office location",
            "cr_status": "status of registration (e.g., Active/Expired)",
            "activities": ["list of commercial activities"],
            "owners_partners": ["list of owners or partners with IDs"],
            "national_address": "national address"
        }

        Instructions:
        1. Return *only* valid JSON. Do not include markdown, code fences, or any text outside the JSON.
        2. Extract all visible fields exactly as they appear in the document.
        3. Use the exact field names shown above.
        4. If a field is missing, omit it from the JSON.
        5. Map common aliases: 'CR Number', 'CR No.' → 'commercial_registration_no'; 'Issue Date' → 'issue_date'; etc.
        6. Dates must be in YYYY-MM-DD format. Convert formats like 'DD/MM/YYYY' or '14 March 2024' to 'YYYY-MM-DD'.
        7. For arrays (activities, owners_partners), use [] even for single items.
        8. If no business-related fields are found, return an empty JSON object: {}.
        9. Maintain exact text from document (don't modify names/numbers).
        """
        
        response = model.generate_content([prompt, image], generation_config=generation_config)
        
        if response.text:
            response_text = response.text.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:].rstrip("```").strip()
            elif response_text.startswith("```"):
                response_text = response_text[3:].rstrip("```").strip()
            try:
                json.loads(response_text)
                return response_text
            except json.JSONDecodeError as e:
                logger.error(f"Gemini response is not valid JSON: {response_text[:500]}...")
                return json.dumps({"error": f"Invalid JSON from Gemini: {str(e)}"})
        return json.dumps({})
            
    except Exception as e:
        logger.error(f"Failed to process image: {str(e)}")
        raise ValueError(f"Failed to process image: {str(e)}")

def _process_text_file(file_bytes: bytes, filename: str) -> str:
    """Process text files"""
    try:
        logger.info(f"Processing text file: {filename}")
        file_content = file_bytes.decode('utf-8')
        return file_content.strip()
    except UnicodeDecodeError:
        logger.error("Failed to decode text file")
        raise ValueError("Failed to decode text file. Please ensure it's a valid UTF-8 text file.")
    except Exception as e:
        logger.error(f"Failed to process text file: {str(e)}")
        raise ValueError(f"Failed to process text file: {str(e)}")

def _process_pdf_file(file_bytes: bytes, filename: str) -> str:
    """Process PDF files by converting to images with improved data extraction"""
    try:
        logger.info(f"Processing PDF file: {filename}")
        images = convert_from_bytes(
            file_bytes,
            dpi=200,
            fmt='jpeg',
            thread_count=4
        )
        
        if not images:
            raise ValueError("PDF conversion failed - no pages extracted")
        
        model = genai.GenerativeModel('gemini-1.5-flash')
        generation_config = genai.types.GenerationConfig(
            temperature=0.1,
            max_output_tokens=8192,
        )
        
        extracted_data = []
        
        for i, image in enumerate(images):
            logger.info(f"Processing page {i+1} of {len(images)}")
            max_size = (1024, 1024)
            if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
                image.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            prompt = f"""
            Extract data from this Saudi Arabian commercial registration document with STRICT adherence to these requirements:

            1. FIELD MAPPING (handle all variations):
            - "CR Number", "CR No.", "Commercial Registration No." → "commercial_registration_no"
            - "Issue Date", "Date of Issue" → "issue_date" (format: YYYY-MM-DD)
            - "Expiry Date", "Expiration Date" → "expiry_date" (format: YYYY-MM-DD)
            - "Legal Form", "Company Type" → "legal_form"
            - "Business Name", "Company Name" → "business_name"
            - "Registration Type" → "registration_type"
            - "Commercial Name" → "commercial_name"
            - "Head Office Location" → "head_office_location"
            - "CR Status" → "cr_status"
            - "Commercial Activities" → "activities" (as array)
            - "Owners/Partners", "Partners" → "owners_partners" (as array with IDs)
            - "National Address" → "national_address"

            2. DATE HANDLING RULES:
            - Convert all dates to YYYY-MM-DD format
            - For day/month-only dates: 
                - "14 March 2024" → "2024-03-14"
                - "30 November 2024" → "2024-11-30"
            - Reject ambiguous dates (like 04/05/2023 without clear day/month)

            3. REQUIRED OUTPUT FORMAT (JSON):
            {{
                "document_type": "commercial_registration",
                "commercial_registration_no": "1040832963",
                "issue_date": "2024-03-14",
                "expiry_date": "2024-11-30",
                "registration_type": "Branch Office",
                "business_name": "Green Planet Enterprises",
                "legal_form": "Branch Office",
                "commercial_name": "Green",
                "head_office_location": "Riyadh, Saudi Arabia",
                "cr_status": "Expired",
                "activities": ["IT Consulting", "Software Development"],
                "owners_partners": [
                    "Sara Al Dossary (ID: 1010003333)",
                    "Hassan Al Qahtani (ID: 1010004444)"
                ],
                "national_address": "Building No. 112, Street 92, Al Olaya District, Riyadh 12241, Saudi Arabia"
            }}

            4. CRITICAL INSTRUCTIONS:
            - RETURN ONLY VALID JSON - no markdown, no explanations
            - Include ALL visible business information
            - Maintain EXACT text from document (don't modify names/numbers)
            - For arrays: always use [] even if single item
            - If field is missing, OMIT it completely
            - Convert dates to Gregorian when needed
            - Handle multi-page documents by combining data
            - Verify CR number is 10 digits (add leading zeros if needed)

            5. COMMON SAUDI-SPECIFIC CASES:
            - National address format: "Building X, Street Y, District, City 12345"
            - Common registration types: Branch Office, Joint Stock, Limited Liability
            - CR status: Active, Expired
            """

            response = model.generate_content([prompt, image], generation_config=generation_config)
            
            if response.text:
                response_text = response.text.strip()
                if response_text.startswith("```json"):
                    response_text = response_text[7:].rstrip("```").strip()
                elif response_text.startswith("```"):
                    response_text = response_text[3:].rstrip("```").strip()
                
                try:
                    page_data = json.loads(response_text)
                    if page_data:  # Process non-empty pages
                        page_data["page_number"] = i+1
                        extracted_data.append(page_data)
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON on page {i+1}: {response_text[:200]}...")
        
        if not extracted_data:
            return json.dumps({})
        
        if len(extracted_data) == 1:
            result = extracted_data[0]
        else:
            result = {
                "document_type": "multi_page_document",
                "total_pages": len(extracted_data),
                "pages": extracted_data
            }
        
        return json.dumps(result, indent=2)
        
    except Exception as e:
        logger.error(f"Failed to process PDF: {str(e)}")
        raise ValueError(f"Document processing error: {str(e)}")