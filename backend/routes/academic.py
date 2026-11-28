from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from backend.core.deps import get_current_user
from backend.database.session import get_db
from backend.models import SchoolClass, Section, Subject, User

router = APIRouter(
    prefix="/api/academic",
    tags=["Academic Metadata"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/classes")
def get_classes(db: Session = Depends(get_db)):
    items = db.query(SchoolClass).order_by(SchoolClass.name.asc()).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "academic_year": c.academic_year,
            "semester": c.semester,
        }
        for c in items
    ]


@router.get("/sections")
def get_sections(class_id: Optional[int] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Section).options(joinedload(Section.school_class))
    if class_id is not None:
        query = query.filter(Section.class_id == class_id)
    items = query.order_by(Section.class_id.asc(), Section.name.asc()).all()
    return [
        {
            "id": s.id,
            "class_id": s.class_id,
            "class_name": s.school_class.name if s.school_class else None,
            "name": s.name,
        }
        for s in items
    ]


@router.get("/subjects")
def get_subjects(class_id: Optional[int] = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Subject).options(joinedload(Subject.school_class))
    if class_id is not None:
        query = query.filter(Subject.class_id == class_id)
    items = query.order_by(Subject.code.asc()).all()
    return [
        {
            "id": sub.id,
            "code": sub.code,
            "name": sub.name,
            "class_id": sub.class_id,
            "class_name": sub.school_class.name if sub.school_class else None,
            "semester": sub.semester,
        }
        for sub in items
    ]
