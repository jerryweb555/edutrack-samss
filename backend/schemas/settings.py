from typing import Optional
from pydantic import BaseModel, Field, field_validator


class SystemSettingsOut(BaseModel):
    low_attendance_threshold: float
    default_semester: str
    default_academic_year: str
    institution_name: str


class SystemSettingsUpdateRequest(BaseModel):
    low_attendance_threshold: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    default_semester: Optional[str] = Field(default=None, min_length=2, max_length=32)
    default_academic_year: Optional[str] = Field(default=None, min_length=4, max_length=32)
    institution_name: Optional[str] = Field(default=None, min_length=2, max_length=120)

    @field_validator("default_semester", "default_academic_year", "institution_name")
    @classmethod
    def strip_non_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Value cannot be blank")
        return cleaned
