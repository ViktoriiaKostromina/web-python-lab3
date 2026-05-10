from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import mongo_crud
from seed import seed_database


app = FastAPI(
    title="Лабораторна робота 3",
    description="FastAPI-додаток для керування навчальними курсами з базою даних MongoDB. Виконала: Вікторія Костроміна.",
    version="3.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
def on_startup() -> None:
    seed_database()


def normalize_role(role: str | None) -> str:
    return "admin" if role == "admin" else "user"


def role_query(role: str) -> str:
    return f"?role={normalize_role(role)}"


def parse_tags(tags: str) -> list[str]:
    return [tag.strip().lower() for tag in tags.split(",") if tag.strip()]


def admin_required(role: str | None) -> HTMLResponse | None:
    if normalize_role(role) != "admin":
        return HTMLResponse(
            content="""
            <html>
                <head><title>Доступ заборонено</title></head>
                <body>
                    <h1>Доступ заборонено</h1>
                    <p>Ця сторінка доступна тільки для адміністратора.</p>
                    <p><a href="/courses?role=user">Назад до курсів</a></p>
                </body>
            </html>
            """,
            status_code=403,
        )
    return None


@app.get("/", response_class=HTMLResponse)
def home(request: Request, role: str | None = Query(default="user")):
    current_role = normalize_role(role)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "role": current_role,
            "role_query": role_query(current_role),
            "courses_count": len(mongo_crud.get_courses()),
            "users_count": len(mongo_crud.get_users()),
            "enrollments_count": len(mongo_crud.get_enrollments()),
        },
    )


@app.get("/courses", response_class=HTMLResponse)
def list_courses(request: Request, role: str | None = Query(default="user")):
    current_role = normalize_role(role)
    return templates.TemplateResponse(
        request,
        "courses.html",
        {
            "role": current_role,
            "role_query": role_query(current_role),
            "courses": mongo_crud.get_courses(),
        },
    )


@app.get("/courses/{course_id}", response_class=HTMLResponse)
def course_detail(request: Request, course_id: str, role: str | None = Query(default="user")):
    current_role = normalize_role(role)
    course = mongo_crud.get_course(course_id)
    if course is None:
        return HTMLResponse("<h1>Курс не знайдено</h1><p><a href='/courses'>Назад до курсів</a></p>", status_code=404)

    current_user = mongo_crud.get_first_user_by_role("user")
    current_enrollment = None
    if current_user is not None:
        current_enrollment = mongo_crud.get_enrollment_by_user_course(current_user["id"], course["id"])

    course_enrollments = [
        enrollment for enrollment in mongo_crud.get_enrollments() if enrollment["course"]["id"] == course["id"]
    ]

    return templates.TemplateResponse(
        request,
        "course_detail.html",
        {
            "role": current_role,
            "role_query": role_query(current_role),
            "course": course,
            "current_enrollment": current_enrollment,
            "course_enrollments": course_enrollments,
        },
    )


@app.get("/admin/courses/new", response_class=HTMLResponse)
def new_course_form(request: Request, role: str | None = Query(default="user")):
    denied = admin_required(role)
    if denied:
        return denied

    current_role = normalize_role(role)
    return templates.TemplateResponse(
        request,
        "course_form.html",
        {
            "role": current_role,
            "role_query": role_query(current_role),
            "course": None,
            "form_title": "Додати курс",
            "action_url": f"/admin/courses/new{role_query(current_role)}",
        },
    )


@app.post("/admin/courses/new")
def create_course(
    role: str | None = Query(default="user"),
    title: str = Form(...),
    description: str = Form(...),
    teacher: str = Form(...),
    hours: int = Form(...),
    tags: str = Form(""),
    level: str = Form("beginner"),
):
    denied = admin_required(role)
    if denied:
        return denied

    mongo_crud.create_course(
        title=title,
        description=description,
        teacher=teacher,
        hours=hours,
        tags=parse_tags(tags),
        level=level,
    )
    return RedirectResponse(url="/courses?role=admin", status_code=303)


@app.get("/admin/courses/{course_id}/edit", response_class=HTMLResponse)
def edit_course_form(request: Request, course_id: str, role: str | None = Query(default="user")):
    denied = admin_required(role)
    if denied:
        return denied

    course = mongo_crud.get_course(course_id)
    if course is None:
        return HTMLResponse("<h1>Курс не знайдено</h1><p><a href='/courses?role=admin'>Назад до курсів</a></p>", status_code=404)

    current_role = normalize_role(role)
    return templates.TemplateResponse(
        request,
        "course_form.html",
        {
            "role": current_role,
            "role_query": role_query(current_role),
            "course": course,
            "form_title": "Змінити курс",
            "action_url": f"/admin/courses/{course['id']}/edit{role_query(current_role)}",
        },
    )


@app.post("/admin/courses/{course_id}/edit")
def update_course(
    course_id: str,
    role: str | None = Query(default="user"),
    title: str = Form(...),
    description: str = Form(...),
    teacher: str = Form(...),
    hours: int = Form(...),
    tags: str = Form(""),
    level: str = Form("beginner"),
):
    denied = admin_required(role)
    if denied:
        return denied

    course = mongo_crud.update_course(
        course_id=course_id,
        title=title,
        description=description,
        teacher=teacher,
        hours=hours,
        tags=parse_tags(tags),
        level=level,
    )
    if course is None:
        return HTMLResponse("<h1>Курс не знайдено</h1><p><a href='/courses?role=admin'>Назад до курсів</a></p>", status_code=404)

    return RedirectResponse(url=f"/courses/{course['id']}?role=admin", status_code=303)


@app.post("/admin/courses/{course_id}/delete")
def delete_course(course_id: str, role: str | None = Query(default="user")):
    denied = admin_required(role)
    if denied:
        return denied

    mongo_crud.delete_course(course_id)
    return RedirectResponse(url="/courses?role=admin", status_code=303)


@app.post("/courses/{course_id}/enroll")
def enroll_in_course(course_id: str, role: str | None = Query(default="user")):
    if normalize_role(role) == "admin":
        return RedirectResponse(url=f"/courses/{course_id}?role=admin", status_code=303)

    user = mongo_crud.get_first_user_by_role("user")
    course = mongo_crud.get_course(course_id)
    if user is None or course is None:
        return HTMLResponse("<h1>Запис недоступний</h1><p><a href='/courses'>Назад до курсів</a></p>", status_code=404)

    mongo_crud.create_enrollment(user_id=user["id"], course_id=course["id"])
    return RedirectResponse(url=f"/courses/{course['id']}?role=user", status_code=303)


@app.get("/users", response_class=HTMLResponse)
def list_users(request: Request, role: str | None = Query(default="user")):
    current_role = normalize_role(role)
    return templates.TemplateResponse(
        request,
        "users.html",
        {
            "role": current_role,
            "role_query": role_query(current_role),
            "users": mongo_crud.get_users(),
        },
    )


@app.get("/enrollments", response_class=HTMLResponse)
def list_enrollments(request: Request, role: str | None = Query(default="user")):
    current_role = normalize_role(role)
    return templates.TemplateResponse(
        request,
        "enrollments.html",
        {
            "role": current_role,
            "role_query": role_query(current_role),
            "enrollments": mongo_crud.get_enrollments(),
        },
    )


@app.get("/admin/mongodb/tools", response_class=HTMLResponse)
def mongodb_tools(request: Request, role: str | None = Query(default="user")):
    denied = admin_required(role)
    if denied:
        return denied

    current_role = normalize_role(role)
    return templates.TemplateResponse(
        request,
        "mongo_tools.html",
        {
            "role": current_role,
            "role_query": role_query(current_role),
            "connection_status": mongo_crud.check_mongodb_connection(),
            "tools": mongo_crud.get_mongodb_tools_data(),
        },
    )
