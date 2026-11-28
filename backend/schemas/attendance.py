from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from backend.models.attendance import AttendanceStatus


class AttendanceMarkItem(BaseModel):
    student_id: int
    status: AttendanceStatus
    remarks: Optional[str] = Field(default=None, max_length=255)


class AttendanceBulkRequest(BaseModel):
    class_id: int
    subject_id: int
    date: date
    overwrite_existing: bool = False
    records: List[AttendanceMarkItem] = Field(..., min_length=1)


class AttendanceUpdateRequest(BaseModel):
    status: AttendanceStatus
    remarks: Optional[str] = Field(default=None, max_length=255)
    reason: Optional[str] = Field(default=None, max_length=255)


class AttendanceAuditLogOut(BaseModel):
    id: int
    attendance_record_id: int
    changed_by_user_id: Optional[int] = None
    changed_by_name: Optional[str] = None
    previous_status: AttendanceStatus
    new_status: AttendanceStatus
    reason: Optional[str] = None
    changed_at: datetime


class PaginatedAttendanceHistoryOut(BaseModel):
    items: List["AttendanceRecordOut"]
    total: int
    page: int
    page_size: int
    total_pages: int


class AttendanceRecordOut(BaseModel):
    id: int
    student_id: int
    student_code: str
    student_name: str
    roll_number: str
    class_id: int
    class_name: str
    section_name: str
    subject_id: int
    subject_code: str
    subject_name: str
    teacher_id: Optional[int] = None
    teacher_name: Optional[str] = None
    date: date
    status: AttendanceStatus
    remarks: Optional[str] = None
    updated_at: datetime


class RosterStudentOut(BaseModel):
    student_id: int
    student_code: str
    roll_number: str
    full_name: str
    section_id: int
    section_name: str
    existing_record_id: Optional[int] = None
    existing_status: Optional[AttendanceStatus] = None
    existing_remarks: Optional[str] = None


class SubjectAttendanceSummary(BaseModel):
    subject_id: int
    subject_code: str
    subject_name: str
    total_days: int
    present_count: int
    absent_count: int
    late_count: int
    attendance_percentage: float


class StudentReportRow(BaseModel):
    student_id: int
    student_code: str
    roll_number: str
    student_name: str
    class_name: str
    section_name: str
    total_days: int
    present_count: int
    absent_count: int
    late_count: int
    attendance_percentage: float
    is_low_attendance: bool
