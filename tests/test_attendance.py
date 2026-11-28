from datetime import date, timedelta
from fastapi.testclient import TestClient
from backend.database.session import SessionLocal
from backend.main import app
from backend.models import AttendanceRecord


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_teacher_attendance_marking_and_duplicate_prevention():
    test_date_obj = date.today() + timedelta(days=365)
    test_date = test_date_obj.isoformat()
    # Ensure clean slate for test_date
    db = SessionLocal()
    try:
        db.query(AttendanceRecord).filter(AttendanceRecord.date == test_date_obj).delete()
        db.commit()
    finally:
        db.close()

    with TestClient(app) as client:
        t1_token = _login(client, "teacher1", "Teacher@123")
        t2_token = _login(client, "teacher2", "Teacher@123")
        t1_headers = {"Authorization": f"Bearer {t1_token}"}
        t2_headers = {"Authorization": f"Bearer {t2_token}"}

        # Get teacher1 assignments
        assigns = client.get("/api/teacher/assignments", headers=t1_headers).json()
        assert len(assigns) >= 1
        first = assigns[0]
        class_id = first["class_id"]
        subject_id = first["subject_id"]
        section_id = first["section_id"]

        # Teacher2 cannot access Teacher1's unassigned class/subject roster
        forbidden = client.get(
            f"/api/teacher/roster?class_id={class_id}&subject_id={subject_id}&date={date.today()}",
            headers=t2_headers,
        )
        assert forbidden.status_code == 403

        roster = client.get(
            f"/api/teacher/roster?class_id={class_id}&subject_id={subject_id}&section_id={section_id}&date={test_date}",
            headers=t1_headers,
        )
        assert roster.status_code == 200
        students = roster.json()
        assert len(students) >= 1

        payload = {
            "class_id": class_id,
            "subject_id": subject_id,
            "date": test_date,
            "overwrite_existing": False,
            "records": [{"student_id": s["student_id"], "status": "present"} for s in students],
        }
        mark_res = client.post("/api/attendance/mark", json=payload, headers=t1_headers)
        assert mark_res.status_code == 200
        assert mark_res.json()["created"] == len(students)

        # Duplicate submission without overwrite_existing must return 409
        dup_res = client.post("/api/attendance/mark", json=payload, headers=t1_headers)
        assert dup_res.status_code == 409

        # Overwrite mode updates existing records
        payload["overwrite_existing"] = True
        payload["records"][0]["status"] = "late"
        payload["records"][0]["remarks"] = "Traffic"
        upd_res = client.post("/api/attendance/mark", json=payload, headers=t1_headers)
        assert upd_res.status_code == 200
        assert upd_res.json()["updated"] == len(students)

    # Clean up test records
    db = SessionLocal()
    try:
        db.query(AttendanceRecord).filter(AttendanceRecord.date == test_date_obj).delete()
        db.commit()
    finally:
        db.close()
