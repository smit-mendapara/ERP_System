# CHAPTER 6: SOFTWARE DEVELOPMENT LIFE CYCLE (SDLC)

## 6.1 Product Vision and Backlog

The K–12 School ERP System was conceived with a clear vision: to establish a modular, secure, and board-agnostic institutional governance platform capable of managing the complete academic lifecycle from early childhood through secondary graduation.

### 6.1.1 Product Backlog Prioritization Strategy
To ensure system stability and structural integrity, the product backlog was organized into three distinct priority tiers:

- **Priority 1: Essential Foundational Modules (Release 1)**:
  - Custom User Identity & Group-Based RBAC (`accounts`)
  - Institutional Profiles & 7-Day Operational Calendars (`school_settings`)
  - Academic Hierarchy: Sessions, Terms, Grades, Classes, Sections, Subjects (`academics`)
  - Permanent Student Information Management & Document Vault (`students`)
  - Decoupled Parent/Guardian & Sibling Network (`parents`)
  - Staff Directory, Departments, Designations & Invitations (`staff`)
  - Daily Student & Staff Attendance with Audit Trails (`attendance`)
  - Centralized Immutable Activity Logging (`activity_logs`)
- **Priority 2: Operational & Academic Workflows (Release 2)**:
  - Institutional Holiday Master & Splitting Engine (`holidays`)
  - Staff Leave Management & Quota Ledger (`leaves`)
  - Timetable Scheduling & Double-Booking Conflict Prevention (`timetables`)
  - End-to-End Admission Pipeline & Enrolment Conversion (`admissions`)
  - Year-End Student Promotion & Transition Engine (`promotions`)
  - Library Circulation & Physical Barcode Tracking (`library`)
  - Verifiable Dynamic PDF Certificates & Public QR Verification (`certificates`)
  - Finance, Class Fee Structures & Payment Invoicing (`fees`)
  - Examinations, Marksheets & Result Publishing (`exams`)
- **Priority 3: Community & Extended Operations (Release 3)**:
  - Official Notice Board with Audience Targeting (`notices`)
  - Institutional Event Calendar (`events`)
  - Alumni Directory & Graduating Batches (`alumni`)
  - Cross-Module Operational Reporting & Analytics (`reports`)

---

## 6.2 Development Methodology: Admin-First Iterative Sprints

The project adopted an **Agile Iterative Sprint Methodology** governed by an **"Admin-First" incremental delivery strategy**. Under this approach:
1. Foundational data models, database constraints, and core administrative interfaces were designed, implemented, and verified first.
2. Once administrative controls were stabilized, role-scoped operational capabilities (for teachers, parents, students, and staff) were layered incrementally.
3. Each sprint encompassed domain modeling, API endpoint construction, service-layer business logic implementation, frontend component development, and automated test authoring.

```mermaid
flowchart LR
    A["Sprint Planning & Domain Modeling"] --> B["Backend Implementation (ORM, Serializers, Views)"]
    B --> C["Automated Testing (Pytest Suite)"]
    C --> D["Frontend UI (React 19, Tailwind, TanStack Query)"]
    D --> E["Integration & End-to-End Verification"]
    E --> F["Sprint Review & Next Module Iteration"]
    F --> A
```

### Sprint Iteration Cadence
- **Sprint 1 (Architecture & Authentication)**: Project foundation, modular settings (`base.py`, `development.py`, `production.py`), custom UUID user model, Django group RBAC, session/CSRF authentication, and initial React application shell.
- **Sprint 2 (Institutional Settings & Academic Hierarchy)**: Singleton school profile, weekly working day schedule, academic year atomic activation, term date containment, reusable class grades, academic classes, sections, and global subject catalogue.
- **Sprint 3 (Student Dossier & Guardian Network)**: Permanent student profiles, sequential admission number generation, historical enrolments, bulk roll number engine, ReportLab PDF certificates, secure file downloads, and decoupled guardian relationships with primary contact switching.
- **Sprint 4 (Staff Management & Academic Allocations)**: Staff categories, departments, designations, sequential employee ID counters, 24-hour cryptographic invitation tokens, class teacher allocations, and subject teacher assignments.
- **Sprint 5 (Attendance & Holiday Master)**: Student and staff daily attendance marking, working-day validation, append-only correction audit trails, holiday categories, cross-year holiday splitting, and holiday-attendance override controls.
- **Sprint 6 (Leave Governance & Timetables)**: Staff leave quotas, chargeable working-day calculation engine, leave application approval workflows, auditable balance ledgers, period structures, physical rooms, and timetable double-booking conflict prevention.
- **Sprint 7 (Admissions Pipeline & Promotion Engine)**: Public enquiries and admission applications, document verification, class capacity tracking, atomic admission confirmation, source-to-destination academic promotions, decision histories, and post-promotion decision alteration.
- **Sprint 8 (Library, Certificates, Fees, Exams & Reporting)**: Book cataloguing and copy circulation, dynamic certificate generation with public QR verification, class fee structures and invoicing, exam scheduling and marks entry, notices, event calendar, and cross-module operational reporting.

---

## 6.3 Review and Feedback Loop

Each iterative milestone incorporated a systematic review and feedback cycle:
1. **Architectural Review**: Ensuring strict separation of concerns between domain apps, verifying that foreign keys employ `models.PROTECT` on historical records, and ensuring no business logic leaks into views.
2. **Security & Permission Audits**: Testing endpoint permissions to ensure unauthenticated users and unauthorized roles are strictly denied access, verifying CSRF token enforcement, and confirming that superusers cannot log in through frontend APIs.
3. **Database Integrity & Concurrency Verification**: Verifying that race conditions during identifier generation (admission numbers, employee IDs, enquiry numbers) are prevented via row-level locks (`select_for_update()`).
4. **UI/UX Walkthroughs**: Validating that all forms implement client-side schema validation (Zod), responsive mobile layouts, and proper error/success toast feedback.

---

## 6.4 Final Integration and System Testing

The final integration phase validated the complete modular monolithic architecture across both backend and frontend tiers.

### 6.4.1 Comprehensive Automated Test Suite (272 Passing Tests)
The backend incorporates a comprehensive automated test suite powered by `pytest` and `pytest-django`, comprising **272 test cases** covering every domain application:
- `apps/academics/tests.py`: 15 tests covering academic year activation, term overlap prevention, grade creation, and subject uniqueness.
- `apps/accounts/tests.py`: 19 tests covering user UUIDs, password hashing, session cookies, CSRF initialization, superuser login rejection, and RBAC permissions.
- `apps/activity_logs/tests.py`: 22 tests covering log immutability, sensitive field redaction, before/after diff tracking, and role-based access restrictions.
- `apps/admissions/tests.py`: 13 tests covering sequential numbering, capacity tracking, atomic admission conversion, and public application intake.
- `apps/attendance/tests.py`: 11 tests covering bulk submissions, future-date prevention, holiday blocking, and correction audit logs.
- `apps/holidays/tests.py`: 11 tests covering cross-year holiday segmentation, copy-holidays workflow, and attendance integration.
- `apps/leaves/tests.py`: 11 tests covering quota deductions, chargeable working-day calculation, approval workflows, and ledger accounting.
- `apps/timetables/tests.py`: 16 tests covering period structures, room/teacher double-booking conflict prevention, and bulk schedule copying.
- `apps/students/tests.py`: 14 tests covering auto-admission numbering, bulk roll number sorting, document vault uploads, and ReportLab PDF certificate streaming.
- `apps/parents/tests.py`: 8 tests covering guardian linking, primary contact uniqueness, and atomic switching.
- `apps/staff/tests.py`: 14 tests covering sequential employee IDs, 24-hour cryptographic invitations, and teacher assignments.
- `apps/promotions/tests.py`: 10 tests covering promotion placement decisions, decision alterations, roll-number reshuffling, and immutable history logs.
- `apps/library/tests.py`, `apps/certificates/tests.py`, `apps/fees/tests.py`, `apps/exams/tests.py`: Integration test suites covering book circulation, certificate QR verification, fee invoice calculation, and exam grade publishing.

### 6.4.2 Frontend Build & Code Verification
The frontend code was verified through automated ESLint linting and a production Vite build (`npm run build`), confirming:
- Clean compilation into static JavaScript and CSS assets.
- Elimination of dead code, syntax errors, and broken component imports.
- Zero TypeScript/JSX runtime bundling errors.
