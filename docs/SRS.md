# Software Requirements Specification (SRS) — School ERP

## 1. Introduction

### 1.1 Purpose
This document specifies the software requirements for a modular School Enterprise Resource Planning (ERP) system designed for a single educational institution. It provides full coverage of academic, administrative, financial, and communication operations across the K–12 lifecycle (Kindergarten through Class 12).

### 1.2 Scope
- **Target Institution**: Single school entity.
- **Academic Lifecycle**: KG, Nursery, LKG, UKG, and Classes 1 through 12.
- **Architecture**: Modular Monolith (Django backend, React frontend, PostgreSQL database).
- **Phasing**: Incremental feature-by-feature implementation strictly prioritizing Essential (Priority 1) modules.

---

## 2. Overall Description

### 2.1 User Classes and Characteristics
The ERP enforces Role-Based Access Control (RBAC) with support for multiple roles per user:
1. **Super Admin**: System configuration, school profile settings, global logs, security.
2. **School Admin**: School settings, academic years, class/section structures, admissions.
3. **Principal**: Academic oversight, school-wide reports, staff management, notice approval.
4. **Teacher**: Attendance entry, marks submission, lesson records for assigned classes/subjects.
5. **Class Teacher**: Special teacher permissions for assigned class/section (attendance, report cards).
6. **Accountant**: Fee structures, payment collection, receipts, financial reports.
7. **Librarian**: Book catalogue, issuing, returns, overdue fines.
8. **Receptionist**: Visitor logs, front-desk enquiries, gate passes.
9. **Parent**: Academic and fee visibility for linked children.
10. **Student**: View timetables, attendance, homework, report cards, notices.
11. **Transport Staff**: Bus routes, stops, vehicle tracking, student transport allocations.

### 2.2 Operating Environment
- **Server**: Linux / Windows Server running Python 3.13+, Django 6.1+, PostgreSQL 18+.
- **Client**: Modern web browsers (Chrome, Edge, Firefox, Safari) running React 19+.

---

## 3. Module Inventory and Priorities

### Priority 1 — Essential Modules (Release 1)
1. **Authentication and User Management**: Custom User model, session auth with CSRF, role assignment, data-level permissions.
2. **School Settings**: School profile, academic year definition, terms, working days, grading configurations.
3. **Class and Section Management**: Classes (KG to 12), sections, class teacher assignments. (Rule: Class creation requires name only; no redundant academic level field).
4. **Student Information Management**: Permanent student profiles, admission IDs, personal info, document uploads, status lifecycle.
5. **Parent/Guardian Management**: Guardian profiles, multi-student linking, relationship mapping.
6. **Staff Management**: Teaching & non-teaching staff, departments, designations, teacher subject/class allocations.
7. **Subject Management**: Core and elective subjects, class curriculum mappings.
8. **Attendance Management**: Daily/period-wise attendance, configurable statuses (Present, Absent, Late), audit trails.
9. **Examination Management**: Exam terms, scheduling, marks entry, validations, report card generation.
10. **Dashboard and Reports**: Role-tailored dashboards and operational metrics.
11. **Notice Board**: Targeted announcements (school-wide, class-specific, role-specific) with expiry dates.
12. **Activity Logs**: Immutable audit logs capturing actor, action, timestamp, and before/after state diffs.

### Priority 2 — Important Modules (Post Release 1)
- Admissions Management, Promotion Management (year-over-year transitions), Timetable Management, Homework/Assignments, Fee Management, Leave Management, Holiday Management, Communication Management (SMS/Email), Parent Portal, Certificate Generation.

### Priority 3 — Optional Modules
- AI Question Paper Generator, Library Management, Transport Management, Inventory & Stock, Disciplinary Records, Alumni Management, Lesson Planning, Task Management, Reception/Visitors, Chat/Class Wall.

---

## 4. Academic Architecture Constraints
1. **Permanent Student Identity**: A student retains one immutable `Student` record throughout their lifecycle at the school.
2. **Decoupled Academic Enrolments**: Each academic year transition creates a separate `StudentEnrolment` record linked to an `AcademicClass` and `Section`. Previous enrolments are never overwritten.
3. **Board-Agnostic Flexibility**: The system does not hardcode board-specific rules (CBSE, GSEB, ICSE); curriculum, grading schemes, and assessment patterns are dynamically configurable.
4. **Result Immutability**: Historical examination marks and issued report cards remain fixed even if the school modifies future grading schemes.
5. **Automated Sequential Admission Numbers**: Admission numbers are generated on the backend using the pattern `{PREFIX}{YEAR}{SEQUENCE}`, where the year originates from the starting date of the selected `AcademicYear` and sequence counters increment independently per session with database-level concurrency protection.
6. **Bulk Roll Number Assignment & Permanent Immutability**: Roll numbers are assigned in bulk per class/section based on configurable alphabetical sorting (First Name / Last Name A-Z). Existing assigned roll numbers are permanently preserved and cannot be overwritten. Newly admitted students receive numbers starting from highest assigned + 1.
7. **Certificate Templates & Verifiable PDF Generation**: Certificate templates (Transfer, Bonafide, Conduct) are centrally managed under School Settings with validated dynamic placeholders. Generated certificates are archived in the student's confidential document vault and streamed through authenticated, permission-checked endpoints.

---

## 5. Non-Functional Requirements
- **Security**: Backend-enforced authorization on all endpoints, password hashing (PBKDF2/Argon2), secure session cookies, CSRF protection, no plain-text credentials in logs or source control.
- **Performance**: Sub-200ms API response times for standard queries, database pagination on all list endpoints.
- **Auditability**: Non-deletable audit log table for data modifications.
- **Extensibility**: Modular domain applications allowing feature expansion without core refactoring.

