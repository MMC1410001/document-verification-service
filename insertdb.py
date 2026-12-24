from typing import Literal, Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from pymongo import MongoClient
from bson import ObjectId
from pydantic_settings import BaseSettings

# Assuming you have these models defined as shown in your code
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

class Settings(BaseSettings):
    mongo_uri: str
    mongo_db_name: str

    class Config:
        env_file = ".env"

def get_settings():
    return Settings()

def insert_business_documents(documents: List[Dict[str, Any]]):
    settings = get_settings()
    client = MongoClient(settings.mongo_uri)
    db = client[settings.mongo_db_name]
    business_collection = db["business"]
    
    inserted_ids = []
    for doc in documents:
        # Validate the document against the BusinessDocument model
        business_doc = BusinessDocument(**doc)
        
        # Convert to dictionary and insert
        result = business_collection.insert_one(business_doc.dict())
        inserted_ids.append(str(result.inserted_id))
    
    client.close()
    return inserted_ids

# Example usage with the extracted data
if __name__ == "__main__":
    extracted_data = [
        {
            "document_type": "commercial_registration",
            "business_name": "AlphaTech Solutions",
            "commercial_registration_no": "1059203102",
            "chamber": "Ministry of Commerce",
            "legal_form": "Joint Stock Company",
            "issue_date": "07 November 2024",
            "expiry_date": "07 October 2025",
            "address": "Riyadh, Saudi Arabia",
            "activities": ["E-Commerce", "Logistics Services"],
            "owners_partners": [
                "Fahad Al Saud (ID: 1010001111)",
                "Omar Al Zahrani (ID: 1010002222)"
            ],
            "national_address": "Building No. 112, Street 92, Al Olaya District, Riyadh 12241, Saudi Arabia"
        },
        {
            "document_type": "commercial_registration",
            "business_name": "GlobalTrade Corp",
            "commercial_registration_no": "1050751222",
            "chamber": "Ministry of Commerce",
            "legal_form": "Joint Stock Company",
            "issue_date": "09 January 2024",
            "expiry_date": "25 February 2026",
            "address": "Riyadh, Saudi Arabia",
            "activities": ["IT Consulting", "Software Development"],
            "owners_partners": [
                "Sara Al Dossary (ID: 1010003333)",
                "Hassan Al Qahtani (ID: 1010004444)"
            ],
            "national_address": "Building No. 112, Street 92, Al Olaya District, Riyadh 12241, Saudi Arabia"
        },
        {
        "document_type": "commercial_registration",
        "business_name": "Future Vision Ltd.",
        "commercial_registration_no": "1014231132",
        "chamber": "Ministry of Commerce",
        "legal_form": "Branch Office",
        "issue_date": "03 March 2023",
        "expiry_date": "20 December 2025",
        "address": "Riyadh, Saudi Arabia",
        "activities": [
            "E-Commerce",
            "Logistics Services"
        ],
        "owners_partners": [
            "Mohammed Al Amri (ID: 1010007777)",
            "Nora Al Anazi (ID: 1010008888)"
        ],
        "national_address": "Building No. 112, Street 92, Al Olaya District, Riyadh 12241, Saudi Arabia",
        "cr_status": "Active"
    },
    {
        "document_type": "commercial_registration",
        "business_name": "Saudi Logistics Hub",
        "commercial_registration_no": "1080888608",
        "chamber": "Ministry of Commerce",
        "legal_form": "Sole Proprietorship",
        "issue_date": "26 April 2024",
        "expiry_date": "27 February 2026",
        "address": "Riyadh, Saudi Arabia",
        "activities": [
            "Financial Services",
            "Investment Advisory"
        ],
        "owners_partners": [
            "Mohammed Al Amri (ID: 1010007777)",
            "Nora Al Anazi (ID: 1010008888)"
        ],
        "national_address": "Building No. 112, Street 92, Al Olaya District, Riyadh 12241, Saudi Arabia",
        "cr_status": "Active"
    },
    {
        "document_type": "commercial_registration",
        "business_name": "InnovateX Technologies",
        "commercial_registration_no": "1091617882",
        "chamber": "Ministry of Commerce",
        "legal_form": "Branch Office",
        "issue_date": "14 February 2024",
        "expiry_date": "09 February 2025",
        "address": "Riyadh, Saudi Arabia",
        "activities": [
            "General Trading",
            "Import and Export"
        ],
        "owners_partners": [
            "Fahad Al Saud (ID: 1010001111)",
            "Omar Al Zahrani (ID: 1010002222)"
        ],
        "national_address": "Building No. 112, Street 92, Al Olaya District, Riyadh 12241, Saudi Arabia",
        "cr_status": "Expired"
    },
    {
        "document_type": "commercial_registration",
        "business_name": "Desert Falcon Supplies",
        "commercial_registration_no": "1068579457",
        "chamber": "Ministry of Commerce",
        "legal_form": "Foreign Entity",
        "issue_date": "13 July 2024",
        "expiry_date": "28 June 2026",
        "address": "Riyadh, Saudi Arabia",
        "activities": [
            "Construction",
            "Real Estate Development"
        ],
        "owners_partners": [
            "Abdullah Al Shammari (ID: 1010009999)",
            "Mona Al Otalbi (ID: 1010010000)"
        ],
        "national_address": "Building No. 112, Street 92, Al Olaya District, Riyadh 12241, Saudi Arabia",
        "cr_status": "Active"
    },
    {
        "document_type": "commercial_registration",
        "business_name": "AlphaTech Solutions",
        "commercial_registration_no": "1059203102",
        "chamber": "Ministry of Commerce",
        "legal_form": "Joint Stock Company",
        "issue_date": "07 November 2024",
        "expiry_date": "07 October 2025",
        "address": "Riyadh, Saudi Arabia",
        "activities": [
            "E-Commerce",
            "Logistics Services"
        ],
        "owners_partners": [
            "Fahad Al Saud (ID: 1010001111)",
            "Omar Al Zahrani (ID: 1010002222)"
        ],
        "national_address": "Building No. 112, Street 92, Al Olaya District, Riyadh 12241, Saudi Arabia",
        "cr_status": "Active"
    },
    {
        "document_type": "commercial_registration",
        "business_name": "GlobalTrade Corp",
        "commercial_registration_no": "1050751222",
        "chamber": "Ministry of Commerce",
        "legal_form": "Joint Stock Company",
        "issue_date": "09 January 2024",
        "expiry_date": "25 February 2026",
        "address": "Riyadh, Saudi Arabia",
        "activities": [
            "IT Consulting",
            "Software Development"
        ],
        "owners_partners": [
            "Sara Al Dossary (ID: 1010003333)",
            "Hassan Al Qahtani (ID: 1010004444)"
        ],
        "national_address": "Building No. 112, Street 92, Al Olaya District, Riyadh 12241, Saudi Arabia",
        "cr_status": "Active"
    }
    ]
    
    inserted_ids = insert_business_documents(extracted_data)
    print(f"Inserted documents with IDs: {inserted_ids}")