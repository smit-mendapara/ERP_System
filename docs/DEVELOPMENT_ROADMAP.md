# Incremental Development Roadmap — School ERP

This roadmap outlines the phased development sequence for the K–12 School ERP.

### Guiding Execution Strategy: Admin-First Incremental Delivery
- We develop **one role/module at a time**, starting specifically with the **Admin** role.
- Foundational infrastructure and models are delivered first, followed by administrative management interfaces, then role-scoped operational capabilities (Teachers, Parents, Students).
- **Priority 1 (Essential Modules)** must be completely implemented, tested, and stabilized before any Priority 2 or 3 modules are considered.

---

## Phase Breakdown

### Week 1: Foundation, Administration, and Academic Setup
- [x] **Task 001**: Project Foundation Audit & Configuration (Django modular settings, Vite/Tailwind, PostgreSQL connectivity, API docs, base guidelines).
- [x] **Task 002**: Custom User Model & Final Setup Verification (`apps/accounts`).
  - Custom User model (`AbstractUser` + UUID primary key) created before migration 0.
  - Django Groups established as the initial role mechanism.
  - Initial migrations applied to PostgreSQL `erp_system`.
  - Frontend entry-point unified (`src/main.jsx` -> `src/app/App.jsx`).
  - Test suite operational with passing pytest suite.
- [x] **Task 003**: School Settings & Academic Hierarchy (`apps/school_settings`, `apps/academics`).
  - School profile (name, logo, address, contact information, singleton enforcement).
  - Weekly working days configuration (Monday–Sunday schedule with persistent bulk updates).
  - Academic year configuration with atomic activation and date check constraints.
  - Academic terms with duration containment and non-overlapping validation.
  - Reusable Class/Grade master definitions requiring **only a name** (e.g. Nursery, LKG, Class 1 ... Class 12).
  - Academic class offerings mapping grades to specific academic year sessions.
  - Section divisions under academic classes.
  - Full React UI with React Hook Form + Zod + TanStack Query + Tailwind CSS.
  - 23/23 backend tests passed.
- [x] **Task 004**: Django Admin — School Admin Creation & React Role-Based Authentication (`apps/accounts`, `frontend`).
  - Strict role separation: Super Admin (Django Admin `/admin/` only) vs School Admin & application users (React frontend `/login`).
  - Dedicated Django Admin proxy model `SchoolAdmin` registered exclusively for superusers.
  - Automatic `'School Admin'` Django Group assignment on user creation.
  - React login screen at `/login` with show/hide password, Zod validation, and session auth.
  - Complete SaaS application shell (`AppShell`) with collapsible desktop sidebar, mobile drawer, active breadcrumbs, and role indicator.
  - School Admin Overview Dashboard at `/`.
  - Full suite of 36 backend tests passing across `accounts`, `school_settings`, and `academics`.
- [x] **Task 004**: Student Information Management (`apps/students`, `frontend`).
  - Permanent `Student` identity profiles with case-insensitive unique admission numbers (`unique_student_admission_number_ci`).
  - Decoupled `StudentEnrolment` placement per academic year preventing historical record loss.
  - Academic consistency validation (class in academic year, section in academic class).
  - Deletion protection (`ProtectedError`) on students with academic history.
  - Confidential `StudentDocument` vault with file extension & size validation (max 5MB) and authorized streaming download.
  - Complete React interface: Student Directory with search/filters, Registration form with dependent dropdowns, Student Dossier view with history and document tabs, and Profile Editor.
  - Full backend test suite expanded to 50 passing tests.
  - Clean frontend production build.
- [x] **Task 005**: Student Management Enhancements (`apps/school_settings`, `apps/students`, `frontend`).
  - **Automatic Sequential Admission Numbers**: Configurable `{PREFIX}{YEAR}{SEQUENCE}` generated concurrency-safely on the backend per academic year with historical collision detection. Manual admission number entry removed from student creation.
  - **Admin-Controlled Bulk Roll-Number Assignment**: Configurable sorting preference (First Name / Last Name A-Z) in School Settings. Sequential assignment starting at highest existing + 1 with permanent immutability of existing numbers. Manual roll number inputs removed from student creation and enrolment forms.
  - **Certificate Template Management in School Settings**: Dedicated section for Transfer, Bonafide, and Conduct certificate templates with placeholder validation, active versioning, and live preview.
  - **Confidential Document Management (Upload + Generate Certificate)**: Two distinct actions in Student Dossier. Option A for uploads (PDF, Images including WEBP, Word DOC/DOCX) and Option B for ReportLab PDF certificate generation from templates with dynamic student and custom placeholders.
  - Full backend test suite expanded to 58 passing tests. Clean production build.
- [x] **Task 006**: Parent/Guardian Management (`apps/parents`, `frontend`).
  - Independent `Guardian` profiles with full name, mobile, email, occupation, address, and optional decoupled User account.
  - Many-to-many `StudentGuardian` model supporting multiple guardians per student and multiple students per guardian (siblings/wards).
  - Strict database constraints: composite unique `(student, guardian)` and partial conditional unique `(student)` where `is_primary_contact=True`.
  - Transaction-safe primary contact switching with automatic demotion of previous primary and preservation of all other family links.
  - School Admin-only authorization on all management APIs (strict rejection of unprivileged staff and `is_staff=True` accounts).
  - Full React UI integration: dedicated Guardians Directory, Profile & Siblings dossier, and responsive Guardians tab in Student Details with two-way linking.
- [x] **Task 007**: Staff Management Module (`apps/staff`, `apps/school_settings`, `frontend`).
  - Independent `Staff` profiles (UUID PK) decoupled from auth User, supporting teaching and non-teaching categories.
  - Concurrency-safe automatic sequential Employee ID generation (`EMP20260001`) with configurable prefix & sequence length in School Settings.
  - Configurable categories, departments, and designations with safe deactivation and deletion protection (`models.PROTECT`).
  - Cryptographically secure single-use 24-hour invitation workflow storing only SHA-256 token hashes, with modal copy-link action, status management (Pending, Accepted, Expired, Revoked), regeneration, and public acceptance page preventing privilege escalation.
  - Academic-year-specific Class Teacher (at most one per section) and Subject Teacher assignments, strictly restricted to teaching staff with curriculum allocation validation.
  - Full React UI integration: Staff Directory with search & filters, Staff Onboarding form with instant invitation modal, Staff Dossier view, Edit profile, Teacher Assignments manager, and public registration page (`/staff-invite/:token`).
  - 91 passing backend tests across all apps and clean frontend production build.
- [x] **Task 007**: Subject & Curriculum Management (`apps/academics`, `frontend`).
  - Reusable global Subject catalogue with case-insensitive unique code (`unique_subject_code_ci`) and name (`unique_subject_name_ci`) constraints.
  - ClassSubject allocation model connecting Subjects to AcademicClass offerings.
  - Flexible Core (Compulsory) and Elective (Optional) classification per class.
  - Sequential display ordering for report cards and schedules.
  - Protected deletion prevents breaking referenced curriculum records.
  - React interface with dedicated Sub-views for Subject Catalogue and Class-Subject Allocations.

### Week 3: Academic Operations
- [x] **Task 008**: Attendance Management (`apps/attendance`, `frontend`).
  - Separate `StudentAttendance` (Present, Absent only) and `StaffAttendance` (Present, Absent, Half Day, On Leave) models with UUID PKs.
  - Concurrency-safe, atomic bulk submissions with transactional integrity.
  - Historical correction audit trails (`StudentAttendanceCorrection`, `StaffAttendanceCorrection`) tracking previous/new status, actor, timestamp, and justification reason.
  - Working day enforcement referencing `school_settings.WorkingDay` with explicit override and reason recording.
  - Strict prevention of future-date attendance and duplicate attendance per date.
  - Scoped role-based permissions: School Admin full access, Class Teachers restricted strictly to assigned sections, other roles denied.
  - Comprehensive reporting: daily summaries, section submission matrices, date-range percentage calculations (excluding unmarked/non-working days), and CSV exports.
  - Full React interface with Student Attendance, Staff Attendance, Student Reports, and Staff Reports tabs, integrated into navigation.
  - 100 passing backend tests across all apps and clean frontend production build.
- [x] **Task 009**: Holiday Master (`apps/holidays`, `apps/attendance`, `frontend`).
  - Configurable `HolidayCategory` model seeded with initial categories (National Holiday, Religious/Festival Holiday, School Holiday, Vacation, Other) supporting safe deactivation.
  - `Holiday` model supporting single-day and multi-day holidays with date check constraints (`end_date >= start_date`) and overlap prevention within the academic year.
  - Automatic segmentation of holidays spanning academic-year boundaries without losing dates or creating duplicate entries.
  - Explicit "Copy Holidays" workflow with date shift calculation, conflict detection, review table, and atomic confirmation.
  - Seamless Attendance integration: active holidays block student and staff attendance marking by default; only School Admin can override with a mandatory justification reason (Class Teachers strictly prohibited from overriding declared holidays).
  - Existing attendance conflict detection preserving historical records when holidays are created or modified on past dates.
  - Attendance percentage and working-day reporting exclude active holidays from calculation denominators.
  - Full responsive React interface: Holiday Directory with search & month filter, Categories manager, Copy Holidays modal, and Holiday Form modal.
  - 111 passing backend tests and clean frontend production build.
- [x] **Task 010**: Staff Leave Management (`apps/leaves`, `apps/attendance`, `frontend`).
  - Configurable `LeaveType` model seeded with standard classifications (Casual, Sick, Earned, Maternity, Emergency, Unpaid) supporting paid/unpaid indicators, annual policy quotas, carry-forward rules, half-day toggles, and document mandates.
  - Annual `StaffLeaveAllocation` records per staff member, leave type, and academic year policy period.
  - Reusable `calculate_chargeable_leave_days` engine excluding weekly non-working days (`WorkingDay`) and declared school holidays (`Holiday`), with 0.5-day half-day counting.
  - `LeaveApplication` workflow with state transitions (`PENDING`, `APPROVED`, `REJECTED`, `CANCEL_REQUESTED`, `CANCELLED`), past-date mandatory explanations, and overlap prevention.
  - Auditable ledger accounting (`LeaveLedgerEntry`) tracking all credits, carry-forward, debits, and reversals with transaction safety.
  - Attendance integration: approved leave updates eligible working days to `StaffAttendance` `ON_LEAVE`. Pre-existing attendance conflicts are detected and resolved with admin confirmation and `StaffAttendanceCorrection` audit logs.
  - Cancellation workflow: pending leaves self-cancel; approved leaves require School Admin decision with safe ledger debit reversal and attendance correction.
  - Responsive React UI: My Leaves & Balances overview, Apply Leave modal with live working-day calculation, Pending Approvals tab with conflict review, All Applications directory with filters, Leave Classifications & Quotas manager, and CSV export.
  - 122 passing backend tests across all apps and clean frontend production build.
- [x] **Task 011**: Timetable Management (`apps/timetables`, `apps/students`, `frontend`).
  - Period structures (`PeriodStructure`) by academic year with flexible durations, break/lunch designations, start/end time validation, and non-overlapping interval constraints.
  - Class-specific period structure overrides with fallback to academic-year defaults.
  - Physical room and lab allocation (`Room`) with seating capacities and double-booking conflict prevention.
  - Manual Timetable Builder with atomic bulk-save (`TimetableEntry`), enforcing teacher authorization (`SubjectTeacherAssignment`), active teaching staff validation, and blocking scheduling during breaks/lunch or school non-working days.
  - Real-time double-booking prevention across teachers and rooms on identical days and period slots.
  - Comprehensive Copy Timetable workflow (section-to-section or cross-year) with conflict preview (analyzing target curriculum, teachers, rooms, and occupied slots) and atomic execution.
  - Strict role-based permissions: School Admin full management, Teachers view personal schedule, Students view enrolled section schedule, Parents view linked children schedules.
  - Print-friendly weekly schedule export.
  - 138/138 passing backend tests across all apps and clean frontend production build.
- [x] **Task 012**: Activity Logs — Centralized Audit Trail (`apps/activity_logs`, `frontend`).
  - Immutable audit trail (`ActivityLog`) capturing actor snapshots, IP address, user agent, actions, affected entity type & display, field-level before/after diffs (`changes`), and metadata.
  - Immutability safeguards: application-level `.save()`, `.update()`, and `.delete()` raise `PermissionDenied`; no modification/deletion endpoints exist.
  - Strict RBAC: Accessible exclusively to authenticated users in the `School Admin` Django group; hidden and blocked from Principal, Teachers, Parents, Students, and Super Admin in React ERP.
  - Automatic sensitive field redaction (passwords, tokens, OTPs, session keys) across all logged dictionaries and JSON objects.
  - Comprehensive integration across all 10 domain modules (Auth, Students, Parents, Academics, Staff, Attendance, Holidays, Leaves, Timetables, School Settings).
  - Secure CSV export with formula injection mitigation and non-recursive audit record generation.
  - Responsive React UI with real-time search, module/action filters, date range selection, formatted table, details diff modal, and CSV export.
  - 164/164 passing backend tests across all apps and clean frontend production build.
- [x] **Task 013**: Admission Management (`apps/admissions`, `frontend`).
  - End-to-end admission lifecycle: Enquiry Management, Direct & Converted Applications, Configurable Document Verification, Assessments/Interviews, Review Workflow, Decisions, Class Capacity Validation & Override, and Enrolment Conversion.
  - Concurrency-safe automatic sequential Enquiry (`ENQ20260001`) and Application (`APP20260001`) numbering with sequence counter per academic year.
  - Duplicate active application prevention per applicant and academic year.
  - Mandatory rejection reason recording when rejecting applications.
  - Sanctioned class capacity tracking per grade and academic year with full capacity warnings and mandatory authorized override justification.
  - Single-transaction atomic admission confirmation: re-validates status and capacity, creates or links family & guardians (supporting existing sibling links), executes `create_student_with_enrolment`, generates secure student portal invitation, and records composite `ActivityLog`.
  - Cryptographically secure single-use 24-hour student portal invitation workflow with SHA-256 token storage, status lifecycle (Pending, Accepted, Expired, Revoked), re-generation, and public activation endpoint (`/student-invite/:token`).
  - Defensive CSV exports for enquiries and applications mitigating formula injection attacks (`=`, `+`, `-`, `@`, `\t`, `\r`).
  - Comprehensive admission dashboard with KPI metrics, pipeline funnel breakdown, and class capacity utilization table.
  - Strict RBAC restricting admission management exclusively to `School Admin` (denying unauthenticated users, teachers, parents, students, and Super Admin in React ERP).
  - 177/177 passing backend tests across all apps and clean frontend production build.
- [x] **Task 014**: Promotion Management (`apps/promotions`, `frontend`).
  - Complete end-of-year academic transition management: source to destination academic years, manual placement decisions for every student, class-wise and whole-school processing modes.
  - Safe destination academic year creation adhering to chronological sequence and strictly created as `is_active=False` (never auto-activated).
  - Four distinct placement outcomes: Promoted (creates active destination enrolment in next class, marks source enrolment as `PROMOTED`), Retained (creates active destination enrolment in same class with mandatory reason, marks source enrolment as `DETAINED`), Transferred Out (marks source enrolment as `WITHDRAWN`, sets student status to `INACTIVE` with mandatory reason), and Withdrawn (marks source enrolment as `WITHDRAWN`, sets student status to `INACTIVE` with mandatory reason).
  - Atomic confirmation with pre-validation: validates all required decisions, verifies destination class and section belong to the destination academic year, prevents duplicate enrolments, and records auditable snapshots.
  - Post-promotion decision alteration workflow: allows modifying finalized records with mandatory justification reason, updating or canceling destination enrolments transactionally, and logging append-only audit entries.
  - Permanent append-only `PromotionDecisionHistory` audit trail: immutable model overriding `save()` and `delete()` to prevent modification or deletion, accessible via School Admin Promotion Management and integrated into the Student Dossier.
  - Optional manual Roll-Number Reshuffling for destination cohorts: calculates sequential 1..N order based on School Settings (`RollNumberConfig` by Last Name or First Name), provides side-by-side preview with changed indicators before manual confirmation, and never runs automatically.
  - Strict RBAC: exclusively accessible to the `School Admin` Django group; denies Principal, Teachers, Staff, Parents, Students, and Super Admin in React ERP.
  - Comprehensive unit and integration test suite (10/10 passing tests in `apps/promotions/tests.py`) and clean React frontend build.
- [ ] **Task 013**: Examination & Grading Management (`apps/examinations`).
  - Exam creation, schedules, and subject allocations.
  - Marks entry with validation constraints.
  - Configurable grading schemes (KG qualitative/descriptive vs higher classes numerical marks).
  - Report card generation referencing historical enrolment.

### Week 4: Finalization & Operational Readiness
- [ ] **Task 010**: Role-based Dashboards & Reports (`apps/dashboard`).
  - Student, staff, attendance, and exam performance visual charts.
- [ ] **Task 011**: Notice Board System (`apps/notices`).
  - Targeted notices by class, role, or school-wide with publication/expiry dates.
- [ ] **Task 011**: Activity Logs & Audit System (`apps/audit`).
  - Immutable activity logs with before-and-after change diffs.
- [ ] **Task 012**: End-to-End Verification & Production Readiness.
  - Automated test suite execution, security audits, and deployment configuration.

---

## Priority 2 & 3 Modules (Backlog / Future Sprints)
- **Priority 2**: Admissions Portal, Year-end Promotion Automation, Timetables, Homework Submissions, Fee Management, Staff Leaves, Holiday Calendar, SMS/Email Communications, Parent Portal, Certificate Generation.
- **Priority 3**: AI Question Paper Generator, Library, Transport, Inventory, Discipline, Alumni, Lesson Plans.
