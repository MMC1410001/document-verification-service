#NOT required.


'''
import json
import logging
from typing import Dict, Any, List, Optional
from app.schemas import VerificationResult, FieldMatch, VerificationDocument
from app.services.verification_db import get_verification_documents

logger = logging.getLogger(__name__)

class DocumentVerificationService:
    def __init__(self):
        self.verification_threshold = 0.8  # 80% match required for verification
        
    def verify_document(self, extracted_text: str, document_type: str = None) -> VerificationResult:
        """
        Verify uploaded document against reference database
        """
        try:
            # Parse extracted JSON data
            uploaded_data = self._parse_extracted_data(extracted_text)
            if not uploaded_data:
                return self._create_failed_result("Failed to parse extracted data")
            
            # Get reference documents from database
            reference_docs = get_verification_documents(document_type)
            
            if not reference_docs:
                return self._create_failed_result("No reference documents found for comparison")
            
            # Find best match
            best_match = self._find_best_match(uploaded_data, reference_docs)
            
            if not best_match:
                return self._create_failed_result("No matching document found in reference database")
            
            return best_match
            
        except Exception as e:
            logger.error(f"Error in document verification: {str(e)}")
            return self._create_failed_result(f"Verification failed: {str(e)}")
    
    def _parse_extracted_data(self, extracted_text: str) -> Optional[Dict[str, Any]]:
        """Parse extracted JSON data from text"""
        try:
            # Try to parse as JSON first
            if extracted_text.strip().startswith('{'):
                return json.loads(extracted_text.strip())
            
            # If not JSON, try to extract JSON from text
            start_idx = extracted_text.find('{')
            end_idx = extracted_text.rfind('}')
            
            if start_idx != -1 and end_idx != -1:
                json_str = extracted_text[start_idx:end_idx + 1]
                return json.loads(json_str)
            
            logger.warning("Could not parse extracted data as JSON")
            return None
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {str(e)}")
            return None
    
    def _find_best_match(self, uploaded_data: Dict[str, Any], reference_docs: List[VerificationDocument]) -> VerificationResult:
        """Find the best matching document from reference database"""
        best_match_result = None
        highest_match_percentage = 0.0
        
        for ref_doc in reference_docs:
            match_result = self._compare_documents(uploaded_data, ref_doc)
            
            if match_result.overall_match_percentage > highest_match_percentage:
                highest_match_percentage = match_result.overall_match_percentage
                best_match_result = match_result
        
        return best_match_result or self._create_failed_result("No suitable match found")
    
    def _compare_documents(self, uploaded_data: Dict[str, Any], ref_doc: VerificationDocument) -> VerificationResult:
        """Compare uploaded document data with reference document"""
        field_matches = []
        total_fields = 0
        matched_fields = 0
        
        # Only check fields that are present in the uploaded document
        for field_name, uploaded_value in uploaded_data.items():
            # Skip empty or None values in uploaded document
            if uploaded_value is None or (isinstance(uploaded_value, str) and uploaded_value.strip() == ""):
                continue
                
            total_fields += 1
            reference_value = ref_doc.extracted_data.get(field_name)
            
            # Check for exact match
            is_match = self._is_exact_match(uploaded_value, reference_value)
            
            if is_match:
                matched_fields += 1
            
            field_matches.append(FieldMatch(
                field_name=field_name,
                uploaded_value=uploaded_value,
                reference_value=reference_value,
                is_match=is_match,
                confidence=1.0 if is_match else 0.0
            ))
        
        # Handle case where no valid fields to compare
        if total_fields == 0:
            return self._create_failed_result("No valid fields found in uploaded document for comparison")
        
        # Calculate overall match percentage
        match_percentage = (matched_fields / total_fields) * 100
        
        # Determine if document is verified
        is_verified = match_percentage >= (self.verification_threshold * 100)
        
        message = self._generate_verification_message(is_verified, match_percentage, matched_fields, total_fields)
        
        return VerificationResult(
            is_verified=is_verified,
            overall_match_percentage=match_percentage,
            matched_document_id=ref_doc.id if hasattr(ref_doc, 'id') else None,
            matched_document_type=ref_doc.document_type,
            field_matches=field_matches,
            total_fields_compared=total_fields,
            matched_fields_count=matched_fields,
            message=message
        )
    
    def _is_exact_match(self, uploaded_value: Any, reference_value: Any) -> bool:
        """Check if two values are exactly equal"""
        # If reference value is None or empty, it's not a match
        if reference_value is None or (isinstance(reference_value, str) and reference_value.strip() == ""):
            return False
        
        # Convert to strings for comparison and normalize
        str1 = str(uploaded_value).strip().lower()
        str2 = str(reference_value).strip().lower()
        
        return str1 == str2
    
    def _generate_verification_message(self, is_verified: bool, match_percentage: float, matched_fields: int, total_fields: int) -> str:
        """Generate human-readable verification message"""
        if is_verified:
            return f"Document verified successfully! {matched_fields}/{total_fields} fields matched ({match_percentage:.1f}% match)"
        else:
            return f"Document verification failed. Only {matched_fields}/{total_fields} fields matched ({match_percentage:.1f}% match). Minimum required: {self.verification_threshold * 100:.1f}%"
    
    def _create_failed_result(self, message: str) -> VerificationResult:
        """Create a failed verification result"""
        return VerificationResult(
            is_verified=False,
            overall_match_percentage=0.0,
            matched_document_id=None,
            matched_document_type=None,
            field_matches=[],
            total_fields_compared=0,
            matched_fields_count=0,
            message=message
        )

# Global instance
verification_service = DocumentVerificationService()
'''