from fastapi.testclient import TestClient
from backend.main import app


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_student_portal_and_reports():
    with TestClient(app) as client:
        student_token = _login(client, "student1", "Student@123")
        s_headers = {"Authorization": f"Bearer {student_token}"}

        # Student overview
        ov = client.get("/api/student/overview", headers=s_headers)
        assert ov.status_code == 200
        ov_data = ov.json()
        assert ov_data["profile"]["student_code"] == "STU-1001"
        assert ov_data["summary"]["total_days"] > 0
        assert len(ov_data["subject_breakdown"]) >= 2
        assert len(ov_data["recent_history"]) > 0

        # Admin dashboard & reports
        admin_token = _login(client, "admin", "Admin@123")
        a_headers = {"Authorization": f"Bearer {admin_token}"}

        dash = client.get("/api/dashboard/overview", headers=a_headers)
        assert dash.status_code == 200
        d_data = dash.json()
        assert d_data["kpis"]["total_students"] >= 10
        assert d_data["kpis"]["total_teachers"] >= 3
        assert d_data["kpis"]["total_classes"] >= 2
        assert len(d_data["trends"]) == 14
        assert len(d_data["low_attendance_students"]) >= 1

        # Reports JSON & CSV
        rep = client.get("/api/reports/attendance?semester=Fall+2026", headers=a_headers)
        assert rep.status_code == 200
        r_data = rep.json()
        assert r_data["summary"]["total_recorded_days"] > 0
        assert len(r_data["students"]) >= 10

        csv_res = client.get("/api/reports/attendance/export?semester=Fall+2026", headers=a_headers)
        assert csv_res.status_code == 200
        assert "text/csv" in csv_res.headers["content-type"]
        assert "Student Code,Roll Number,Student Name" in csv_res.text
