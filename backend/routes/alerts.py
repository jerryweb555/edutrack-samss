from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, case, func, or_
from sqlalchemy.orm import Session, joinedload

from backend.core.deps import get_current_user, require_roles
from backend.database.session import get_db
from backend.models import (
    AlertStatus,
    AttendanceRecord,
    AttendanceStatus,
    LowAttendanceAlert,
    Student,
    Teacher,
    TeacherAssignment,
    User,
    UserRole,
)
from backend.schemas.alerts import (
    AlertNotifyRequest,
    LowAttendanceAlertOut,
    LowAttendanceStudentItem,
)
from backend.services.attendance_calc import compute_percentage, get_student_attendance_counts
from backend.services.settings_service import get_low_attendance_threshold

router = APIRouter(prefix="/api/alerts", tags=["Low Attendance Alerts"])


def _teacher_covers_student(db: Session, teacher: Teacher, student: Student) -> bool:
    """Return True if the teacher has an assignment matching the student's class and section."""
    return (
        db.query(TeacherAssignment)
        .filter(
            TeacherAssignment.teacher_id == teacher.id,
            TeacherAssignment.class_id == student.class_id,
            (TeacherAssignment.section_id == student.section_id) | (TeacherAssignment.section_id.is_(None)),
        )
        .first()
        is not None
    )


def _teacher_scoped_student_ids(db: Session, teacher: Teacher) -> List[int]:
    """Return all student IDs in classes/sections assigned to the teacher."""
    assigns = (
        db.query(TeacherAssignment.class_id, TeacherAssignment.section_id)
        .filter(TeacherAssignment.teacher_id == teacher.id)
        .all()
    )
    if not assigns:
        return []
    conditions = []
    for cid, sec_id in assigns:
        if sec_id is not None:
            conditions.append(and_(Student.class_id == cid, Student.section_id == sec_id))
        else:
            conditions.append(Student.class_id == cid)
    rows = db.query(Student.id).filter(or_(*conditions)).all()
    return [r.id for r in rows]


def _alert_to_out(alert: LowAttendanceAlert) -> LowAttendanceAlertOut:
    return LowAttendanceAlertOut(
        id=alert.id,
        student_id=alert.student_id,
        student_code=alert.student.student_code,
        student_name=alert.student.user.full_name,
        class_name=alert.student.school_class.name,
        section_name=alert.student.section.name,
        created_by_user_id=alert.created_by_user_id,
        created_by_name=alert.created_by.full_name if alert.created_by else None,
        attendance_percentage=alert.attendance_percentage,
        threshold=alert.threshold,
        recipient=alert.recipient,
        channel=alert.channel,
        message=alert.message,
        status=alert.status,
        created_at=alert.created_at,
        acknowledged_at=alert.acknowledged_at,
        acknowledged_by_name=alert.acknowledged_by.full_name if alert.acknowledged_by else None,
    )


@router.get("/low-attendance", response_model=List[LowAttendanceStudentItem])
def get_low_attendance_students(
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER)),
    db: Session = Depends(get_db),
):
    """Identify students below the configured attendance threshold, scoped by role."""
    threshold = get_low_attendance_threshold(db)

    student_query = db.query(Student).options(
        joinedload(Student.user),
        joinedload(Student.school_class),
        joinedload(Student.section),
    )
    if current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            return []
        allowed_ids = _teacher_scoped_student_ids(db, current_user.teacher_profile)
        if not allowed_ids:
            return []
        student_query = student_query.filter(Student.id.in_(allowed_ids))

    students = student_query.order_by(Student.class_id.asc(), Student.roll_number.asc()).all()
    if not students:
        return []

    counts_map = get_student_attendance_counts(db, [s.id for s in students])

    # Latest alert per student
    latest_alerts = {}
    alert_rows = (
        db.query(LowAttendanceAlert)
        .filter(LowAttendanceAlert.student_id.in_([s.id for s in students]))
        .order_by(LowAttendanceAlert.created_at.desc(), LowAttendanceAlert.id.desc())
        .all()
    )
    for al in alert_rows:
        if al.student_id not in latest_alerts:
            latest_alerts[al.student_id] = al

    results: List[LowAttendanceStudentItem] = []
    for st in students:
        total, present, absent, late = counts_map.get(st.id, (0, 0, 0, 0))
        if total == 0:
            continue
        pct = compute_percentage(present, total)
        if pct < threshold:
            latest = latest_alerts.get(st.id)
            results.append(
                LowAttendanceStudentItem(
                    student_id=st.id,
                    student_code=st.student_code,
                    student_name=st.user.full_name,
                    class_name=st.school_class.name,
                    section_name=st.section.name,
                    email=st.user.email,
                    guardian_contact=st.guardian_contact,
                    total_days=total,
                    present_count=present,
                    absent_count=absent,
                    late_count=late,
                    attendance_percentage=pct,
                    threshold=threshold,
                    latest_alert_status=latest.status if latest else None,
                    latest_alert_at=latest.created_at if latest else None,
                )
            )

    results.sort(key=lambda x: x.attendance_percentage)
    return results


@router.post("/notify", response_model=List[LowAttendanceAlertOut], status_code=status.HTTP_201_CREATED)
def create_low_attendance_alerts(
    payload: AlertNotifyRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER)),
    db: Session = Depends(get_db),
):
    """Create tracked low-attendance notification records for selected students."""
    threshold = get_low_attendance_threshold(db)
    unique_ids = list(dict.fromkeys(payload.student_ids))

    students = (
        db.query(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.school_class),
            joinedload(Student.section),
        )
        .filter(Student.id.in_(unique_ids))
        .all()
    )
    student_map = {s.id: s for s in students}
    if len(student_map) != len(unique_ids):
        raise HTTPException(status_code=404, detail="One or more selected students were not found")

    if current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            raise HTTPException(status_code=403, detail="Teacher profile not found")
        for sid in unique_ids:
            if not _teacher_covers_student(db, current_user.teacher_profile, student_map[sid]):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not authorized to send alerts for one or more selected students",
                )

    counts_map = get_student_attendance_counts(db, unique_ids)
    created_alerts: List[LowAttendanceAlert] = []

    for sid in unique_ids:
        st = student_map[sid]
        total, present, _, _ = counts_map.get(sid, (0, 0, 0, 0))
        pct = compute_percentage(present, total)

        if payload.channel == "sms_queued":
            recipient = st.guardian_contact or st.contact or st.user.email
        else:
            recipient = st.user.email

        msg = (
            payload.custom_message.strip()
            if payload.custom_message and payload.custom_message.strip()
            else (
                f"Low attendance notice for {st.user.full_name} ({st.student_code}): "
                f"current attendance is {pct:.1f}% (below {threshold:.1f}% threshold)."
            )
        )

        alert = LowAttendanceAlert(
            student_id=st.id,
            created_by_user_id=current_user.id,
            attendance_percentage=pct,
            threshold=threshold,
            recipient=recipient,
            channel=payload.channel,
            message=msg,
            status=AlertStatus.PENDING,
        )
        db.add(alert)
        created_alerts.append(alert)

    db.commit()
    for al in created_alerts:
        db.refresh(al)

    # Reload with relationships for clean output
    loaded = (
        db.query(LowAttendanceAlert)
        .options(
            joinedload(LowAttendanceAlert.student).joinedload(Student.user),
            joinedload(LowAttendanceAlert.student).joinedload(Student.school_class),
            joinedload(LowAttendanceAlert.student).joinedload(Student.section),
            joinedload(LowAttendanceAlert.created_by),
            joinedload(LowAttendanceAlert.acknowledged_by),
        )
        .filter(LowAttendanceAlert.id.in_([a.id for a in created_alerts]))
        .order_by(LowAttendanceAlert.id.asc())
        .all()
    )
    return [_alert_to_out(al) for al in loaded]


@router.get("/history", response_model=List[LowAttendanceAlertOut])
def get_alert_history(
    student_id: Optional[int] = Query(default=None),
    status_filter: Optional[AlertStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return low-attendance notification history scoped strictly by user role."""
    query = db.query(LowAttendanceAlert).options(
        joinedload(LowAttendanceAlert.student).joinedload(Student.user),
        joinedload(LowAttendanceAlert.student).joinedload(Student.school_class),
        joinedload(LowAttendanceAlert.student).joinedload(Student.section),
        joinedload(LowAttendanceAlert.created_by),
        joinedload(LowAttendanceAlert.acknowledged_by),
    )

    if current_user.role == UserRole.STUDENT:
        if not current_user.student_profile:
            return []
        if student_id is not None and student_id != current_user.student_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view other students' alerts")
        query = query.filter(LowAttendanceAlert.student_id == current_user.student_profile.id)
    elif current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            return []
        allowed_ids = _teacher_scoped_student_ids(db, current_user.teacher_profile)
        if not allowed_ids:
            return []
        if student_id is not None:
            if student_id not in allowed_ids:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this student's alerts")
            query = query.filter(LowAttendanceAlert.student_id == student_id)
        else:
            query = query.filter(LowAttendanceAlert.student_id.in_(allowed_ids))
    else:
        if student_id is not None:
            query = query.filter(LowAttendanceAlert.student_id == student_id)

    if status_filter is not None:
        query = query.filter(LowAttendanceAlert.status == status_filter)

    alerts = query.order_by(LowAttendanceAlert.created_at.desc(), LowAttendanceAlert.id.desc()).limit(limit).all()
    return [_alert_to_out(al) for al in alerts]


@router.put("/{alert_id}/acknowledge", response_model=LowAttendanceAlertOut)
def acknowledge_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a low-attendance alert as acknowledged by an authorized user or the owning student."""
    alert = (
        db.query(LowAttendanceAlert)
        .options(
            joinedload(LowAttendanceAlert.student).joinedload(Student.user),
            joinedload(LowAttendanceAlert.student).joinedload(Student.school_class),
            joinedload(LowAttendanceAlert.student).joinedload(Student.section),
            joinedload(LowAttendanceAlert.created_by),
            joinedload(LowAttendanceAlert.acknowledged_by),
        )
        .filter(LowAttendanceAlert.id == alert_id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if current_user.role == UserRole.STUDENT:
        if not current_user.student_profile or alert.student_id != current_user.student_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to acknowledge this alert")
    elif current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile or not _teacher_covers_student(
            db, current_user.teacher_profile, alert.student
        ):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to acknowledge this alert")

    alert.status = AlertStatus.ACKNOWLEDGED
    alert.acknowledged_at = datetime.now(timezone.utc)
    alert.acknowledged_by_user_id = current_user.id
    db.commit()
    db.refresh(alert)
    return _alert_to_out(alert)
