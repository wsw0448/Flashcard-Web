from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlmodel import Session, select

from database import get_session
from models import User, UserForm


router = APIRouter()

templates = Jinja2Templates(directory="templates")


@router.get("/")
def read_root(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "Flashcard App"},
    )


@router.get("/users")
def users_page(
    request: Request,
    session: Session = Depends(get_session),
):
    users = session.exec(select(User)).all()

    return templates.TemplateResponse(
        request=request,
        name="users/list.html",
        context={
            "users": users,
            "active": "users",
        },
    )


@router.get("/users/new")
def new_user_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="users/form.html",
        context={
            "heading": "New user",
            "action": "/users",
            "values": {},
            "errors": {},
            "active": "users",
        },
    )


def collect_errors(exc: ValidationError) -> dict:
    """Turn a Pydantic ValidationError into {field_name: message}."""
    return {err["loc"][0]: err["msg"] for err in exc.errors()}


@router.post("/users")
def create_user_page(
    request: Request,
    username: str = Form(""),
    email: str = Form(""),
    session: Session = Depends(get_session),
):
    values = {
        "username": username.strip(),
        "email": email.strip(),
    }

    # 1. Validate form data with Pydantic
    try:
        form = UserForm(**values)
    except ValidationError as exc:
        return templates.TemplateResponse(
            request=request,
            name="users/form.html",
            context={
                "heading": "New user",
                "action": "/users",
                "values": values,
                "errors": collect_errors(exc),
                "active": "users",
            },
            status_code=400,
        )

    # 2. Check whether the email is already registered
    taken = session.exec(
        select(User).where(User.email == form.email)
    ).first()

    if taken:
        return templates.TemplateResponse(
            request=request,
            name="users/form.html",
            context={
                "heading": "New user",
                "action": "/users",
                "values": values,
                "errors": {
                    "email": "That email is already registered."
                },
                "active": "users",
            },
            status_code=400,
        )

    # 3. Save the valid user
    session.add(
        User(
            username=form.username,
            email=form.email,
        )
    )
    session.commit()

    return RedirectResponse(
        url="/users",
        status_code=status.HTTP_303_SEE_OTHER,
    )
