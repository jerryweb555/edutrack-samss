from datetime import date
import math
from typing import List, Literal, Optional, Union
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session, joinedload

from backend.core.deps import get_current_user, require_roles
from backend.database.session import get_db
from backend.models import (
    AttendanceAuditLog,
    AttendanceRecord,
    AttendanceStatus,
    SchoolClass,
    Section,
    Student,
    Subject,
    Teacher,
    TeacherAssignment,
    User,
    UserRole,
)
from backend.schemas.attendance import (
    AttendanceAuditLogOut,
    AttendanceBulkRequest,
    AttendanceRecordOut,
    AttendanceUpdateRequest,
    PaginatedAttendanceHistoryOut,
    RosterStudentOut,
)

router = APIRouter(prefix="/api", tags=["Attendance & Teacher Operations"])


def _verify_teacher_assignment(
    db: Session,
    teacher: Teacher,
    class_id: int,
    subject_id: int,
    section_id: Optional[int] = None,
) -> None:
    """Ensure a teacher is assigned to the given class/subject (and section if specified)."""
    query = db.query(TeacherAssignment).filter(
        TeacherAssignment.teacher_id == teacher.id,
        TeacherAssignment.class_id == class_id,
        TeacherAssignment.subject_id == subject_id,
    )
    if section_id is not None:
        query = query.filter(
            (TeacherAssignment.section_id == section_id) | (TeacherAssignment.section_id.is_(None))
        )
    if not query.first():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to this class/subject",
        )


def _record_to_out(rec: AttendanceRecord) -> AttendanceRecordOut:
    return AttendanceRecordOut(
        id=rec.id,
        student_id=rec.student_id,
        student_code=rec.student.student_code,
        student_name=rec.student.user.full_name,
        roll_number=rec.student.roll_number,
        class_id=rec.class_id,
        class_name=rec.school_class.name,
        section_name=rec.student.section.name,
        subject_id=rec.subject_id,
        subject_code=rec.subject.code,
        subject_name=rec.subject.name,
        teacher_id=rec.teacher_id,
        teacher_name=rec.teacher.user.full_name if rec.teacher else None,
        date=rec.date,
        status=rec.status,
        remarks=rec.remarks,
        updated_at=rec.updated_at,
    )


@router.get("/teacher/assignments")
def get_my_assignments(
    current_user: User = Depends(require_roles(UserRole.TEACHER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """Return assigned classes, sections, and subjects for the current teacher (or all for admin)."""
    query = db.query(TeacherAssignment).options(
        joinedload(TeacherAssignment.school_class),
        joinedload(TeacherAssignment.section),
        joinedload(TeacherAssignment.subject),
        joinedload(TeacherAssignment.teacher).joinedload(Teacher.user),
    )
    if current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            raise HTTPException(status_code=404, detail="Teacher profile not found")
        query = query.filter(TeacherAssignment.teacher_id == current_user.teacher_profile.id)

    items = query.all()
    return [
        {
            "id": a.id,
            "teacher_id": a.teacher_id,
            "teacher_name": a.teacher.user.full_name,
            "class_id": a.class_id,
            "class_name": a.school_class.name,
            "section_id": a.section_id,
            "section_name": a.section.name if a.section else "All Sections",
            "subject_id": a.subject_id,
            "subject_code": a.subject.code,
            "subject_name": a.subject.name,
        }
        for a in items
    ]


@router.get("/teacher/roster", response_model=List[RosterStudentOut])
def get_attendance_roster(
    class_id: int = Query(...),
    subject_id: int = Query(...),
    attendance_date: date = Query(..., alias="date"),
    section_id: Optional[int] = Query(default=None),
    current_user: User = Depends(require_roles(UserRole.TEACHER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """Fetch student roster for marking attendance, including any existing status for that date/subject."""
    if current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            raise HTTPException(status_code=404, detail="Teacher profile not found")
        _verify_teacher_assignment(db, current_user.teacher_profile, class_id, subject_id, section_id)

    subj = db.query(Subject).filter(Subject.id == subject_id, Subject.class_id == class_id).first()
    if not subj:
        raise HTTPException(status_code=400, detail="Subject does not belong to the selected class")

    student_query = (
        db.query(Student)
        .options(joinedload(Student.user), joinedload(Student.section))
        .filter(Student.class_id == class_id)
    )
    if section_id is not None:
        student_query = student_query.filter(Student.section_id == section_id)

    students = student_query.order_by(Student.roll_number.asc()).all()
    student_ids = [s.id for s in students]

    existing_map = {}
    if student_ids:
        existing_records = (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.student_id.in_(student_ids),
                AttendanceRecord.subject_id == subject_id,
                AttendanceRecord.date == attendance_date,
            )
            .all()
        )
        existing_map = {r.student_id: r for r in existing_records}

    return [
        RosterStudentOut(
            student_id=s.id,
            student_code=s.student_code,
            roll_number=s.roll_number,
            full_name=s.user.full_name,
            section_id=s.section_id,
            section_name=s.section.name,
            existing_record_id=existing_map[s.id].id if s.id in existing_map else None,
            existing_status=existing_map[s.id].status if s.id in existing_map else None,
            existing_remarks=existing_map[s.id].remarks if s.id in existing_map else None,
        )
        for s in students
    ]


@router.post("/attendance/mark")
def mark_attendance_bulk(
    payload: AttendanceBulkRequest,
    current_user: User = Depends(require_roles(UserRole.TEACHER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """
    Mark attendance for multiple students in a class & subject on a given date.
    Prevents duplicate records for the same (student_id, subject_id, date) unless overwrite_existing=True.
    """
    teacher_id: Optional[int] = None
    if current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            raise HTTPException(status_code=404, detail="Teacher profile not found")
        teacher_id = current_user.teacher_profile.id
        _verify_teacher_assignment(db, current_user.teacher_profile, payload.class_id, payload.subject_id)
    else:
        # Admin can attribute to the assigned teacher if one exists
        assign = (
            db.query(TeacherAssignment)
            .filter(
                TeacherAssignment.class_id == payload.class_id,
                TeacherAssignment.subject_id == payload.subject_id,
            )
            .first()
        )
        teacher_id = assign.teacher_id if assign else None

    subj = db.query(Subject).filter(Subject.id == payload.subject_id, Subject.class_id == payload.class_id).first()
    if not subj:
        raise HTTPException(status_code=400, detail="Subject does not belong to the selected class")

    student_ids = [item.student_id for item in payload.records]
    valid_students = {
        s.id: s
        for s in db.query(Student).filter(Student.id.in_(student_ids), Student.class_id == payload.class_id).all()
    }
    if len(valid_students) != len(set(student_ids)):
        raise HTTPException(status_code=400, detail="One or more students do not belong to the selected class")

    if current_user.role == UserRole.TEACHER:
        student_section_ids = {s.section_id for s in valid_students.values()}
        for sec_id in student_section_ids:
            _verify_teacher_assignment(
                db,
                current_user.teacher_profile,
                payload.class_id,
                payload.subject_id,
                sec_id,
            )

    existing_records = {
        r.student_id: r
        for r in db.query(AttendanceRecord)
        .filter(
            AttendanceRecord.student_id.in_(student_ids),
            AttendanceRecord.subject_id == payload.subject_id,
            AttendanceRecord.date == payload.date,
        )
        .all()
    }

    if existing_records and not payload.overwrite_existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Attendance already recorded for one or more students on this date and subject. Enable edit/overwrite mode to update.",
        )

    created_count = 0
    updated_count = 0
    for item in payload.records:
        if item.student_id in existing_records:
            rec = existing_records[item.student_id]
            previous_status = rec.status
            if previous_status != item.status:
                db.add(
                    AttendanceAuditLog(
                        attendance_record_id=rec.id,
                        changed_by_user_id=current_user.id,
                        previous_status=previous_status,
                        new_status=item.status,
                        reason=item.remarks or "Bulk attendance overwrite",
                    )
                )
            rec.status = item.status
            rec.remarks = item.remarks
            if teacher_id is not None:
                rec.teacher_id = teacher_id
            updated_count += 1
        else:
            rec = AttendanceRecord(
                student_id=item.student_id,
                class_id=payload.class_id,
                subject_id=payload.subject_id,
                teacher_id=teacher_id,
                date=payload.date,
                status=item.status,
                remarks=item.remarks,
            )
            db.add(rec)
            created_count += 1

    db.commit()
    return {
        "message": "Attendance saved successfully",
        "created": created_count,
        "updated": updated_count,
        "date": str(payload.date),
    }


@router.put("/attendance/{record_id}", response_model=AttendanceRecordOut)
def update_attendance_record(
    record_id: int,
    payload: AttendanceUpdateRequest,
    current_user: User = Depends(require_roles(UserRole.TEACHER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """Correct a single attendance record (Admin or assigned Teacher)."""
    rec = (
        db.query(AttendanceRecord)
        .options(
            joinedload(AttendanceRecord.student).joinedload(Student.user),
            joinedload(AttendanceRecord.student).joinedload(Student.section),
            joinedload(AttendanceRecord.school_class),
            joinedload(AttendanceRecord.subject),
            joinedload(AttendanceRecord.teacher).joinedload(Teacher.user),
        )
        .filter(AttendanceRecord.id == record_id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Attendance record not found")

    if current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            raise HTTPException(status_code=404, detail="Teacher profile not found")
        _verify_teacher_assignment(
            db,
            current_user.teacher_profile,
            rec.class_id,
            rec.subject_id,
            rec.student.section_id,
        )

    previous_status = rec.status
    if previous_status != payload.status:
        db.add(
            AttendanceAuditLog(
                attendance_record_id=rec.id,
                changed_by_user_id=current_user.id,
                previous_status=previous_status,
                new_status=payload.status,
                reason=payload.reason or payload.remarks,
            )
        )

    rec.status = payload.status
    rec.remarks = payload.remarks
    db.commit()
    db.refresh(rec)
    return _record_to_out(rec)


def _audit_to_out(log: AttendanceAuditLog) -> AttendanceAuditLogOut:
    return AttendanceAuditLogOut(
        id=log.id,
        attendance_record_id=log.attendance_record_id,
        changed_by_user_id=log.changed_by_user_id,
        changed_by_name=log.changed_by.full_name if log.changed_by else None,
        previous_status=log.previous_status,
        new_status=log.new_status,
        reason=log.reason,
        changed_at=log.changed_at,
    )


def _teacher_assignment_scope_filter(db: Session, teacher: Teacher):
    """Build SQLAlchemy OR filter for a teacher's assigned class, subject, and optional section."""
    assigns = (
        db.query(TeacherAssignment.class_id, TeacherAssignment.subject_id, TeacherAssignment.section_id)
        .filter(TeacherAssignment.teacher_id == teacher.id)
        .all()
    )
    if not assigns:
        return None
    conditions = []
    for cid, sid, sec_id in assigns:
        if sec_id is not None:
            conditions.append(
                and_(
                    AttendanceRecord.class_id == cid,
                    AttendanceRecord.subject_id == sid,
                    Student.section_id == sec_id,
                )
            )
        else:
            conditions.append(and_(AttendanceRecord.class_id == cid, AttendanceRecord.subject_id == sid))
    return or_(*conditions)


@router.get("/attendance/audit", response_model=List[AttendanceAuditLogOut])
def list_attendance_audit_logs(
    record_id: Optional[int] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER)),
    db: Session = Depends(get_db),
):
    """List immutable attendance audit logs (Admin sees all; Teacher sees assigned classes/sections)."""
    query = (
        db.query(AttendanceAuditLog)
        .join(AttendanceRecord, AttendanceAuditLog.attendance_record_id == AttendanceRecord.id)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .options(joinedload(AttendanceAuditLog.changed_by))
    )

    if current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            return []
        scope = _teacher_assignment_scope_filter(db, current_user.teacher_profile)
        if scope is None:
            return []
        query = query.filter(scope)

    if record_id is not None:
        query = query.filter(AttendanceAuditLog.attendance_record_id == record_id)

    logs = query.order_by(AttendanceAuditLog.changed_at.desc(), AttendanceAuditLog.id.desc()).limit(limit).all()
    return [_audit_to_out(log) for log in logs]


@router.get("/attendance/{record_id}/audit", response_model=List[AttendanceAuditLogOut])
def get_record_audit_logs(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """View audit history for a specific attendance record with strict role-based authorization."""
    rec = (
        db.query(AttendanceRecord)
        .options(joinedload(AttendanceRecord.student))
        .filter(AttendanceRecord.id == record_id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Attendance record not found")

    if current_user.role == UserRole.STUDENT:
        if not current_user.student_profile or rec.student_id != current_user.student_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view this audit log")
    elif current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Teacher profile not found")
        _verify_teacher_assignment(
            db,
            current_user.teacher_profile,
            rec.class_id,
            rec.subject_id,
            rec.student.section_id,
        )

    logs = (
        db.query(AttendanceAuditLog)
        .options(joinedload(AttendanceAuditLog.changed_by))
        .filter(AttendanceAuditLog.attendance_record_id == record_id)
        .order_by(AttendanceAuditLog.changed_at.desc(), AttendanceAuditLog.id.desc())
        .all()
    )
    return [_audit_to_out(log) for log in logs]


@router.get("/attendance/history", response_model=Union[PaginatedAttendanceHistoryOut, List[AttendanceRecordOut]])
def get_attendance_history(
    class_id: Optional[int] = Query(default=None),
    section_id: Optional[int] = Query(default=None),
    subject_id: Optional[int] = Query(default=None),
    student_id: Optional[int] = Query(default=None),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    status_filter: Optional[AttendanceStatus] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    sort_by: Literal["date", "student_name", "status", "updated_at"] = Query(default="date"),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    page: Optional[int] = Query(default=None, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    limit: int = Query(default=200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Query attendance history with role-based scoping, filtering, sorting, and optional pagination."""
    query = (
        db.query(AttendanceRecord)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .join(User, Student.user_id == User.id)
        .options(
            joinedload(AttendanceRecord.student).joinedload(Student.user),
            joinedload(AttendanceRecord.student).joinedload(Student.section),
            joinedload(AttendanceRecord.school_class),
            joinedload(AttendanceRecord.subject),
            joinedload(AttendanceRecord.teacher).joinedload(Teacher.user),
        )
    )

    # Enforce role-based scoping
    if current_user.role == UserRole.STUDENT:
        if not current_user.student_profile:
            return (
                PaginatedAttendanceHistoryOut(items=[], total=0, page=page, page_size=page_size, total_pages=0)
                if page is not None
                else []
            )
        query = query.filter(AttendanceRecord.student_id == current_user.student_profile.id)
    elif current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            return (
                PaginatedAttendanceHistoryOut(items=[], total=0, page=page, page_size=page_size, total_pages=0)
                if page is not None
                else []
            )
        scope = _teacher_assignment_scope_filter(db, current_user.teacher_profile)
        if scope is None:
            return (
                PaginatedAttendanceHistoryOut(items=[], total=0, page=page, page_size=page_size, total_pages=0)
                if page is not None
                else []
            )
        query = query.filter(scope)

    if class_id is not None:
        query = query.filter(AttendanceRecord.class_id == class_id)
    if section_id is not None:
        query = query.filter(Student.section_id == section_id)
    if subject_id is not None:
        query = query.filter(AttendanceRecord.subject_id == subject_id)
    if student_id is not None and current_user.role != UserRole.STUDENT:
        query = query.filter(AttendanceRecord.student_id == student_id)
    if date_from is not None:
        query = query.filter(AttendanceRecord.date >= date_from)
    if date_to is not None:
        query = query.filter(AttendanceRecord.date <= date_to)
    if status_filter is not None:
        query = query.filter(AttendanceRecord.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (User.full_name.ilike(term))
            | (Student.student_code.ilike(term))
            | (Student.roll_number.ilike(term))
        )

    sort_map = {
        "date": AttendanceRecord.date,
        "student_name": User.full_name,
        "status": AttendanceRecord.status,
        "updated_at": AttendanceRecord.updated_at,
    }
    sort_col = sort_map[sort_by]
    order_expr = sort_col.asc() if sort_order == "asc" else sort_col.desc()
    secondary_order = AttendanceRecord.id.asc() if sort_order == "asc" else AttendanceRecord.id.desc()
    ordered_query = query.order_by(order_expr, secondary_order)

    if page is not None:
        total = ordered_query.count()
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        offset = (page - 1) * page_size
        records = ordered_query.offset(offset).limit(page_size).all()
        return PaginatedAttendanceHistoryOut(
            items=[_record_to_out(r) for r in records],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    records = ordered_query.limit(limit).all()
    return [_record_to_out(r) for r in records]
