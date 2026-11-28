import csv
import io
from datetime import date, timedelta
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import and_, case, func, or_
from sqlalchemy.orm import Session, joinedload

from backend.core.config import get_settings
from backend.core.deps import get_current_user
from backend.database.session import get_db
from backend.models import (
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
from backend.services.attendance_calc import compute_percentage
from backend.services.settings_service import get_low_attendance_threshold

settings = get_settings()
router = APIRouter(prefix="/api", tags=["Analytics & Reports"])

POLICY_NOTE = (
    "Attendance Percentage = (Present Days / Total Recorded Attendance Days) × 100. "
    "Late records are tracked separately in all reports and included in Total Recorded Attendance Days."
)


def _apply_role_scope(query, current_user: User, db: Session):
    """Restrict attendance record queries based on the user's role."""
    if current_user.role == UserRole.STUDENT:
        if not current_user.student_profile:
            return query.filter(AttendanceRecord.id == -1)
        return query.filter(AttendanceRecord.student_id == current_user.student_profile.id)

    if current_user.role == UserRole.TEACHER:
        if not current_user.teacher_profile:
            return query.filter(AttendanceRecord.id == -1)
        assigns = (
            db.query(TeacherAssignment.class_id, TeacherAssignment.subject_id, TeacherAssignment.section_id)
            .filter(TeacherAssignment.teacher_id == current_user.teacher_profile.id)
            .all()
        )
        if not assigns:
            return query.filter(AttendanceRecord.id == -1)
        conditions = []
        for cid, sid, sec_id in assigns:
            if sec_id is not None:
                conditions.append(
                    and_(
                        AttendanceRecord.class_id == cid,
                        AttendanceRecord.subject_id == sid,
                        AttendanceRecord.student.has(Student.section_id == sec_id),
                    )
                )
            else:
                conditions.append(and_(AttendanceRecord.class_id == cid, AttendanceRecord.subject_id == sid))
        return query.filter(or_(*conditions))
    return query


@router.get("/dashboard/overview")
def get_dashboard_overview(
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    class_id: Optional[int] = Query(default=None),
    section_id: Optional[int] = Query(default=None),
    subject_id: Optional[int] = Query(default=None),
    semester: Optional[str] = Query(default=None),
    granularity: Literal["daily", "weekly", "monthly"] = Query(default="daily"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return real-time KPIs, daily/weekly/monthly trends, class & subject analytics, recent activity, and low-attendance students."""
    today = date.today()
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=400, detail="date_from cannot be after date_to")

    total_students = db.query(func.count(Student.id)).scalar() or 0
    total_teachers = db.query(func.count(Teacher.id)).scalar() or 0
    total_classes = db.query(func.count(SchoolClass.id)).scalar() or 0
    total_sections = db.query(func.count(Section.id)).scalar() or 0

    assigned_classes_count = 0
    assigned_subjects_count = 0
    if current_user.role == UserRole.TEACHER and current_user.teacher_profile:
        t_assigns = (
            db.query(TeacherAssignment.class_id, TeacherAssignment.subject_id)
            .filter(TeacherAssignment.teacher_id == current_user.teacher_profile.id)
            .all()
        )
        assigned_classes_count = len({c for c, _ in t_assigns})
        assigned_subjects_count = len({s for _, s in t_assigns})

    def _apply_dashboard_filters(q):
        q = _apply_role_scope(q, current_user, db)
        if class_id is not None:
            q = q.filter(AttendanceRecord.class_id == class_id)
        if section_id is not None:
            q = q.filter(AttendanceRecord.student.has(Student.section_id == section_id))
        if subject_id is not None:
            q = q.filter(AttendanceRecord.subject_id == subject_id)
        if semester:
            sem = semester.strip()
            q = q.filter(
                AttendanceRecord.subject.has(Subject.semester == sem)
                | AttendanceRecord.school_class.has(SchoolClass.semester == sem)
            )
        if date_from is not None:
            q = q.filter(AttendanceRecord.date >= date_from)
        if date_to is not None:
            q = q.filter(AttendanceRecord.date <= date_to)
        return q

    base_query = _apply_dashboard_filters(db.query(AttendanceRecord))

    # Today's counts (always reflects today within the selected class/section/subject/semester/role scope)
    today_scope_query = _apply_role_scope(db.query(AttendanceRecord), current_user, db)
    if class_id is not None:
        today_scope_query = today_scope_query.filter(AttendanceRecord.class_id == class_id)
    if section_id is not None:
        today_scope_query = today_scope_query.filter(AttendanceRecord.student.has(Student.section_id == section_id))
    if subject_id is not None:
        today_scope_query = today_scope_query.filter(AttendanceRecord.subject_id == subject_id)
    if semester:
        sem = semester.strip()
        today_scope_query = today_scope_query.filter(
            AttendanceRecord.subject.has(Subject.semester == sem)
            | AttendanceRecord.school_class.has(SchoolClass.semester == sem)
        )

    today_agg = (
        today_scope_query.filter(AttendanceRecord.date == today)
        .with_entities(
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
        )
        .first()
    )
    today_present = int(today_agg.present or 0)
    today_absent = int(today_agg.absent or 0)
    today_late = int(today_agg.late or 0)
    today_total = int(today_agg.total or 0)
    today_percentage = compute_percentage(today_present, today_total)

    # Overall percentage in filtered scope
    all_agg = base_query.with_entities(
        func.count(AttendanceRecord.id).label("total"),
        func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
    ).first()
    overall_pct = compute_percentage(int(all_agg.present or 0), int(all_agg.total or 0))

    # Trend series (daily / weekly / monthly)
    if granularity == "daily":
        eff_end = date_to or today
        eff_start = date_from or (eff_end - timedelta(days=13))
        if (eff_end - eff_start).days > 90:
            eff_start = eff_end - timedelta(days=90)
        trend_rows = (
            base_query.filter(AttendanceRecord.date >= eff_start, AttendanceRecord.date <= eff_end)
            .with_entities(
                AttendanceRecord.date,
                func.count(AttendanceRecord.id).label("total"),
                func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
                func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
                func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
            )
            .group_by(AttendanceRecord.date)
            .order_by(AttendanceRecord.date.asc())
            .all()
        )
        trend_map = {r.date: r for r in trend_rows}
        trends = []
        span_days = (eff_end - eff_start).days + 1
        for i in range(span_days):
            d = eff_start + timedelta(days=i)
            r = trend_map.get(d)
            t_total = int(r.total or 0) if r else 0
            t_present = int(r.present or 0) if r else 0
            t_absent = int(r.absent or 0) if r else 0
            t_late = int(r.late or 0) if r else 0
            trends.append(
                {
                    "date": d.isoformat(),
                    "label": d.strftime("%b %d"),
                    "present": t_present,
                    "absent": t_absent,
                    "late": t_late,
                    "percentage": compute_percentage(t_present, t_total),
                }
            )
    else:
        raw_rows = (
            base_query.with_entities(
                AttendanceRecord.date,
                AttendanceRecord.status,
            )
            .order_by(AttendanceRecord.date.asc())
            .all()
        )
        buckets = {}
        for rec_date, rec_status in raw_rows:
            if granularity == "weekly":
                iso_y, iso_w, _ = rec_date.isocalendar()
                key = f"{iso_y}-W{iso_w:02d}"
                label = f"W{iso_w:02d} ({rec_date.strftime('%b')})"
            else:
                key = rec_date.strftime("%Y-%m")
                label = rec_date.strftime("%b %Y")
            if key not in buckets:
                buckets[key] = {"label": label, "present": 0, "absent": 0, "late": 0, "total": 0}
            b = buckets[key]
            b["total"] += 1
            if rec_status == AttendanceStatus.PRESENT:
                b["present"] += 1
            elif rec_status == AttendanceStatus.ABSENT:
                b["absent"] += 1
            elif rec_status == AttendanceStatus.LATE:
                b["late"] += 1

        trends = [
            {
                "date": k,
                "label": v["label"],
                "present": v["present"],
                "absent": v["absent"],
                "late": v["late"],
                "percentage": compute_percentage(v["present"], v["total"]),
            }
            for k, v in sorted(buckets.items())
        ]

    # Class-wise comparison
    class_rows = (
        base_query.join(SchoolClass, AttendanceRecord.class_id == SchoolClass.id)
        .with_entities(
            SchoolClass.id.label("class_id"),
            SchoolClass.name.label("class_name"),
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
        )
        .group_by(SchoolClass.id, SchoolClass.name)
        .order_by(SchoolClass.name.asc())
        .all()
    )
    class_comparison = [
        {
            "class_id": r.class_id,
            "class_name": r.class_name,
            "total": int(r.total or 0),
            "present": int(r.present or 0),
            "absent": int(r.absent or 0),
            "late": int(r.late or 0),
            "percentage": compute_percentage(int(r.present or 0), int(r.total or 0)),
        }
        for r in class_rows
    ]

    # Subject-wise insights
    subj_rows = (
        base_query.join(Subject, AttendanceRecord.subject_id == Subject.id)
        .with_entities(
            Subject.id.label("subject_id"),
            Subject.code.label("subject_code"),
            Subject.name.label("subject_name"),
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
        )
        .group_by(Subject.id, Subject.code, Subject.name)
        .order_by(Subject.code.asc())
        .all()
    )
    subject_insights = [
        {
            "subject_id": r.subject_id,
            "subject_code": r.subject_code,
            "subject_name": r.subject_name,
            "total": int(r.total or 0),
            "present": int(r.present or 0),
            "absent": int(r.absent or 0),
            "late": int(r.late or 0),
            "percentage": compute_percentage(int(r.present or 0), int(r.total or 0)),
        }
        for r in subj_rows
    ]

    # Recent attendance activity (last 10 in filtered scope)
    recent_rows = (
        _apply_dashboard_filters(
            db.query(AttendanceRecord).options(
                joinedload(AttendanceRecord.student).joinedload(Student.user),
                joinedload(AttendanceRecord.school_class),
                joinedload(AttendanceRecord.subject),
            )
        )
        .order_by(AttendanceRecord.updated_at.desc(), AttendanceRecord.id.desc())
        .limit(10)
        .all()
    )
    recent_activity = [
        {
            "id": r.id,
            "student_name": r.student.user.full_name,
            "student_code": r.student.student_code,
            "class_name": r.school_class.name,
            "subject_code": r.subject.code,
            "date": r.date.isoformat(),
            "status": r.status.value,
        }
        for r in recent_rows
    ]

    # Low attendance students (< threshold)
    threshold = get_low_attendance_threshold(db)
    low_attendance_students = []
    if current_user.role in (UserRole.ADMIN, UserRole.TEACHER):
        student_agg = (
            base_query.with_entities(
                AttendanceRecord.student_id,
                func.count(AttendanceRecord.id).label("total"),
                func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
                func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
                func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
            )
            .group_by(AttendanceRecord.student_id)
            .all()
        )
        agg_map = {r.student_id: r for r in student_agg}
        if agg_map:
            students = (
                db.query(Student)
                .options(joinedload(Student.user), joinedload(Student.school_class), joinedload(Student.section))
                .filter(Student.id.in_(list(agg_map.keys())))
                .all()
            )
            for st in students:
                r = agg_map[st.id]
                tot = int(r.total or 0)
                pres = int(r.present or 0)
                pct = compute_percentage(pres, tot)
                if tot > 0 and pct < threshold:
                    low_attendance_students.append(
                        {
                            "student_id": st.id,
                            "student_code": st.student_code,
                            "student_name": st.user.full_name,
                            "class_name": st.school_class.name,
                            "section_name": st.section.name,
                            "present_count": pres,
                            "absent_count": int(r.absent or 0),
                            "late_count": int(r.late or 0),
                            "total_days": tot,
                            "attendance_percentage": pct,
                        }
                    )
            low_attendance_students.sort(key=lambda x: x["attendance_percentage"])

    return {
        "kpis": {
            "total_students": int(total_students),
            "total_teachers": int(total_teachers),
            "total_classes": int(total_classes),
            "total_sections": int(total_sections),
            "assigned_classes_count": assigned_classes_count,
            "assigned_subjects_count": assigned_subjects_count,
            "today_present": today_present,
            "today_absent": today_absent,
            "today_late": today_late,
            "today_percentage": today_percentage,
            "overall_percentage": overall_pct,
            "low_attendance_count": len(low_attendance_students),
            "threshold": threshold,
        },
        "trends": trends,
        "class_comparison": class_comparison,
        "subject_insights": subject_insights,
        "recent_activity": recent_activity,
        "low_attendance_students": low_attendance_students,
        "policy_note": POLICY_NOTE,
    }


def _build_report_data(
    db: Session,
    current_user: User,
    student_id: Optional[int],
    class_id: Optional[int],
    subject_id: Optional[int],
    exact_date: Optional[date],
    month: Optional[str],
    semester: Optional[str],
    threshold: float,
):
    query = (
        _apply_role_scope(db.query(AttendanceRecord), current_user, db)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .join(SchoolClass, AttendanceRecord.class_id == SchoolClass.id)
        .join(Subject, AttendanceRecord.subject_id == Subject.id)
    )

    if student_id is not None and current_user.role != UserRole.STUDENT:
        query = query.filter(AttendanceRecord.student_id == student_id)
    if class_id is not None:
        query = query.filter(AttendanceRecord.class_id == class_id)
    if subject_id is not None:
        query = query.filter(AttendanceRecord.subject_id == subject_id)
    if exact_date is not None:
        query = query.filter(AttendanceRecord.date == exact_date)
    if month:
        # Expect YYYY-MM
        try:
            year_str, month_str = month.strip().split("-")
            y, m = int(year_str), int(month_str)
            first_day = date(y, m, 1)
            next_month = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
            query = query.filter(AttendanceRecord.date >= first_day, AttendanceRecord.date < next_month)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid month format. Expected YYYY-MM.")
    if semester:
        query = query.filter(
            (Subject.semester == semester.strip()) | (SchoolClass.semester == semester.strip())
        )

    # Overall summary
    overall = query.with_entities(
        func.count(AttendanceRecord.id).label("total"),
        func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
        func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
        func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
    ).first()

    tot = int(overall.total or 0)
    pres = int(overall.present or 0)
    abse = int(overall.absent or 0)
    late = int(overall.late or 0)

    # Per-student breakdown
    student_rows = (
        query.with_entities(
            AttendanceRecord.student_id,
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
        )
        .group_by(AttendanceRecord.student_id)
        .all()
    )
    st_map = {r.student_id: r for r in student_rows}
    students_out = []
    if st_map:
        students = (
            db.query(Student)
            .options(joinedload(Student.user), joinedload(Student.school_class), joinedload(Student.section))
            .filter(Student.id.in_(list(st_map.keys())))
            .order_by(Student.class_id.asc(), Student.roll_number.asc())
            .all()
        )
        for st in students:
            r = st_map[st.id]
            s_tot = int(r.total or 0)
            s_pres = int(r.present or 0)
            s_abs = int(r.absent or 0)
            s_late = int(r.late or 0)
            pct = compute_percentage(s_pres, s_tot)
            students_out.append(
                {
                    "student_id": st.id,
                    "student_code": st.student_code,
                    "roll_number": st.roll_number,
                    "student_name": st.user.full_name,
                    "class_name": st.school_class.name,
                    "section_name": st.section.name,
                    "total_days": s_tot,
                    "present_count": s_pres,
                    "absent_count": s_abs,
                    "late_count": s_late,
                    "attendance_percentage": pct,
                    "is_low_attendance": s_tot > 0 and pct < threshold,
                }
            )

    # Per-subject breakdown
    subj_rows = (
        query.with_entities(
            AttendanceRecord.subject_id,
            func.count(AttendanceRecord.id).label("total"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.PRESENT, 1), else_=0)).label("present"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.ABSENT, 1), else_=0)).label("absent"),
            func.sum(case((AttendanceRecord.status == AttendanceStatus.LATE, 1), else_=0)).label("late"),
        )
        .group_by(AttendanceRecord.subject_id)
        .all()
    )
    sub_map = {r.subject_id: r for r in subj_rows}
    subjects_out = []
    if sub_map:
        subjects = db.query(Subject).filter(Subject.id.in_(list(sub_map.keys()))).order_by(Subject.code.asc()).all()
        for sub in subjects:
            r = sub_map[sub.id]
            sub_tot = int(r.total or 0)
            sub_pres = int(r.present or 0)
            subjects_out.append(
                {
                    "subject_id": sub.id,
                    "subject_code": sub.code,
                    "subject_name": sub.name,
                    "total_days": sub_tot,
                    "present_count": sub_pres,
                    "absent_count": int(r.absent or 0),
                    "late_count": int(r.late or 0),
                    "attendance_percentage": compute_percentage(sub_pres, sub_tot),
                }
            )

    return {
        "summary": {
            "total_recorded_days": tot,
            "present_count": pres,
            "absent_count": abse,
            "late_count": late,
            "attendance_percentage": compute_percentage(pres, tot),
            "threshold": threshold,
            "policy_note": POLICY_NOTE,
        },
        "students": students_out,
        "subjects": subjects_out,
    }


@router.get("/reports/attendance")
def get_attendance_report(
    student_id: Optional[int] = Query(default=None),
    class_id: Optional[int] = Query(default=None),
    subject_id: Optional[int] = Query(default=None),
    exact_date: Optional[date] = Query(default=None, alias="date"),
    month: Optional[str] = Query(default=None, description="YYYY-MM"),
    semester: Optional[str] = Query(default=None),
    threshold: Optional[float] = Query(default=None, ge=0, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate structured attendance report with filters for student, class, subject, date, month, or semester."""
    effective_threshold = threshold if threshold is not None else get_low_attendance_threshold(db)
    return _build_report_data(
        db, current_user, student_id, class_id, subject_id, exact_date, month, semester, effective_threshold
    )


@router.get("/reports/attendance/export")
def export_attendance_report_csv(
    student_id: Optional[int] = Query(default=None),
    class_id: Optional[int] = Query(default=None),
    subject_id: Optional[int] = Query(default=None),
    exact_date: Optional[date] = Query(default=None, alias="date"),
    month: Optional[str] = Query(default=None),
    semester: Optional[str] = Query(default=None),
    threshold: Optional[float] = Query(default=None, ge=0, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export the filtered attendance report as a downloadable CSV file."""
    effective_threshold = threshold if threshold is not None else get_low_attendance_threshold(db)
    report = _build_report_data(
        db, current_user, student_id, class_id, subject_id, exact_date, month, semester, effective_threshold
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Student Code",
        "Roll Number",
        "Student Name",
        "Class",
        "Section",
        "Total Recorded Days",
        "Present",
        "Absent",
        "Late",
        "Attendance %",
        "Status",
    ])
    for row in report["students"]:
        writer.writerow([
            row["student_code"],
            row["roll_number"],
            row["student_name"],
            row["class_name"],
            row["section_name"],
            row["total_days"],
            row["present_count"],
            row["absent_count"],
            row["late_count"],
            f"{row['attendance_percentage']:.2f}%",
            "Low Attendance" if row["is_low_attendance"] else "Good Standing",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="attendance_report.csv"'},
    )
