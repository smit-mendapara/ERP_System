# CHAPTER 1: INTRODUCTION

## 1.1 Project Overview

The **K–12 School Enterprise Resource Planning (ERP) System** is an enterprise-grade, comprehensive software solution engineered specifically to govern, automate, and streamline the administrative, academic, financial, and operational lifecycle of a single primary and secondary educational institution. In contrast to fragmented commercial school management software or multi-tenant Software-as-a-Service (SaaS) platforms that impose rigid billing models and generic educational workflows, this system is purposefully built as a high-performance **Modular Monolith**.

The solution unites a modern, responsive Single Page Application (SPA) frontend built on **React 19**, **Vite**, **Tailwind CSS 4**, and **TanStack Query 5**, with an enterprise-ready backend powered by **Python 3.13**, **Django 6.1**, **Django REST Framework (DRF 3.15)**, and an underlying **PostgreSQL 18** relational database engine.

The core educational scope encompasses the entire **K–12 continuum**—spanning pre-primary foundational stages (Kindergarten, Nursery, LKG, UKG) through elementary, secondary, and higher secondary divisions (Class 1 through Class 12). The system addresses fundamental institutional requirements, including:
- Permanent student identity governance decoupled from transient, yearly academic class enrolments.
- Strict Role-Based Access Control (RBAC) with segregation of duties between Super Administrators, School Administrators, Principals, Teachers, Class Teachers, Accountants, Librarians, Receptionists/Staff, Guardians/Parents, Students, and Alumni.
- Concurrency-safe, transactional business workflows such as automated sequential admission numbering (`{PREFIX}{YEAR}{SEQUENCE}`), atomic student admissions, deterministic bulk roll-number assignment, and automated fee invoice generation.
- Automated compliance, auditability, and validation rules including working-day scheduling, attendance correction ledgers, cross-year holiday segmentation, leave quota ledgers, room/teacher timetable conflict detection, end-of-year student promotion pipelines, and cryptographic single-use invitation links.
- Cryptographically verifiable document generation, including pure-Python ReportLab PDF certificates with dynamic student placeholders, QR-code attestation, and public verification endpoints (`/verify/:code`).
- A non-deletable, append-only centralized activity logging framework that intercepts state modifications across all system domains and captures field-level before-and-after change diffs with automated sensitive-field redaction.

## 1.2 Scope and Institutional Boundaries

### 1.2.1 Target Institution & Institutional Model
The system is explicitly designed for a **single school organization** rather than a multi-school conglomerate or multi-tenant SaaS clearinghouse. The institutional configuration is encapsulated within a singleton profile (`SchoolProfile`) governing branding, contact coordinates, logo media assets, and institutional operating policies. This design eliminates tenant partitioning overhead, cross-tenant data leak risks, and distributed consensus complexities, while providing native performance on dedicated institutional servers.

### 1.2.2 Educational Continuum Boundaries
The platform accommodates all academic cohorts across the K–12 spectrum:
- **Pre-Primary / Early Childhood**: Kindergarten (KG), Nursery, Lower Kindergarten (LKG), Upper Kindergarten (UKG).
- **Primary / Elementary Education**: Class 1 through Class 5.
- **Middle / Lower Secondary Education**: Class 6 through Class 8.
- **Secondary Education**: Class 9 and Class 10.
- **Higher Secondary / Senior Secondary Education**: Class 11 and Class 12 (supporting elective subjects, stream specializations, and departmental teacher allocations).

### 1.2.3 Functional Boundaries of the Codebase
The codebase strictly implements 20 specialized domain modules across administrative and academic areas:

1. **Identity & Security Boundary**: Custom User model using UUID primary keys, Django Groups for RBAC, session cookie management with strict CSRF protection, and separation between Django administrative superusers and ERP application users.
2. **Institutional Governance Boundary**: Singleton institutional profiles, persistent 7-day weekly operating schedules, global admission number sequences, employee ID counters, and dynamic certificate templates.
3. **Academic Structure Boundary**: Board-agnostic class grades requiring only a name (e.g., "Class 10"), academic sessions with strict single-active atomic activation, terms with non-overlapping duration validation, section subdivisions, and reusable subject catalogues with core versus elective allocations.
4. **Student Lifecycle Boundary**: Permanent student identity models, non-destructive historical enrolments across sessions, student document vault, ReportLab PDF certificate generation, and secure byte-streamed document downloads.
5. **Family & Guardian Boundary**: Independent guardian profiles decoupled from user authentication to eliminate sibling record duplication, composite many-to-many relationships, and transaction-safe primary contact switching.
6. **Human Resources & Staff Boundary**: Teaching and non-teaching categories, departments, designations, automated employee ID generation, 24-hour cryptographic invitation onboarding, and academic-year-specific class teacher and subject teacher allocations.
7. **Attendance & Operational Audit Boundary**: Student attendance (Present/Absent) and staff attendance (Present/Absent/Half Day/On Leave), working day verification, holiday blocking with admin override, and append-only correction audit trails.
8. **Holiday & Calendar Boundary**: Holiday categories, single and multi-day holiday scheduling, automatic splitting of holidays across academic year boundaries, and safe holiday replication across consecutive years.
9. **Staff Leave & Quota Boundary**: Configurable leave classifications, annual staff leave allocations, working-day and holiday deduction calculation engine, multi-state approval workflows, and transactional leave ledger accounting.
10. **Timetable & Facility Allocation Boundary**: Period structures, physical rooms and laboratory inventories, double-booking conflict prevention for teachers and physical spaces, and cross-session schedule replication.
11. **Admission Pipeline Boundary**: Public enquiry and application forms, sequential tracking numbers, document verification, assessment scheduling, sanctioned class capacity tracking with administrative overrides, atomic admission conversion, and student onboarding invitations.
12. **Student Promotion & Transition Boundary**: Source-to-destination academic year transitions, class-wise and whole-school student placement decisions (Promoted, Retained, Transferred Out, Withdrawn), append-only decision audit logging, and bulk roll-number reshuffling.
13. **Library & Circulation Boundary**: Authors, publishers, categories, book cataloguing, physical copy barcode tracking, borrowing rules with configurable duration and maximum limits, return workflows with late fine assessment, and lost/damaged book handling.
14. **Verifiable Certificates Boundary**: Certificate types with automated lifecycle side-effects (e.g., marking students as 'LEFT' upon Transfer Certificate issuance), template versioning with dynamic placeholders, cryptographically signed verification tokens, and public QR verification endpoints.
15. **Finance & Fee Administration Boundary**: Master fee heads, versioned class fee structures, student fee allocations, instalment schedules, automated invoice generation, payment receipting with partial payment tracking, payment proof uploads, and mock gateway emulation.
16. **Examination & Assessment Boundary**: Exam types, exam scheduling, subject maximum and passing marks, marks entry with validation constraints, section result publication workflows, and student/parent result portals.
17. **Institutional Communications Boundary**: Official announcements with role-based and class-based audience targeting, markdown body support, file attachments, and publication/expiry scheduling.
18. **Events & Calendar Boundary**: Institutional events with calendar integration, audience filtering, location tagging, and cancellation management.
19. **Alumni Governance Boundary**: Passing-out batch cohorts, alumni profiles linked to graduated students, batchmate directories, and school news placeholders.
20. **Audit & Regulatory Compliance Boundary**: Immutable, non-deletable system audit trail capturing actor, IP address, user agent, entity reference, before/after field changes, and automatic sensitive-field redaction.
