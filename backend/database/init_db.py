from datetime import date, timedelta
from sqlalchemy.orm import Session
from backend.core.security import hash_password
from backend.database.session import engine, SessionLocal
from backend.services.settings_service import ensure_default_settings
from backend.models import (
    Base,
    User,
    UserRole,
    SchoolClass,
    Section,
    Subject,
    Student,
    Teacher,
    TeacherAssignment,
    AttendanceRecord,
    AttendanceStatus,
)


def create_tables() -> None:
    """Create all database tables if they do not exist."""
    Base.metadata.create_all(bind=engine)


def seed_demo_data(db: Session) -> None:
    """Seed realistic demo data if the database is empty."""
    if db.query(User).first() is not None:
        return

    # 1. Users: Admin
    admin_user = User(
        username="admin",
        email="admin@sams.edu",
        full_name="Dr. Tariq Mahmood",
        password_hash=hash_password("Admin@123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db.add(admin_user)
    db.flush()

    # 2. Classes & Sections
    cls_bscs4 = SchoolClass(
        name="BSCS-4",
        academic_year="2026-2027",
        semester="Fall 2026",
        description="Bachelor of Science in Computer Science - Semester 4",
    )
    cls_bsse2 = SchoolClass(
        name="BSSE-2",
        academic_year="2026-2027",
        semester="Fall 2026",
        description="Bachelor of Science in Software Engineering - Semester 2",
    )
    db.add_all([cls_bscs4, cls_bsse2])
    db.flush()

    sec_bscs4_a = Section(class_id=cls_bscs4.id, name="A", capacity=45)
    sec_bscs4_b = Section(class_id=cls_bscs4.id, name="B", capacity=45)
    sec_bsse2_a = Section(class_id=cls_bsse2.id, name="A", capacity=50)
    db.add_all([sec_bscs4_a, sec_bscs4_b, sec_bsse2_a])
    db.flush()

    # 3. Subjects
    subj_dsa = Subject(code="CS-401", name="Data Structures & Algorithms", class_id=cls_bscs4.id, semester="Fall 2026", credits=4)
    subj_dbms = Subject(code="CS-402", name="Database Management Systems", class_id=cls_bscs4.id, semester="Fall 2026", credits=3)
    subj_la = Subject(code="MT-403", name="Linear Algebra", class_id=cls_bscs4.id, semester="Fall 2026", credits=3)
    subj_oop = Subject(code="SE-201", name="Object-Oriented Programming", class_id=cls_bsse2.id, semester="Fall 2026", credits=4)
    subj_se = Subject(code="SE-202", name="Software Engineering", class_id=cls_bsse2.id, semester="Fall 2026", credits=3)
    db.add_all([subj_dsa, subj_dbms, subj_la, subj_oop, subj_se])
    db.flush()

    # 4. Teachers
    teacher_specs = [
        ("teacher1", "sarah.ahmed@sams.edu", "Prof. Sarah Ahmed", "TCH-101", "Computer Science", "+92-300-1112233"),
        ("teacher2", "usman.khalid@sams.edu", "Prof. Usman Khalid", "TCH-102", "Software Engineering", "+92-300-2223344"),
        ("teacher3", "ayesha.noor@sams.edu", "Dr. Ayesha Noor", "TCH-103", "Mathematics", "+92-300-3334455"),
    ]
    teachers = []
    teacher_pw = hash_password("Teacher@123")
    for username, email, full_name, emp_code, dept, contact in teacher_specs:
        u = User(
            username=username,
            email=email,
            full_name=full_name,
            password_hash=teacher_pw,
            role=UserRole.TEACHER,
            is_active=True,
        )
        db.add(u)
        db.flush()
        t = Teacher(user_id=u.id, employee_code=emp_code, department=dept, contact=contact)
        db.add(t)
        db.flush()
        teachers.append(t)

    t1, t2, t3 = teachers

    # 5. Teacher Assignments
    assignments = [
        TeacherAssignment(teacher_id=t1.id, class_id=cls_bscs4.id, section_id=sec_bscs4_a.id, subject_id=subj_dsa.id),
        TeacherAssignment(teacher_id=t1.id, class_id=cls_bscs4.id, section_id=sec_bscs4_b.id, subject_id=subj_dsa.id),
        TeacherAssignment(teacher_id=t1.id, class_id=cls_bscs4.id, section_id=sec_bscs4_a.id, subject_id=subj_dbms.id),
        TeacherAssignment(teacher_id=t1.id, class_id=cls_bscs4.id, section_id=sec_bscs4_b.id, subject_id=subj_dbms.id),
        TeacherAssignment(teacher_id=t3.id, class_id=cls_bscs4.id, section_id=sec_bscs4_a.id, subject_id=subj_la.id),
        TeacherAssignment(teacher_id=t2.id, class_id=cls_bsse2.id, section_id=sec_bsse2_a.id, subject_id=subj_oop.id),
        TeacherAssignment(teacher_id=t2.id, class_id=cls_bsse2.id, section_id=sec_bsse2_a.id, subject_id=subj_se.id),
    ]
    db.add_all(assignments)
    db.flush()

    # 6. Students
    student_specs = [
        ("student1", "ali.raza@student.sams.edu", "Ali Raza", "STU-1001", "01", cls_bscs4.id, sec_bscs4_a.id, "+92-321-1000001", "high"),
        ("student2", "fatima.zahra@student.sams.edu", "Fatima Zahra", "STU-1002", "02", cls_bscs4.id, sec_bscs4_a.id, "+92-321-1000002", "high"),
        ("student3", "hamza.sheikh@student.sams.edu", "Hamza Sheikh", "STU-1003", "03", cls_bscs4.id, sec_bscs4_a.id, "+92-321-1000003", "low"),
        ("student4", "zainab.malik@student.sams.edu", "Zainab Malik", "STU-1004", "04", cls_bscs4.id, sec_bscs4_a.id, "+92-321-1000004", "med"),
        ("student5", "bilal.hassan@student.sams.edu", "Bilal Hassan", "STU-1005", "05", cls_bscs4.id, sec_bscs4_b.id, "+92-321-1000005", "low"),
        ("student6", "hira.siddiqui@student.sams.edu", "Hira Siddiqui", "STU-1006", "06", cls_bscs4.id, sec_bscs4_b.id, "+92-321-1000006", "high"),
        ("student7", "omar.farooq@student.sams.edu", "Omar Farooq", "STU-1007", "01", cls_bsse2.id, sec_bsse2_a.id, "+92-321-1000007", "high"),
        ("student8", "maryam.nawaz@student.sams.edu", "Maryam Nawaz", "STU-1008", "02", cls_bsse2.id, sec_bsse2_a.id, "+92-321-1000008", "low"),
        ("student9", "saad.iqbal@student.sams.edu", "Saad Iqbal", "STU-1009", "03", cls_bsse2.id, sec_bsse2_a.id, "+92-321-1000009", "med"),
        ("student10", "amna.tariq@student.sams.edu", "Amna Tariq", "STU-1010", "04", cls_bsse2.id, sec_bsse2_a.id, "+92-321-1000010", "high"),
    ]
    student_pw = hash_password("Student@123")
    students_with_profile = []
    for uname, email, full_name, code, roll, cid, sid, contact, tier in student_specs:
        u = User(
            username=uname,
            email=email,
            full_name=full_name,
            password_hash=student_pw,
            role=UserRole.STUDENT,
            is_active=True,
        )
        db.add(u)
        db.flush()
        st = Student(
            user_id=u.id,
            student_code=code,
            roll_number=roll,
            class_id=cid,
            section_id=sid,
            contact=contact,
            guardian_contact=contact.replace("-321-", "-300-"),
        )
        db.add(st)
        db.flush()
        students_with_profile.append((st, tier))

    # 7. Seed 12 recent days of attendance records (including today)
    today = date.today()
    school_days = [today - timedelta(days=i) for i in range(11, -1, -1)]

    def pick_status(tier: str, day_idx: int, subj_idx: int) -> AttendanceStatus:
        seed = (day_idx * 7 + subj_idx * 3) % 10
        if tier == "high":
            if seed == 9:
                return AttendanceStatus.LATE
            return AttendanceStatus.PRESENT
        if tier == "med":
            if seed in (0, 5):
                return AttendanceStatus.ABSENT
            if seed == 8:
                return AttendanceStatus.LATE
            return AttendanceStatus.PRESENT
        # low attendance tier (~55-65%)
        if seed in (1, 3, 6, 9):
            return AttendanceStatus.ABSENT
        if seed == 4:
            return AttendanceStatus.LATE
        return AttendanceStatus.PRESENT

    records = []
    for day_idx, rec_date in enumerate(school_days):
        for st, tier in students_with_profile:
            if st.class_id == cls_bscs4.id:
                class_subjects = [(subj_dsa, t1), (subj_dbms, t1)]
                if st.section_id == sec_bscs4_a.id:
                    class_subjects.append((subj_la, t3))
            else:
                class_subjects = [(subj_oop, t2), (subj_se, t2)]

            for subj_idx, (subj, teacher) in enumerate(class_subjects):
                status = pick_status(tier, day_idx, subj_idx)
                records.append(
                    AttendanceRecord(
                        student_id=st.id,
                        class_id=st.class_id,
                        subject_id=subj.id,
                        teacher_id=teacher.id,
                        date=rec_date,
                        status=status,
                        remarks="Late arrival" if status == AttendanceStatus.LATE else None,
                    )
                )

    db.add_all(records)
    db.commit()


def init_db() -> None:
    """Initialize database tables, ensure default settings, and seed demo data if empty."""
    create_tables()
    db = SessionLocal()
    try:
        seed_demo_data(db)
        ensure_default_settings(db)
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized and seeded successfully.")
