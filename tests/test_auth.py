from fastapi.testclient import TestClient
from backend.main import app


def test_health_and_auth_flows():
    with TestClient(app) as client:
        # Health check
        res = client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"

        # Invalid login
        bad = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
        assert bad.status_code == 401

        # Admin login
        admin_res = client.post("/api/auth/login", json={"username": "admin", "password": "Admin@123"})
        assert admin_res.status_code == 200
        admin_data = admin_res.json()
        assert admin_data["user"]["role"] == "admin"
        assert "password_hash" not in admin_data["user"]

        # Teacher login
        teacher_res = client.post("/api/auth/login", json={"username": "teacher1", "password": "Teacher@123"})
        assert teacher_res.status_code == 200
        assert teacher_res.json()["user"]["role"] == "teacher"
        assert teacher_res.json()["user"]["teacher_id"] is not None

        # Student login
        student_res = client.post("/api/auth/login", json={"username": "student1", "password": "Student@123"})
        assert student_res.status_code == 200
        assert student_res.json()["user"]["role"] == "student"
        assert student_res.json()["user"]["student_id"] is not None

        # /api/auth/me with token
        token = admin_data["access_token"]
        me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_res.status_code == 200
        assert me_res.json()["username"] == "admin"

        # Unauthenticated /api/auth/me
        unauth = client.get("/api/auth/me")
        assert unauth.status_code == 401
