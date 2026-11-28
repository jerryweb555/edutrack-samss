from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- Class & Section ----------
class ClassCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    academic_year: str = Field(default="2026-2027", min_length=4, max_length=32)
    semester: str = Field(default="Fall 2026", min_length=2, max_length=32)
    description: Optional[str] = Field(default=None, max_length=255)


class ClassUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    academic_year: Optional[str] = Field(default=None, min_length=4, max_length=32)
    semester: Optional[str] = Field(default=None, min_length=2, max_length=32)
    description: Optional[str] = Field(default=None, max_length=255)


class ClassOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    academic_year: str
    semester: str
    description: Optional[str] = None
    created_at: datetime
    student_count: int = 0
    section_count: int = 0


class SectionCreate(BaseModel):
    class_id: int
    name: str = Field(..., min_length=1, max_length=32)
    capacity: int = Field(default=50, ge=1, le=500)


class SectionUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=32)
    capacity: Optional[int] = Field(default=None, ge=1, le=500)


class SectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    class_id: int
    class_name: Optional[str] = None
    name: str
    capacity: int
    student_count: int = 0
    created_at: datetime


# ---------- Subject ----------
class SubjectCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=120)
    class_id: int
    semester: str = Field(default="Fall 2026", min_length=2, max_length=32)
    credits: int = Field(default=3, ge=1, le=10)


class SubjectUpdate(BaseModel):
    code: Optional[str] = Field(default=None, min_length=2, max_length=32)
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    class_id: Optional[int] = None
    semester: Optional[str] = Field(default=None, min_length=2, max_length=32)
    credits: Optional[int] = Field(default=None, ge=1, le=10)


class SubjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    class_id: int
    class_name: Optional[str] = None
    semester: str
    credits: int
    created_at: datetime


# ---------- Student ----------
class StudentCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(default="Student@123", min_length=6, max_length=128)
    student_code: str = Field(..., min_length=2, max_length=32)
    roll_number: str = Field(..., min_length=1, max_length=32)
    class_id: int
    section_id: int
    contact: Optional[str] = Field(default=None, max_length=40)
    guardian_contact: Optional[str] = Field(default=None, max_length=40)


class StudentUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)
    student_code: Optional[str] = Field(default=None, min_length=2, max_length=32)
    roll_number: Optional[str] = Field(default=None, min_length=1, max_length=32)
    class_id: Optional[int] = None
    section_id: Optional[int] = None
    contact: Optional[str] = Field(default=None, max_length=40)
    guardian_contact: Optional[str] = Field(default=None, max_length=40)
    is_active: Optional[bool] = None


class StudentOut(BaseModel):
    id: int
    user_id: int
    username: str
    email: str
    full_name: str
    is_active: bool
    student_code: str
    roll_number: str
    class_id: int
    class_name: str
    section_id: int
    section_name: str
    contact: Optional[str] = None
    guardian_contact: Optional[str] = None
    attendance_percentage: float = 0.0
    created_at: datetime


# ---------- Teacher ----------
class TeacherCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(default="Teacher@123", min_length=6, max_length=128)
    employee_code: str = Field(..., min_length=2, max_length=32)
    department: str = Field(default="Computer Science", min_length=2, max_length=80)
    contact: Optional[str] = Field(default=None, max_length=40)


class TeacherUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)
    employee_code: Optional[str] = Field(default=None, min_length=2, max_length=32)
    department: Optional[str] = Field(default=None, min_length=2, max_length=80)
    contact: Optional[str] = Field(default=None, max_length=40)
    is_active: Optional[bool] = None


class TeacherOut(BaseModel):
    id: int
    user_id: int
    username: str
    email: str
    full_name: str
    is_active: bool
    employee_code: str
    department: str
    contact: Optional[str] = None
    assigned_subjects_count: int = 0
    created_at: datetime


# ---------- Teacher Assignment ----------
class TeacherAssignmentCreate(BaseModel):
    teacher_id: int
    class_id: int
    section_id: Optional[int] = None
    subject_id: int


class TeacherAssignmentOut(BaseModel):
    id: int
    teacher_id: int
    teacher_name: str
    employee_code: str
    class_id: int
    class_name: str
    section_id: Optional[int] = None
    section_name: Optional[str] = None
    subject_id: int
    subject_code: str
    subject_name: str
    created_at: datetime
