from pymongo import MongoClient
from app.schemas import DocumentCreate, DocumentResponse
from app.utils import get_settings
from typing import List, Dict, Any
import logging
import base64
from bson import ObjectId

logger = logging.getLogger(__name__)
settings = get_settings()

client = MongoClient(settings.mongo_uri)
db = client[settings.mongo_db_name]
documents_collection = db["documents"]
users_collection = db["users"]  # Collection for user data

def save_document(document: DocumentCreate) -> DocumentResponse:
    """Save document to MongoDB"""
    try:
        doc_dict = document.dict()
        result = documents_collection.insert_one(doc_dict)
        return DocumentResponse(
            id=str(result.inserted_id),
            **doc_dict
        )
    except Exception as e:
        logger.error(f"Error saving document: {str(e)}")
        raise ValueError(f"Failed to save document: {str(e)}")

def get_documents() -> List[DocumentResponse]:
    """Get all documents from MongoDB"""
    try:
        docs = []
        for doc in documents_collection.find():
            doc["id"] = str(doc["_id"])
            docs.append(DocumentResponse(**doc))
        return docs
    except Exception as e:
        logger.error(f"Error getting documents: {str(e)}")
        raise ValueError(f"Failed to get documents: {str(e)}")

def get_user_by_id(user_id: str) -> Dict[str, Any]:
    """Get user data by ID from MongoDB"""
    try:
        user = users_collection.find_one({"user_id": user_id})
        if user:
            user["_id"] = str(user["_id"])  # Convert ObjectId to string
        return user
    except Exception as e:
        logger.error(f"Error getting user by ID {user_id}: {str(e)}")
        raise ValueError(f"Failed to get user data: {str(e)}")

def get_business_by_cr_number(cr_number: str) -> Dict[str, Any]:
    """Get business data by Commercial Registration number"""
    try:
        business = db.businesses.find_one({"commercial_registration_no": cr_number})
        if business:
            business["_id"] = str(business["_id"])
        return business
    except Exception as e:
        logger.error(f"Error getting business by CR number: {str(e)}")
        raise ValueError(f"Failed to get business data: {str(e)}")