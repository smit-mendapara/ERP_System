# API Guidelines & Conventions — School ERP

## 1. URL Structure & Versioning

All API routes follow explicit versioning:
```text
/api/v1/<domain>/<resource>/
```

### Registered Domain Endpoints:
- `/api/v1/auth/`: Authentication and session management (`login/`, `logout/`, `me/`, `csrf/`, `password-change/`).
- `/api/v1/school/`: Institutional profile, 7-day schedule, admission number configuration, roll number configuration, certificate templates, and employee ID configuration (`profile/`, `working-days/`, `admission-number-config/`, `roll-number-config/`, `certificate-templates/`, `employee-id-config/`).
- `/api/v1/academics/`: Academic years, terms, grades, section allocations, subjects, and curriculum allocations (`academic-years/`, `academic-terms/`, `class-grades/`, `academic-classes/`, `sections/`, `subjects/`, `class-subjects/`).
- `/api/v1/students/`: Student profiles, enrolment placement history, confidential document vault, and report card/certificate generation (`students/`, `students/{id}/enrolments/`, `students/{id}/documents/`, `students/{id}/certificates/generate/`).
- `/api/v1/guardians/`: Parent/guardian directory, profile dossier, sibling/ward associations, and primary contact designation.
- `/api/v1/staff/`: Staff directory, employment profiles, login invitation workflow, departments, designations, staff categories, and academic teacher allocations (`members/`, `categories/`, `departments/`, `designations/`, `class-teachers/`, `subject-teachers/`, `invitations/validate/`, `invitations/accept/`).

#### Documentation Endpoints:
- `/api/v1/schema/`: OpenAPI 3.0 YAML/JSON specification.
- `/api/v1/docs/`: Swagger UI interactive documentation.
- `/api/v1/redoc/`: ReDoc interactive documentation.

---

## 2. HTTP Methods & Idempotence

| Method | Purpose | Idempotent | Expected Response Code |
| :--- | :--- | :---: | :--- |
| `GET` | Retrieve resource or collection | Yes | `200 OK` |
| `POST` | Create a new resource or trigger an action | No | `201 Created` or `200 OK` |
| `PUT` | Full replacement of an existing resource | Yes | `200 OK` |
| `PATCH` | Partial update of an existing resource | No | `200 OK` |
| `DELETE` | Remove or soft-deactivate resource | Yes | `204 No Content` or `200 OK` |

---

## 3. Standard Response Format

### Success Response (Single resource)
```json
{
  "id": "c1f7b8a2-1111-4444-9999-000000000001",
  "name": "2026–2027",
  "start_date": "2026-06-01",
  "end_date": "2027-04-30",
  "is_active": true
}
```

### Paginated List Response
```json
{
  "count": 142,
  "next": "http://127.0.0.1:8000/api/v1/staff/members/?page=2",
  "previous": null,
  "results": [
    {
      "id": "e89d1b64-5832-4d51-92b5-59b646c0a001",
      "employee_id": "EMP20260001",
      "full_name": "Dr. Sarah Connor",
      "category_name": "Teacher",
      "is_teaching": true,
      "department_name": "Academics",
      "designation_name": "Senior Teacher",
      "employment_type": "PERMANENT",
      "employment_status": "ACTIVE",
      "is_active": true,
      "has_account": true,
      "invitation_status": "ACCEPTED"
    }
  ]
}
```

### Error Response
```json
{
  "detail": "Descriptive error message explaining the constraint violation or missing requirement."
}
```

---

## 4. Authentication Architecture & Flow

The School ERP uses **Stateful Session Authentication** with HTTP-Only cookies (`sessionid`) and CSRF protection (`csrftoken`). No tokens or credentials are stored in `localStorage`.

```mermaid
sequenceDiagram
    participant React as React Frontend (Axios)
    participant Django as Django Backend (/api/v1/)
    participant DB as PostgreSQL (django_session)

    Note over React,Django: 1. Login Request
    React->>Django: POST /api/v1/auth/login/ {username, password}
    Django->>Django: authenticate(username, password)
    Django->>DB: Create session record in django_session
    Django-->>React: 200 OK (Set-Cookie: sessionid=...; HttpOnly; SameSite=Lax, Set-Cookie: csrftoken=...)

    Note over React,Django: 2. Authenticated Data Request
    React->>Django: GET /api/v1/staff/members/ (Cookie: sessionid=...)
    Django->>DB: Validate session & check School Admin role
    Django-->>React: 200 OK [Staff Listing JSON]

    Note over React,Django: 3. State-Mutating Request (CSRF Protected)
    React->>Django: POST /api/v1/staff/members/ (Cookie: sessionid=..., Header: X-CSRFToken)
    Django->>Django: Validate CSRF & School Admin Group
    Django->>DB: Execute service transaction & auto-generate Employee ID
    Django-->>React: 201 Created [Dossier + Single-Use Invitation Link]
```

---

## 5. Parent / Guardian Management Endpoints (`/api/v1/guardians/` & `/api/v1/students/{id}/guardians/`)

### Guardian Directory & Profiles
- `GET /api/v1/guardians/`: Searchable and filterable listing of guardian profiles (`?search=`, `?is_active=`).
- `POST /api/v1/guardians/`: Create new guardian profile (requires `full_name`, `mobile_number`; optional `email`, `occupation`, `address`).
- `GET /api/v1/guardians/{id}/`: Retrieve guardian dossier including linked wards/students with their relationship types and primary flags.
- `PUT / PATCH /api/v1/guardians/{id}/`: Update guardian details.
- `POST /api/v1/guardians/{id}/toggle-status/`: Toggle guardian active/inactive status.
- `GET /api/v1/guardians/{id}/students/`: List all students linked to this guardian.
- `POST /api/v1/guardians/{id}/link-student/`: Link a student to this guardian (`student_id`, `relationship_type`, `is_primary_contact`).

### Student-Guardian Relationship Endpoints
- `GET /api/v1/students/{student_id}/guardians/`: Retrieve all linked guardians for a student (ordered by primary contact first).
- `POST /api/v1/students/{student_id}/guardians/`: Link existing guardian (`guardian_id`) OR quick-create & link (`guardian: {...}`) with relationship and primary flag.
- `PATCH /api/v1/students/{student_id}/guardians/{guardian_id}/`: Update relationship details (`relationship_type`, `is_primary_contact`).
- `DELETE /api/v1/students/{student_id}/guardians/{guardian_id}/`: Unlink guardian from student (preserves both student and guardian records).
- `POST /api/v1/students/{student_id}/guardians/{guardian_id}/set-primary/`: Atomically designate guardian as primary contact (demotes previous primary).
- `DELETE /api/v1/guardians/relationships/{relationship_id}/`: Direct removal of relationship record by UUID.

---

## 6. Staff Management Endpoints (`/api/v1/staff/` & `/api/v1/school/employee-id-config/`)

### Staff Directory & Profiles
- `GET /api/v1/staff/members/`: Searchable & filterable staff directory (`?search=`, `?category=`, `?department=`, `?designation=`, `?employment_type=`, `?employment_status=`, `?is_teaching=`, `?is_active=`).
- `POST /api/v1/staff/members/`: Onboard new staff profile (auto-generates sequential Employee ID and single-use 24-hour invitation link).
- `GET /api/v1/staff/members/{id}/`: Staff dossier including employment details, personal details, linked user account, latest invitation status, and teaching allocations.
- `PUT / PATCH /api/v1/staff/members/{id}/`: Update staff profile attributes (`employee_id` is immutable).
- `DELETE /api/v1/staff/members/{id}/`: Safe deactivation (sets `is_active=False` and status to `TERMINATED`).
- `POST /api/v1/staff/members/{id}/deactivate/`: Soft deactivation action.
- `POST /api/v1/staff/members/{id}/activate/`: Reactivation action.
- `POST /api/v1/staff/members/{id}/generate-invitation/`: Regenerate 24-hour single-use login invitation token (revokes previous token).
- `POST /api/v1/staff/members/{id}/revoke-invitation/`: Revoke pending invitation tokens.

### Public Staff Invitation Workflow
- `GET /api/v1/staff/invitations/validate/?token={raw_token}`: Public token validation before rendering setup screen. Returns safe staff profile metadata if valid; generic 400 if invalid/expired. Never leaks internal user state.
- `POST /api/v1/staff/invitations/accept/`: Public registration submission (`token`, `username`, `password`, `confirm_password`). Creates User account, links to Staff member, marks token Accepted, and assigns non-privileged role group. Never allows privilege escalation to School Admin.

### Categories, Departments & Designations
- `GET /api/v1/staff/categories/`: Configurable categories (`?is_active=`, `?is_teaching=`).
- `POST /api/v1/staff/categories/`: Create category (`name`, `code`, `is_teaching`, `description`).
- `PATCH /api/v1/staff/categories/{id}/`: Update category.
- `DELETE /api/v1/staff/categories/{id}/`: Deletion with protection (rejects deletion if staff assigned; safe deactivation required).
- `GET /api/v1/staff/departments/`: School departments (`?is_active=`).
- `POST /api/v1/staff/departments/`: Create department (`name`, `code`, `description`).
- `PATCH /api/v1/staff/departments/{id}/`: Update department.
- `DELETE /api/v1/staff/departments/{id}/`: Deletion with protection.
- `GET /api/v1/staff/designations/`: Staff designations (`?department=`, `?is_active=`).
- `POST /api/v1/staff/designations/`: Create designation (`name`, `code`, `department`, `description`).
- `PATCH /api/v1/staff/designations/{id}/`: Update designation.
- `DELETE /api/v1/staff/designations/{id}/`: Deletion with protection.

### Academic Teacher Assignments
- `GET /api/v1/staff/class-teachers/`: Class teacher allocations (`?academic_year=`, `?teacher=`, `?section=`).
- `POST /api/v1/staff/class-teachers/`: Assign class teacher to section for academic year (enforces at most one class teacher per section per academic year, teaching staff only).
- `DELETE /api/v1/staff/class-teachers/{id}/`: Unassign class teacher.
- `GET /api/v1/staff/subject-teachers/`: Subject teacher allocations (`?academic_year=`, `?academic_class=`, `?section=`, `?subject=`, `?teacher=`).
- `POST /api/v1/staff/subject-teachers/`: Assign subject teacher to section (enforces teaching staff only, validates curriculum allocation, prevents duplicate assignments).
- `DELETE /api/v1/staff/subject-teachers/{id}/`: Unassign subject teacher.

### Institutional Configuration
- `GET /api/v1/school/employee-id-config/`: Retrieve Employee ID generation rules (`prefix`, `sequence_length`, `sample_preview`).
- `PUT / PATCH /api/v1/school/employee-id-config/`: Update Employee ID formatting rules.

---

## 7. Attendance Management (`/api/v1/attendance/`)

### Student Attendance
- `GET /api/v1/attendance/students/sheet/?academic_year={id}&section={id}&date={YYYY-MM-DD}`:
  Retrieve section attendance roster with current status (`PRESENT`, `ABSENT`), session status (`SUBMITTED` or `NOT_MARKED`), and working-day indicator.
- `POST /api/v1/attendance/students/bulk/`:
  Atomic bulk submission of student attendance records. Supports `is_override` and `override_reason` for non-working days. Updates existing records with audit correction tracking.
- `POST /api/v1/attendance/students/{id}/correct/`:
  Correct single student attendance record (`status`, `reason`). Logs audit history.
- `GET /api/v1/attendance/students/summary/?academic_year={id}&date={YYYY-MM-DD}&class={id}&section={id}`:
  Daily student attendance summary counts and section-wise submission matrix.
- `GET /api/v1/attendance/students/report/?academic_year={id}&class={id}&section={id}&student={id}&start_date={YYYY-MM-DD}&end_date={YYYY-MM-DD}`:
  Date-range student attendance statistics and percentage calculations (strictly over submitted days).
- `GET /api/v1/attendance/students/export-csv/?...`:
  Downloadable CSV report of student attendance statistics.

### Staff Attendance
- `GET /api/v1/attendance/staff/sheet/?date={YYYY-MM-DD}&department={id}`:
  Retrieve staff attendance roster (`PRESENT`, `ABSENT`, `HALF_DAY`, `ON_LEAVE`), session status, and working-day indicator. (School Admin only).
- `POST /api/v1/attendance/staff/bulk/`:
  Atomic bulk submission of staff attendance records. (School Admin only).
- `POST /api/v1/attendance/staff/{id}/correct/`:
  Correct single staff attendance record (`status`, `reason`). (School Admin only).
- `GET /api/v1/attendance/staff/summary/?date={YYYY-MM-DD}&department={id}`:
  Daily staff attendance summary breakdown. (School Admin only).
- `GET /api/v1/attendance/staff/report/?staff={id}&department={id}&start_date={YYYY-MM-DD}&end_date={YYYY-MM-DD}`:
  Date-range staff attendance history and effective percentage statistics. (School Admin only).
- `GET /api/v1/attendance/staff/export-csv/?...`:
  Downloadable CSV report of staff attendance statistics. (School Admin only).
