from datetime import datetime

from mongo_db import courses_collection, enrollments_collection, users_collection
from mongo_crud import create_course, create_user, ensure_indexes


def seed_database() -> None:
    ensure_indexes()
    has_users = users_collection.count_documents({}) > 0
    has_courses = courses_collection.count_documents({}) > 0
    if has_users or has_courses:
        return

    create_user(username="admin", full_name="Адміністратор", role="admin")
    user = create_user(username="student", full_name="Вікторія Костроміна", role="user")

    python_course = create_course(
        title="Основи Python",
        description="Прості програми на Python, функції та робота з модулями.",
        teacher="Іван Петренко",
        hours=36,
        tags=["python", "programming", "basics"],
        level="beginner",
    )
    create_course(
        title="FastAPI",
        description="Маршрути, HTML-шаблони, форми та робота з вебдодатком.",
        teacher="Олена Шевченко",
        hours=42,
        tags=["python", "web", "api"],
        level="middle",
    )
    create_course(
        title="Бази даних MongoDB",
        description="Документи, колекції, фільтрація, індекси та агрегація.",
        teacher="Андрій Коваленко",
        hours=30,
        tags=["mongodb", "database", "nosql"],
        level="beginner",
    )

    enrollments_collection.insert_one(
        {
            "user_id": user["_id"],
            "course_id": python_course["_id"],
            "enrolled_at": datetime(2026, 1, 10, 9, 0),
        }
    )
