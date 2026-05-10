from datetime import datetime
from typing import Any

from pymongo import ASCENDING, DESCENDING

from mongo_db import (
    MONGO_DB_NAME,
    client,
    courses_collection,
    enrollments_collection,
    object_id_to_str,
    parse_object_id,
    users_collection,
)


def serialize_course(course: dict[str, Any] | None) -> dict[str, Any] | None:
    return object_id_to_str(course)


def serialize_user(user: dict[str, Any] | None) -> dict[str, Any] | None:
    return object_id_to_str(user)


def serialize_enrollment(enrollment: dict[str, Any] | None) -> dict[str, Any] | None:
    if enrollment is None:
        return None
    result = object_id_to_str(enrollment)
    result["user_id"] = str(result["user_id"])
    result["course_id"] = str(result["course_id"])
    return result


def ensure_indexes() -> None:
    users_collection.create_index("username", unique=True)
    courses_collection.create_index("title")
    courses_collection.create_index("level")
    courses_collection.create_index("tags")
    enrollments_collection.create_index([("user_id", ASCENDING), ("course_id", ASCENDING)], unique=True)


def get_users() -> list[dict[str, Any]]:
    return [serialize_user(user) for user in users_collection.find().sort("_id", ASCENDING)]


def get_first_user_by_role(role: str) -> dict[str, Any] | None:
    return serialize_user(users_collection.find_one({"role": role}, sort=[("_id", ASCENDING)]))


def create_user(username: str, full_name: str, role: str) -> dict[str, Any]:
    user = {
        "username": username,
        "full_name": full_name,
        "role": role,
    }
    result = users_collection.insert_one(user)
    return serialize_user(users_collection.find_one({"_id": result.inserted_id}))


def get_courses() -> list[dict[str, Any]]:
    return [serialize_course(course) for course in courses_collection.find().sort("_id", ASCENDING)]


def get_course(course_id: str) -> dict[str, Any] | None:
    object_id = parse_object_id(course_id)
    if object_id is None:
        return None
    return serialize_course(courses_collection.find_one({"_id": object_id}))


def create_course(
    title: str,
    description: str,
    teacher: str,
    hours: int,
    tags: list[str],
    level: str,
) -> dict[str, Any]:
    course = {
        "title": title,
        "description": description,
        "teacher": teacher,
        "hours": hours,
        "tags": tags,
        "level": level,
    }
    result = courses_collection.insert_one(course)
    return serialize_course(courses_collection.find_one({"_id": result.inserted_id}))


def update_course(
    course_id: str,
    title: str,
    description: str,
    teacher: str,
    hours: int,
    tags: list[str],
    level: str,
) -> dict[str, Any] | None:
    object_id = parse_object_id(course_id)
    if object_id is None:
        return None

    courses_collection.update_one(
        {"_id": object_id},
        {
            "$set": {
                "title": title,
                "description": description,
                "teacher": teacher,
                "hours": hours,
                "tags": tags,
                "level": level,
            }
        },
    )
    return get_course(course_id)


def delete_course(course_id: str) -> bool:
    object_id = parse_object_id(course_id)
    if object_id is None:
        return False

    result = courses_collection.delete_one({"_id": object_id})
    enrollments_collection.delete_many({"course_id": object_id})
    return result.deleted_count > 0


def get_enrollments() -> list[dict[str, Any]]:
    pipeline = [
        {"$sort": {"enrolled_at": ASCENDING}},
        {
            "$lookup": {
                "from": "users",
                "localField": "user_id",
                "foreignField": "_id",
                "as": "user",
            }
        },
        {"$unwind": "$user"},
        {
            "$lookup": {
                "from": "courses",
                "localField": "course_id",
                "foreignField": "_id",
                "as": "course",
            }
        },
        {"$unwind": "$course"},
    ]
    enrollments = []
    for enrollment in enrollments_collection.aggregate(pipeline):
        item = serialize_enrollment(enrollment)
        item["user"] = serialize_user(enrollment["user"])
        item["course"] = serialize_course(enrollment["course"])
        enrollments.append(item)
    return enrollments


def get_enrollment_by_user_course(user_id: str, course_id: str) -> dict[str, Any] | None:
    user_object_id = parse_object_id(user_id)
    course_object_id = parse_object_id(course_id)
    if user_object_id is None or course_object_id is None:
        return None

    enrollment = enrollments_collection.find_one(
        {
            "user_id": user_object_id,
            "course_id": course_object_id,
        }
    )
    return serialize_enrollment(enrollment)


def create_enrollment(user_id: str, course_id: str) -> dict[str, Any] | None:
    user_object_id = parse_object_id(user_id)
    course_object_id = parse_object_id(course_id)
    if user_object_id is None or course_object_id is None:
        return None

    existing = enrollments_collection.find_one(
        {
            "user_id": user_object_id,
            "course_id": course_object_id,
        }
    )
    if existing is not None:
        return serialize_enrollment(existing)

    enrollment = {
        "user_id": user_object_id,
        "course_id": course_object_id,
        "enrolled_at": datetime.utcnow(),
    }
    result = enrollments_collection.insert_one(enrollment)
    return serialize_enrollment(enrollments_collection.find_one({"_id": result.inserted_id}))


def check_mongodb_connection() -> dict[str, Any]:
    try:
        client.admin.command("ping")
        return {
            "ok": True,
            "message": "Підключення до MongoDB працює.",
            "database": MONGO_DB_NAME,
        }
    except Exception as error:
        return {
            "ok": False,
            "message": str(error),
            "database": MONGO_DB_NAME,
        }


def get_mongodb_tools_data() -> dict[str, Any]:
    ensure_indexes()
    beginner_level = "beginner"
    selected_tag = "python"

    course_counts_pipeline = [
        {
            "$lookup": {
                "from": "enrollments",
                "localField": "_id",
                "foreignField": "course_id",
                "as": "enrollments",
            }
        },
        {
            "$project": {
                "title": 1,
                "teacher": 1,
                "hours": 1,
                "level": 1,
                "enrollments_count": {"$size": "$enrollments"},
            }
        },
        {"$sort": {"title": ASCENDING}},
    ]
    average_hours_pipeline = [
        {
            "$group": {
                "_id": None,
                "average_hours": {"$avg": "$hours"},
            }
        }
    ]

    average_row = next(courses_collection.aggregate(average_hours_pipeline), None)

    return {
        "counts": {
            "users": users_collection.count_documents({}),
            "courses": courses_collection.count_documents({}),
            "enrollments": enrollments_collection.count_documents({}),
        },
        "collections": client[MONGO_DB_NAME].list_collection_names(),
        "courses_sorted_by_hours": [
            serialize_course(course) for course in courses_collection.find().sort("hours", DESCENDING)
        ],
        "courses_by_level": [
            serialize_course(course) for course in courses_collection.find({"level": beginner_level}).sort("title", ASCENDING)
        ],
        "regex_courses": [
            serialize_course(course) for course in courses_collection.find({"title": {"$regex": "Python", "$options": "i"}})
        ],
        "courses_by_tag": [
            serialize_course(course) for course in courses_collection.find({"tags": selected_tag}).sort("title", ASCENDING)
        ],
        "selected_level": beginner_level,
        "selected_tag": selected_tag,
        "enrollment_counts": [dict(row, id=str(row["_id"])) for row in courses_collection.aggregate(course_counts_pipeline)],
        "average_hours": round(average_row["average_hours"], 2) if average_row else 0,
        "course_indexes": courses_collection.index_information(),
    }
