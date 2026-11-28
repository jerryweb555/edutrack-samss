# System Architecture & Database Design

## Database Schema (SQLite + SQLAlchemy)

| Table | Purpose | Key Constraints |
| :--- | :--- | :--- |
| `users` | Authentication & role identity (`admin`, `teacher`, `student`) | `username` UNIQUE, `email` UNIQUE |
| `classes` | Academic cohorts (e.g., `BSCS-4`) | `name` UNIQUE |
| `sections` | Class subdivisions (`A`, `B`) | UNIQUE(`class_id`, `name`), FK `class_id` |
| `subjects` | Course subjects per class | `code` UNIQUE, FK `class_id` |
| `students` | Student profile linked to `users`, `classes`, `sections` | `user_id` UNIQUE, `student_code` UNIQUE, UNIQUE(`class_id`, `roll_number`) |
| `teachers` | Faculty profile linked to `users` | `user_id` UNIQUE, `employee_code` UNIQUE |
| `teacher_assignments` | Maps teachers to class, optional section, and subject | UNIQUE(`teacher_id`, `class_id`, `section_id`, `subject_id`) |
| `attendance_records` | Daily subject-level attendance (`present`, `absent`, `late`) | UNIQUE(`student_id`, `subject_id`, `date`) |

## API Endpoints Overview

- **Auth**: `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/change-password`
- **Admin**: CRUD for `/api/admin/classes`, `/api/admin/sections`, `/api/admin/subjects`, `/api/admin/students`, `/api/admin/teachers`, `/api/admin/assignments`
- **Academic Metadata**: `GET /api/academic/classes`, `/api/academic/sections`, `/api/academic/subjects`
- **Teacher & Attendance**: `GET /api/teacher/assignments`, `GET /api/teacher/roster`, `POST /api/attendance/mark`, `PUT /api/attendance/{record_id}`, `GET /api/attendance/history`
- **Student Portal**: `GET /api/student/overview`
- **Analytics & Reports**: `GET /api/dashboard/overview`, `GET /api/reports/attendance`, `GET /api/reports/attendance/export`
