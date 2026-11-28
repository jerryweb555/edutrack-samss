# Student Attendance Management System (SAMS)

A full-stack, role-based **Student Attendance Management System** built with **FastAPI**, **SQLite + SQLAlchemy**, and a modern responsive **HTML5 / CSS3 / JavaScript + Chart.js** frontend.

---

## Features

- **Role-Based Access Control (Admin, Teacher, Student)** enforced at both API and UI levels.
- **JWT Authentication & Bcrypt Password Hashing**: Secure token-based auth; passwords are never stored or returned in plain text.
- **Admin Management Suite**:
  - Manage Students (create, edit, delete, search, filter by class/section).
  - Manage Teachers (create, edit, delete, search).
  - Manage Classes & Sections.
  - Manage Subjects & Teacher-Class-Subject Assignments.
- **Teacher Operations**:
  - View assigned classes and subjects.
  - Mark students **Present**, **Absent**, or **Late** by class, section, subject, and date.
  - Duplicate prevention (`409 Conflict` if already recorded unless edit/overwrite mode is enabled).
  - Correct individual attendance records.
- **Student Portal**:
  - Personal attendance summary and percentage.
  - Subject-wise attendance breakdown and chart.
  - Day-by-day attendance history.
- **Analytics & Reports**:
  - Real-time KPIs, 14-day attendance trend chart, today's distribution chart, and low-attendance alerts (`< 75%`).
  - Filterable reports by Student, Class, Subject, Date, Month, and Semester.
  - Printable report view and **CSV Export**.

---

## Attendance Calculation Policy

```
Attendance Percentage = (Number of Present Days / Total Recorded Attendance Days) × 100
```

- **Present**, **Absent**, and **Late** are recorded as distinct statuses.
- **Late** records are tracked separately in all summaries and reports and are included in **Total Recorded Attendance Days**, while only **Present** counts in the numerator of the percentage formula.
- Students below `LOW_ATTENDANCE_THRESHOLD` (default `75.0%`) are automatically flagged.

---

## Project Structure

```
Student Attendance Management System/
├── backend/
│   ├── core/           # Configuration, JWT & bcrypt security, RBAC dependencies
│   ├── database/       # SQLAlchemy engine/session & init_db seeder
│   ├── models/         # ORM models (User, Student, Teacher, Class, Section, Subject, etc.)
│   ├── routes/         # FastAPI routers (auth, admin, academic, attendance, student, reports)
│   ├── schemas/        # Pydantic request/response schemas
│   ├── services/       # Shared attendance calculation logic
│   └── main.py         # FastAPI application entrypoint
├── frontend/
│   ├── css/styles.css  # Responsive navy-blue SaaS theme & print styles
│   ├── js/api.js       # Fetch API client & CSV download helper
│   ├── js/app.js       # SPA views, Chart.js analytics, modals, & forms
│   └── index.html      # Application shell & login screen
├── docs/
│   └── ARCHITECTURE.md # Database schema & API reference
├── tests/              # Pytest integration tests
├── .env.example        # Environment variable template
├── requirements.txt    # Python dependencies
└── README.md
```

---

## Setup & Running Locally

### 1. Create Virtual Environment & Install Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` (a default `.env` is already included for local development):

```powershell
copy .env.example .env
```

### 3. Initialize & Seed the Database

```powershell
python -m backend.database.init_db
```

### 4. Start the Application

```powershell
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open your browser at:
- **Web App**: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Interactive API Docs (Swagger)**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## Demo Login Credentials

| Role | Username | Password |
| :--- | :--- | :--- |
| **Admin** | `admin` | `Admin@123` |
| **Teacher** | `teacher1` | `Teacher@123` |
| **Teacher** | `teacher2` | `Teacher@123` |
| **Student** | `student1` | `Student@123` |
| **Student** | `student3` *(Low Attendance)* | `Student@123` |

---

## Running Tests

```powershell
python -m pytest -v
```
