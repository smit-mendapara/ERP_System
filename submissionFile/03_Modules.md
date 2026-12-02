# CHAPTER 3: MODULES & FUNCTIONAL SPECIFICATIONS

## 3.1 Authentication, RBAC, and Identity Domain (`apps/accounts`)

### 3.1.1 Module Description
The `accounts` module manages authentication, user identity, and Role-Based Access Control (RBAC). It implements a custom user model (`accounts.User`) extending Django's `AbstractUser` with a UUID primary key, ensuring global uniqueness across all distributed relational logs. The system enforces strict role segregation: Super Administrators are restricted exclusively to the Django Admin interface (`/admin/`), while educational stakeholders (School Admins, Teachers, Students, Parents, Staff) authenticate through the React SPA application.

### 3.1.2 Functional Requirements
- **FR-AUTH-01 (Custom Identity Model)**: The system shall utilize a custom user model with UUID primary keys and case-insensitive unique usernames.
- **FR-AUTH-02 (Role Separation)**: The login endpoint (`POST /api/v1/auth/login/`) shall authenticate application users and explicitly reject superuser accounts with HTTP 403 Forbidden, preventing administrative credential exposure on frontend endpoints.
- **FR-AUTH-03 (Session & CSRF Management)**: Authentication shall utilize HTTP-only session cookies paired with explicit CSRF token verification via `GET /api/v1/auth/csrf/`.
- **FR-AUTH-04 (Introspection Endpoint)**: The endpoint `GET /api/v1/auth/me/` shall return the authenticated user's profile, assigned roles, permissions, and active session status.
- **FR-AUTH-05 (Self-Service Password Updates)**: Authenticated users shall update their credentials via `POST /api/v1/auth/password-change/` by providing their existing password and a valid new password meeting complexity requirements.
- **FR-AUTH-06 (Administrative Proxy Workflow)**: A dedicated `SchoolAdmin` proxy model in Django Admin shall allow Super Admins to provision School Admin users, automatically assigning them to the `School Admin` Django group without granting unnecessary `is_staff` or `is_superuser` privileges.

---

## 3.2 Institutional Settings and Configurations (`apps/school_settings`)

### 3.2.1 Module Description
The `school_settings` module maintains global institutional metadata, operational schedules, and formatting rules. It enforces singleton database patterns for school profile information and dynamic identifier generators.

### 3.2.2 Functional Requirements
- **FR-SET-01 (Singleton Institutional Profile)**: The system shall maintain exactly one `SchoolProfile` record storing institutional name, address, phone number, email, website, description, and logo media path.
- **FR-SET-02 (7-Day Weekly Schedule)**: The system shall enforce a persistent 7-day schedule (`WorkingDay` model for Monday through Sunday) specifying operational working days and weekends.
- **FR-SET-03 (Automated Admission Number Formatting)**: The singleton `AdmissionNumberConfig` shall govern automatic sequential admission number formatting using the schema `{PREFIX}{YEAR}{SEQUENCE}` with configurable sequence padding (3 to 8 digits).
- **FR-SET-04 (Roll Number Ordering Preference)**: The singleton `RollNumberConfig` shall define the institution-wide sorting criterion for automated bulk roll number assignment (`FIRST_NAME` vs `LAST_NAME`).
- **FR-SET-05 (Automated Employee ID Formatting)**: The singleton `EmployeeIDConfig` shall govern sequential staff employee ID generation with configurable prefixes (e.g., `EMP`) and sequence padding.
- **FR-SET-06 (Certificate Template Versioning)**: The system shall store versioned certificate templates (Transfer, Bonafide, Conduct) with active version tracking, dynamic student placeholders (`{{student_name}}`, `{{admission_number}}`, `{{class_name}}`), and header/footer configurations.

---

## 3.3 Academic Session & Curriculum Hierarchy (`apps/academics`)

### 3.3.1 Module Description
The `academics` module defines the structural backbone of the school. It manages academic years, terms, master grade standards, class offerings, sections, and curriculum subject allocations.

### 3.3.2 Functional Requirements
- **FR-ACAD-01 (Atomic Academic Year Activation)**: The system shall support multiple academic year sessions with date boundary validation (`end_date > start_date`) and enforce that at most one academic year is marked `is_active=True` using database transaction locks (`select_for_update`).
- **FR-ACAD-02 (Academic Terms)**: Multiple terms (semesters) shall be configured under an academic year, validating that term dates fall within the parent year duration and do not overlap.
- **FR-ACAD-03 (Decoupled Grade Standards)**: Master grades (`ClassGrade`) shall require only a name (e.g., "Nursery", "Class 10") without redundant educational level tags, establishing a reusable catalogue.
- **FR-ACAD-04 (Academic Class Offerings)**: An `AcademicClass` shall map a `ClassGrade` to a specific `AcademicYear`, enforcing unique composite constraints `(academic_year, class_grade)`.
- **FR-ACAD-05 (Section Divisions)**: Each `AcademicClass` shall subdivide into one or more `Section` records (e.g., "A", "B", "C") with unique composite naming per class.
- **FR-ACAD-06 (Subject Catalogue)**: Global subject definitions (`Subject`) shall enforce case-insensitive uniqueness across subject names and codes.
- **FR-ACAD-07 (Class Curriculum Allocation)**: The `ClassSubject` model shall link subjects to academic classes, classifying them as `CORE` or `ELECTIVE`, defining display ordering, and protecting referenced curriculum records from accidental deletion via `models.PROTECT`.

---

## 3.4 Student Information Lifecycle & Vault (`apps/students`)

### 3.4.1 Module Description
The `students` module maintains permanent student identity records, historical academic session enrolments, roll number tracking, confidential document repositories, and PDF certificate generation.

### 3.4.2 Functional Requirements
- **FR-STUD-01 (Permanent Student Identity)**: Each student shall have a single permanent `Student` record with a UUID primary key, case-insensitive unique admission number, demographic data, and lifecycle status (`ACTIVE`, `INACTIVE`, `GRADUATED`, `LEFT`).
- **FR-STUD-02 (Concurrency-Safe Admission Number Generation)**: When creating a student, the system shall atomically increment the session counter in `AcademicYearAdmissionSequence` using `select_for_update()`, generating collision-free sequential identifiers.
- **FR-STUD-03 (Decoupled Historical Enrolment)**: Academic placements shall be stored in `StudentEnrolment`, linking the student to an `AcademicClass`, `Section`, and `AcademicYear`. Historical enrolments must never be overwritten upon grade progression.
- **FR-STUD-04 (Bulk Roll Number Engine)**: The system shall deterministically assign sequential roll numbers to all enrolled students in a section based on institutional sorting rules, permanently preserving existing assigned numbers and assigning newly admitted students starting from `highest + 1`.
- **FR-STUD-05 (Confidential Document Vault)**: The `StudentDocument` repository shall store uploaded files (PDF, JPEG, PNG, DOCX up to 5MB) and system-generated certificates with metadata.
- **FR-STUD-06 (Pure-Python ReportLab Certificate Generator)**: The system shall dynamically generate print-ready PDF certificates from active templates, embedding institutional branding, dynamic student data, and issuance metadata.
- **FR-STUD-07 (Authorized File Streaming)**: Student documents shall not be served via public media URLs; instead, downloads shall be mediated through `StudentDocumentDownloadView`, verifying authentication and access permissions before streaming bytes via Django `FileResponse`.

---

## 3.5 Parent & Guardian Relationship Mapping (`apps/parents`)

### 3.5.1 Module Description
The `parents` module manages family contacts, legal guardians, and multi-student relationship networks. It decouples guardian records from student identities and authentication accounts to eliminate data redundancy for siblings.

### 3.5.2 Functional Requirements
- **FR-PAR-01 (Decoupled Guardian Identity)**: The `Guardian` model shall store parent/guardian contact information (full name, mobile, email, occupation, residential address) independently of student records.
- **FR-PAR-02 (Many-to-Many Sibling Linking)**: The `StudentGuardian` junction model shall link multiple guardians to a student (Father, Mother, Local Guardian) and multiple students to a single guardian (siblings and wards).
- **FR-PAR-03 (Single Primary Contact Constraint)**: The database shall enforce that each student has at most one primary contact using a conditional unique constraint: `UniqueConstraint(fields=['student'], condition=Q(is_primary_contact=True))`.
- **FR-PAR-04 (Atomic Primary Contact Switching)**: When designating a new primary contact, the system shall execute an atomic transaction demoting the previous primary contact while preserving all sibling and family links.
- **FR-PAR-05 (Guardian Portal Invitations)**: The system shall support generating secure, time-limited invitation links allowing guardians to activate user accounts linked to their guardian profiles.

---

## 3.6 Staff Directory, Roles & Teacher Assignments (`apps/staff`)

### 3.6.1 Module Description
The `staff` module manages human resources, employee directories, organizational departments, job designations, automated employee IDs, faculty onboarding invitations, and academic teacher allocations.

### 3.6.2 Functional Requirements
- **FR-STAFF-01 (Staff Profile Entity)**: The `Staff` model shall maintain personal, contact, and employment data with UUID primary keys and case-insensitive unique employee IDs.
- **FR-STAFF-02 (Organizational Taxonomies)**: The system shall manage configurable `StaffCategory` (teaching vs non-teaching flags), `Department`, and `Designation` records protected from accidental deletion via `models.PROTECT`.
- **FR-STAFF-03 (Sequential Employee ID Generation)**: The system shall generate sequential employee IDs (e.g., `EMP20260001`) atomically per calendar year utilizing the `EmployeeIDSequence` counter table with row-level locking.
- **FR-STAFF-04 (Cryptographic 24-Hour Invitation Workflow)**: When onboarding staff, the system shall generate a cryptographically secure random token, store its SHA-256 hash in `StaffInvitation`, and provide an invitation URL (`/staff-invite/:token`) valid for 24 hours.
- **FR-STAFF-05 (Invitation Acceptance & Account Provisioning)**: Upon public token submission, the system shall validate the hash, create an authenticated `User` account, link it to the staff profile, and assign appropriate Django groups (Teacher, Accountant, Librarian) while preventing privilege escalation.
- **FR-STAFF-06 (Class Teacher Assignment)**: The `ClassTeacherAssignment` model shall allocate teaching staff to sections per academic year, enforcing at the database level that each section has at most one class teacher: `UniqueConstraint(fields=['academic_year', 'section'])`.
- **FR-STAFF-07 (Subject Teacher Allocation)**: The `SubjectTeacherAssignment` model shall allocate teachers to specific class-subject offerings per academic year, ensuring teaching qualifications align with curriculum allocations.

---

## 3.7 Attendance Governance & Audit Trail (`apps/attendance`)

### 3.7.1 Module Description
The `attendance` module provides attendance tracking for both students and staff. It enforces working-day validation, holiday blocking, role-scoped entry restrictions, and historical correction audit trails.

### 3.7.2 Functional Requirements
- **FR-ATT-01 (Dual Attendance Architecture)**: The system shall maintain separate data models for student attendance (`StudentAttendance`: Present, Absent) and staff attendance (`StaffAttendance`: Present, Absent, Half Day, On Leave).
- **FR-ATT-02 (Atomic Bulk Submission)**: The system shall accept bulk daily attendance submissions per class-section or staff roster within an atomic database transaction.
- **FR-ATT-03 (Working Day & Future Date Validation)**: Attendance marking shall be restricted to current or past dates, rejecting future dates, and shall cross-reference `school_settings.WorkingDay` to block non-working days unless an explicit override reason is provided.
- **FR-ATT-04 (Holiday Conflict Blocking)**: The system shall prevent attendance entry on dates marked as active school holidays, allowing only School Admins to override with a mandatory explanation.
- **FR-ATT-05 (Append-Only Correction Audit Trails)**: Any modification to previously recorded attendance shall create an immutable audit record (`StudentAttendanceCorrection` or `StaffAttendanceCorrection`) recording the previous status, new status, actor, timestamp, and justification reason.
- **FR-ATT-06 (Scoped Teacher Permissions)**: Class teachers shall be restricted to entering and viewing attendance exclusively for their assigned sections; school administrators retain global access.
- **FR-ATT-07 (Attendance Aggregation & CSV Export)**: The system shall compute percentage attendance over date ranges (excluding unmarked days and declared holidays) and provide formula-injection-safe CSV exports.

---

## 3.8 Institutional Holiday Master & Splitting (`apps/holidays`)

### 3.8.1 Module Description
The `holidays` module manages the institutional holiday calendar, vacation periods, and national observances, integrating with attendance and leave calculations.

### 3.8.2 Functional Requirements
- **FR-HOL-01 (Configurable Holiday Categories)**: The system shall categorize holidays using `HolidayCategory` (e.g., National, Religious, School Holiday, Vacation) with safe deactivation support.
- **FR-HOL-02 (Single and Multi-Day Holiday Scheduling)**: The `Holiday` model shall support single-day and date-range holidays with database check constraints (`end_date >= start_date`) and overlap prevention within the academic year.
- **FR-HOL-03 (Automatic Cross-Year Holiday Segmentation)**: When a vacation period spans the boundary between two academic years, the system shall automatically split the interval into two segmented holiday records aligned with each academic year session.
- **FR-HOL-04 (Replication Workflow)**: The system shall provide an explicit "Copy Holidays" workflow that calculates date offsets, previews scheduling conflicts in the target year, and atomically copies approved holiday sets.
- **FR-HOL-05 (Attendance & Reporting Integration)**: Active holidays shall automatically block regular attendance recording and be excluded from attendance percentage denominators and chargeable leave calculations.

---

## 3.9 Staff Leave Quotas & Ledger Accounting (`apps/leaves`)

### 3.9.1 Module Description
The `leaves` module manages faculty and staff leave policies, annual quota allocations, leave applications, multi-state approval workflows, and auditable balance ledgers.

### 3.9.2 Functional Requirements
- **FR-LEV-01 (Configurable Leave Classifications)**: The system shall define leave policies via `LeaveType` (Casual, Sick, Earned, Maternity, Emergency, Unpaid), setting paid/unpaid status, annual quotas, carry-forward limits, half-day toggles, and document mandates.
- **FR-LEV-02 (Annual Staff Leave Allocations)**: The `StaffLeaveAllocation` model shall track allocated leave quotas per staff member, leave type, and academic year policy cycle.
- **FR-LEV-03 (Chargeable Working-Day Engine)**: The system shall calculate chargeable leave duration dynamically, excluding weekly non-working days (`WorkingDay`) and declared holidays (`Holiday`), while supporting 0.5-day increments for half-day requests.
- **FR-LEV-04 (Leave Application Lifecycle)**: Applications (`LeaveApplication`) shall progress through formal state transitions (`PENDING`, `APPROVED`, `REJECTED`, `CANCEL_REQUESTED`, `CANCELLED`) with overlap validation and mandatory explanations for retrospective past-date applications.
- **FR-LEV-05 (Auditable Leave Ledger)**: All quota adjustments, approvals, and cancellations shall create auditable transactions in `LeaveLedgerEntry` (credits, debits, reversals) ensuring balance integrity.
- **FR-LEV-06 (Attendance Synchronization)**: Approved staff leaves shall automatically synchronize with `StaffAttendance`, marking the employee as `ON_LEAVE` and prompting administrative resolution for any existing attendance records.

---

## 3.10 Timetable Structures & Conflict Prevention (`apps/timetables`)

### 3.10.1 Module Description
The `timetables` module manages daily period schedules, physical rooms and laboratories, teacher scheduling, and timetable entry generation with real-time double-booking conflict prevention.

### 3.10.2 Functional Requirements
- **FR-TIME-01 (Configurable Period Structures)**: The `PeriodStructure` model shall define daily bell schedules per academic year, specifying period start/end times, durations, and break/lunch designations with interval overlap validation.
- **FR-TIME-02 (Physical Room Inventory)**: The `Room` model shall maintain physical classrooms, science laboratories, and facilities with designated seating capacities.
- **FR-TIME-03 (Real-Time Double-Booking Prevention)**: The timetable scheduling engine shall prevent double-booking conflicts across identical day and period slots for both teachers and physical rooms.
- **FR-TIME-04 (Curriculum & Authorization Validation)**: The builder shall verify that scheduled teachers hold active `SubjectTeacherAssignment` credentials for the targeted class-subject and shall block scheduling during designated break periods or non-working days.
- **FR-TIME-05 (Atomic Bulk Save & Copy Workflow)**: Timetables shall be saved in bulk within an atomic database transaction. Administrators may clone schedules across sections or academic years with conflict preview analysis.
- **FR-TIME-06 (Role-Tailored Schedule Views)**: Teachers shall view their personal teaching schedules; students and guardians shall view the weekly timetable for their enrolled section.

---

## 3.11 Centralized Immutable Audit Trail (`apps/activity_logs`)

### 3.11.1 Module Description
The `activity_logs` module provides an immutable, tamper-proof audit trail capturing all critical data mutations across the entire ERP platform for regulatory compliance and accountability.

### 3.11.2 Functional Requirements
- **FR-LOG-01 (Immutable Activity Model)**: The `ActivityLog` model shall record actor user ID, username snapshot, role snapshot, client IP address, user agent, action verb, target entity type, entity ID, display label, and field-level change dictionaries.
- **FR-LOG-02 (Application-Level Tamper Resistance)**: The `ActivityLog` model shall override `.save()`, `.update()`, and `.delete()` methods to raise `PermissionDenied`, guaranteeing that historical audit logs cannot be edited or purged through application APIs.
- **FR-LOG-03 (Automated Sensitive Field Redaction)**: The logging service shall automatically redact sensitive fields (passwords, tokens, OTPs, session keys, credit card numbers) from logged change dictionaries and request payloads.
- **FR-LOG-04 (Transaction Isolation)**: Activity records shall be generated only upon successful database transaction commits, ensuring aborted or rolled-back transactions do not leave orphan log entries.
- **FR-LOG-05 (Restricted Administrative Access)**: Audit log viewing shall be restricted exclusively to the `School Admin` Django group, completely hidden from other roles.
- **FR-LOG-06 (Formula-Injection-Safe CSV Export)**: Audit log exports shall sanitize leading control characters (`=`, `+`, `-`, `@`, `\t`, `\r`) to mitigate spreadsheet formula injection attacks.

---

## 3.12 Admission Pipeline & Enrolment Conversion (`apps/admissions`)

### 3.12.1 Module Description
The `admissions` module manages prospective student enquiries, formal application reviews, document verification checklists, candidate interviews, sanctioned class capacity tracking, and atomic enrolment conversion.

### 3.12.2 Functional Requirements
- **FR-ADM-01 (Sequential Enquiry & Application Numbering)**: The system shall generate sequential enquiry numbers (`ENQ20260001`) and application numbers (`APP20260001`) atomically per academic year using database sequence counters.
- **FR-ADM-02 (Public & Administrative Application Intake)**: Prospective parents may submit public enquiries and admission forms online, which administrators review in the admissions pipeline.
- **FR-ADM-03 (Document Verification & Assessment Tracking)**: The system shall track mandatory document verification status and schedule candidate assessments or interviews.
- **FR-ADM-04 (Sanctioned Class Capacity Enforcement)**: The system shall track class capacity limits, issuing warnings when capacity is reached and requiring explicit administrative justifications to exceed quotas.
- **FR-ADM-05 (Atomic Admission Conversion)**: Confirming an admission shall execute an atomic transaction that creates the permanent `Student` record, provisions the `StudentEnrolment`, links or creates guardian profiles, generates a 24-hour student portal invitation link, and writes an audit log.

---

## 3.13 Academic Promotion & Cohort Transition (`apps/promotions`)

### 3.13.1 Module Description
The `promotions` module governs end-of-year academic transitions, allowing administrators to execute student promotions, retentions, transfers, and withdrawals across academic sessions.

### 3.13.2 Functional Requirements
- **FR-PROM-01 (Dual Processing Modes)**: The promotion engine shall support both class-wise and whole-school processing modes from a source academic year to a future destination year.
- **FR-PROM-02 (Four Distinct Placement Decisions)**: For each student, the administrator shall record one of four explicit outcomes:
  - `PROMOTED`: Creates an active enrolment in the next class; marks source enrolment as `PROMOTED`.
  - `RETAINED`: Creates an active enrolment in the same class with mandatory reason; marks source enrolment as `DETAINED`.
  - `TRANSFERRED_OUT`: Marks source enrolment as `WITHDRAWN`; transitions student status to `INACTIVE`.
  - `WITHDRAWN`: Marks source enrolment as `WITHDRAWN`; transitions student status to `INACTIVE`.
- **FR-PROM-03 (Atomic Execution & Validation)**: Promotion batches shall execute atomically, validating that destination classes belong to the destination year and preventing duplicate enrolments.
- **FR-PROM-04 (Post-Promotion Decision Alteration)**: Administrators may adjust finalized promotion decisions by providing a mandatory explanation, updating destination enrolments and logging the alteration in `PromotionDecisionHistory`.
- **FR-PROM-05 (Manual Bulk Roll Number Reshuffling)**: Following promotion, administrators may optionally trigger bulk roll number recalculation (1..N) based on institutional sorting preferences, reviewing side-by-side previews before confirmation.

---

## 3.14 Library Circulation & Cataloging (`apps/library`)

### 3.14.1 Module Description
The `library` module manages book cataloguing, physical copies, borrowing privileges, return processing, and overdue fine calculations.

### 3.14.2 Functional Requirements
- **FR-LIB-01 (Bibliographic Cataloguing)**: The system shall maintain `Author`, `Publisher`, and `BookCategory` master records, indexing books by title, ISBN, edition, and call number.
- **FR-LIB-02 (Physical Copy Barcode Tracking)**: The `BookCopy` model shall track individual physical copies using unique barcode identifiers, tracking copy condition and circulation availability.
- **FR-LIB-03 (Circulation Governance)**: The system shall enforce borrower rules based on role (Student vs Staff), defining maximum concurrent borrowings and loan durations.
- **FR-LIB-04 (Issue, Renewal, and Return Workflows)**: Librarians shall issue available copies, process loan renewals within allowed limits, and record returns with automated late-fee calculations for overdue items.
- **FR-LIB-05 (Lost & Damaged Copy Processing)**: Copies reported lost or damaged shall transition status, assess replacement fees, and update inventory counts.

---

## 3.15 Verifiable Certificates & QR Attestation (`apps/certificates`)

### 3.15.1 Module Description
The `certificates` module manages dynamic certificate templates, formal certificate generation, side-effect triggers, and public QR code verification.

### 3.15.2 Functional Requirements
- **FR-CERT-01 (Certificate Types & Side Effects)**: Configurable `CertificateType` definitions shall support automated lifecycle side-effects (e.g., automatically marking a student as `LEFT` upon issuance of a Transfer Certificate).
- **FR-CERT-02 (Dynamic Placeholder Replacement)**: Certificate generation shall substitute dynamic student and school variables (`{{student_name}}`, `{{admission_number}}`, `{{class_name}}`, `{{issue_date}}`).
- **FR-CERT-03 (Cryptographic Attestation & QR Codes)**: Issued certificates shall receive a unique, non-guessable verification code and embedded QR code linking to the verification URL.
- **FR-CERT-04 (Public Verification Portal)**: The public endpoint `/verify/:code` shall allow external employers, universities, and regulatory bodies to verify certificate authenticity without requiring authentication.

---

## 3.16 Finance, Fee Billing & Gateway Emulation (`apps/fees`)

### 3.16.1 Module Description
The `fees` module manages fee categories, versioned class fee structures, student fee allocations, automated invoicing, payment receipts, and payment gateway integration.

### 3.16.2 Functional Requirements
- **FR-FEE-01 (Master Fee Heads & Structures)**: The system shall define `FeeHead` categories (Tuition, Admission, Laboratory, Sports, Transport) and versioned `FeeStructure` schedules per class and academic year.
- **FR-FEE-02 (Automated Invoicing & Instalments)**: The billing engine shall generate student invoices according to configured instalment schedules (Monthly, Term-wise, Annual) with calculated due dates.
- **FR-FEE-03 (Payment Collection & Receipts)**: Accountants shall record offline payments (Cash, Cheque, Bank Transfer) and generate printable PDF payment receipts with running balance updates.
- **FR-FEE-04 (Parent Portal Payments & Mock Gateway)**: Parents may view fee balances and initiate payments through an emulated payment gateway interface (`/mock-gateway/:order_id`).

---

## 3.17 Examinations, Grading & Result Publishing (`apps/exams`)

### 3.17.1 Module Description
The `exams` module manages examination types, assessment schedules, subject-wise marks entry, grade boundaries, section result publishing, and student report cards.

### 3.17.2 Functional Requirements
- **FR-EXAM-01 (Exam Cycles & Scheduling)**: Administrators shall configure exam types (Unit Tests, Mid-Term, Final Exam) and schedule dates and timings per subject.
- **FR-EXAM-02 (Marks Entry with Boundary Validation)**: Teachers shall input marks for their assigned classes and subjects, with real-time validation against maximum and passing marks thresholds.
- **FR-EXAM-03 (Configurable Grading Schemes)**: The grading engine shall translate numerical percentages into letter grades (A1, A2, B1, etc.) based on configurable scale definitions.
- **FR-EXAM-04 (Section Publication Workflow)**: Examination results shall progress through review stages (`IN_PROGRESS`, `READY`, `PUBLISHED`), releasing student and parent view access only upon formal administrative publication.

---

## 3.18 Communication, Events & Cross-Domain Reporting (`notices`, `events`, `reports`, `alumni`)

### 3.18.1 Module Description
This group provides institutional communication tools, school event calendars, alumni directories, and aggregate operational analytics.

### 3.18.2 Functional Requirements
- **FR-COMM-01 (Audience-Targeted Notices)**: The `Notice` system shall broadcast markdown announcements targeted by role (All, Teachers, Parents, Students) and specific classes, with publication and expiry scheduling.
- **FR-COMM-02 (Institutional Event Calendar)**: The `Event` system shall schedule school activities, parent-teacher meetings, sports days, and academic deadlines with calendar view integration.
- **FR-ALUM-03 (Alumni Directory)**: Students with status `LEFT` or `GRADUATED` may be enrolled in passing-out batches (`PassingOutBatch`), providing an alumni directory and profile management.
- **FR-REP-04 (Cross-Module Operational Reports)**: The reporting engine shall aggregate operational metrics across attendance, fee collections, student demographics, exam grade distributions, and staff workloads, supporting filterable table views and CSV exports.
