from fastapi.testclient import TestClient
from backend.main import app


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_admin_rbac_and_crud():
    with TestClient(app) as client:
        teacher_token = _login(client, "teacher1", "Teacher@123")
        student_token = _login(client, "student1", "Student@123")
        admin_token = _login(client, "admin", "Admin@123")

        # Non-admins must be blocked with 403
        assert client.get("/api/admin/students", headers={"Authorization": f"Bearer {teacher_token}"}).status_code == 403
        assert client.get("/api/admin/students", headers={"Authorization": f"Bearer {student_token}"}).status_code == 403

        headers = {"Authorization": f"Bearer {admin_token}"}

        # List seeded data
        assert len(client.get("/api/admin/classes", headers=headers).json()) >= 2
        assert len(client.get("/api/admin/students", headers=headers).json()) >= 10
        assert len(client.get("/api/admin/teachers", headers=headers).json()) >= 3

        # Create, update, delete class + section + subject
        c_res = client.post("/api/admin/classes", json={"name": "BSAI-1", "academic_year": "2026-2027", "semester": "Fall 2026"}, headers=headers)
        assert c_res.status_code == 201
        cid = c_res.json()["id"]

        sec_res = client.post("/api/admin/sections", json={"class_id": cid, "name": "A", "capacity": 40}, headers=headers)
        assert sec_res.status_code == 201
        sid = sec_res.json()["id"]

        sub_res = client.post("/api/admin/subjects", json={"code": "AI-101", "name": "Intro to AI", "class_id": cid, "semester": "Fall 2026", "credits": 3}, headers=headers)
        assert sub_res.status_code == 201
        sub_id = sub_res.json()["id"]

        # Create & delete student
        st_res = client.post(
            "/api/admin/students",
            json={
                "username": "temp_student_test",
                "email": "temp_student_test@sams.edu",
                "full_name": "Temp Student",
                "student_code": "STU-9999",
                "roll_number": "99",
                "class_id": cid,
                "section_id": sid,
            },
            headers=headers,
        )
        assert st_res.status_code == 201
        st_id = st_res.json()["id"]

        assert client.delete(f"/api/admin/students/{st_id}", headers=headers).status_code == 200
        assert client.delete(f"/api/admin/subjects/{sub_id}", headers=headers).status_code == 200
        assert client.delete(f"/api/admin/sections/{sid}", headers=headers).status_code == 200
        assert client.delete(f"/api/admin/classes/{cid}", headers=headers).status_code == 200
