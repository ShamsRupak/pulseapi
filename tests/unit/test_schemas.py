import pytest
from pydantic import ValidationError

from app.schemas.project import ProjectCreate
from app.schemas.user import UserCreate


class TestUserCreateSchema:
    def test_valid_user(self):
        user = UserCreate(email="test@example.com", password="securepass123", full_name="John Doe")
        assert user.email == "test@example.com"

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            UserCreate(email="notanemail", password="securepass123", full_name="John Doe")

    def test_short_password(self):
        with pytest.raises(ValidationError):
            UserCreate(email="test@example.com", password="short", full_name="John Doe")

    def test_empty_name(self):
        with pytest.raises(ValidationError):
            UserCreate(email="test@example.com", password="securepass123", full_name="")


class TestProjectCreateSchema:
    def test_valid_project(self):
        project = ProjectCreate(name="My Project", slug="my-project")
        assert project.slug == "my-project"

    def test_invalid_slug_uppercase(self):
        with pytest.raises(ValidationError):
            ProjectCreate(name="My Project", slug="My-Project")

    def test_invalid_slug_spaces(self):
        with pytest.raises(ValidationError):
            ProjectCreate(name="My Project", slug="my project")

    def test_valid_slug_with_numbers(self):
        project = ProjectCreate(name="Project 1", slug="project-1")
        assert project.slug == "project-1"
