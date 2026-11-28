from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from backend.models.alerts import AlertStatus


class AlertNotifyRequest(BaseModel):
    student_ids: List[int] = Field(..., min_length=1, max_length=100)
    channel: Literal["in_app", "email_queued", "sms_queued"] = "in_app"
    custom_message: Optional[str] = Field(default=None, max_length=400)


class LowAttendanceStudentItem(BaseModel):
    student_id: int
    student_code: str
    student_name: str
    class_name: str
    section_name: str
    email: str
    guardian_contact: Optional[str] = None
    total_days: int
    present_count: int
    absent_count: int
    late_count: int
    attendance_percentage: float
    threshold: float
    latest_alert_status: Optional[AlertStatus] = None
    latest_alert_at: Optional[datetime] = None


class LowAttendanceAlertOut(BaseModel):
    id: int
    student_id: int
    student_code: str
    student_name: str
    class_name: str
    section_name: str
    created_by_user_id: Optional[int] = None
    created_by_name: Optional[str] = None
    attendance_percentage: float
    threshold: float
    recipient: str
    channel: str
    message: str
    status: AlertStatus
    created_at: datetime
    acknowledged_at: Optional[datetime] = None
    acknowledged_by_name: Optional[str] = None
