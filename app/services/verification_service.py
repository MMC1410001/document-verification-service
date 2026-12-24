import logging
import json
from typing import Dict, Any
from app.services.mongodb import get_business_by_cr_number
from app.utils import get_settings
from datetime import datetime

logger = logging.getLogger(__name__)
settings = get_settings()

logger.info("Imported get_business_by_cr_number successfully")

class VerificationService:
    def __init__(self):
        pass

    def verify_document(self, extracted_text: str) -> Dict[str, Any]:
        try:
            doc_data = json.loads(extracted_text)
            return self._verify_cr_document(doc_data)
        except json.JSONDecodeError:
            return {
                "verified": False,
                "message": "Invalid document format - failed to parse extracted text",
                "details": {}
            }

    def _verify_cr_document(self, doc_data: Dict) -> Dict[str, Any]:
        """Special verification for Commercial Registration documents"""
        cr_number = doc_data.get("commercial_registration_no")
        if not cr_number:
            return {
                "verified": False,
                "message": "No Commercial Registration number found",
                "details": {}
            }
        
        try:
            business_data = get_business_by_cr_number(cr_number)
            if not business_data:
                return {
                    "verified": False,
                    "message": f"No business found with CR number {cr_number}",
                    "details": {}
                }
            
            verification_details = {}
            all_verified = True
            date_fields = ["issue_date", "expiry_date"]

            def normalize_date(date_str: str) -> str:
                if not date_str:
                    return ""
                try:
                    # Try DD/MM/YYYY
                    parsed_date = datetime.strptime(date_str, "%d/%m/%Y")
                    return parsed_date.strftime("%Y-%m-%d")
                except ValueError:
                    try:
                        # Try YYYY-MM-DD
                        parsed_date = datetime.strptime(date_str, "%Y-%m-%d")
                        return parsed_date.strftime("%Y-%m-%d")
                    except ValueError:
                        logger.warning(f"Unable to parse date: {date_str}")
                        return date_str
            
            # Check if document is expired
            is_valid = True
            expiry_date_str = business_data.get("expiry_date", "") or doc_data.get("expiry_date", "")
            if expiry_date_str:
                try:
                    expiry_date = datetime.strptime(expiry_date_str, "%Y-%m-%d")
                    if expiry_date < datetime.now():
                        is_valid = False
                except ValueError:
                    try:
                        expiry_date = datetime.strptime(expiry_date_str, "%d/%m/%Y")
                        if expiry_date < datetime.now():
                            is_valid = False
                    except ValueError:
                        logger.warning(f"Unable to parse expiry_date for validity check: {expiry_date_str}")
            
            critical_fields = [
                "business_name",
                "commercial_registration_no",
                "chamber",
                "legal_form",
                "issue_date",
                "expiry_date",
                "activities",
                "owners_partners",
                "national_address",
                "registration_type",
                "legal_form",
                "commercial_name",
                "head_office_location",
                "cr_status"
            ]
            
            for field in critical_fields:
                if field in doc_data:
                    # If field is in document but not in database or is null in database, consider it verified
                    if field not in business_data or business_data.get(field) is None:
                        verification_details[field] = {
                            "document_value": doc_data[field],
                            "database_value": None,
                            "match": True  # Consider it a match if not present in DB
                        }
                        continue
                        
                    if field == "activities" or field == "owners_partners":
                        # Handle list comparison
                        doc_value = sorted([str(x).strip().lower() for x in doc_data[field] or []])
                        db_value = sorted([str(x).strip().lower() for x in business_data.get(field, []) or []])
                        match = doc_value == db_value
                        verification_details[field] = {
                            "document_value": doc_data[field],
                            "database_value": business_data.get(field),
                            "match": match
                        }
                    elif field in date_fields:
                        # Handle date fields
                        doc_value_normalized = normalize_date(doc_data[field])
                        db_value_normalized = normalize_date(business_data.get(field, ""))
                        match = doc_value_normalized == db_value_normalized
                        verification_details[field] = {
                            "document_value": doc_data[field],
                            "database_value": business_data.get(field),
                            "match": match
                        }
                    else:
                        # Handle string fields
                        doc_value = str(doc_data[field]).strip().lower()
                        db_value = str(business_data.get(field, "")).strip().lower()
                        match = doc_value == db_value
                        verification_details[field] = {
                            "document_value": doc_data[field],
                            "database_value": business_data.get(field),
                            "match": match
                        }
                    
                    if not verification_details[field]["match"]:
                        all_verified = False
            
            return {
                "verified": all_verified,
                "is_valid": is_valid,
                "message": "Commercial Registration verification completed" + ("" if is_valid else " but document is expired"),
                "details": verification_details,
                "cr_number": cr_number
            }
        except Exception as e:
            logger.error(f"Error in _verify_cr_document: {str(e)}")
            raise

# Singleton instance
verification_service = VerificationService()

