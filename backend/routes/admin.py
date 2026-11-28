from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from backend.core.deps import require_roles
from backend.core.security import hash_password
from backend.database.session import get_db
from backend.models import (
    SchoolClass,
    Section,
    Student,
    Subject,
    Teacher,
    TeacherAssignment,
    User,
    UserRole,
)
from backend.schemas.admin import (
    ClassCreate,
    ClassOut,
    ClassUpdate,
    SectionCreate,
    SectionOut,
    SectionUpdate,
    StudentCreate,
    StudentOut,
    StudentUpdate,
    SubjectCreate,
    SubjectOut,
    SubjectUpdate,
    TeacherAssignmentCreate,
    TeacherAssignmentOut,
    TeacherCreate,
    TeacherOut,
    TeacherUpdate,
)
from backend.services.attendance_calc import compute_percentage, get_student_attendance_counts

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin Management"],
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)


# ==================== CLASSES ====================
@router.get("/classes", response_model=List[ClassOut])
def list_classes(db: Session = Depends(get_db)):
    classes = db.query(SchoolClass).order_by(SchoolClass.name.asc()).all()
    student_counts = dict(
        db.query(Student.class_id, func.count(Student.id)).group_by(Student.class_id).all()
    )
    section_counts = dict(
        db.query(Section.class_id, func.count(Section.id)).group_by(Section.class_id).all()
    )
    return [
        ClassOut(
            id=c.id,
            name=c.name,
            academic_year=c.academic_year,
            semester=c.semester,
            description=c.description,
            created_at=c.created_at,
            student_count=int(student_counts.get(c.id, 0)),
            section_count=int(section_counts.get(c.id, 0)),
        )
        for c in classes
    ]


@router.post("/classes", response_model=ClassOut, status_code=status.HTTP_201_CREATED)
def create_class(payload: ClassCreate, db: Session = Depends(get_db)):
    existing = db.query(SchoolClass).filter(SchoolClass.name == payload.name.strip()).first()
    if existing:
        raise HTTPException(status_code=409, detail="A class with this name already exists")
    cls = SchoolClass(
        name=payload.name.strip(),
        academic_year=payload.academic_year.strip(),
        semester=payload.semester.strip(),
        description=payload.description,
    )
    db.add(cls)
    db.commit()
    db.refresh(cls)
    return ClassOut(
        id=cls.id,
        name=cls.name,
        academic_year=cls.academic_year,
        semester=cls.semester,
        description=cls.description,
        created_at=cls.created_at,
        student_count=0,
        section_count=0,
    )


@router.put("/classes/{class_id}", response_model=ClassOut)
def update_class(class_id: int, payload: ClassUpdate, db: Session = Depends(get_db)):
    cls = db.query(SchoolClass).filter(SchoolClass.id == class_id).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")

    if payload.name is not None:
        name = payload.name.strip()
        dup = db.query(SchoolClass).filter(SchoolClass.name == name, SchoolClass.id != class_id).first()
        if dup:
            raise HTTPException(status_code=409, detail="Class name already in use")
        cls.name = name
    if payload.academic_year is not None:
        cls.academic_year = payload.academic_year.strip()
    if payload.semester is not None:
        cls.semester = payload.semester.strip()
    if payload.description is not None:
        cls.description = payload.description

    db.commit()
    db.refresh(cls)
    sc = db.query(func.count(Student.id)).filter(Student.class_id == cls.id).scalar() or 0
    secc = db.query(func.count(Section.id)).filter(Section.class_id == cls.id).scalar() or 0
    return ClassOut(
        id=cls.id,
        name=cls.name,
        academic_year=cls.academic_year,
        semester=cls.semester,
        description=cls.description,
        created_at=cls.created_at,
        student_count=int(sc),
        section_count=int(secc),
    )


@router.delete("/classes/{class_id}")
def delete_class(class_id: int, db: Session = Depends(get_db)):
    cls = db.query(SchoolClass).filter(SchoolClass.id == class_id).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    if db.query(Student).filter(Student.class_id == class_id).first():
        raise HTTPException(
            status_code=409,
            detail="Cannot delete class with enrolled students. Reassign or remove students first.",
        )
    db.delete(cls)
    db.commit()
    return {"message": "Class deleted successfully"}


# ==================== SECTIONS ====================
@router.get("/sections", response_model=List[SectionOut])
def list_sections(class_id: Optional[int] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Section).options(joinedload(Section.school_class))
    if class_id is not None:
        query = query.filter(Section.class_id == class_id)
    sections = query.order_by(Section.class_id.asc(), Section.name.asc()).all()
    student_counts = dict(
        db.query(Student.section_id, func.count(Student.id)).group_by(Student.section_id).all()
    )
    return [
        SectionOut(
            id=s.id,
            class_id=s.class_id,
            class_name=s.school_class.name if s.school_class else None,
            name=s.name,
            capacity=s.capacity,
            student_count=int(student_counts.get(s.id, 0)),
            created_at=s.created_at,
        )
        for s in sections
    ]


@router.post("/sections", response_model=SectionOut, status_code=status.HTTP_201_CREATED)
def create_section(payload: SectionCreate, db: Session = Depends(get_db)):
    cls = db.query(SchoolClass).filter(SchoolClass.id == payload.class_id).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    dup = (
        db.query(Section)
        .filter(Section.class_id == payload.class_id, Section.name == payload.name.strip())
        .first()
    )
    if dup:
        raise HTTPException(status_code=409, detail="Section already exists in this class")

    sec = Section(class_id=payload.class_id, name=payload.name.strip(), capacity=payload.capacity)
    db.add(sec)
    db.commit()
    db.refresh(sec)
    return SectionOut(
        id=sec.id,
        class_id=sec.class_id,
        class_name=cls.name,
        name=sec.name,
        capacity=sec.capacity,
        student_count=0,
        created_at=sec.created_at,
    )


@router.put("/sections/{section_id}", response_model=SectionOut)
def update_section(section_id: int, payload: SectionUpdate, db: Session = Depends(get_db)):
    sec = db.query(Section).options(joinedload(Section.school_class)).filter(Section.id == section_id).first()
    if not sec:
        raise HTTPException(status_code=404, detail="Section not found")
    if payload.name is not None:
        name = payload.name.strip()
        dup = (
            db.query(Section)
            .filter(Section.class_id == sec.class_id, Section.name == name, Section.id != section_id)
            .first()
        )
        if dup:
            raise HTTPException(status_code=409, detail="Section name already exists in this class")
        sec.name = name
    if payload.capacity is not None:
        sec.capacity = payload.capacity
    db.commit()
    db.refresh(sec)
    sc = db.query(func.count(Student.id)).filter(Student.section_id == sec.id).scalar() or 0
    return SectionOut(
        id=sec.id,
        class_id=sec.class_id,
        class_name=sec.school_class.name if sec.school_class else None,
        name=sec.name,
        capacity=sec.capacity,
        student_count=int(sc),
        created_at=sec.created_at,
    )


@router.delete("/sections/{section_id}")
def delete_section(section_id: int, db: Session = Depends(get_db)):
    sec = db.query(Section).filter(Section.id == section_id).first()
    if not sec:
        raise HTTPException(status_code=404, detail="Section not found")
    if db.query(Student).filter(Student.section_id == section_id).first():
        raise HTTPException(
            status_code=409,
            detail="Cannot delete section with enrolled students.",
        )
    db.delete(sec)
    db.commit()
    return {"message": "Section deleted successfully"}


# ==================== SUBJECTS ====================
@router.get("/subjects", response_model=List[SubjectOut])
def list_subjects(class_id: Optional[int] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Subject).options(joinedload(Subject.school_class))
    if class_id is not None:
        query = query.filter(Subject.class_id == class_id)
    subjects = query.order_by(Subject.code.asc()).all()
    return [
        SubjectOut(
            id=sub.id,
            code=sub.code,
            name=sub.name,
            class_id=sub.class_id,
            class_name=sub.school_class.name if sub.school_class else None,
            semester=sub.semester,
            credits=sub.credits,
            created_at=sub.created_at,
        )
        for sub in subjects
    ]


@router.post("/subjects", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(payload: SubjectCreate, db: Session = Depends(get_db)):
    cls = db.query(SchoolClass).filter(SchoolClass.id == payload.class_id).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    if db.query(Subject).filter(Subject.code == payload.code.strip().upper()).first():
        raise HTTPException(status_code=409, detail="Subject code already exists")

    sub = Subject(
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
        class_id=payload.class_id,
        semester=payload.semester.strip(),
        credits=payload.credits,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return SubjectOut(
        id=sub.id,
        code=sub.code,
        name=sub.name,
        class_id=sub.class_id,
        class_name=cls.name,
        semester=sub.semester,
        credits=sub.credits,
        created_at=sub.created_at,
    )


@router.put("/subjects/{subject_id}", response_model=SubjectOut)
def update_subject(subject_id: int, payload: SubjectUpdate, db: Session = Depends(get_db)):
    sub = db.query(Subject).options(joinedload(Subject.school_class)).filter(Subject.id == subject_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Subject not found")

    if payload.code is not None:
        code = payload.code.strip().upper()
        if db.query(Subject).filter(Subject.code == code, Subject.id != subject_id).first():
            raise HTTPException(status_code=409, detail="Subject code already in use")
        sub.code = code
    if payload.name is not None:
        sub.name = payload.name.strip()
    if payload.class_id is not None:
        cls = db.query(SchoolClass).filter(SchoolClass.id == payload.class_id).first()
        if not cls:
            raise HTTPException(status_code=404, detail="Target class not found")
        sub.class_id = payload.class_id
    if payload.semester is not None:
        sub.semester = payload.semester.strip()
    if payload.credits is not None:
        sub.credits = payload.credits

    db.commit()
    db.refresh(sub)
    return SubjectOut(
        id=sub.id,
        code=sub.code,
        name=sub.name,
        class_id=sub.class_id,
        class_name=sub.school_class.name if sub.school_class else None,
        semester=sub.semester,
        credits=sub.credits,
        created_at=sub.created_at,
    )


@router.delete("/subjects/{subject_id}")
def delete_subject(subject_id: int, db: Session = Depends(get_db)):
    sub = db.query(Subject).filter(Subject.id == subject_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Subject not found")
    db.delete(sub)
    db.commit()
    return {"message": "Subject deleted successfully"}


# ==================== STUDENTS ====================
def _student_to_out(st: Student, pct: float = 0.0) -> StudentOut:
    return StudentOut(
        id=st.id,
        user_id=st.user_id,
        username=st.user.username,
        email=st.user.email,
        full_name=st.user.full_name,
        is_active=st.user.is_active,
        student_code=st.student_code,
        roll_number=st.roll_number,
        class_id=st.class_id,
        class_name=st.school_class.name,
        section_id=st.section_id,
        section_name=st.section.name,
        contact=st.contact,
        guardian_contact=st.guardian_contact,
        attendance_percentage=pct,
        created_at=st.created_at,
    )


@router.get("/students", response_model=List[StudentOut])
def list_students(
    search: Optional[str] = Query(default=None),
    class_id: Optional[int] = Query(default=None),
    section_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Student)
        .join(User, Student.user_id == User.id)
        .options(joinedload(Student.user), joinedload(Student.school_class), joinedload(Student.section))
    )
    if class_id is not None:
        query = query.filter(Student.class_id == class_id)
    if section_id is not None:
        query = query.filter(Student.section_id == section_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (User.full_name.ilike(term))
            | (User.username.ilike(term))
            | (User.email.ilike(term))
            | (Student.student_code.ilike(term))
            | (Student.roll_number.ilike(term))
        )

    students = query.order_by(Student.class_id.asc(), Student.roll_number.asc()).all()
    counts = get_student_attendance_counts(db, [s.id for s in students])
    result = []
    for st in students:
        total, present, _, _ = counts.get(st.id, (0, 0, 0, 0))
        result.append(_student_to_out(st, compute_percentage(present, total)))
    return result


@router.post("/students", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    sec = db.query(Section).filter(Section.id == payload.section_id, Section.class_id == payload.class_id).first()
    if not sec:
        raise HTTPException(status_code=400, detail="Selected section does not belong to the selected class")

    if db.query(User).filter((User.username == payload.username.strip()) | (User.email == payload.email.lower())).first():
        raise HTTPException(status_code=409, detail="Username or email already exists")
    if db.query(Student).filter(Student.student_code == payload.student_code.strip().upper()).first():
        raise HTTPException(status_code=409, detail="Student code already exists")
    if db.query(Student).filter(Student.class_id == payload.class_id, Student.roll_number == payload.roll_number.strip()).first():
        raise HTTPException(status_code=409, detail="Roll number already exists in this class")

    user = User(
        username=payload.username.strip(),
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=UserRole.STUDENT,
        is_active=True,
    )
    db.add(user)
    db.flush()

    st = Student(
        user_id=user.id,
        student_code=payload.student_code.strip().upper(),
        roll_number=payload.roll_number.strip(),
        class_id=payload.class_id,
        section_id=payload.section_id,
        contact=payload.contact,
        guardian_contact=payload.guardian_contact,
    )
    db.add(st)
    db.commit()

    st = (
        db.query(Student)
        .options(joinedload(Student.user), joinedload(Student.school_class), joinedload(Student.section))
        .filter(Student.id == st.id)
        .first()
    )
    return _student_to_out(st, 0.0)


@router.put("/students/{student_id}", response_model=StudentOut)
def update_student(student_id: int, payload: StudentUpdate, db: Session = Depends(get_db)):
    st = (
        db.query(Student)
        .options(joinedload(Student.user), joinedload(Student.school_class), joinedload(Student.section))
        .filter(Student.id == student_id)
        .first()
    )
    if not st:
        raise HTTPException(status_code=404, detail="Student not found")

    target_class_id = payload.class_id if payload.class_id is not None else st.class_id
    target_section_id = payload.section_id if payload.section_id is not None else st.section_id
    sec = db.query(Section).filter(Section.id == target_section_id, Section.class_id == target_class_id).first()
    if not sec:
        raise HTTPException(status_code=400, detail="Section does not belong to the specified class")

    if payload.email is not None:
        email = payload.email.lower()
        if db.query(User).filter(User.email == email, User.id != st.user_id).first():
            raise HTTPException(status_code=409, detail="Email already in use")
        st.user.email = email
    if payload.full_name is not None:
        st.user.full_name = payload.full_name.strip()
    if payload.password is not None:
        st.user.password_hash = hash_password(payload.password)
    if payload.is_active is not None:
        st.user.is_active = payload.is_active

    if payload.student_code is not None:
        code = payload.student_code.strip().upper()
        if db.query(Student).filter(Student.student_code == code, Student.id != student_id).first():
            raise HTTPException(status_code=409, detail="Student code already in use")
        st.student_code = code

    target_roll = payload.roll_number.strip() if payload.roll_number is not None else st.roll_number
    if (
        db.query(Student)
        .filter(Student.class_id == target_class_id, Student.roll_number == target_roll, Student.id != student_id)
        .first()
    ):
        raise HTTPException(status_code=409, detail="Roll number already exists in target class")

    st.class_id = target_class_id
    st.section_id = target_section_id
    st.roll_number = target_roll
    if payload.contact is not None:
        st.contact = payload.contact
    if payload.guardian_contact is not None:
        st.guardian_contact = payload.guardian_contact

    db.commit()
    db.refresh(st)
    counts = get_student_attendance_counts(db, [st.id])
    total, present, _, _ = counts.get(st.id, (0, 0, 0, 0))
    return _student_to_out(st, compute_percentage(present, total))


@router.delete("/students/{student_id}")
def delete_student(student_id: int, db: Session = Depends(get_db)):
    st = db.query(Student).filter(Student.id == student_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student not found")
    user = db.query(User).filter(User.id == st.user_id).first()
    db.delete(st)
    if user:
        db.delete(user)
    db.commit()
    return {"message": "Student deleted successfully"}


# ==================== TEACHERS ====================
def _teacher_to_out(t: Teacher, assigned_count: int = 0) -> TeacherOut:
    return TeacherOut(
        id=t.id,
        user_id=t.user_id,
        username=t.user.username,
        email=t.user.email,
        full_name=t.user.full_name,
        is_active=t.user.is_active,
        employee_code=t.employee_code,
        department=t.department,
        contact=t.contact,
        assigned_subjects_count=assigned_count,
        created_at=t.created_at,
    )


@router.get("/teachers", response_model=List[TeacherOut])
def list_teachers(search: Optional[str] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Teacher).join(User, Teacher.user_id == User.id).options(joinedload(Teacher.user))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (User.full_name.ilike(term))
            | (User.username.ilike(term))
            | (User.email.ilike(term))
            | (Teacher.employee_code.ilike(term))
            | (Teacher.department.ilike(term))
        )
    teachers = query.order_by(Teacher.employee_code.asc()).all()
    assign_counts = dict(
        db.query(TeacherAssignment.teacher_id, func.count(TeacherAssignment.id))
        .group_by(TeacherAssignment.teacher_id)
        .all()
    )
    return [_teacher_to_out(t, int(assign_counts.get(t.id, 0))) for t in teachers]


@router.post("/teachers", response_model=TeacherOut, status_code=status.HTTP_201_CREATED)
def create_teacher(payload: TeacherCreate, db: Session = Depends(get_db)):
    if db.query(User).filter((User.username == payload.username.strip()) | (User.email == payload.email.lower())).first():
        raise HTTPException(status_code=409, detail="Username or email already exists")
    if db.query(Teacher).filter(Teacher.employee_code == payload.employee_code.strip().upper()).first():
        raise HTTPException(status_code=409, detail="Employee code already exists")

    user = User(
        username=payload.username.strip(),
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=UserRole.TEACHER,
        is_active=True,
    )
    db.add(user)
    db.flush()

    t = Teacher(
        user_id=user.id,
        employee_code=payload.employee_code.strip().upper(),
        department=payload.department.strip(),
        contact=payload.contact,
    )
    db.add(t)
    db.commit()
    t = db.query(Teacher).options(joinedload(Teacher.user)).filter(Teacher.id == t.id).first()
    return _teacher_to_out(t, 0)


@router.put("/teachers/{teacher_id}", response_model=TeacherOut)
def update_teacher(teacher_id: int, payload: TeacherUpdate, db: Session = Depends(get_db)):
    t = db.query(Teacher).options(joinedload(Teacher.user)).filter(Teacher.id == teacher_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Teacher not found")

    if payload.email is not None:
        email = payload.email.lower()
        if db.query(User).filter(User.email == email, User.id != t.user_id).first():
            raise HTTPException(status_code=409, detail="Email already in use")
        t.user.email = email
    if payload.full_name is not None:
        t.user.full_name = payload.full_name.strip()
    if payload.password is not None:
        t.user.password_hash = hash_password(payload.password)
    if payload.is_active is not None:
        t.user.is_active = payload.is_active

    if payload.employee_code is not None:
        code = payload.employee_code.strip().upper()
        if db.query(Teacher).filter(Teacher.employee_code == code, Teacher.id != teacher_id).first():
            raise HTTPException(status_code=409, detail="Employee code already in use")
        t.employee_code = code
    if payload.department is not None:
        t.department = payload.department.strip()
    if payload.contact is not None:
        t.contact = payload.contact

    db.commit()
    db.refresh(t)
    ac = db.query(func.count(TeacherAssignment.id)).filter(TeacherAssignment.teacher_id == t.id).scalar() or 0
    return _teacher_to_out(t, int(ac))


@router.delete("/teachers/{teacher_id}")
def delete_teacher(teacher_id: int, db: Session = Depends(get_db)):
    t = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Teacher not found")
    user = db.query(User).filter(User.id == t.user_id).first()
    db.delete(t)
    if user:
        db.delete(user)
    db.commit()
    return {"message": "Teacher deleted successfully"}


# ==================== TEACHER ASSIGNMENTS ====================
@router.get("/assignments", response_model=List[TeacherAssignmentOut])
def list_assignments(teacher_id: Optional[int] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(TeacherAssignment).options(
        joinedload(TeacherAssignment.teacher).joinedload(Teacher.user),
        joinedload(TeacherAssignment.school_class),
        joinedload(TeacherAssignment.section),
        joinedload(TeacherAssignment.subject),
    )
    if teacher_id is not None:
        query = query.filter(TeacherAssignment.teacher_id == teacher_id)
    items = query.order_by(TeacherAssignment.id.desc()).all()
    return [
        TeacherAssignmentOut(
            id=a.id,
            teacher_id=a.teacher_id,
            teacher_name=a.teacher.user.full_name,
            employee_code=a.teacher.employee_code,
            class_id=a.class_id,
            class_name=a.school_class.name,
            section_id=a.section_id,
            section_name=a.section.name if a.section else None,
            subject_id=a.subject_id,
            subject_code=a.subject.code,
            subject_name=a.subject.name,
            created_at=a.created_at,
        )
        for a in items
    ]


@router.post("/assignments", response_model=TeacherAssignmentOut, status_code=status.HTTP_201_CREATED)
def create_assignment(payload: TeacherAssignmentCreate, db: Session = Depends(get_db)):
    teacher = db.query(Teacher).options(joinedload(Teacher.user)).filter(Teacher.id == payload.teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found")
    cls = db.query(SchoolClass).filter(SchoolClass.id == payload.class_id).first()
    if not cls:
        raise HTTPException(status_code=404, detail="Class not found")
    subj = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if not subj or subj.class_id != payload.class_id:
        raise HTTPException(status_code=400, detail="Subject does not belong to the selected class")

    sec = None
    if payload.section_id is not None:
        sec = db.query(Section).filter(Section.id == payload.section_id, Section.class_id == payload.class_id).first()
        if not sec:
            raise HTTPException(status_code=400, detail="Section does not belong to the selected class")

    dup = (
        db.query(TeacherAssignment)
        .filter(
            TeacherAssignment.teacher_id == payload.teacher_id,
            TeacherAssignment.class_id == payload.class_id,
            TeacherAssignment.section_id == payload.section_id,
            TeacherAssignment.subject_id == payload.subject_id,
        )
        .first()
    )
    if dup:
        raise HTTPException(status_code=409, detail="This teacher assignment already exists")

    a = TeacherAssignment(
        teacher_id=payload.teacher_id,
        class_id=payload.class_id,
        section_id=payload.section_id,
        subject_id=payload.subject_id,
    )
    db.add(a)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Duplicate assignment")
    db.refresh(a)

    return TeacherAssignmentOut(
        id=a.id,
        teacher_id=a.teacher_id,
        teacher_name=teacher.user.full_name,
        employee_code=teacher.employee_code,
        class_id=a.class_id,
        class_name=cls.name,
        section_id=a.section_id,
        section_name=sec.name if sec else None,
        subject_id=a.subject_id,
        subject_code=subj.code,
        subject_name=subj.name,
        created_at=a.created_at,
    )


@router.delete("/assignments/{assignment_id}")
def delete_assignment(assignment_id: int, db: Session = Depends(get_db)):
    a = db.query(TeacherAssignment).filter(TeacherAssignment.id == assignment_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found")
    db.delete(a)
    db.commit()
    return {"message": "Assignment removed successfully"}
