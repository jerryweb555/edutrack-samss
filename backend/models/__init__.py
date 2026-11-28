from backend.database.base import Base
from backend.models.user import User, UserRole
from backend.models.academic import SchoolClass, Section, Subject
from backend.models.profiles import Student, Teacher, TeacherAssignment
from backend.models.attendance import AttendanceRecord, AttendanceStatus, AttendanceAuditLog
from backend.models.alerts import LowAttendanceAlert, AlertStatus
from backend.models.settings import SystemSetting

__all__ = [
    "Base",
    "User",
    "UserRole",
    "SchoolClass",
    "Section",
    "Subject",
    "Student",
    "Teacher",
    "TeacherAssignment",
    "AttendanceRecord",
    "AttendanceStatus",
    "AttendanceAuditLog",
    "LowAttendanceAlert",
    "AlertStatus",
    "SystemSetting",
]
