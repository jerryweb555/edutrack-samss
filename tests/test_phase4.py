from datetime import date, timedelta
from fastapi.testclient import TestClient

from backend.main import app


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_admin_dashboard_analytics_and_filters():
    with TestClient(app) as client:
        admin_h = {"Authorization": f"Bearer {_login(client, 'admin', 'Admin@123')}"}

        # Default daily overview
        res = client.get("/api/dashboard/overview", headers=admin_h)
        assert res.status_code == 200
        data = res.json()
        assert "total_sections" in data["kpis"]
        assert "today_percentage" in data["kpis"]
        assert len(data["trends"]) == 14
        assert len(data["class_comparison"]) >= 2
        assert len(data["subject_insights"]) >= 4

        # Weekly & monthly granularity
        weekly = client.get("/api/dashboard/overview?granularity=weekly", headers=admin_h)
        assert weekly.status_code == 200
        assert len(weekly.json()["trends"]) >= 1

        monthly = client.get("/api/dashboard/overview?granularity=monthly", headers=admin_h)
        assert monthly.status_code == 200
        assert len(monthly.json()["trends"]) >= 1

        # Filter by class_id
        classes = client.get("/api/academic/classes", headers=admin_h).json()
        bscs4 = next(c for c in classes if c["name"] == "BSCS-4")
        filtered = client.get(f"/api/dashboard/overview?class_id={bscs4['id']}", headers=admin_h)
        assert filtered.status_code == 200
        comp = filtered.json()["class_comparison"]
        assert len(comp) == 1
        assert comp[0]["class_name"] == "BSCS-4"

        # Invalid date range returns 400
        bad_dates = client.get(
            f"/api/dashboard/overview?date_from={date.today()}&date_to={date.today() - timedelta(days=5)}",
            headers=admin_h,
        )
        assert bad_dates.status_code == 400


def test_teacher_dashboard_scoped_analytics():
    with TestClient(app) as client:
        # teacher3 is assigned ONLY to BSCS-4 Section A (MT-403)
        t3_h = {"Authorization": f"Bearer {_login(client, 'teacher3', 'Teacher@123')}"}
        res = client.get("/api/dashboard/overview", headers=t3_h)
        assert res.status_code == 200
        data = res.json()

        assert data["kpis"]["assigned_classes_count"] == 1
        assert data["kpis"]["assigned_subjects_count"] == 1

        # Only MT-403 should appear in subject_insights
        subj_codes = [s["subject_code"] for s in data["subject_insights"]]
        assert subj_codes == ["MT-403"]

        # Only Section A students should appear in low_attendance_students
        for st in data["low_attendance_students"]:
            assert st["class_name"] == "BSCS-4"
            assert st["section_name"] == "A"
