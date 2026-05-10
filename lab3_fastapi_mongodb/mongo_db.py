import os
from typing import Any

from bson import ObjectId
from pymongo import MongoClient


MONGO_URI = os.getenv("LAB3_MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB_NAME = os.getenv("LAB3_MONGO_DB_NAME", "lab3_courses_db")

client = MongoClient(MONGO_URI)
db = client[MONGO_DB_NAME]

users_collection = db["users"]
courses_collection = db["courses"]
enrollments_collection = db["enrollments"]


def object_id_to_str(document: dict[str, Any] | None) -> dict[str, Any] | None:
    if document is None:
        return None

    result = dict(document)
    if "_id" in result:
        result["id"] = str(result["_id"])
    return result


def parse_object_id(value: str | ObjectId | None) -> ObjectId | None:
    if isinstance(value, ObjectId):
        return value
    if value is None or not ObjectId.is_valid(value):
        return None
    return ObjectId(value)
