# CHAPTER 2: OVERALL DESCRIPTION

## 2.1 Problem Statement

Educational institutions across the primary and secondary education spectrum face significant administrative friction, data fragmentation, and operational vulnerabilities due to disparate management tools. In typical institutional environments:
1. **Academic History Loss During Promotions**: Traditional school management applications overwrite student placement records upon annual grade promotion. As a result, when a student progresses from Class 9 to Class 10, their historical section assignments, roll numbers, attendance records, and past examination scores become obscured or corrupted.
2. **Sibling and Guardian Record Duplication**: Systems that tightly bind parent information to individual student records force administrators to re-enter guardian contact information, addresses, and billing profiles for each sibling, causing data inconsistencies when addresses or phone numbers change.
3. **Absence of Concurrency-Safe Identifier Generation**: Manual entry or non-atomic auto-incrementing of admission numbers and roll numbers leads to race conditions, accidental number reuse, and sequence gaps during simultaneous student registrations.
4. **Lack of Immutable Audit Trails**: Administrative errors, unauthorized grade alterations, or unverified attendance overrides often occur without an immutable, tamper-proof audit trail capturing who initiated the change, from which IP address, and what the precise field-level before-and-after values were.
5. **Overcomplicated SaaS Multi-Tenancy**: Commercial school software often adopts multi-tenant cloud architectures designed to host thousands of institutions simultaneously. This introduces high subscription overhead, complex cloud configurations, multi-tenant data leaks, and dependency on constant high-bandwidth internet connectivity.

The K–12 School ERP System resolves these challenges by providing a dedicated, single-institution Modular Monolith that guarantees complete academic history preservation, decoupled family entity modeling, concurrency-safe database-locked sequences, tamper-proof activity logging, and granular Role-Based Access Control.

---

## 2.2 Tech Stack Architecture & Version Manifest

The system stack is carefully selected for performance, type safety, modular maintainability, and clean separation of concerns.

### 2.2.1 Backend Technology Stack

| Layer / Component | Technology / Library | Version Specified | Purpose & Architectural Role |
| :--- | :--- | :--- | :--- |
| **Language Runtime** | Python | `3.13+` | High-performance backend execution environment |
| **Web Framework** | Django | `>=6.1.0, <6.2.0` | Core MVC framework, ORM, migrations, and session management |
| **API Framework** | Django REST Framework | `>=3.15.0, <4.0.0` | Serialization, ViewSets, API routing, and request validation |
| **Database Engine** | PostgreSQL | `18+` | Relational database management system with ACID guarantees |
| **Database Driver** | psycopg (binary) | `>=3.2.0, <4.0.0` | High-efficiency native C-driver for PostgreSQL connectivity |
| **Query Filtering** | django-filter | `>=25.0.0, <27.0.0` | Declarative URL query parameter filtering across list views |
| **API Documentation** | drf-spectacular | `>=0.28.0, <1.0.0` | OpenAPI 3.0 schema generation, Swagger UI, and ReDoc views |
| **CORS Middleware** | django-cors-headers | `>=4.7.0, <5.0.0` | Cross-Origin Resource Sharing control for SPA integration |
| **Environment Config** | python-dotenv | `>=1.0.0, <2.0.0` | Environment variable extraction from `.env` files |
| **Document Generation**| ReportLab | `>=5.0.0, <6.0.0` | Pure-Python programmatic PDF generation for certificates |
| **PDF Conversion** | xhtml2pdf | `>=0.2.29` | HTML/CSS to PDF rendering engine for fee receipts and reports |
| **Attestation** | qrcode | `>=8.0.0` | QR Code generation for verifiable certificate authentication |
| **Image Processing** | Pillow | `>=11.0.0, <14.0.0`| Image validation, resizing, and profile photo processing |
| **Templating Engine** | Jinja2 | `>=3.1.0` | High-speed dynamic string and document templating |
| **Testing Suite** | pytest & pytest-django | `>=9.2.0` | Automated unit and integration testing suite (272 tests) |

### 2.2.2 Frontend Technology Stack

| Layer / Component | Technology / Library | Version Specified | Purpose & Architectural Role |
| :--- | :--- | :--- | :--- |
| **UI Library** | React | `^19.3.1` | Core declarative component rendering engine |
| **DOM Renderer** | React DOM | `^19.3.1` | React virtual DOM reconciliation for web browsers |
| **Build Tool & Server** | Vite | `^8.3.5` | Ultra-fast ESM-based bundler and local development server |
| **CSS Framework** | Tailwind CSS | `^4.3.4` | Modern utility-first styling and responsive design system |
| **State & Data Fetching**| @tanstack/react-query | `^5.105.3` | Asynchronous server state caching, invalidation, and refetching |
| **Client Routing** | React Router DOM | `^7.18.5` | Client-side routing, protected navigation guards, and history |
| **HTTP Client** | Axios | `^1.21.0` | Promise-based HTTP client with CSRF and error interceptors |
| **Form Handling** | React Hook Form | `^7.91.0` | High-performance uncontrolled form state management |
| **Schema Validation** | Zod | `^4.6.7` | Client-side schema definition and real-time input validation |
| **Form Resolvers** | @hookform/resolvers | `^7.0.2` | Glue layer connecting React Hook Form with Zod schemas |
| **Iconography** | Lucide React | `^1.80.0` | Clean, consistent SVG icon set for modern UI controls |
| **Data Visualization** | Recharts | `^3.10.1` | Declarative SVG charting library for dashboards and analytics |
| **UI Primitives** | @base-ui/react | `^1.9.0` | Unstyled, accessible component primitives |
| **Typography** | @fontsource-variable/inter| `^5.3.0` | Variable Inter typeface for clear screen typography |

---

## 2.3 Product Functions

The core functional capabilities of the system comprise:
1. **Administrative Governance**: Complete control over school profiles, logo uploads, 7-day operational working schedules, admission number rules, employee ID rules, and roll-number sorting preferences.
2. **Academic Year & Session Lifecycles**: Atomic activation of academic years ensuring only one session is active at any given moment; hierarchical configuration of terms, grades, offered classes, sections, and subjects.
3. **Student Enrolment & Document Vault**: Admission processing with auto-generated identifiers, demographic records, class placement, document uploads (PDF, DOCX, images), and native PDF certificate generation.
4. **Guardian & Sibling Network**: Centralized guardian records linked across multiple students with designation of primary legal contacts and automated contact switching.
5. **Faculty & Staff Administration**: Staff directory with teaching and non-teaching designations, automated employee ID creation, 24-hour cryptographic invitation tokens, and class/subject teacher assignments.
6. **Attendance Tracking & Auditing**: Single-click bulk student and staff attendance recording, working day enforcement, holiday conflict blocking, and correction histories.
7. **Leave & Quota Ledger**: Annual leave policy quotas, leave application workflows with live working-day computation, and auditable balance ledgers.
8. **Timetable & Facility Allocation**: Period structures, physical room scheduling, double-booking prevention for teachers and rooms, and cross-section schedule cloning.
9. **Admission Pipeline**: Public enquiry and application handling, document verification, interview tracking, class capacity enforcement with override justifications, and single-click admission conversion.
10. **Annual Promotion Engine**: Multi-mode student promotion processing, status transitions (Promoted, Retained, Transferred Out, Withdrawn), roll number reshuffling, and immutable decision logging.
11. **Library Circulation**: Cataloguing books by ISBN, author, publisher, and category; physical copy tracking; circulation rules; borrowing workflows; and overdue fine calculations.
12. **Verifiable Certificates**: Dynamic certificate templates, side-effect triggers (e.g., automated student withdrawal upon Transfer Certificate issuance), and public QR code verification.
13. **Financial Billing & Fee Collection**: Versioned class fee structures, student fee allocations, automated invoices, payment logging with partial payments, and mock payment gateway integration.
14. **Examinations & Gradebook**: Exam scheduling, subject marks entry with range validations, grading scales, section publication workflows, and report cards.
15. **Targeted Announcements & Calendar**: Role-targeted notices with markdown formatting, institutional event calendars, and schedule tracking.
16. **Alumni Governance**: Graduating batch management, student status transitions to 'LEFT', alumni directory, and batchmate networking.
17. **Centralized Immutable Audit Logging**: Application-wide capture of data modifications with actor attribution, client IP, before/after JSON diffs, and automatic credential redaction.

---

## 2.4 User Classes and Characteristics

The system implements Role-Based Access Control (RBAC) utilizing Django Groups. Roles can be assigned individually or composited.

```
+---------------------------------------------------------------------------------------------------+
|                                  ROLE-BASED PERMISSION MATRIX                                    |
+-------------------+---------+-----------+-----------+---------+-----------+---------+-------------+
| System Module     | Super   | School    | Principal | Teacher | Account-  | Librar- | Student /   |
|                   | Admin   | Admin     |           |         | ant       | ian     | Guardian    |
+-------------------+---------+-----------+-----------+---------+-----------+---------+-------------+
| Django Admin      | Full    | None      | None      | None    | None      | None    | None        |
| School Settings   | Read    | Full      | Read-Only | None    | None      | None    | None        |
| Academic Setup    | Read    | Full      | Read-Only | Read    | None      | None    | Read-Only   |
| Student Records   | Read    | Full      | Full      | Read    | Read      | Read    | Self-Only   |
| Guardians & Kin   | Read    | Full      | Full      | Read    | Read      | None    | Self-Only   |
| Staff Management  | Read    | Full      | Read-Only | Read    | None      | None    | None        |
| Attendance Entry  | None    | Full      | Full      | Class*  | None      | None    | View Self   |
| Leaves (Approve)  | None    | Full      | Full      | None    | None      | None    | None        |
| Leaves (Apply)    | None    | None      | Full      | Full    | Full      | Full    | None        |
| Timetable Builder | None    | Full      | Read-Only | ViewOwn | None      | None    | View Own    |
| Admissions        | None    | Full      | Full      | None    | None      | None    | Apply (Pub) |
| Promotions        | None    | Full      | None      | None    | None      | None    | None        |
| Library Catalog   | None    | Full      | Read-Only | Read    | None      | Full    | View / Borrow|
| Certificates      | None    | Full      | Full      | Read    | None      | None    | View Own    |
| Fee Structures    | None    | Full      | Read-Only | None    | Full      | None    | View / Pay  |
| Exams & Marks     | None    | Full      | Full      | Entry*  | None      | None    | View Result |
| Notices & Events  | None    | Full      | Full      | Create  | Read      | Read    | View Target |
| Activity Logs     | None    | Full      | None      | None    | None      | None    | None        |
| Cross Reports     | None    | Full      | Full      | Scoped  | Financial | Scoped  | Scoped      |
+-------------------+---------+-----------+-----------+---------+-----------+---------+-------------+
*Note: Teachers can enter attendance and marks strictly for their assigned classes and subjects.
```

### Detailed Role Specifications:
1. **Super Admin**: Strictly reserved for backend database and infrastructure maintenance via Django Admin (`/admin/`). Explicitly blocked from logging into the React SPA to enforce segregation of administrative duties.
2. **School Admin**: Full administrative authority over all operational modules in the React ERP, including school profile, fee configurations, promotions, user invitations, and activity logs.
3. **Principal**: Academic and supervisory authority over curriculum, admissions, student records, staff directories, examinations, and institutional reports.
4. **Teacher & Class Teacher**: Subject teachers view personal schedules and enter exam scores for assigned class-subjects. Class Teachers hold elevated permissions to take daily attendance, issue class notices, and review class report cards.
5. **Accountant**: Dedicated financial role managing fee heads, fee structures, student invoice generation, payment receipts, fee concessions, and financial reports.
6. **Librarian**: Specialized authority over author/publisher master records, book cataloguing, physical copies, borrower circulation, and overdue fine collection.
7. **Staff / Receptionist**: Non-teaching administrative personnel who submit personal leave requests, manage front-desk visitor records, and assist with general communications.
8. **Student**: Portal access to personal timetables, attendance history, homework/notices, examination results, library borrowings, and issued certificates.
9. **Parent / Guardian**: Portal access to linked children's academic attendance, fee invoices, online payment receipts, exam report cards, and school notices.
10. **Alumni**: Graduated students with access to their passing-out cohort directory, school news, and verifiable academic certificates.
