# System Architecture Document — School ERP

## 1. Architectural Style: Modular Monolith

The School ERP is built as a **Modular Monolith** for a single educational institution (single-school system, not multi-tenant SaaS). It runs as a unified Django backend backed by a single PostgreSQL database, paired with a modern React single-page frontend.

### Justification
- Eliminates distributed transaction complexity, network latency, and orchestration overhead (e.g., Kubernetes/Docker bloat) while fitting smoothly on hardware-constrained developer environments (8 GB RAM).
- Enforces clear domain boundaries via decoupled Django apps (`apps/<domain>/`), facilitating maintainability and future separation if ever required.
- **Admin-First Incremental Approach**: We develop one role/module at a time, beginning with Admin, verifying each layer before progressing.

---

## 2. High-Level Architecture Diagram

```mermaid
flowchart TD
    Client["React 19 SPA (Vite + Tailwind + TanStack Query)"]
    API["API Gateway / Base Routing (/api/v1/)"]
    AuthModule["apps/accounts (Custom User [UUID] + Groups RBAC)"]
    SchoolModule["apps/school_settings (Profile, Logo, 7-Day Schedule)"]
    AcademicModule["apps/academics (Years, Terms, ClassGrades, Sections, Subjects)"]
    StudentModule["apps/students (Profiles, Enrolments, Document Vault)"]
    ParentModule["apps/parents (Guardian Profiles, Multi-Student Linking, Primary Contacts)"]
    StaffModule["apps/staff (Future: Employees & Teacher Assignments)"]
    DB[("PostgreSQL 18 Database: erp_system")]

    Client -->|HTTP / JSON (REST + Session Cookies + CSRF)| API
    API --> AuthModule
    API --> SchoolModule
    API --> AcademicModule
    API --> StudentModule
    API --> ParentModule
    API -.-> StaffModule

    AuthModule --> DB
    SchoolModule --> DB
    AcademicModule --> DB
    StudentModule --> DB
    StaffModule -.-> DB
```

---

## 3. Backend Architecture & Domain Layering

Each Django application located under `backend/apps/<app_name>/` follows standard separation of concerns:

```text
apps/<domain>/
├── models.py            # ORM definitions with UUID keys and database constraints
├── serializers.py       # DRF input validation and JSON representations
├── views.py             # API ViewSets and endpoints
├── urls.py              # Endpoint path mappings under /api/v1/<domain>/
├── services.py          # Core business logic and database transaction blocks
├── selectors.py         # Complex queries, filters, and reporting aggregations
├── permissions.py       # Data-level and role-based permission classes
└── tests.py             # Domain-specific unit and integration tests
```

### Core Implemented Domains:
1. **`apps/accounts/`**:
   - `User`: Custom user model extending `AbstractUser` with UUID primary key.
   - `SchoolAdmin`: Dedicated Proxy Model on `User` registered in Django Admin exclusively for Super Administrators to create and manage School Admin accounts.
   - Permissions Architecture:
     - `IsSuperAdmin`: Strictly reserved for Django Admin and backend operations (`is_superuser=True`).
     - `IsSchoolAdmin`: Identifies application school administrators strictly via Django Group membership (`School Admin`).
     - `IsSchoolAdminOrSuperAdmin`: Protects administrative operations (School Profile updates, Academic Year activations).
     - `IsSchoolAdminOrReadOnly`: Allows safe reads (`GET`, `HEAD`, `OPTIONS`) to authenticated users, restricting writes to School Admins.
     - `IsAuthenticatedApplicationUser`: Grants access to authenticated users while explicitly rejecting superusers from using application APIs.
   - Authentication Endpoints:
     - `GET /api/v1/auth/csrf/`: CSRF cookie initialization.
     - `POST /api/v1/auth/login/`: Single application login screen (explicitly rejects Super Admin accounts with 403).
     - `GET /api/v1/auth/me/`: Current user session and roles introspection.
     - `POST /api/v1/auth/logout/`: Session destruction.
     - `POST /api/v1/auth/password-change/`: Self-service password updates.
2. **`apps/school_settings/`**:
   - `SchoolProfile`: Singleton institutional branding, address, contact, and logo storage via configured media path.
   - `WorkingDay`: Persistent 7-day schedule (Monday to Sunday) with bulk updates.
   - `AdmissionNumberConfig`: Singleton automated admission number formatting rules (`{PREFIX}{YEAR}{SEQUENCE}`).
   - `RollNumberConfig`: Singleton sorting criteria for bulk roll-number assignment (`FIRST_NAME` vs `LAST_NAME`).
   - `CertificateTemplate`: Customizable certificate templates (Transfer, Bonafide, Conduct) supporting versioning and approved dynamic placeholders.
3. **`apps/academics/`**:
   - `AcademicYear`: Session intervals with atomic activation service ensuring at most one active year at a time (`select_for_update`).
   - `AcademicTerm`: Non-overlapping semesters/terms contained within parent year duration.
   - `ClassGrade`: Master grade definitions requiring only a name (e.g. "Nursery", "Class 1", "Class 12").
   - `AcademicClass`: Linking of a master grade to an academic year session.
   - `Section`: Class divisions (A, B, C) created under specific academic classes.
   - `Subject`: Global reusable subject catalogue (e.g. Mathematics, English) with case-insensitive unique code and name constraints.
   - `ClassSubject`: Class-specific subject allocations connecting a Subject to an AcademicClass with Core vs Elective classification and visual ordering. Protected against destructive deletion when referenced.
4. **`apps/students/`**:
   - `Student`: Permanent human identity with UUID PK, case-insensitive unique admission number, full demographic/contact fields, photo, and lifecycle status (`ACTIVE`, `INACTIVE`, `GRADUATED`).
   - `AcademicYearAdmissionSequence`: Concurrency-safe counter per academic year utilizing `select_for_update()` to prevent race conditions during student admission.
   - `StudentEnrolment`: Decoupled academic placement linking a student to an `AcademicClass`, `Section`, and `AcademicYear` with roll number tracking. Preserves academic history across academic sessions without overwriting. Enforces unique enrolment per student per year and unique roll numbers per class/section.
   - Bulk Roll Number Assignment Engine: Deterministically assigns sequential roll numbers starting at highest existing + 1 based on school sorting preference.
   - `StudentDocument`: Confidential document repository supporting both uploaded files (PDF, images, Word) and system-generated PDF certificates from templates.
   - Pure Python PDF Generator: Leverages ReportLab for native PDF rendering with school branding, student placeholders, and verifiable attestation headers.
   - Secure File Streaming: Document files are strictly served through `StudentDocumentDownloadView` which performs authentication and cross-resource authorization checks before streaming bytes via `FileResponse`. Direct unauthorized media URLs are prevented.
5. **`apps/parents/`**:
   - `Guardian`: Master parent/guardian profile containing full name, primary mobile number, email, occupation, and address. Decoupled from User model (no automatic account creation) to eliminate duplicate records for siblings.
   - `StudentGuardian`: Association model representing relationships (Father, Mother, Legal Guardian, Other) with explicit `is_primary_contact` indicator.
   - Database Constraints: Enforces composite uniqueness on `(student, guardian)` and conditional uniqueness on `(student)` where `is_primary_contact=True`.
   - Atomic Re-designation Service: Changing a primary contact executes inside a database transaction to demote the incumbent primary contact while preserving all existing familial associations.
   - Security: Operations are strictly restricted to School Admins (`IsAuthenticated` + `IsSchoolAdmin`). Access from unauthenticated clients or unprivileged staff is rejected.

---

## 4. Frontend Architecture & Entry-Point Startup Flow

### Application Entry-Point Structure
```text
index.html
  │
  └── src/main.jsx (Mounts Root to DOM)
        │
        └── src/app/App.jsx (App Root)
              │
              ├── src/providers/index.jsx (AppProviders)
              │     ├── src/providers/QueryProvider.jsx (TanStack QueryClient)
              │     └── src/features/auth/context/AuthContext.jsx (Session AuthProvider)
              │
              └── <RouterProvider router={router} />
                    │
                    └── src/router/index.jsx
                          ├── /login: LoginPage (Public React Hook Form + Zod login)
                          └── /: ProtectedRoute (Guards authenticated School Admin session)
                                └── AppShell (SaaS layout: Desktop sidebar, mobile drawer, top header)
                                      ├── /: OverviewPage (Admin control center)
                                      ├── /settings: SchoolSettingsPage (Profile & Working Days tabs)
                                      ├── /academics: AcademicManagementPage (Years, Terms, Classes, Sections tabs)
                                      ├── /students: StudentListPage (Directory with filters, search, pagination)
                                      ├── /students/new: StudentCreatePage (Admission registration form)
                                      ├── /students/:id: StudentDetailPage (Dossier, history, document vault)
                                      ├── /students/:id/edit: StudentEditPage (Profile edit form)
                                      └── *: NotFoundPage
```

### Centralized API Client (`src/services/api.js`)
- Axios instance with `withCredentials: true` transmitting session cookies.
- CSRF interceptor: Reads `csrftoken` cookie and attaches `X-CSRFToken` to mutating requests (`POST`, `PUT`, `PATCH`, `DELETE`).
- Centralized error handling for 401, 403, and 500 status codes.

---

## 5. Security & Permission Architecture
- **Stateful Session Authentication**: Uses Django's battle-tested session framework with HTTP-only cookies (`sessionid`), mitigating XSS token theft.
- **CSRF Defense**: Automatic CSRF token validation on all state-mutating HTTP methods.
- **Backend-Enforced Authorization**:
  - `IsAdminRole`: Requires user to be authenticated and have `is_superuser`, `is_staff`, or membership in the `'Admin'` group.
  - `IsAdminOrReadOnly`: Allows safe reads (`GET`, `HEAD`, `OPTIONS`) to authenticated users, but restricts write operations (`POST`, `PUT`, `PATCH`, `DELETE`) to Admin users.
- **Production Cookie Hardening**: `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`, `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = 'Lax'`.
- **Student Document Security & Controlled File Streaming**:
  - Student verification documents (birth certificates, ID proofs, transfer certificates) and photos are strictly validated at the serializer and model level for file extension (`.pdf`, `.jpg`, `.jpeg`, `.png`) and max payload size (5MB for documents, 2MB for photos).
  - Storage paths are isolated and randomized (`students/documents/<year>/<student_uuid>/<uuid4>.<ext>`) preventing directory traversal and filename collisions.
  - Document downloads are served strictly through the authenticated backend view (`StudentDocumentDownloadView`), verifying session credentials and student existence before streaming bytes via `FileResponse(as_attachment=True)`. Media directories are not exposed with unauthenticated public directory browsing.
