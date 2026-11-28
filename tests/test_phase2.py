from datetime import date, timedelta
from fastapi.testclient import TestClient

from backend.database.session import SessionLocal
from backend.main import app
from backend.models import AttendanceAuditLog, AttendanceRecord, LowAttendanceAlert, Student, Teacher, User
from backend.services.attendance_calc import compute_percentage


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_attendance_calculation_edge_cases():
    assert compute_percentage(0, 0) == 0.0
    assert compute_percentage(0, -5) == 0.0
    assert compute_percentage(10, 10) == 100.0
    assert compute_percentage(0, 10) == 0.0
    # 7 present, 2 absent, 1 late -> total 10, present 7 -> 70.0%
    assert compute_percentage(7, 10) == 70.0
    assert compute_percentage(2, 3) == 66.67


def test_attendance_audit_trail_and_bulk_overwrite():
    test_date_obj = date.today() + timedelta(days=400)
    test_date = test_date_obj.isoformat()

    db = SessionLocal()
    try:
        db.query(AttendanceRecord).filter(AttendanceRecord.date == test_date_obj).delete()
        db.commit()
    finally:
        db.close()

    with TestClient(app) as client:
        t1_token = _login(client, "teacher1", "Teacher@123")
        s1_token = _login(client, "student1", "Student@123")
        s7_token = _login(client, "student7", "Student@123")

        t1_headers = {"Authorization": f"Bearer {t1_token}"}
        s1_headers = {"Authorization": f"Bearer {s1_token}"}
        s7_headers = {"Authorization": f"Bearer {s7_token}"}

        assigns = client.get("/api/teacher/assignments", headers=t1_headers).json()
        first = assigns[0]
        class_id = first["class_id"]
        subject_id = first["subject_id"]
        section_id = first["section_id"]

        roster = client.get(
            f"/api/teacher/roster?class_id={class_id}&subject_id={subject_id}&section_id={section_id}&date={test_date}",
            headers=t1_headers,
        ).json()
        assert len(roster) >= 2

        # Initial mark: all present
        mark_payload = {
            "class_id": class_id,
            "subject_id": subject_id,
            "date": test_date,
            "overwrite_existing": False,
            "records": [{"student_id": s["student_id"], "status": "present"} for s in roster],
        }
        assert client.post("/api/attendance/mark", json=mark_payload, headers=t1_headers).status_code == 200

        # Bulk overwrite: change ONLY student[0] to 'late'; leave others 'present'
        mark_payload["overwrite_existing"] = True
        mark_payload["records"][0]["status"] = "late"
        mark_payload["records"][0]["remarks"] = "Bus delay"
        assert client.post("/api/attendance/mark", json=mark_payload, headers=t1_headers).status_code == 200

        # Fetch updated roster to get record_ids
        updated_roster = client.get(
            f"/api/teacher/roster?class_id={class_id}&subject_id={subject_id}&section_id={section_id}&date={test_date}",
            headers=t1_headers,
        ).json()
        changed_rec_id = updated_roster[0]["existing_record_id"]
        unchanged_rec_id = updated_roster[1]["existing_record_id"]

        # Changed record should have 1 audit entry; unchanged should have 0
        changed_audit = client.get(f"/api/attendance/{changed_rec_id}/audit", headers=t1_headers).json()
        assert len(changed_audit) == 1
        assert changed_audit[0]["previous_status"] == "present"
        assert changed_audit[0]["new_status"] == "late"
        assert changed_audit[0]["reason"] == "Bus delay"

        unchanged_audit = client.get(f"/api/attendance/{unchanged_rec_id}/audit", headers=t1_headers).json()
        assert len(unchanged_audit) == 0

        # Single-record update with SAME status should NOT create an audit entry
        same_res = client.put(
            f"/api/attendance/{changed_rec_id}",
            json={"status": "late", "remarks": "Still late"},
            headers=t1_headers,
        )
        assert same_res.status_code == 200
        assert len(client.get(f"/api/attendance/{changed_rec_id}/audit", headers=t1_headers).json()) == 1

        # Single-record update with NEW status SHOULD create an audit entry
        diff_res = client.put(
            f"/api/attendance/{changed_rec_id}",
            json={"status": "absent", "reason": "Corrected after verification"},
            headers=t1_headers,
        )
        assert diff_res.status_code == 200
        logs = client.get(f"/api/attendance/{changed_rec_id}/audit", headers=t1_headers).json()
        assert len(logs) == 2
        assert logs[0]["previous_status"] == "late"
        assert logs[0]["new_status"] == "absent"
        assert logs[0]["reason"] == "Corrected after verification"

        # Audit authorization: Student cannot access global /api/attendance/audit
        assert client.get("/api/attendance/audit", headers=s1_headers).status_code == 403
        # Student7 (different class/student) cannot view Student1's record audit
        assert client.get(f"/api/attendance/{changed_rec_id}/audit", headers=s7_headers).status_code == 403

    db = SessionLocal()
    try:
        db.query(AttendanceRecord).filter(AttendanceRecord.date == test_date_obj).delete()
        db.commit()
    finally:
        db.close()


def test_teacher_section_scoped_authorization():
    with TestClient(app) as client:
        # teacher3 is assigned ONLY to BSCS-4 Section A (MT-403)
        t3_token = _login(client, "teacher3", "Teacher@123")
        t3_headers = {"Authorization": f"Bearer {t3_token}"}

        assigns = client.get("/api/teacher/assignments", headers=t3_headers).json()
        assert len(assigns) == 1
        class_id = assigns[0]["class_id"]
        subject_id = assigns[0]["subject_id"]
        assigned_sec_id = assigns[0]["section_id"]

        # Find Section B of the same class
        sections = client.get(f"/api/academic/sections?class_id={class_id}", headers=t3_headers).json()
        other_sections = [s for s in sections if s["id"] != assigned_sec_id]
        assert len(other_sections) >= 1
        sec_b_id = other_sections[0]["id"]

        # Attempting to load roster for Section B must be forbidden (403)
        res = client.get(
            f"/api/teacher/roster?class_id={class_id}&subject_id={subject_id}&section_id={sec_b_id}&date={date.today()}",
            headers=t3_headers,
        )
        assert res.status_code == 403

        # Attempting to mark attendance for a student in Section B must be forbidden (403)
        db = SessionLocal()
        try:
            sec_b_student = db.query(Student).filter(Student.class_id == class_id, Student.section_id == sec_b_id).first()
            assert sec_b_student is not None
            sec_b_student_id = sec_b_student.id
        finally:
            db.close()

        mark_res = client.post(
            "/api/attendance/mark",
            json={
                "class_id": class_id,
                "subject_id": subject_id,
                "date": (date.today() + timedelta(days=401)).isoformat(),
                "overwrite_existing": False,
                "records": [{"student_id": sec_b_student_id, "status": "present"}],
            },
            headers=t3_headers,
        )
        assert mark_res.status_code == 403


def test_low_attendance_alerts_and_authorization():
    created_alert_ids = []
    with TestClient(app) as client:
        admin_token = _login(client, "admin", "Admin@123")
        t2_token = _login(client, "teacher2", "Teacher@123")
        s1_token = _login(client, "student1", "Student@123")
        s3_token = _login(client, "student3", "Student@123")

        admin_h = {"Authorization": f"Bearer {admin_token}"}
        t2_h = {"Authorization": f"Bearer {t2_token}"}
        s1_h = {"Authorization": f"Bearer {s1_token}"}
        s3_h = {"Authorization": f"Bearer {s3_token}"}

        # Student cannot view low-attendance management list
        assert client.get("/api/alerts/low-attendance", headers=s1_h).status_code == 403

        # Admin views low-attendance students (includes student3 in BSCS-4)
        low_list = client.get("/api/alerts/low-attendance", headers=admin_h).json()
        assert len(low_list) >= 1
        s3_item = next((x for x in low_list if x["student_code"] == "STU-1003"), None)
        assert s3_item is not None
        s3_id = s3_item["student_id"]

        # Teacher2 (only assigned to BSSE-2) cannot notify Student3 (BSCS-4)
        forb_notify = client.post(
            "/api/alerts/notify",
            json={"student_ids": [s3_id], "channel": "in_app"},
            headers=t2_h,
        )
        assert forb_notify.status_code == 403

        # Admin creates alert for Student3
        notify_res = client.post(
            "/api/alerts/notify",
            json={"student_ids": [s3_id], "channel": "email_queued"},
            headers=admin_h,
        )
        assert notify_res.status_code == 201
        created = notify_res.json()
        assert len(created) == 1
        alert_id = created[0]["id"]
        created_alert_ids.append(alert_id)
        assert created[0]["status"] == "pending"
        assert created[0]["channel"] == "email_queued"

        # Student1 cannot view Student3's alert history or acknowledge Student3's alert
        assert client.get(f"/api/alerts/history?student_id={s3_id}", headers=s1_h).status_code == 403
        assert client.put(f"/api/alerts/{alert_id}/acknowledge", headers=s1_h).status_code == 403

        # Student3 can view and acknowledge their own alert
        s3_hist = client.get("/api/alerts/history", headers=s3_h).json()
        assert any(a["id"] == alert_id for a in s3_hist)

        ack_res = client.put(f"/api/alerts/{alert_id}/acknowledge", headers=s3_h)
        assert ack_res.status_code == 200
        assert ack_res.json()["status"] == "acknowledged"
        assert ack_res.json()["acknowledged_at"] is not None

    if created_alert_ids:
        db = SessionLocal()
        try:
            db.query(LowAttendanceAlert).filter(LowAttendanceAlert.id.in_(created_alert_ids)).delete()
            db.commit()
        finally:
            db.close()


def test_admin_settings_permissions_and_validation():
    with TestClient(app) as client:
        admin_h = {"Authorization": f"Bearer {_login(client, 'admin', 'Admin@123')}"}
        teacher_h = {"Authorization": f"Bearer {_login(client, 'teacher1', 'Teacher@123')}"}
        student_h = {"Authorization": f"Bearer {_login(client, 'student1', 'Student@123')}"}

        # Authenticated users can read settings
        get_res = client.get("/api/settings", headers=student_h)
        assert get_res.status_code == 200
        original = get_res.json()
        assert "low_attendance_threshold" in original

        # Teacher & Student cannot update settings (403)
        assert client.put("/api/settings", json={"low_attendance_threshold": 80}, headers=teacher_h).status_code == 403
        assert client.put("/api/settings", json={"low_attendance_threshold": 80}, headers=student_h).status_code == 403

        # Validation: threshold > 100 or < 0 or blank semester must fail (422)
        assert client.put("/api/settings", json={"low_attendance_threshold": 150}, headers=admin_h).status_code == 422
        assert client.put("/api/settings", json={"default_semester": "   "}, headers=admin_h).status_code == 422

        # Valid Admin update
        upd = client.put(
            "/api/settings",
            json={"low_attendance_threshold": 80.0, "default_semester": "Spring 2027"},
            headers=admin_h,
        )
        assert upd.status_code == 200
        assert upd.json()["low_attendance_threshold"] == 80.0
        assert upd.json()["default_semester"] == "Spring 2027"

        # Restore original settings
        restore = client.put("/api/settings", json=original, headers=admin_h)
        assert restore.status_code == 200


def test_attendance_history_pagination_and_sorting():
    with TestClient(app) as client:
        admin_h = {"Authorization": f"Bearer {_login(client, 'admin', 'Admin@123')}"}

        # Backward compatibility: no page param returns a list
        legacy = client.get("/api/attendance/history?limit=5", headers=admin_h)
        assert legacy.status_code == 200
        assert isinstance(legacy.json(), list)
        assert len(legacy.json()) <= 5

        # Paginated mode: page=1, page_size=10
        page1 = client.get(
            "/api/attendance/history?page=1&page_size=10&sort_by=student_name&sort_order=asc",
            headers=admin_h,
        )
        assert page1.status_code == 200
        data = page1.json()
        assert set(data.keys()) == {"items", "total", "page", "page_size", "total_pages"}
        assert data["page"] == 1
        assert data["page_size"] == 10
        assert len(data["items"]) <= 10
        assert data["total"] >= len(data["items"])

        # Enforce max page_size (200)
        too_large = client.get("/api/attendance/history?page=1&page_size=500", headers=admin_h)
        assert too_large.status_code == 422
