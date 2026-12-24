from pydantic import BaseModel
from typing import Optional, List
from datetime import date

class User(BaseModel):
    user_id: str
    full_name: str
    date_of_birth: Optional[date]
    company_name: str
    registration_number: str
    issue_date: Optional[date]
    expiry_date: Optional[date]
    issuing_authority: Optional[str]
    address: Optional[str]
    contact_email: Optional[str]
    phone_number: Optional[str]
    activities: Optional[List[str]] = None
    owners_partners: Optional[List[str]] = None
    national_address: Optional[str] = None