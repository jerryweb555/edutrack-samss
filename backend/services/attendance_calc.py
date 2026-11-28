from typing import Dict, Iterable, Tuple
from sqlalchemy import case, func
from sqlalchemy.orm import Session
from backend.models.attendance import AttendanceRecord, AttendanceStatus


def compute_percentage(present_count: int, total_count: int) -> float:
    """
    Attendance Policy:
    Attendance Percentage = (Number of Present Days / Total Recorded Attendance Days) * 100.
    Late records are tracked separately in reports and included in Total Recorded Attendance Days,
    while only 'present' counts in the numerator.
    """
    if total_count <= 0:
        return 0.0
    return round((present_count / total_count) * 100.0, 2)


def get_student_attendance_counts(
    db: Session, student_ids: Iterable[int]
) -> Dict[int, Tuple[int, int, int, int]]:
    """
    Return a mapping of student_id -> (total, present, absent, late)
    using a single aggregated SQL query.
    """
    ids = list(student_ids)
    if not ids:
        return {}

    rows = (
        db.query(
            AttendanceRecord.student_id,
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
        )
        .filter(AttendanceRecord.student_id.in_(ids))
        .group_by(AttendanceRecord.student_id)
        .all()
    )

    result: Dict[int, Tuple[int, int, int, int]] = {sid: (0, 0, 0, 0) for sid in ids}
    for row in rows:
        result[row.student_id] = (
            int(row.total or 0),
            int(row.present or 0),
            int(row.absent or 0),
            int(row.late or 0),
        )
    return result
