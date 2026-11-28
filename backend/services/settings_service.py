from typing import Any, Dict
from sqlalchemy.orm import Session
from backend.core.config import get_settings
from backend.models.settings import SystemSetting

env_settings = get_settings()

DEFAULT_SETTINGS_META: Dict[str, tuple[str, str]] = {
    "low_attendance_threshold": (
        str(env_settings.LOW_ATTENDANCE_THRESHOLD),
        "Minimum attendance percentage required before flagging a student.",
    ),
    "default_semester": (
        "Fall 2026",
        "Default active academic semester.",
    ),
    "default_academic_year": (
        "2026-2027",
        "Default active academic year.",
    ),
    "institution_name": (
        "EduTrack Academy",
        "Institution display name used in reports and portals.",
    ),
}


def ensure_default_settings(db: Session) -> None:
    """Safely seed any missing institutional settings without overwriting existing values."""
    existing_keys = {row.key for row in db.query(SystemSetting.key).all()}
    added = False
    for key, (default_val, desc) in DEFAULT_SETTINGS_META.items():
        if key not in existing_keys:
            db.add(SystemSetting(key=key, value=default_val, description=desc))
            added = True
    if added:
        db.commit()


def get_low_attendance_threshold(db: Session) -> float:
    """Return the configured low-attendance threshold from DB, falling back to .env."""
    row = db.query(SystemSetting).filter(SystemSetting.key == "low_attendance_threshold").first()
    if row is not None:
        try:
            return float(row.value)
        except ValueError:
            pass
    return float(env_settings.LOW_ATTENDANCE_THRESHOLD)


def get_all_institutional_settings(db: Session) -> Dict[str, Any]:
    """Return typed institutional settings with defaults for any missing keys."""
    rows = {row.key: row.value for row in db.query(SystemSetting).all()}
    raw_threshold = rows.get("low_attendance_threshold", str(env_settings.LOW_ATTENDANCE_THRESHOLD))
    try:
        threshold = float(raw_threshold)
    except ValueError:
        threshold = float(env_settings.LOW_ATTENDANCE_THRESHOLD)

    return {
        "low_attendance_threshold": threshold,
        "default_semester": rows.get("default_semester", DEFAULT_SETTINGS_META["default_semester"][0]),
        "default_academic_year": rows.get("default_academic_year", DEFAULT_SETTINGS_META["default_academic_year"][0]),
        "institution_name": rows.get("institution_name", DEFAULT_SETTINGS_META["institution_name"][0]),
    }


def update_institutional_settings(db: Session, updates: Dict[str, Any]) -> Dict[str, Any]:
    """Persist validated institutional settings updates to the database."""
    for key, value in updates.items():
        if key not in DEFAULT_SETTINGS_META or value is None:
            continue
        str_val = str(value).strip()
        row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
        if row:
            row.value = str_val
        else:
            db.add(
                SystemSetting(
                    key=key,
                    value=str_val,
                    description=DEFAULT_SETTINGS_META[key][1],
                )
            )
    db.commit()
    return get_all_institutional_settings(db)
