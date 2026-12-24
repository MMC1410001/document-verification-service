from typing import Literal, Optional, List, Dict, Any
from pydantic import BaseModel

'''in database- master data is in table business, uploaded data after verification
is added to separate documents table'''

class BusinessDocument(BaseModel):
    document_type: Literal["commercial_registration"] = "commercial_registration"
    business_name: str
    commercial_registration_no: str
    chamber: str
    legal_form: Optional[str] = None
    issue_date: str
    expiry_date: str
    address: Optional[str] = None
    activities: Optional[List[str]] = None
    owners_partners: Optional[List[str]] = None
    national_address: Optional[str] = None

class DocumentCreate(BaseModel):
    filename: str
    content: str
    extracted_text: str
    document_type: str = "commercial_registration"
    document_id: Optional[str] = None

class DocumentResponse(DocumentCreate):
    id: str

class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    verification_result: Dict[str, Any]

class VerificationDocumentResponse(BaseModel):
    verified: bool
    is_valid: bool  # Added this field
    message: str
    details: Dict[str, Any]
    cr_number: Optional[str]