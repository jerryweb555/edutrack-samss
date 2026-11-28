from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import case, func
from sqlalchemy.orm import Session, joinedload

from backend.core.config import get_settings
from backend.core.deps import require_roles
from backend.database.session import get_db
from backend.models import (
    AttendanceRecord,
    AttendanceStatus,
    Student,
    Subject,
    Teacher,
    User,
    UserRole,
)
from backend.services.attendance_calc import compute_percentage
from backend.services.settings_service import get_low_attendance_threshold

settings = get_settings()
router = APIRouter(
    prefix="/api/student",
    tags=["Student Portal"],
    dependencies=[Depends(require_roles(UserRole.STUDENT))],
)


@router.get("/overview")
def get_student_overview(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """Return personal profile, overall attendance stats, subject-wise breakdown, and recent history."""
    student = (
        db.query(Student)
        .options(joinedload(Student.school_class), joinedload(Student.section))
        .filter(Student.user_id == current_user.id)
        .first()
    )
    if not student:
        raise HTTPException(status_code=404, detail="Student profile not found")

    agg = (
        db.query(
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
        )
        .filter(AttendanceRecord.student_id == student.id)
        .first()
    )

    total = int(agg.total or 0)
    present = int(agg.present or 0)
    absent = int(agg.absent or 0)
    late = int(agg.late or 0)
    overall_pct = compute_percentage(present, total)
    threshold = get_low_attendance_threshold(db)

    # Subject-wise breakdown for student's class
    subjects = db.query(Subject).filter(Subject.class_id == student.class_id).order_by(Subject.code.asc()).all()
    subj_rows = (
        db.query(
            AttendanceRecord.subject_id,
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
        )
        .filter(AttendanceRecord.student_id == student.id)
        .group_by(AttendanceRecord.subject_id)
        .all()
    )
    subj_map = {r.subject_id: r for r in subj_rows}

    subject_breakdown = []
    for sub in subjects:
        r = subj_map.get(sub.id)
        s_total = int(r.total or 0) if r else 0
        s_present = int(r.present or 0) if r else 0
        s_absent = int(r.absent or 0) if r else 0
        s_late = int(r.late or 0) if r else 0
        subject_breakdown.append(
            {
                "subject_id": sub.id,
                "subject_code": sub.code,
                "subject_name": sub.name,
                "total_days": s_total,
                "present_count": s_present,
                "absent_count": s_absent,
                "late_count": s_late,
                "attendance_percentage": compute_percentage(s_present, s_total),
            }
        )

    recent_records = (
        db.query(AttendanceRecord)
        .options(
            joinedload(AttendanceRecord.subject),
            joinedload(AttendanceRecord.teacher).joinedload(Teacher.user),
        )
        .filter(AttendanceRecord.student_id == student.id)
        .order_by(AttendanceRecord.date.desc(), AttendanceRecord.id.desc())
        .limit(30)
        .all()
    )

    return {
        "profile": {
            "student_id": student.id,
            "student_code": student.student_code,
            "roll_number": student.roll_number,
            "full_name": current_user.full_name,
            "email": current_user.email,
            "class_id": student.class_id,
            "class_name": student.school_class.name,
            "section_name": student.section.name,
            "semester": student.school_class.semester,
        },
        "summary": {
            "total_days": total,
            "present_count": present,
            "absent_count": absent,
            "late_count": late,
            "attendance_percentage": overall_pct,
            "threshold": threshold,
            "is_low_attendance": total > 0 and overall_pct < threshold,
        },
        "subject_breakdown": subject_breakdown,
        "recent_history": [
            {
                "id": rec.id,
                "date": str(rec.date),
                "subject_code": rec.subject.code,
                "subject_name": rec.subject.name,
                "status": rec.status.value,
                "teacher_name": rec.teacher.user.full_name if rec.teacher else None,
                "remarks": rec.remarks,
            }
            for rec in recent_records
        ],
    }
