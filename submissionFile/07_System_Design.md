# CHAPTER 7: SYSTEM DESIGN & ARCHITECTURAL MODELS

## 7.1 High-Level System Architecture

The K–12 School ERP System is engineered as a **Modular Monolith**. It pairs a high-performance **React 19 Single Page Application (SPA)** with a domain-layered **Django 6.1 REST backend** and a dedicated **PostgreSQL 18** relational database. This architecture eliminates distributed transaction overhead, network latency, and orchestration complexities while ensuring strict domain decoupling and data integrity.

```mermaid
flowchart TD
    subgraph ClientTier["Client Presentation Tier (Browser)"]
        SPA["React 19 SPA (Vite + Tailwind CSS 4)"]
        State["Client State & Cache (TanStack Query 5 + Axios)"]
        Forms["Form Layer (React Hook Form + Zod Validation)"]
        SPA --- State
        SPA --- Forms
    end

    subgraph SecurityGate["Security & Routing Layer"]
        CORS["django-cors-headers"]
        CSRF["CSRF Cookie Verification Middleware"]
        Session["Session Authentication Middleware"]
        Router["URL Router (/api/v1/ and /admin/)"]
        DocEngine["OpenAPI 3.0 / Swagger UI (drf-spectacular)"]
        CORS --> CSRF --> Session --> Router
        Router --> DocEngine
    end

    subgraph BackendModules["Django Modular Domain Applications (/backend/apps/)"]
        subgraph CoreIdentity["Identity & Administration"]
            Accounts["accounts (Custom User [UUID] + Groups RBAC)"]
            Settings["school_settings (Profile, 7-Day Schedule, Sequence Configs)"]
            Audit["activity_logs (Immutable Audit Trail + Redaction)"]
        end

        subgraph AcademicCore["Academic Architecture"]
            Academics["academics (Years, Terms, Grades, Classes, Sections, Subjects)"]
            Students["students (Profiles, Enrolments, Document Vault)"]
            Parents["parents (Guardians, Sibling Links, Primary Contacts)"]
            Staff["staff (Profiles, Employee IDs, 24h Invitations, Assignments)"]
            Promotions["promotions (Transitions, Decision History, Roll Reshuffle)"]
        end

        subgraph DailyOperations["Operational Governance"]
            Attendance["attendance (Student/Staff Attendance, Corrections, CSV)"]
            Holidays["holidays (Categories, Dates, Cross-Year Splitting)"]
            Leaves["leaves (Leave Types, Annual Allocations, Working-Day Engine, Ledgers)"]
            Timetables["timetables (Period Structures, Rooms, Conflict Prevention)"]
        end

        subgraph InstitutionalServices["Institutional Services & Portals"]
            Admissions["admissions (Enquiries, Applications, Capacity, Atomic Enrol)"]
            Library["library (Catalog, Physical Barcodes, Circulation, Fines)"]
            Certificates["certificates (Dynamic Templates, ReportLab PDF, QR Verify)"]
            Fees["fees (Fee Heads, Versioned Structures, Invoices, Mock Gateway)"]
            Exams["exams (Exam Types, Schedules, Marks Validation, Publish Results)"]
            Notices["notices (Audience-Targeted Markdown Announcements)"]
            Events["events (School Calendar, Activities, Audience Filters)"]
            Reports["reports (Cross-Module Operational Analytics)"]
            Alumni["alumni (Graduating Batches, Directory, Profiles)"]
        end
    end

    subgraph StorageLayer["Data & Persistence Tier"]
        DB[("PostgreSQL 18 Relational Database (erp_system)")]
        Media["Local Media Storage (Encrypted / Protected Documents & Photos)"]
    end

    subgraph ExternalIntegrations["External Interfaces & Attestation"]
        MockPay["Mock Payment Gateway (/mock-gateway/:order_id)"]
        PublicVerify["Public Certificate Verification Portal (/verify/:code)"]
        PublicAdmit["Public Enquiry & Application Forms"]
    end

    ClientTier -->|HTTP REST JSON with Session Cookies and CSRF Header| SecurityGate
    Router --> CoreIdentity
    Router --> AcademicCore
    Router --> DailyOperations
    Router --> InstitutionalServices

    CoreIdentity --> DB
    AcademicCore --> DB
    DailyOperations --> DB
    InstitutionalServices --> DB

    Students --> Media
    Certificates --> Media
    Fees -.-> MockPay
    Certificates -.-> PublicVerify
    Admissions -.-> PublicAdmit
```

---

## 7.2 Core Feature Sequence Diagram: Student Admission to Enrolment

This sequence diagram depicts the end-to-end atomic workflow of processing an approved student admission application, generating sequential identifiers with row-level database locks, provisioning the student and guardian profiles, creating the active academic enrolment, and emitting an immutable audit log.

```mermaid
sequenceDiagram
    autonumber
    actor Admin as School Administrator
    participant UI as React Frontend (AppShell / Admissions)
    participant API as Admission ViewSet (apps/admissions)
    participant SeqEngine as Sequence Service (apps/students)
    participant StudentSvc as Student & Enrolment Service
    participant GuardSvc as Guardian Service (apps/parents)
    participant AuditSvc as Activity Log Engine (apps/activity_logs)
    participant DB as PostgreSQL Database

    Admin->>UI: Click "Confirm & Enroll" on Approved Application
    UI->>API: POST /api/v1/admissions/applications/{id}/enroll/ (CSRF + Session)
    Note over API: Permission Check: IsSchoolAdmin
    API->>DB: Begin Atomic Transaction (transaction.atomic)
    
    API->>DB: Verify Sanctioned Class Capacity for AcademicClass
    DB-->>API: Capacity Available (or Authorized Override Verified)

    API->>SeqEngine: Request Next Sequential Admission Number (academic_year_id)
    SeqEngine->>DB: SELECT * FROM students_academicyearadmissionsequence WHERE year_id = ? FOR UPDATE
    Note over SeqEngine,DB: Row-level lock prevents concurrent race conditions
    DB-->>SeqEngine: Sequence Counter Record (last_sequence = N)
    SeqEngine->>DB: UPDATE sequence SET last_sequence = N + 1
    SeqEngine-->>API: Formatted Admission Number (e.g. "SCH20260042")

    API->>StudentSvc: Create Permanent Student Record
    StudentSvc->>DB: INSERT INTO students_student (id, admission_number, names, dob, status='ACTIVE')
    DB-->>StudentSvc: Student Created (UUID)

    API->>StudentSvc: Create Academic Enrolment
    StudentSvc->>DB: INSERT INTO students_studentenrolment (student_id, class_id, section_id, year_id, status='ACTIVE')
    DB-->>StudentSvc: Enrolment Created

    API->>GuardSvc: Link or Create Guardian Details
    GuardSvc->>DB: INSERT / UPDATE parents_guardian & parents_studentguardian (is_primary_contact=True)
    DB-->>GuardSvc: Family Relationship Established

    API->>API: Generate 24-Hour Student Portal Invitation Token
    API->>DB: INSERT INTO accounts_studentinvitation (token_hash=SHA256(token), expires_at=NOW()+24h)
    
    API->>AuditSvc: Record Event (Action='STUDENT_ADMITTED', Entity='Student', ID=UUID)
    AuditSvc->>DB: INSERT INTO activity_logs_activitylog (actor, ip, changes_json)
    
    API->>DB: Commit Transaction
    DB-->>API: Transaction Committed Successfully
    API-->>UI: 201 Created (Student Details, Enrolment, and One-Time Invitation Link)
    UI-->>Admin: Display Success Modal with Student Dossier Link and Copy Invitation Button
```

---

## 7.3 Data Model Diagram / Entity-Relationship Diagram (ERD)

The entity-relationship diagram below maps out the primary database models, primary keys, foreign keys, and cardinalities implemented in the PostgreSQL database.

```mermaid
erDiagram
    User ||--o{ accounts_user_groups : "assigned"
    Group ||--o{ accounts_user_groups : "includes"
    
    SchoolProfile {
        uuid id PK
        string name
        string logo
        text address
        string contact_number
        string email
    }

    WorkingDay {
        uuid id PK
        int day "0=Mon .. 6=Sun"
        bool is_working_day
    }

    AcademicYear ||--o{ AcademicTerm : "subdivided into"
    AcademicYear ||--o{ AcademicClass : "offers"
    AcademicYear ||--o{ StudentEnrolment : "enrols in"
    AcademicYear ||--o{ ClassTeacherAssignment : "assigns"
    AcademicYear ||--o{ SubjectTeacherAssignment : "assigns"
    AcademicYear ||--o{ Holiday : "observes"
    AcademicYear ||--o{ StaffLeaveAllocation : "allocates"
    AcademicYear ||--o{ PeriodStructure : "schedules"
    AcademicYear ||--o{ FeeStructure : "bills under"
    AcademicYear ||--o{ Exam : "schedules"

    ClassGrade ||--o{ AcademicClass : "instantiates"
    AcademicClass ||--o{ Section : "divided into"
    AcademicClass ||--o{ ClassSubject : "curriculum of"
    AcademicClass ||--o{ StudentEnrolment : "contains"
    Subject ||--o{ ClassSubject : "taught via"

    Student ||--o{ StudentEnrolment : "maintains"
    Student ||--o{ StudentDocument : "stores"
    Student ||--o{ StudentGuardian : "linked to"
    Student ||--o{ StudentAttendance : "recorded for"
    Student ||--o{ StudentCertificate : "awarded"
    Student ||--o{ FeeInvoice : "billed to"
    Student ||--o{ ExamScore : "evaluated on"
    Student ||--o| AlumniProfile : "becomes"

    Guardian ||--o{ StudentGuardian : "represents"
    Guardian |o--o| User : "linked to auth"

    StaffCategory ||--o{ Staff : "classifies"
    Department ||--o{ Staff : "employs"
    Designation ||--o{ Staff : "designates"
    Staff |o--o| User : "linked to auth"
    Staff ||--o{ ClassTeacherAssignment : "serves as"
    Staff ||--o{ SubjectTeacherAssignment : "instructs"
    Staff ||--o{ StaffAttendance : "recorded for"
    Staff ||--o{ StaffLeaveAllocation : "granted"
    Staff ||--o{ LeaveApplication : "submits"

    Section ||--o{ StudentEnrolment : "places"
    Section ||--o{ ClassTeacherAssignment : "supervised by"
    Section ||--o{ TimetableEntry : "scheduled for"

    PeriodStructure ||--o{ TimetableEntry : "slots"
    Room ||--o{ TimetableEntry : "hosts"

    FeeHead ||--o{ FeeStructureItem : "categorizes"
    FeeStructure ||--o{ FeeStructureItem : "itemizes"
    FeeStructure ||--o{ FeeInvoice : "generates"
    FeeInvoice ||--o{ FeePayment : "settled by"

    ExamType ||--o{ Exam : "categorizes"
    Exam ||--o{ ExamSchedule : "contains"
    ExamSchedule ||--o{ ExamScore : "grades"

    BookCategory ||--o{ Book : "classifies"
    Author ||--o{ Book : "writes"
    Publisher ||--o{ Book : "publishes"
    Book ||--o{ BookCopy : "stocks"
    BookCopy ||--o{ BookIssueTransaction : "circulates"

    ActivityLog {
        uuid id PK
        uuid actor_id FK
        string actor_username
        string action
        string entity_type
        uuid entity_id
        jsonb changes
        inet client_ip
        timestamptz timestamp
    }
```

---

## 7.4 Activity Diagrams

### 7.4.1 Flow 1: Student Admission, Verification & Enrolment Flow
This flow represents the lifecycle of a prospective applicant from enquiry/application intake through document verification, capacity checks, and enrolment confirmation.

```mermaid
flowchart TD
    Start([Applicant / Parent Initiates Flow]) --> Choice{Submission Channel}
    Choice -->|Public Portal| PublicForm["Submit Public Application Form (/admissions/apply)"]
    Choice -->|In-Person Enquiry| AdminForm["Staff Logs Enquiry in Office Dashboard"]
    
    PublicForm --> Intake["System Assigns Sequential Number (APP2026XXXX)"]
    AdminForm --> Intake
    
    Intake --> DocVerify["Document Verification Phase"]
    DocVerify --> CheckDocs{All Required Documents Valid?}
    CheckDocs -->|No| RequestDocs["Mark Verification Incomplete & Request Files"]
    RequestDocs --> DocVerify
    
    CheckDocs -->|Yes| Interview["Schedule Candidate Assessment / Interview"]
    Interview --> Decision{Administrative Review Decision}
    
    Decision -->|Rejected| RecordReject["Record Mandatory Rejection Reason & Close"]
    RecordReject --> EndReject([Admission Rejected])
    
    Decision -->|Approved| CapCheck{Check Sanctioned Class Capacity}
    CapCheck -->|Capacity Exceeded| OverrideCheck{Admin Authorizes Override?}
    OverrideCheck -->|No| Waitlist["Place on Waiting List"]
    Waitlist --> EndReject
    OverrideCheck -->|Yes| RequireReason["Record Mandatory Justification Reason"]
    RequireReason --> AtomicEnroll["Begin Atomic Enrolment Transaction"]
    
    CapCheck -->|Within Capacity| AtomicEnroll
    
    AtomicEnroll --> LockSeq["Lock & Increment AcademicYearAdmissionSequence"]
    LockSeq --> CreateStudent["Create Permanent Student Record (UUID, Admission ID)"]
    CreateStudent --> CreateEnrol["Create StudentEnrolment (Year, Class, Section)"]
    CreateEnrol --> LinkParents["Link / Create Guardian & Set Primary Contact"]
    LinkParents --> GenInvite["Generate 24h Cryptographic Portal Invitation Link"]
    GenInvite --> LogAudit["Write Immutable ActivityLog Record"]
    LogAudit --> CommitTx["Commit Transaction"]
    CommitTx --> EndSuccess([Student Successfully Enrolled & Portal Invite Issued])
```

### 7.4.2 Flow 2: Staff Leave Application, Chargeable Working-Day Engine & Attendance Sync
This flow details how staff leave requests are evaluated against working days, holidays, quota ledgers, and synchronized with attendance records.

```mermaid
flowchart TD
    StartLeave([Staff Member Opens Portal]) --> SelectType["Select Leave Type & Input Date Range"]
    SelectType --> HalfDayCheck{Is Half Day?}
    HalfDayCheck -->|Yes| SetHalf["Duration = 0.5 Day"]
    HalfDayCheck -->|No| CalcWorking["Run calculate_chargeable_leave_days Engine"]
    
    CalcWorking --> QueryDays["Filter out Weekly Non-Working Days (WorkingDay)"]
    QueryDays --> QueryHolidays["Filter out Active Declared Holidays (Holiday)"]
    QueryHolidays --> NetDays["Compute Net Chargeable Days"]
    
    SetHalf --> CheckQuota
    NetDays --> CheckQuota{Check StaffLeaveAllocation Balance}
    
    CheckQuota -->|Insufficient Balance| BlockApp["Display Insufficient Quota Error"]
    BlockApp --> EndFail([Submission Aborted])
    
    CheckQuota -->|Sufficient Balance| PastDateCheck{Is Start Date in Past?}
    PastDateCheck -->|Yes| ReqExp["Require Mandatory Justification Explanation"]
    PastDateCheck -->|No| SubmitApp["Create LeaveApplication (Status='PENDING')"]
    ReqExp --> SubmitApp
    
    SubmitApp --> NotifyAdmin["School Administrator Reviews Application"]
    NotifyAdmin --> ReviewDecision{Admin Decision}
    
    ReviewDecision -->|Reject| RecordReject["Record Mandatory Rejection Reason"]
    RecordReject --> UpdateStatusRej["Set Status='REJECTED'"]
    UpdateStatusRej --> EndReject([Leave Rejected])
    
    ReviewDecision -->|Approve| BeginApproveTx["Begin Atomic Approval Transaction"]
    BeginApproveTx --> UpdateStatusApp["Set Status='APPROVED'"]
    UpdateStatusApp --> DeductLedger["Insert LeaveLedgerEntry (Type='DEBIT', Days=NetDays)"]
    DeductLedger --> SyncAttendance["Scan Dates for Existing StaffAttendance"]
    
    SyncAttendance --> ConflictCheck{Existing Attendance Found?}
    ConflictCheck -->|Yes| CorrectAtt["Create StaffAttendanceCorrection & Update to ON_LEAVE"]
    ConflictCheck -->|No| CreateAtt["Create StaffAttendance with Status='ON_LEAVE'"]
    
    CorrectAtt --> LogAudit["Write ActivityLog Record"]
    CreateAtt --> LogAudit
    LogAudit --> CommitApprove["Commit Transaction"]
    CommitApprove --> EndApprove([Leave Approved, Ledger Debited, Attendance Updated])
```

---

## 7.5 Comprehensive System Use Case Diagram

The use case diagram illustrates the functional boundaries and operational capabilities accessible across the distinct institutional roles.

```mermaid
flowchart LR
    subgraph Actors["Institutional User Classes"]
        AdminActor["School Administrator"]
        PrincipalActor["Principal"]
        TeacherActor["Teacher / Class Teacher"]
        AccountantActor["Accountant"]
        LibrarianActor["Librarian"]
        ParentActor["Parent / Guardian"]
        StudentActor["Student"]
        PublicActor["Public / Prospective Applicant"]
    end

    subgraph InstitutionalGovernance["Institutional Administration"]
        UC_Settings["Configure School Profile & Schedules"]
        UC_Academic["Manage Academic Years, Classes & Subjects"]
        UC_Audit["Inspect Immutable Activity Logs"]
        UC_Promote["Execute Year-End Student Promotions"]
        UC_Holidays["Configure Holidays & Copy Across Sessions"]
    end

    subgraph PersonnelAndAcademic["Academic & Personnel Management"]
        UC_Staff["Manage Staff Directory & Invitations"]
        UC_Assign["Assign Class & Subject Teachers"]
        UC_Timetable["Build Weekly Timetables & Manage Rooms"]
        UC_Leaves["Approve / Review Staff Leaves"]
    end

    subgraph StudentOperations["Student Lifecycle & Operations"]
        UC_Admissions["Manage Admissions Pipeline & Capacity"]
        UC_Students["Manage Student Profiles & Document Vault"]
        UC_Guardians["Manage Guardians & Primary Contacts"]
        UC_Certificates["Generate & Issue PDF Certificates"]
        UC_Attendance["Record Daily Class Attendance"]
        UC_Exams["Manage Exam Schedules & Enter Marks"]
    end

    subgraph ServicesAndPortals["Financial, Library & Community Portals"]
        UC_Fees["Configure Fee Structures & Record Payments"]
        UC_Library["Manage Books, Barcode Copies & Circulation"]
        UC_Notices["Publish Audience-Targeted Notices"]
        UC_Events["Schedule Institutional Events"]
        UC_ViewPortal["View Personal Timetable, Attendance & Results"]
        UC_PayFees["View & Pay Fees Online via Mock Gateway"]
        UC_PublicApply["Submit Online Admission Enquiry / Application"]
        UC_VerifyCert["Verify Certificate Authenticity via QR / Public Code"]
    end

    AdminActor --> UC_Settings
    AdminActor --> UC_Academic
    AdminActor --> UC_Audit
    AdminActor --> UC_Promote
    AdminActor --> UC_Holidays
    AdminActor --> UC_Staff
    AdminActor --> UC_Assign
    AdminActor --> UC_Timetable
    AdminActor --> UC_Leaves
    AdminActor --> UC_Admissions
    AdminActor --> UC_Students
    AdminActor --> UC_Guardians
    AdminActor --> UC_Certificates
    AdminActor --> UC_Attendance
    AdminActor --> UC_Fees
    AdminActor --> UC_Notices
    AdminActor --> UC_Events

    PrincipalActor --> UC_Academic
    PrincipalActor --> UC_Staff
    PrincipalActor --> UC_Leaves
    PrincipalActor --> UC_Admissions
    PrincipalActor --> UC_Students
    PrincipalActor --> UC_Attendance
    PrincipalActor --> UC_Exams
    PrincipalActor --> UC_Notices
    PrincipalActor --> UC_Events

    TeacherActor --> UC_Attendance
    TeacherActor --> UC_Exams
    TeacherActor --> UC_Leaves
    TeacherActor --> UC_Notices
    TeacherActor --> UC_ViewPortal

    AccountantActor --> UC_Fees
    AccountantActor --> UC_Leaves

    LibrarianActor --> UC_Library
    LibrarianActor --> UC_Leaves

    ParentActor --> UC_ViewPortal
    ParentActor --> UC_PayFees
    ParentActor --> UC_Notices

    StudentActor --> UC_ViewPortal
    StudentActor --> UC_Notices

    PublicActor --> UC_PublicApply
    PublicActor --> UC_VerifyCert
```

---

## 7.6 Exhaustive Physical Database Schema & Master Data Dictionary (119 Tables)

### 7.6.1 Architectural Rationale: Conceptual Domain ERD vs. Physical Database Schema

In academic software engineering documentation, complex enterprise systems implement a two-tier database specification:

1. **Conceptual Aggregate ERD (Section 7.3)**: Visualizes the primary domain aggregate roots (e.g. Student, AcademicYear, Staff, FeeStructure, Exam) and high-level cardinalities. Rendering all 119 tables and hundreds of join/sequence/ledger relations on a single graphical canvas would cause visual illegibility and exceed Mermaid graph parsing boundaries.
2. **Physical Relational Schema (Section 7.6)**: Documents **every single one of the 119 physical PostgreSQL tables** created by the Django ORM migration engine (erp_system), including many-to-many junction tables, cryptographic invitation repositories, sequence lock counters, fine waiver audit logs, and versioned templates.

### 7.6.2 Master Table Inventory & Distribution Matrix (All 119 Tables)

| # | Application Domain | Django Model Class | Physical Database Table (db_table) | Total Columns | Primary Architectural Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | admin | LogEntry | django_admin_log | 8 | Audit & History Ledger |
| 2 | auth | Permission | auth_permission | 4 | Core Security / Infrastructure |
| 3 | auth | Group_permissions | auth_group_permissions | 3 | Many-to-Many Junction Table |
| 4 | auth | Group | auth_group | 3 | Core Security / Infrastructure |
| 5 | contenttypes | ContentType | django_content_type | 3 | Core Security / Infrastructure |
| 6 | sessions | Session | django_session | 3 | Core Security / Infrastructure |
| 7 | accounts | User_groups | accounts_user_groups | 3 | Many-to-Many Junction Table |
| 8 | accounts | User_user_permissions | accounts_user_user_permissions | 3 | Many-to-Many Junction Table |
| 9 | accounts | User | accounts_user | 13 | Domain Entity |
| 10 | accounts | SchoolAdmin | accounts_user | 13 | Domain Entity |
| 11 | school_settings | SchoolProfile | school_settings_schoolprofile | 10 | Domain Entity |
| 12 | school_settings | WorkingDay | school_settings_workingday | 4 | Domain Entity |
| 13 | school_settings | AdmissionNumberConfig | school_settings_admissionnumberconfig | 4 | Institutional Configuration |
| 14 | school_settings | RollNumberConfig | school_settings_rollnumberconfig | 3 | Institutional Configuration |
| 15 | school_settings | EmployeeIDConfig | school_settings_employeeidconfig | 4 | Institutional Configuration |
| 16 | school_settings | CertificateTemplate | school_settings_certificatetemplate | 13 | Domain Entity |
| 17 | academics | AcademicYear | academics_academicyear | 7 | Domain Entity |
| 18 | academics | AcademicTerm | academics_academicterm | 8 | Domain Entity |
| 19 | academics | ClassGrade | academics_classgrade | 6 | Domain Entity |
| 20 | academics | AcademicClass | academics_academicclass | 5 | Domain Entity |
| 21 | academics | Section | academics_section | 5 | Domain Entity |
| 22 | academics | Subject | academics_subject | 7 | Domain Entity |
| 23 | academics | ClassSubject | academics_classsubject | 8 | Domain Entity |
| 24 | students | Student | students_student | 23 | Domain Entity |
| 25 | students | StudentEnrolment | students_studentenrolment | 10 | Domain Entity |
| 26 | students | StudentDocument | students_studentdocument | 15 | Document / Media Vault |
| 27 | students | AcademicYearAdmissionSequence | students_academicyearadmissionsequence | 4 | Concurrency Sequence Counter |
| 28 | parents | Family | parents_family | 6 | Domain Entity |
| 29 | parents | Guardian | parents_guardian | 11 | Domain Entity |
| 30 | parents | FamilyGuardian | parents_familyguardian | 6 | Domain Entity |
| 31 | parents | StudentGuardian | parents_studentguardian | 6 | Domain Entity |
| 32 | parents | GuardianInvitation | parents_guardianinvitation | 9 | Cryptographic Onboarding |
| 33 | staff | StaffCategory | staff_staffcategory | 8 | Domain Entity |
| 34 | staff | Department | staff_department | 7 | Domain Entity |
| 35 | staff | Designation | staff_designation | 8 | Domain Entity |
| 36 | staff | EmployeeIDSequence | staff_employeeidsequence | 4 | Concurrency Sequence Counter |
| 37 | staff | Staff | staff_staff | 23 | Domain Entity |
| 38 | staff | StaffInvitation | staff_staffinvitation | 9 | Cryptographic Onboarding |
| 39 | staff | ClassTeacherAssignment | staff_classteacherassignment | 6 | Domain Entity |
| 40 | staff | SubjectTeacherAssignment | staff_subjectteacherassignment | 8 | Domain Entity |
| 41 | attendance | StudentAttendance | attendance_studentattendance | 14 | Domain Entity |
| 42 | attendance | StudentAttendanceCorrection | attendance_studentattendancecorrection | 7 | Audit & History Ledger |
| 43 | attendance | StaffAttendance | attendance_staffattendance | 11 | Domain Entity |
| 44 | attendance | StaffAttendanceCorrection | attendance_staffattendancecorrection | 7 | Audit & History Ledger |
| 45 | holidays | HolidayCategory | holidays_holidaycategory | 7 | Domain Entity |
| 46 | holidays | Holiday | holidays_holiday | 12 | Domain Entity |
| 47 | leaves | LeaveType | leaves_leavetype | 15 | Domain Entity |
| 48 | leaves | StaffLeaveAllocation | leaves_staffleaveallocation | 11 | Domain Entity |
| 49 | leaves | LeaveApplication | leaves_leaveapplication | 25 | Domain Entity |
| 50 | leaves | LeaveLedgerEntry | leaves_leaveledgerentry | 10 | Domain Entity |
| 51 | timetables | PeriodStructure_applicable_classes | timetables_periodstructure_applicable_classes | 3 | Many-to-Many Junction Table |
| 52 | timetables | PeriodStructure | timetables_periodstructure | 8 | Domain Entity |
| 53 | timetables | Period | timetables_period | 10 | Domain Entity |
| 54 | timetables | Room | timetables_room | 7 | Domain Entity |
| 55 | timetables | TimetableEntry | timetables_timetableentry | 14 | Domain Entity |
| 56 | activity_logs | ActivityLog | activity_logs_activitylog | 15 | Audit & History Ledger |
| 57 | admissions | AdmissionEnquiry | admissions_admissionenquiry | 17 | Domain Entity |
| 58 | admissions | AdmissionApplication | admissions_admissionapplication | 43 | Domain Entity |
| 59 | admissions | AdmissionDocument | admissions_admissiondocument | 13 | Document / Media Vault |
| 60 | admissions | AdmissionAssessment | admissions_admissionassessment | 15 | Domain Entity |
| 61 | admissions | ClassCapacity | admissions_classcapacity | 6 | Domain Entity |
| 62 | admissions | AdmissionSequence | admissions_admissionsequence | 5 | Concurrency Sequence Counter |
| 63 | admissions | StudentInvitation | admissions_studentinvitation | 10 | Cryptographic Onboarding |
| 64 | promotions | PromotionTransition | promotions_promotiontransition | 9 | Domain Entity |
| 65 | promotions | StudentPromotionDecision | promotions_studentpromotiondecision | 14 | Domain Entity |
| 66 | promotions | PromotionDecisionHistory | promotions_promotiondecisionhistory | 15 | Audit & History Ledger |
| 67 | library | Author | library_author | 5 | Domain Entity |
| 68 | library | Publisher | library_publisher | 6 | Domain Entity |
| 69 | library | BookCategory | library_bookcategory | 6 | Domain Entity |
| 70 | library | Book_authors | library_book_authors | 3 | Many-to-Many Junction Table |
| 71 | library | Book | library_book | 16 | Domain Entity |
| 72 | library | BookAcquisition | library_bookacquisition | 10 | Domain Entity |
| 73 | library | BookCopy | library_bookcopy | 14 | Domain Entity |
| 74 | library | BorrowingRule | library_borrowingrule | 13 | Domain Entity |
| 75 | library | LibrarySettings | library_librarysettings | 6 | Institutional Configuration |
| 76 | library | BookLoan | library_bookloan | 17 | Domain Entity |
| 77 | library | BookRenewalHistory | library_bookrenewalhistory | 8 | Audit & History Ledger |
| 78 | library | BookReservation | library_bookreservation | 16 | Domain Entity |
| 79 | library | LibraryFine | library_libraryfine | 14 | Domain Entity |
| 80 | library | FinePayment | library_finepayment | 9 | Financial Transaction Entity |
| 81 | library | FineWaiver | library_finewaiver | 6 | Financial Transaction Entity |
| 82 | library | BookCopyIncident | library_bookcopyincident | 18 | Domain Entity |
| 83 | library | StockVerification | library_stockverification | 9 | Domain Entity |
| 84 | library | StockVerificationItem | library_stockverificationitem | 7 | Line Item / Child Detail Entity |
| 85 | library | LibraryNotification | library_librarynotification | 8 | Domain Entity |
| 86 | certificates | CertificateType | certificates_certificatetype | 14 | Domain Entity |
| 87 | certificates | CertificateTemplate | certificates_certificatetemplate | 6 | Domain Entity |
| 88 | certificates | CertificateTemplateVersion | certificates_certificatetemplateversion | 8 | Versioned Template Definition |
| 89 | certificates | CertificateNumberSequence | certificates_certificatenumbersequence | 6 | Concurrency Sequence Counter |
| 90 | certificates | Certificate | certificates_certificate | 22 | Domain Entity |
| 91 | certificates | CertificateRequest | certificates_certificaterequest | 14 | Domain Entity |
| 92 | alumni | PassingOutBatch | alumni_passingoutbatch | 8 | Domain Entity |
| 93 | alumni | AlumniProfile | alumni_alumniprofile | 25 | Domain Entity |
| 94 | notices | Notice_target_classes | notices_notice_target_classes | 3 | Many-to-Many Junction Table |
| 95 | notices | Notice | notices_notice | 13 | Domain Entity |
| 96 | notices | NoticeAttachment | notices_noticeattachment | 7 | Document / Media Vault |
| 97 | events | Event_audience_classes | events_event_audience_classes | 3 | Many-to-Many Junction Table |
| 98 | events | Event | events_event | 19 | Domain Entity |
| 99 | events | EventAttachment | events_eventattachment | 7 | Document / Media Vault |
| 100 | fees | FeeHead | fees_feehead | 8 | Domain Entity |
| 101 | fees | FeeStructure | fees_feestructure | 8 | Domain Entity |
| 102 | fees | FeeStructureItem | fees_feestructureitem | 7 | Line Item / Child Detail Entity |
| 103 | fees | StudentFeeLineOverride | fees_studentfeelineoverride | 9 | Line Item / Child Detail Entity |
| 104 | fees | Invoice | fees_invoice | 12 | Domain Entity |
| 105 | fees | InvoiceLine | fees_invoiceline | 6 | Line Item / Child Detail Entity |
| 106 | fees | Concession | fees_concession | 12 | Domain Entity |
| 107 | fees | Waiver | fees_waiver | 6 | Financial Transaction Entity |
| 108 | fees | Payment | fees_payment | 13 | Financial Transaction Entity |
| 109 | fees | PaymentAttempt | fees_paymentattempt | 12 | Financial Transaction Entity |
| 110 | fees | ReceiptSequence | fees_receiptsequence | 3 | Concurrency Sequence Counter |
| 111 | fees | Receipt | fees_receipt | 6 | Financial Transaction Entity |
| 112 | exams | ExamType | exams_examtype | 9 | Domain Entity |
| 113 | exams | Exam | exams_exam | 12 | Domain Entity |
| 114 | exams | ExamSubjectSchedule | exams_examsubjectschedule | 12 | Domain Entity |
| 115 | exams | GradeScheme | exams_gradescheme | 10 | Domain Entity |
| 116 | exams | GradeSchemeEntry | exams_gradeschemeentry | 6 | Domain Entity |
| 117 | exams | StudentMark | exams_studentmark | 12 | Domain Entity |
| 118 | exams | ExamSectionPublication | exams_examsectionpublication | 12 | Domain Entity |
| 119 | exams | ReportCard | exams_reportcard | 6 | Domain Entity |

---

### 7.6.3 Domain-by-Domain Physical Table Specifications

#### 7.6.3.ADMIN Domain: admin (1 Tables)

##### Table: django_admin_log (Model: LogEntry)

- **App Domain**: admin
- **Table Name**: django_admin_log
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | AutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| action_time | DateTimeField | NOT NULL | action time |
| user_id | ForeignKey | NOT NULL, FK -> accounts_user | user |
| content_type_id | ForeignKey | NULL, FK -> django_content_type | content type |
| object_id | TextField | NULL | object id |
| object_repr | CharField | NOT NULL | object repr |
| action_flag | PositiveSmallIntegerField | NOT NULL | action flag |
| change_message | TextField | NOT NULL | change message |


#### 7.6.3.AUTH Domain: auth (3 Tables)

##### Table: auth_permission (Model: Permission)

- **App Domain**: auth
- **Table Name**: auth_permission
- **Total Columns**: 4

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | AutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| name | CharField | NOT NULL | name |
| content_type_id | ForeignKey | NOT NULL, FK -> django_content_type | content type |
| codename | CharField | NOT NULL | codename |


##### Table: auth_group_permissions (Model: Group_permissions)

- **App Domain**: auth
- **Table Name**: auth_group_permissions
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | AutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| group_id | ForeignKey | NOT NULL, FK -> auth_group | group |
| permission_id | ForeignKey | NOT NULL, FK -> auth_permission | permission |


##### Table: auth_group (Model: Group)

- **App Domain**: auth
- **Table Name**: auth_group
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | AutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| name | CharField | UNIQUE, NOT NULL | name |
| None | ManyToManyField | NOT NULL | permissions |


#### 7.6.3.CONTENTTYPES Domain: contenttypes (1 Tables)

##### Table: django_content_type (Model: ContentType)

- **App Domain**: contenttypes
- **Table Name**: django_content_type
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | AutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| app_label | CharField | NOT NULL | app label |
| model | CharField | NOT NULL | python model class name |


#### 7.6.3.SESSIONS Domain: sessions (1 Tables)

##### Table: django_session (Model: Session)

- **App Domain**: sessions
- **Table Name**: django_session
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| session_key | CharField | **PRIMARY KEY**, UNIQUE, NOT NULL | session key |
| session_data | TextField | NOT NULL | session data |
| expire_date | DateTimeField | NOT NULL | expire date |


#### 7.6.3.ACCOUNTS Domain: accounts (4 Tables)

##### Table: accounts_user_groups (Model: User_groups)

- **App Domain**: accounts
- **Table Name**: accounts_user_groups
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | BigAutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| user_id | ForeignKey | NOT NULL, FK -> accounts_user | user |
| group_id | ForeignKey | NOT NULL, FK -> auth_group | group |


##### Table: accounts_user_user_permissions (Model: User_user_permissions)

- **App Domain**: accounts
- **Table Name**: accounts_user_user_permissions
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | BigAutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| user_id | ForeignKey | NOT NULL, FK -> accounts_user | user |
| permission_id | ForeignKey | NOT NULL, FK -> auth_permission | permission |


##### Table: accounts_user (Model: User)

- **App Domain**: accounts
- **Table Name**: accounts_user
- **Total Columns**: 13

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| password | CharField | NOT NULL | password |
| last_login | DateTimeField | NULL | last login |
| is_superuser | BooleanField | NOT NULL | Designates that this user has all permissions without explicitly assigning them. |
| username | CharField | UNIQUE, NOT NULL | Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only. |
| first_name | CharField | NOT NULL | first name |
| last_name | CharField | NOT NULL | last name |
| email | CharField | NOT NULL | email address |
| is_staff | BooleanField | NOT NULL | Designates whether the user can log into this admin site. |
| is_active | BooleanField | NOT NULL | Designates whether this user should be treated as active. Unselect this instead of deleting accounts. |
| date_joined | DateTimeField | NOT NULL | date joined |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | Unique identifier for the user account. |
| None | ManyToManyField | NOT NULL | The groups this user belongs to. A user will get all permissions granted to each of their groups. |
| None | ManyToManyField | NOT NULL | Specific permissions for this user. |


##### Table: accounts_user (Model: SchoolAdmin)

- **App Domain**: accounts
- **Table Name**: accounts_user
- **Total Columns**: 13

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| password | CharField | NOT NULL | password |
| last_login | DateTimeField | NULL | last login |
| is_superuser | BooleanField | NOT NULL | Designates that this user has all permissions without explicitly assigning them. |
| username | CharField | UNIQUE, NOT NULL | Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only. |
| first_name | CharField | NOT NULL | first name |
| last_name | CharField | NOT NULL | last name |
| email | CharField | NOT NULL | email address |
| is_staff | BooleanField | NOT NULL | Designates whether the user can log into this admin site. |
| is_active | BooleanField | NOT NULL | Designates whether this user should be treated as active. Unselect this instead of deleting accounts. |
| date_joined | DateTimeField | NOT NULL | date joined |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | Unique identifier for the user account. |
| None | ManyToManyField | NOT NULL | The groups this user belongs to. A user will get all permissions granted to each of their groups. |
| None | ManyToManyField | NOT NULL | Specific permissions for this user. |


#### 7.6.3.SCHOOL_SETTINGS Domain: school_settings (6 Tables)

##### Table: school_settings_schoolprofile (Model: SchoolProfile)

- **App Domain**: school_settings
- **Table Name**: school_settings_schoolprofile
- **Total Columns**: 10

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | NOT NULL | Full legal name of the school. |
| logo | FileField | NULL | Official school logo image. |
| address | TextField | NOT NULL | Physical mailing and campus address. |
| contact_number | CharField | NOT NULL | Primary telephone / contact number. |
| email | CharField | NOT NULL | Official contact email address. |
| website | CharField | NOT NULL | Official school website URL. |
| description | TextField | NOT NULL | Brief description or mission statement. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: school_settings_workingday (Model: WorkingDay)

- **App Domain**: school_settings
- **Table Name**: school_settings_workingday
- **Total Columns**: 4

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| day | IntegerField | UNIQUE, NOT NULL | Day of the week (0=Monday, 6=Sunday). |
| is_working_day | BooleanField | NOT NULL | Flag indicating if the day is an active school working day. |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: school_settings_admissionnumberconfig (Model: AdmissionNumberConfig)

- **App Domain**: school_settings
- **Table Name**: school_settings_admissionnumberconfig
- **Total Columns**: 4

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| prefix | CharField | NOT NULL | Admission number prefix (e.g. 'STU' or 'DPS'). |
| sequence_length | PositiveIntegerField | NOT NULL | Total digits for zero-padding the sequence (e.g. 4 for '0001'). |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: school_settings_rollnumberconfig (Model: RollNumberConfig)

- **App Domain**: school_settings
- **Table Name**: school_settings_rollnumberconfig
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| sort_by | CharField | NOT NULL | Alphabetical criteria used when auto-assigning student roll numbers. |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: school_settings_employeeidconfig (Model: EmployeeIDConfig)

- **App Domain**: school_settings
- **Table Name**: school_settings_employeeidconfig
- **Total Columns**: 4

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| prefix | CharField | NOT NULL | Employee ID prefix (e.g. 'EMP' or 'DPS-EMP'). |
| sequence_length | PositiveIntegerField | NOT NULL | Total digits for zero-padding the sequence (e.g. 4 for '0001'). |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: school_settings_certificatetemplate (Model: CertificateTemplate)

- **App Domain**: school_settings
- **Table Name**: school_settings_certificatetemplate
- **Total Columns**: 13

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| certificate_type | CharField | NOT NULL | Classification of certificate. |
| title | CharField | NOT NULL | Template title/label. |
| version | PositiveIntegerField | NOT NULL | Template version number. |
| heading | CharField | NOT NULL | heading |
| subheading | CharField | NOT NULL | subheading |
| body_content | TextField | NOT NULL | Main certificate prose with {{ placeholders }}. |
| footer_content | TextField | NOT NULL | Optional footer text / notes. |
| signature_title | CharField | NOT NULL | signature title |
| include_school_logo | BooleanField | NOT NULL | Whether to include school logo in header. |
| is_active | BooleanField | NOT NULL | Only one active template allowed per certificate type. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.ACADEMICS Domain: academics (7 Tables)

##### Table: academics_academicyear (Model: AcademicYear)

- **App Domain**: academics
- **Table Name**: academics_academicyear
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Academic year label, e.g. '2026–2027'. |
| start_date | DateField | NOT NULL | Starting date of the academic year. |
| end_date | DateField | NOT NULL | Ending date of the academic year. |
| is_active | BooleanField | NOT NULL | Indicates whether this academic year is currently active. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: academics_academicterm (Model: AcademicTerm)

- **App Domain**: academics
- **Table Name**: academics_academicterm
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Parent academic year. |
| name | CharField | NOT NULL | Term name, e.g. 'Term 1'. |
| start_date | DateField | NOT NULL | Term start date. |
| end_date | DateField | NOT NULL | Term end date. |
| display_order | PositiveIntegerField | NOT NULL | Display ordering sequence. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: academics_classgrade (Model: ClassGrade)

- **App Domain**: academics
- **Table Name**: academics_classgrade
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Class/Grade name, e.g. 'Class 5', 'UKG'. |
| display_order | PositiveIntegerField | NOT NULL | Visual ordering in listings and dropdowns. |
| is_active | BooleanField | NOT NULL | Whether this grade definition is actively available. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: academics_academicclass (Model: AcademicClass)

- **App Domain**: academics
- **Table Name**: academics_academicclass
- **Total Columns**: 5

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year offering this class. |
| class_grade_id | ForeignKey | NOT NULL, FK -> academics_classgrade | Underlying reusable Class / Grade. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: academics_section (Model: Section)

- **App Domain**: academics
- **Table Name**: academics_section
- **Total Columns**: 5

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_class_id | ForeignKey | NOT NULL, FK -> academics_academicclass | Parent academic class offering. |
| name | CharField | NOT NULL | Section name/code, e.g. 'A', 'B', 'Rose'. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: academics_subject (Model: Subject)

- **App Domain**: academics
- **Table Name**: academics_subject
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | NOT NULL | Subject name, e.g. 'Mathematics', 'English Language'. |
| code | CharField | UNIQUE, NOT NULL | Unique subject code, e.g. 'MATH', 'ENG'. |
| description | TextField | NOT NULL | Optional syllabus description or notes. |
| is_active | BooleanField | NOT NULL | Whether this subject is currently active in the catalogue. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: academics_classsubject (Model: ClassSubject)

- **App Domain**: academics
- **Table Name**: academics_classsubject
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_class_id | ForeignKey | NOT NULL, FK -> academics_academicclass | Academic class offering this subject. |
| subject_id | ForeignKey | NOT NULL, FK -> academics_subject | Subject from the reusable catalogue. |
| subject_type | CharField | NOT NULL | Classification: Core (compulsory) or Elective (optional). |
| display_order | PositiveIntegerField | NOT NULL | Display sequence for schedules and reports. |
| is_active | BooleanField | NOT NULL | Whether this subject allocation is currently active. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.STUDENTS Domain: students (4 Tables)

##### Table: students_student (Model: Student)

- **App Domain**: students
- **Table Name**: students_student
- **Total Columns**: 23

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| user_id | OneToOneField | UNIQUE, NULL | Optional linked login user account for student portal access. |
| admission_number | CharField | UNIQUE, NOT NULL | Unique institutional admission or registration identifier. |
| first_name | CharField | NOT NULL | Student given name. |
| middle_name | CharField | NOT NULL | Optional middle name. |
| last_name | CharField | NOT NULL | Student surname / family name. |
| date_of_birth | DateField | NOT NULL | Date of birth. |
| gender | CharField | NOT NULL | Biological or self-identified gender. |
| blood_group | CharField | NOT NULL | Medical blood group. |
| photo | FileField | NULL | Passport-size student avatar / photograph. |
| email | CharField | NOT NULL | Optional student or contact email address. |
| mobile_number | CharField | NOT NULL | Primary contact phone number. |
| family_id | ForeignKey | NULL, FK -> parents_family | Family unit to which this student belongs. |
| address_line1 | CharField | NOT NULL | Street address / house number. |
| address_line2 | CharField | NOT NULL | Apartment, suite, or unit. |
| city | CharField | NOT NULL | City / Town. |
| state | CharField | NOT NULL | State / Province / Region. |
| postal_code | CharField | NOT NULL | ZIP / Postal code. |
| emergency_contact_name | CharField | NOT NULL | Emergency contact person name. |
| emergency_contact_number | CharField | NOT NULL | Emergency telephone number. |
| status | CharField | NOT NULL | Overall student lifecycle status. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: students_studentenrolment (Model: StudentEnrolment)

- **App Domain**: students
- **Table Name**: students_studentenrolment
- **Total Columns**: 10

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | Enrolled student. |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year session of enrolment. |
| academic_class_id | ForeignKey | NOT NULL, FK -> academics_academicclass | Offered academic class. |
| section_id | ForeignKey | NOT NULL, FK -> academics_section | Assigned section cohort. |
| roll_number | CharField | NOT NULL | Class roll number / seat position. |
| enrolment_date | DateField | NOT NULL | Date enrolment became effective. |
| status | CharField | NOT NULL | Current state of this academic year enrolment. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: students_studentdocument (Model: StudentDocument)

- **App Domain**: students
- **Table Name**: students_studentdocument
- **Total Columns**: 15

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | Student this document belongs to. |
| document_type | CharField | NOT NULL | Classification of the document. |
| title | CharField | NOT NULL | Human-readable title for the document. |
| file | FileField | NOT NULL | Stored document binary file. |
| original_filename | CharField | NOT NULL | Original upload filename. |
| file_size | PositiveIntegerField | NOT NULL | File size in bytes. |
| mime_type | CharField | NOT NULL | MIME content type. |
| description | TextField | NOT NULL | Optional notes or description. |
| is_generated | BooleanField | NOT NULL | Flag indicating whether this document was generated from a certificate template. |
| certificate_type | CharField | NOT NULL | Certificate type if generated. |
| template_version | PositiveIntegerField | NULL | Template version used during certificate generation. |
| generation_metadata | JSONField | NOT NULL | Metadata, placeholder inputs, and generation audit logs. |
| uploaded_by_id | ForeignKey | NULL, FK -> accounts_user | Staff or admin user who performed the upload or generation. |
| uploaded_at | DateTimeField | NOT NULL | uploaded at |


##### Table: students_academicyearadmissionsequence (Model: AcademicYearAdmissionSequence)

- **App Domain**: students
- **Table Name**: students_academicyearadmissionsequence
- **Total Columns**: 4

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | OneToOneField | UNIQUE, NOT NULL | Academic year session this sequence applies to. |
| last_sequence | PositiveIntegerField | NOT NULL | Highest sequence allocated for this academic year. |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.PARENTS Domain: parents (5 Tables)

##### Table: parents_family (Model: Family)

- **App Domain**: parents
- **Table Name**: parents_family
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| family_label | CharField | NOT NULL | Optional admin-defined family label / household description for search and notes (e.g. 'Agrawal Household'). |
| primary_guardian_id | ForeignKey | NULL, FK -> parents_guardian | Direct pointer to the designated primary guardian for fast joins. |
| is_active | BooleanField | NOT NULL | Active status of the family unit. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: parents_guardian (Model: Guardian)

- **App Domain**: parents
- **Table Name**: parents_guardian
- **Total Columns**: 11

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| family_id | ForeignKey | NULL, FK -> parents_family | Family unit to which this guardian belongs. |
| full_name | CharField | NOT NULL | Full legal name of the parent or guardian. |
| mobile_number | CharField | NOT NULL | Primary telephone/mobile contact number. |
| email | CharField | NOT NULL | Optional contact email address. |
| occupation | CharField | NOT NULL | Optional profession / occupation. |
| address | TextField | NOT NULL | Optional residential or mailing address. |
| user_id | OneToOneField | UNIQUE, NULL | Optional system user account (future Parent Portal integration; never created automatically). |
| is_active | BooleanField | NOT NULL | Active status of the guardian profile. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: parents_familyguardian (Model: FamilyGuardian)

- **App Domain**: parents
- **Table Name**: parents_familyguardian
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| family_id | ForeignKey | NOT NULL, FK -> parents_family | Family unit. |
| guardian_id | ForeignKey | NOT NULL, FK -> parents_guardian | Guardian member. |
| is_primary | BooleanField | NOT NULL | Designates this member as the primary contact for the family. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: parents_studentguardian (Model: StudentGuardian)

- **App Domain**: parents
- **Table Name**: parents_studentguardian
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | Student associated with this guardian. |
| guardian_id | ForeignKey | NOT NULL, FK -> parents_guardian | Guardian linked to this student. |
| relationship_type | CharField | NOT NULL | Specific nature of the relationship to this child. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: parents_guardianinvitation (Model: GuardianInvitation)

- **App Domain**: parents
- **Table Name**: parents_guardianinvitation
- **Total Columns**: 9

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| guardian_id | ForeignKey | NOT NULL, FK -> parents_guardian | Guardian for whom this invitation was issued. |
| token_hash | CharField | UNIQUE, NOT NULL | SHA-256 hash of the secure invitation token. |
| status | CharField | NOT NULL | Current invitation status. |
| expires_at | DateTimeField | NOT NULL | Expiry time (24 hours from generation). |
| accepted_at | DateTimeField | NULL | Timestamp of acceptance. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.STAFF Domain: staff (8 Tables)

##### Table: staff_staffcategory (Model: StaffCategory)

- **App Domain**: staff
- **Table Name**: staff_staffcategory
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Category name, e.g. 'Teacher', 'Principal'. |
| code | CharField | UNIQUE, NOT NULL | Unique category identifier code, e.g. 'TEACHER'. |
| is_teaching | BooleanField | NOT NULL | Flag indicating if staff in this category are teaching staff eligible for class/subject assignments. |
| description | TextField | NOT NULL | Optional description of the category responsibilities. |
| is_active | BooleanField | NOT NULL | Active status flag for safe deactivation. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: staff_department (Model: Department)

- **App Domain**: staff
- **Table Name**: staff_department
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Department name, e.g. 'Mathematics', 'Science'. |
| code | CharField | UNIQUE, NOT NULL | Unique departmental code, e.g. 'MATH', 'SCI'. |
| description | TextField | NOT NULL | Optional description of the department. |
| is_active | BooleanField | NOT NULL | Active status flag for safe deactivation. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: staff_designation (Model: Designation)

- **App Domain**: staff
- **Table Name**: staff_designation
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Designation title, e.g. 'Senior Teacher'. |
| code | CharField | NOT NULL | Optional designation code, e.g. 'SR-TCH'. |
| department_id | ForeignKey | NULL, FK -> staff_department | Optional parent department for this designation. |
| description | TextField | NOT NULL | Optional job description or notes. |
| is_active | BooleanField | NOT NULL | Active status flag for safe deactivation. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: staff_employeeidsequence (Model: EmployeeIDSequence)

- **App Domain**: staff
- **Table Name**: staff_employeeidsequence
- **Total Columns**: 4

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| year | PositiveIntegerField | UNIQUE, NOT NULL | Calendar year for this sequence counter. |
| last_sequence | PositiveIntegerField | NOT NULL | Highest sequence allocated for this calendar year. |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: staff_staff (Model: Staff)

- **App Domain**: staff
- **Table Name**: staff_staff
- **Total Columns**: 23

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| employee_id | CharField | UNIQUE, NOT NULL | Automatically generated unique Employee ID (e.g. EMP20260001). |
| full_name | CharField | NOT NULL | Full legal name of the staff member. |
| category_id | ForeignKey | NOT NULL, FK -> staff_staffcategory | Configurable staff category (Teaching or Non-teaching). |
| department_id | ForeignKey | NULL, FK -> staff_department | Assigned department. |
| designation_id | ForeignKey | NULL, FK -> staff_designation | Official designation / job title. |
| gender | CharField | NOT NULL | Gender identity. |
| date_of_birth | DateField | NULL | Date of birth. |
| joining_date | DateField | NOT NULL | Official joining date at the institution. |
| employment_type | CharField | NOT NULL | Employment classification. |
| employment_status | CharField | NOT NULL | Current lifecycle employment status. |
| qualification | CharField | NOT NULL | Academic qualifications and degrees. |
| experience | CharField | NOT NULL | Prior work experience details. |
| mobile_number | CharField | NOT NULL | Primary contact telephone / mobile number. |
| email | CharField | NOT NULL | Official or personal email address. |
| address | TextField | NOT NULL | Residential or mailing address. |
| photo | FileField | NULL | Profile photograph (max 2MB, .jpg, .jpeg, .png, .webp). |
| emergency_contact_name | CharField | NOT NULL | Optional emergency contact person name. |
| emergency_contact_number | CharField | NOT NULL | Optional emergency contact phone number. |
| user_id | OneToOneField | UNIQUE, NULL | Optional linked authentication User account created upon invitation acceptance. |
| is_active | BooleanField | NOT NULL | Safe deactivation flag. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: staff_staffinvitation (Model: StaffInvitation)

- **App Domain**: staff
- **Table Name**: staff_staffinvitation
- **Total Columns**: 9

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| staff_id | ForeignKey | NOT NULL, FK -> staff_staff | Staff member to whom this invitation was issued. |
| token_hash | CharField | UNIQUE, NOT NULL | SHA-256 hash of the cryptographically secure single-use invitation token. |
| role_group_name | CharField | NOT NULL | Pre-configured role / group name assigned on acceptance (e.g. 'Teacher' or 'Staff'). Never School Admin. |
| status | CharField | NOT NULL | Invitation status. |
| expires_at | DateTimeField | NOT NULL | Expiration timestamp (strictly 24 hours from issuance). |
| accepted_at | DateTimeField | NULL | Timestamp when the staff member accepted the invitation. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: staff_classteacherassignment (Model: ClassTeacherAssignment)

- **App Domain**: staff
- **Table Name**: staff_classteacherassignment
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year for this assignment. |
| section_id | ForeignKey | NOT NULL, FK -> academics_section | Assigned academic section. |
| teacher_id | ForeignKey | NOT NULL, FK -> staff_staff | Assigned teaching staff member. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: staff_subjectteacherassignment (Model: SubjectTeacherAssignment)

- **App Domain**: staff
- **Table Name**: staff_subjectteacherassignment
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year for this curriculum assignment. |
| academic_class_id | ForeignKey | NOT NULL, FK -> academics_academicclass | Academic class offering. |
| section_id | ForeignKey | NOT NULL, FK -> academics_section | Class section. |
| subject_id | ForeignKey | NOT NULL, FK -> academics_subject | Subject from the catalogue. |
| teacher_id | ForeignKey | NOT NULL, FK -> staff_staff | Assigned teaching staff member. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.ATTENDANCE Domain: attendance (4 Tables)

##### Table: attendance_studentattendance (Model: StudentAttendance)

- **App Domain**: attendance
- **Table Name**: attendance_studentattendance
- **Total Columns**: 14

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | Enrolled student. |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year context. |
| academic_class_id | ForeignKey | NOT NULL, FK -> academics_academicclass | Academic class context. |
| section_id | ForeignKey | NOT NULL, FK -> academics_section | Class section context. |
| date | DateField | NOT NULL | Calendar date of attendance. |
| status | CharField | NOT NULL | Attendance status (Present or Absent only). |
| remarks | TextField | NOT NULL | Optional notes or reason for absence. |
| is_override | BooleanField | NOT NULL | True if attendance was recorded on a non-working day via override. |
| override_reason | CharField | NOT NULL | Mandatory recorded justification when is_override is True. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | User who initially marked this record. |
| updated_by_id | ForeignKey | NULL, FK -> accounts_user | User who last modified this record. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: attendance_studentattendancecorrection (Model: StudentAttendanceCorrection)

- **App Domain**: attendance
- **Table Name**: attendance_studentattendancecorrection
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| attendance_id | ForeignKey | NOT NULL, FK -> attendance_studentattendance | Parent student attendance record. |
| previous_status | CharField | NOT NULL | Status before correction. |
| new_status | CharField | NOT NULL | Status after correction. |
| reason | TextField | NOT NULL | Stated reason for the correction. |
| changed_by_id | ForeignKey | NULL, FK -> accounts_user | User who made the correction. |
| created_at | DateTimeField | NOT NULL | created at |


##### Table: attendance_staffattendance (Model: StaffAttendance)

- **App Domain**: attendance
- **Table Name**: attendance_staffattendance
- **Total Columns**: 11

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| staff_id | ForeignKey | NOT NULL, FK -> staff_staff | Active staff member. |
| date | DateField | NOT NULL | Calendar date of attendance. |
| status | CharField | NOT NULL | Attendance status. |
| remarks | TextField | NOT NULL | Optional remarks or notes. |
| is_override | BooleanField | NOT NULL | True if recorded on a non-working day via override. |
| override_reason | CharField | NOT NULL | Mandatory recorded justification when is_override is True. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | User who recorded this record. |
| updated_by_id | ForeignKey | NULL, FK -> accounts_user | User who last updated this record. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: attendance_staffattendancecorrection (Model: StaffAttendanceCorrection)

- **App Domain**: attendance
- **Table Name**: attendance_staffattendancecorrection
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| attendance_id | ForeignKey | NOT NULL, FK -> attendance_staffattendance | Parent staff attendance record. |
| previous_status | CharField | NOT NULL | Status before correction. |
| new_status | CharField | NOT NULL | Status after correction. |
| reason | TextField | NOT NULL | Stated reason for the correction. |
| changed_by_id | ForeignKey | NULL, FK -> accounts_user | User who made the correction. |
| created_at | DateTimeField | NOT NULL | created at |


#### 7.6.3.HOLIDAYS Domain: holidays (2 Tables)

##### Table: holidays_holidaycategory (Model: HolidayCategory)

- **App Domain**: holidays
- **Table Name**: holidays_holidaycategory
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Category name, e.g. 'National Holiday'. |
| code | CharField | UNIQUE, NOT NULL | Unique category identifier code, e.g. 'NATIONAL'. |
| description | TextField | NOT NULL | Optional category description or guidelines. |
| is_active | BooleanField | NOT NULL | Safe deactivation flag. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: holidays_holiday (Model: Holiday)

- **App Domain**: holidays
- **Table Name**: holidays_holiday
- **Total Columns**: 12

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | NOT NULL | Official name of the holiday. |
| category_id | ForeignKey | NOT NULL, FK -> holidays_holidaycategory | Configurable holiday classification. |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year session in which this holiday occurs. |
| start_date | DateField | NOT NULL | Starting date of holiday (inclusive). |
| end_date | DateField | NOT NULL | Ending date of holiday (inclusive). Equal to start_date for single-day holidays. |
| description | TextField | NOT NULL | Optional background, administrative notes, or instructions. |
| is_active | BooleanField | NOT NULL | Active status flag. Inactive holidays do not block attendance. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | User who created this holiday entry. |
| updated_by_id | ForeignKey | NULL, FK -> accounts_user | User who last updated this holiday entry. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.LEAVES Domain: leaves (4 Tables)

##### Table: leaves_leavetype (Model: LeaveType)

- **App Domain**: leaves
- **Table Name**: leaves_leavetype
- **Total Columns**: 15

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Leave type name, e.g. 'Casual Leave'. |
| code | CharField | UNIQUE, NOT NULL | Unique uppercase code, e.g. 'CASUAL'. |
| description | TextField | NOT NULL | Description and policy guidance. |
| is_paid | BooleanField | NOT NULL | Paid leave consumes allocated balance; unpaid leave is tracked separately without balance deduction. |
| is_active | BooleanField | NOT NULL | Active status flag for safe deactivation. |
| annual_quota | DecimalField | NOT NULL | Default annual allocation policy in days. |
| is_carry_forward_enabled | BooleanField | NOT NULL | Whether unspent balance carries forward to the following policy year. |
| max_carry_forward_days | DecimalField | NOT NULL | Maximum days eligible to carry forward if carry-forward is enabled. |
| is_half_day_allowed | BooleanField | NOT NULL | Allow staff to request 0.5-day half-day leaves. |
| is_document_required | BooleanField | NOT NULL | Require staff to attach supporting medical/official documents. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| updated_by_id | ForeignKey | NULL, FK -> accounts_user | updated by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: leaves_staffleaveallocation (Model: StaffLeaveAllocation)

- **App Domain**: leaves
- **Table Name**: leaves_staffleaveallocation
- **Total Columns**: 11

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| staff_id | ForeignKey | NOT NULL, FK -> staff_staff | Assigned staff member. |
| leave_type_id | ForeignKey | NOT NULL, FK -> leaves_leavetype | Applicable leave type. |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Applicable policy academic year. |
| allocated_days | DecimalField | NOT NULL | Days allocated for this academic year. |
| carried_forward_days | DecimalField | NOT NULL | Days carried forward from prior policy year. |
| notes | TextField | NOT NULL | Optional remarks or allocation policy notes. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| updated_by_id | ForeignKey | NULL, FK -> accounts_user | updated by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: leaves_leaveapplication (Model: LeaveApplication)

- **App Domain**: leaves
- **Table Name**: leaves_leaveapplication
- **Total Columns**: 25

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| staff_id | ForeignKey | NOT NULL, FK -> staff_staff | Staff member applying for leave. |
| leave_type_id | ForeignKey | NOT NULL, FK -> leaves_leavetype | Selected leave classification. |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year context. |
| start_date | DateField | NOT NULL | Starting date of leave. |
| end_date | DateField | NOT NULL | Ending date of leave. |
| is_half_day | BooleanField | NOT NULL | True if applying for a 0.5-day half-day leave. |
| half_day_period | CharField | NOT NULL | Morning or afternoon period if half-day. |
| reason | TextField | NOT NULL | Stated reason for the leave application. |
| past_date_explanation | TextField | NOT NULL | Mandatory justification when leave includes past dates. |
| document | FileField | NULL | Optional or mandatory supporting document. |
| document_name | CharField | NOT NULL | document name |
| applied_days | DecimalField | NOT NULL | Calculated chargeable working days (excluding holidays & non-working days). |
| status | CharField | NOT NULL | Lifecycle state of the leave application. |
| submitted_at | DateTimeField | NOT NULL | submitted at |
| decided_at | DateTimeField | NULL | decided at |
| decided_by_id | ForeignKey | NULL, FK -> accounts_user | School Admin who decided this application. |
| decision_remarks | TextField | NOT NULL | Remarks recorded upon approval/rejection. |
| cancellation_reason | TextField | NOT NULL | Reason for cancellation request. |
| cancellation_requested_at | DateTimeField | NULL | cancellation requested at |
| cancellation_decided_at | DateTimeField | NULL | cancellation decided at |
| cancellation_decided_by_id | ForeignKey | NULL, FK -> accounts_user | School Admin who decided the cancellation request. |
| cancellation_remarks | TextField | NOT NULL | Remarks recorded upon cancellation decision. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: leaves_leaveledgerentry (Model: LeaveLedgerEntry)

- **App Domain**: leaves
- **Table Name**: leaves_leaveledgerentry
- **Total Columns**: 10

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| staff_id | ForeignKey | NOT NULL, FK -> staff_staff | Staff member. |
| leave_type_id | ForeignKey | NOT NULL, FK -> leaves_leavetype | Applicable leave type. |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Applicable academic year context. |
| application_id | ForeignKey | NULL, FK -> leaves_leaveapplication | Associated leave application (if debit or reversal). |
| entry_type | CharField | NOT NULL | Ledger entry transaction category. |
| days | DecimalField | NOT NULL | Debit (-) or Credit (+) amount in days. |
| notes | TextField | NOT NULL | Transaction notes or audit reason. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| created_at | DateTimeField | NOT NULL | created at |


#### 7.6.3.TIMETABLES Domain: timetables (5 Tables)

##### Table: timetables_periodstructure_applicable_classes (Model: PeriodStructure_applicable_classes)

- **App Domain**: timetables
- **Table Name**: timetables_periodstructure_applicable_classes
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | BigAutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| periodstructure_id | ForeignKey | NOT NULL, FK -> timetables_periodstructure | periodstructure |
| academicclass_id | ForeignKey | NOT NULL, FK -> academics_academicclass | academicclass |


##### Table: timetables_periodstructure (Model: PeriodStructure)

- **App Domain**: timetables
- **Table Name**: timetables_periodstructure
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | NOT NULL | Name of the period structure (e.g. 'Standard Secondary Schedule'). |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year this structure applies to. |
| is_default | BooleanField | NOT NULL | Whether this is the default period structure for classes without an explicit structure. |
| is_active | BooleanField | NOT NULL | Active status of this period structure. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |
| None | ManyToManyField | NOT NULL | Specific classes using this structure (leave empty if default). |


##### Table: timetables_period (Model: Period)

- **App Domain**: timetables
- **Table Name**: timetables_period
- **Total Columns**: 10

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| period_structure_id | ForeignKey | NOT NULL, FK -> timetables_periodstructure | Parent period structure. |
| name | CharField | NOT NULL | Display label (e.g. 'Period 1', 'Morning Break', 'Lunch'). |
| period_number | PositiveIntegerField | NOT NULL | Sequence number of this period in the day (e.g. 1, 2, 3). |
| period_type | CharField | NOT NULL | Type of period. |
| start_time | TimeField | NOT NULL | Period start time. |
| end_time | TimeField | NOT NULL | Period end time. |
| is_active | BooleanField | NOT NULL | Active status. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: timetables_room (Model: Room)

- **App Domain**: timetables
- **Table Name**: timetables_room
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Room name or identifier, e.g. 'Room 101', 'Science Lab A'. |
| description | TextField | NOT NULL | Optional room description, location or equipment notes. |
| capacity | PositiveIntegerField | NULL | Seating capacity of the room. |
| is_active | BooleanField | NOT NULL | Active status of the room. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: timetables_timetableentry (Model: TimetableEntry)

- **App Domain**: timetables
- **Table Name**: timetables_timetableentry
- **Total Columns**: 14

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year for this schedule. |
| academic_class_id | ForeignKey | NOT NULL, FK -> academics_academicclass | Academic class offering. |
| section_id | ForeignKey | NOT NULL, FK -> academics_section | Section being scheduled. |
| day_of_week | IntegerField | NOT NULL | Day of the week (0=Monday, 6=Sunday). |
| period_id | ForeignKey | NOT NULL, FK -> timetables_period | Scheduled period slot. |
| subject_id | ForeignKey | NOT NULL, FK -> academics_subject | Subject to be taught. |
| teacher_id | ForeignKey | NOT NULL, FK -> staff_staff | Assigned teaching staff member. |
| room_id | ForeignKey | NULL, FK -> timetables_room | Optional assigned room. |
| remarks | CharField | NOT NULL | Optional notes or remarks. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| updated_by_id | ForeignKey | NULL, FK -> accounts_user | updated by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.ACTIVITY_LOGS Domain: activity_logs (1 Tables)

##### Table: activity_logs_activitylog (Model: ActivityLog)

- **App Domain**: activity_logs
- **Table Name**: activity_logs_activitylog
- **Total Columns**: 15

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | Unique identifier for the activity log entry. |
| actor_id | ForeignKey | NULL, FK -> accounts_user | User who initiated the action. Null for unauthenticated or system events. |
| actor_name | CharField | NOT NULL | Immutable snapshot of actor's full name at the time of the event. |
| actor_username | CharField | NOT NULL | Immutable snapshot of actor's username at the time of the event. |
| action | CharField | NOT NULL | Type of operation performed. |
| module | CharField | NOT NULL | Business domain where the action originated. |
| entity_type | CharField | NOT NULL | Name of affected entity/model (e.g., Student, AttendanceRecord). |
| entity_id | CharField | NOT NULL | String representation of affected entity primary key. |
| entity_display | CharField | NOT NULL | Human-readable descriptor of the entity (e.g., student name, class code). |
| description | TextField | NOT NULL | Human-readable prose explaining what occurred. |
| changes | JSONField | NOT NULL | Structured field diff: {"field_name": {"old": ..., "new": ...}}. |
| metadata | JSONField | NOT NULL | Sanitized auxiliary contextual information. |
| ip_address | GenericIPAddressField | NULL | Client IP address from which the request was issued. |
| user_agent | TextField | NOT NULL | Client user-agent string. |
| created_at | DateTimeField | NOT NULL | Timestamp when the activity occurred. |


#### 7.6.3.ADMISSIONS Domain: admissions (7 Tables)

##### Table: admissions_admissionenquiry (Model: AdmissionEnquiry)

- **App Domain**: admissions
- **Table Name**: admissions_admissionenquiry
- **Total Columns**: 17

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| enquiry_number | CharField | UNIQUE, NOT NULL | Unique sequential enquiry identifier (e.g. ENQ20260001). |
| student_name | CharField | NOT NULL | Prospective student full name. |
| parent_name | CharField | NOT NULL | Contact parent / guardian name. |
| contact_number | CharField | NOT NULL | Primary telephone / mobile number. |
| email | CharField | NOT NULL | Contact email address. |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Target academic year session. |
| requested_class_id | ForeignKey | NOT NULL, FK -> academics_classgrade | Target grade / class for admission. |
| enquiry_source | CharField | NOT NULL | Source channel through which enquiry was received. |
| enquiry_date | DateField | NOT NULL | Date enquiry was recorded. |
| remarks | TextField | NOT NULL | Administrative notes and discussion summary. |
| follow_up_date | DateField | NULL | Optional scheduled follow-up date. |
| status | CharField | NOT NULL | Current status of the enquiry. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| updated_by_id | ForeignKey | NULL, FK -> accounts_user | updated by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: admissions_admissionapplication (Model: AdmissionApplication)

- **App Domain**: admissions
- **Table Name**: admissions_admissionapplication
- **Total Columns**: 43

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| application_number | CharField | UNIQUE, NOT NULL | Unique sequential application identifier (e.g. APP20260001). |
| enquiry_id | ForeignKey | NULL, FK -> admissions_admissionenquiry | Originating enquiry if converted. |
| first_name | CharField | NOT NULL | Applicant given name. |
| middle_name | CharField | NOT NULL | Applicant middle name. |
| last_name | CharField | NOT NULL | Applicant family name. |
| date_of_birth | DateField | NOT NULL | Applicant date of birth. |
| gender | CharField | NOT NULL | Gender. |
| blood_group | CharField | NOT NULL | Blood group. |
| email | CharField | NOT NULL | Applicant email. |
| mobile_number | CharField | NOT NULL | Applicant contact phone. |
| address_line1 | CharField | NOT NULL | Residential street address. |
| address_line2 | CharField | NOT NULL | Apartment, suite, unit. |
| city | CharField | NOT NULL | City / Town. |
| state | CharField | NOT NULL | State / Province. |
| postal_code | CharField | NOT NULL | Postal / ZIP code. |
| previous_school | CharField | NOT NULL | Last school attended. |
| previous_class | CharField | NOT NULL | Highest grade/class completed. |
| primary_guardian_name | CharField | NOT NULL | Primary guardian full legal name. |
| primary_guardian_relation | CharField | NOT NULL | Relationship to applicant. |
| primary_guardian_phone | CharField | NOT NULL | Primary guardian mobile number. |
| primary_guardian_email | CharField | NOT NULL | Primary guardian email address. |
| primary_guardian_occupation | CharField | NOT NULL | Occupation. |
| secondary_guardian_name | CharField | NOT NULL | Secondary guardian name. |
| secondary_guardian_relation | CharField | NOT NULL | Relationship to applicant. |
| secondary_guardian_phone | CharField | NOT NULL | Secondary guardian phone. |
| secondary_guardian_email | CharField | NOT NULL | Secondary guardian email. |
| secondary_guardian_occupation | CharField | NOT NULL | Occupation. |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Target academic year for admission. |
| requested_class_id | ForeignKey | NOT NULL, FK -> academics_classgrade | Target class grade. |
| application_date | DateField | NOT NULL | Submission date. |
| admission_category | CharField | NOT NULL | Admission quota / category. |
| status | CharField | NOT NULL | Lifecycle workflow status. |
| rejection_reason | TextField | NOT NULL | Reason recorded upon rejection. |
| internal_remarks | TextField | NOT NULL | Confidential notes by admission staff. |
| capacity_overridden | BooleanField | NOT NULL | Flag indicating admission exceeded class capacity. |
| capacity_override_reason | TextField | NOT NULL | Admin rationale for capacity override. |
| student_id | OneToOneField | UNIQUE, NULL | Converted student profile upon admission confirmation. |
| confirmed_enrolment_id | ForeignKey | NULL, FK -> students_studentenrolment | Created initial enrolment. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| updated_by_id | ForeignKey | NULL, FK -> accounts_user | updated by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: admissions_admissiondocument (Model: AdmissionDocument)

- **App Domain**: admissions
- **Table Name**: admissions_admissiondocument
- **Total Columns**: 13

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| application_id | ForeignKey | NOT NULL, FK -> admissions_admissionapplication | Parent admission application. |
| document_type | CharField | NOT NULL | Standard document category. |
| title | CharField | NOT NULL | Human-readable title or description. |
| file | FileField | NOT NULL | Uploaded document binary (PDF, PNG, JPG). |
| file_size | PositiveIntegerField | NOT NULL | File size in bytes. |
| mime_type | CharField | NOT NULL | MIME content type. |
| verification_status | CharField | NOT NULL | Document verification status. |
| verification_remarks | TextField | NOT NULL | Reason for rejection or verification notes. |
| verified_by_id | ForeignKey | NULL, FK -> accounts_user | verified by |
| verified_at | DateTimeField | NULL | Verification timestamp. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: admissions_admissionassessment (Model: AdmissionAssessment)

- **App Domain**: admissions
- **Table Name**: admissions_admissionassessment
- **Total Columns**: 15

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| application_id | ForeignKey | NOT NULL, FK -> admissions_admissionapplication | Parent admission application. |
| assessment_type | CharField | NOT NULL | Assessment format. |
| title | CharField | NOT NULL | Assessment title (e.g. 'Class 6 Math & English Entrance'). |
| scheduled_date | DateField | NOT NULL | Date scheduled. |
| scheduled_time | TimeField | NULL | Time scheduled. |
| max_marks | DecimalField | NULL | Total maximum score. |
| marks_obtained | DecimalField | NULL | Applicant score. |
| qualitative_result | CharField | NOT NULL | Grade or qualitative summary (e.g. 'Excellent'). |
| outcome | CharField | NOT NULL | Assessment recommendation outcome. |
| remarks | TextField | NOT NULL | Detailed examiner feedback. |
| conducted_by | CharField | NOT NULL | Staff member or interviewer name. |
| recorded_by_id | ForeignKey | NULL, FK -> accounts_user | recorded by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: admissions_classcapacity (Model: ClassCapacity)

- **App Domain**: admissions
- **Table Name**: admissions_classcapacity
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year. |
| class_grade_id | ForeignKey | NOT NULL, FK -> academics_classgrade | Class grade level. |
| max_capacity | PositiveIntegerField | NOT NULL | Maximum sanctioned enrolment capacity for this class in this academic year. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: admissions_admissionsequence (Model: AdmissionSequence)

- **App Domain**: admissions
- **Table Name**: admissions_admissionsequence
- **Total Columns**: 5

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| year | PositiveIntegerField | NOT NULL | Calendar year. |
| sequence_type | CharField | NOT NULL | Type of sequence counter. |
| last_sequence | PositiveIntegerField | NOT NULL | Highest sequence allocated for this year. |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: admissions_studentinvitation (Model: StudentInvitation)

- **App Domain**: admissions
- **Table Name**: admissions_studentinvitation
- **Total Columns**: 10

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | Student for whom this invitation was issued. |
| application_id | ForeignKey | NULL, FK -> admissions_admissionapplication | Originating admission application. |
| token_hash | CharField | UNIQUE, NOT NULL | SHA-256 hash of the secure invitation token. |
| status | CharField | NOT NULL | Current invitation status. |
| expires_at | DateTimeField | NOT NULL | Expiry time (24 hours from generation). |
| accepted_at | DateTimeField | NULL | Timestamp of acceptance. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.PROMOTIONS Domain: promotions (3 Tables)

##### Table: promotions_promotiontransition (Model: PromotionTransition)

- **App Domain**: promotions
- **Table Name**: promotions_promotiontransition
- **Total Columns**: 9

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| source_academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Origin academic year from which students are being promoted/retained/withdrawn. |
| destination_academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Target academic year to which students are moving. |
| status | CharField | NOT NULL | Overall transition status. Remains In Progress until all students have finalized decisions. |
| finalized_at | DateTimeField | NULL | Timestamp when the entire transition was marked completed. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| updated_by_id | ForeignKey | NULL, FK -> accounts_user | updated by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: promotions_studentpromotiondecision (Model: StudentPromotionDecision)

- **App Domain**: promotions
- **Table Name**: promotions_studentpromotiondecision
- **Total Columns**: 14

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| transition_id | ForeignKey | NOT NULL, FK -> promotions_promotiontransition | Parent promotion transition session. |
| student_id | ForeignKey | NOT NULL, FK -> students_student | Target student being evaluated. |
| source_enrolment_id | ForeignKey | NOT NULL, FK -> students_studentenrolment | Student's original enrolment in the source academic year. |
| decision | CharField | NOT NULL | Placement outcome decided by the School Admin. |
| destination_class_id | ForeignKey | NULL, FK -> academics_academicclass | Target academic class in destination year (required for Promoted/Retained). |
| destination_section_id | ForeignKey | NULL, FK -> academics_section | Target section in destination year (required for Promoted/Retained). |
| destination_enrolment_id | ForeignKey | NULL, FK -> students_studentenrolment | Created enrolment in the destination academic year upon confirmation. |
| reason | TextField | NOT NULL | Mandatory justification for non-standard decisions (retained, transferred, withdrawn) or post-promotion changes. |
| is_finalized | BooleanField | NOT NULL | Indicates whether this decision has been confirmed and enacted into actual enrolments. |
| finalized_at | DateTimeField | NULL | finalized at |
| finalized_by_id | ForeignKey | NULL, FK -> accounts_user | finalized by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: promotions_promotiondecisionhistory (Model: PromotionDecisionHistory)

- **App Domain**: promotions
- **Table Name**: promotions_promotiondecisionhistory
- **Total Columns**: 15

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| decision_record_id | ForeignKey | NOT NULL, FK -> promotions_studentpromotiondecision | Reference to the live promotion decision record. |
| student_id | ForeignKey | NOT NULL, FK -> students_student | Student associated with this history event. |
| source_academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | source academic year |
| source_class_name | CharField | NOT NULL | Snapshot of source class. |
| source_section_name | CharField | NOT NULL | Snapshot of source section. |
| destination_academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | destination academic year |
| previous_decision | CharField | NOT NULL | Previous decision state if changed. |
| new_decision | CharField | NOT NULL | Enacted decision state. |
| previous_destination | CharField | NOT NULL | Previous destination class & section. |
| new_destination | CharField | NOT NULL | Enacted destination class & section. |
| reason | TextField | NOT NULL | Mandatory explanation for changes or non-standard decisions. |
| action_type | CharField | NOT NULL | action type |
| performed_by_id | ForeignKey | NULL, FK -> accounts_user | performed by |
| created_at | DateTimeField | NOT NULL | created at |


#### 7.6.3.LIBRARY Domain: library (19 Tables)

##### Table: library_author (Model: Author)

- **App Domain**: library
- **Table Name**: library_author
- **Total Columns**: 5

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Author full name. |
| biography | TextField | NOT NULL | Author biography or background. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_publisher (Model: Publisher)

- **App Domain**: library
- **Table Name**: library_publisher
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Publisher company/house name. |
| contact_email | CharField | NOT NULL | Publisher contact email. |
| address | TextField | NOT NULL | Publisher mailing address. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_bookcategory (Model: BookCategory)

- **App Domain**: library
- **Table Name**: library_bookcategory
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Category name. |
| code | CharField | UNIQUE, NOT NULL | Category short code (e.g. 'FIC', 'SCI'). |
| description | TextField | NOT NULL | Category description. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_book_authors (Model: Book_authors)

- **App Domain**: library
- **Table Name**: library_book_authors
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | BigAutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| book_id | ForeignKey | NOT NULL, FK -> library_book | book |
| author_id | ForeignKey | NOT NULL, FK -> library_author | author |


##### Table: library_book (Model: Book)

- **App Domain**: library
- **Table Name**: library_book
- **Total Columns**: 16

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| title | CharField | NOT NULL | Book title. |
| subtitle | CharField | NOT NULL | Optional subtitle. |
| isbn | CharField | NOT NULL | ISBN-10 or ISBN-13. |
| edition | CharField | NOT NULL | Edition (e.g. 1st, 2nd Revised). |
| publication_year | PositiveIntegerField | NULL | Year of publication. |
| language | CharField | NOT NULL | Language of the work. |
| description | TextField | NOT NULL | Synopsis or book description. |
| cover_image | FileField | NULL | Optional book cover image. |
| publisher_id | ForeignKey | NULL, FK -> library_publisher | Book publisher. |
| category_id | ForeignKey | NULL, FK -> library_bookcategory | Subject/Genre category. |
| subject | CharField | NOT NULL | Curriculum subject or topic association. |
| is_archived | BooleanField | NOT NULL | Soft-archived catalogue status. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |
| None | ManyToManyField | NOT NULL | Book authors. |


##### Table: library_bookacquisition (Model: BookAcquisition)

- **App Domain**: library
- **Table Name**: library_bookacquisition
- **Total Columns**: 10

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| book_id | ForeignKey | NOT NULL, FK -> library_book | Associated book catalogue entry. |
| acquisition_date | DateField | NOT NULL | Date of procurement or donation. |
| quantity | PositiveIntegerField | NOT NULL | Number of copies acquired. |
| supplier_vendor | CharField | NOT NULL | Vendor, bookstore, or donor name. |
| invoice_number | CharField | NOT NULL | Invoice / receipt / bill reference. |
| total_amount | DecimalField | NULL | Total purchase amount for the batch (optional for donations). |
| notes | TextField | NOT NULL | Acquisition notes or procurement details. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_bookcopy (Model: BookCopy)

- **App Domain**: library
- **Table Name**: library_bookcopy
- **Total Columns**: 14

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| book_id | ForeignKey | NOT NULL, FK -> library_book | Associated catalogue title. |
| accession_number | CharField | UNIQUE, NOT NULL | Unique accession identifier (e.g. LIB-0001). |
| barcode | CharField | UNIQUE, NOT NULL | Unique barcode printed/scanned on the physical copy. |
| acquisition_id | ForeignKey | NULL, FK -> library_bookacquisition | Optional acquisition record this copy originated from. |
| purchase_price | DecimalField | NULL | Specific replacement/purchase price for this individual copy. |
| shelf_location | CharField | NOT NULL | Shelf, rack, or aisle location (e.g. Shelf A-3). |
| status | CharField | NOT NULL | Current physical circulation status. |
| condition | CharField | NOT NULL | Physical copy condition. |
| acquisition_date | DateField | NULL | Date copy entered inventory. |
| is_archived | BooleanField | NOT NULL | Archived or decommissioned status. |
| notes | TextField | NOT NULL | Condition or historical notes. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_borrowingrule (Model: BorrowingRule)

- **App Domain**: library
- **Table Name**: library_borrowingrule
- **Total Columns**: 13

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| borrower_type | CharField | UNIQUE, NOT NULL | Borrower category this rule applies to. |
| borrowing_period_days | PositiveIntegerField | NOT NULL | Standard loan duration in days (Default: Student=14, Staff=30). |
| max_active_books | PositiveIntegerField | NOT NULL | Maximum concurrent active loans permitted (Default: Student=2, Staff=5). |
| max_renewals | PositiveIntegerField | NOT NULL | Maximum consecutive renewals permitted per loan. |
| renewal_duration_days | PositiveIntegerField | NOT NULL | Renewal extension period in days. |
| reservation_eligibility | BooleanField | NOT NULL | Whether this borrower category can reserve books. |
| fine_enabled | BooleanField | NOT NULL | Whether overdue fines are assessed for this category. |
| fine_rate_per_day | DecimalField | NOT NULL | Monetary fine assessed per calendar day overdue. |
| grace_period_days | PositiveIntegerField | NOT NULL | Grace period days before overdue fines begin calculating. |
| max_fine_amount | DecimalField | NOT NULL | Maximum cap on total fine for a single loan. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_librarysettings (Model: LibrarySettings)

- **App Domain**: library
- **Table Name**: library_librarysettings
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| default_collection_period_days | PositiveIntegerField | NOT NULL | Days a reserved book is held for collection after notice before being re-allocated. |
| overdue_calculation_enabled | BooleanField | NOT NULL | Whether background or on-demand overdue status calculations are active. |
| allow_borrower_self_renew | BooleanField | NOT NULL | Allow borrowers to initiate eligible renewals from their portal. |
| allow_borrower_reservation | BooleanField | NOT NULL | Allow borrowers to initiate book reservations from their portal. |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_bookloan (Model: BookLoan)

- **App Domain**: library
- **Table Name**: library_bookloan
- **Total Columns**: 17

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| borrower_type | CharField | NOT NULL | Borrower classification. |
| student_id | ForeignKey | NULL, FK -> students_student | Student borrower reference. |
| staff_id | ForeignKey | NULL, FK -> staff_staff | Staff borrower reference. |
| book_copy_id | ForeignKey | NOT NULL, FK -> library_bookcopy | Physical copy issued. |
| issue_date | DateTimeField | NOT NULL | Timestamp book was issued. |
| due_date | DateTimeField | NOT NULL | Calculated due date. |
| return_date | DateTimeField | NULL | Timestamp copy was returned. |
| status | CharField | NOT NULL | Current loan state. |
| issued_by_id | ForeignKey | NULL, FK -> accounts_user | User/Librarian who authorized the issue. |
| returned_by_id | ForeignKey | NULL, FK -> accounts_user | User/Librarian who processed the return. |
| return_condition | CharField | NOT NULL | Condition of copy upon return. |
| return_notes | TextField | NOT NULL | Remarks on return. |
| renewal_count | PositiveIntegerField | NOT NULL | Times this loan has been renewed. |
| initial_borrowing_rule | JSONField | NOT NULL | Snapshot of borrowing rule terms applied at time of issue. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_bookrenewalhistory (Model: BookRenewalHistory)

- **App Domain**: library
- **Table Name**: library_bookrenewalhistory
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| loan_id | ForeignKey | NOT NULL, FK -> library_bookloan | Circulation loan. |
| renewal_number | PositiveIntegerField | NOT NULL | Sequential renewal count (1, 2, ...). |
| previous_due_date | DateTimeField | NOT NULL | Due date prior to this renewal. |
| new_due_date | DateTimeField | NOT NULL | New due date after renewal. |
| renewed_at | DateTimeField | NOT NULL | Timestamp renewal occurred. |
| renewed_by_id | ForeignKey | NULL, FK -> accounts_user | User who initiated or authorized the renewal. |
| created_at | DateTimeField | NOT NULL | created at |


##### Table: library_bookreservation (Model: BookReservation)

- **App Domain**: library
- **Table Name**: library_bookreservation
- **Total Columns**: 16

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| book_id | ForeignKey | NOT NULL, FK -> library_book | Book title reserved. |
| borrower_type | CharField | NOT NULL | Borrower classification. |
| student_id | ForeignKey | NULL, FK -> students_student | Student reservation anchor. |
| staff_id | ForeignKey | NULL, FK -> staff_staff | Staff reservation anchor. |
| queue_position | PositiveIntegerField | NOT NULL | Fair queue order position. |
| status | CharField | NOT NULL | Reservation queue status. |
| reserved_at | DateTimeField | NOT NULL | Timestamp reservation was created. |
| held_copy_id | ForeignKey | NULL, FK -> library_bookcopy | Physical copy currently held for this reservation. |
| available_from | DateTimeField | NULL | When held copy became available for pickup. |
| collection_deadline | DateTimeField | NULL | Expiry deadline to collect held book. |
| fulfilled_at | DateTimeField | NULL | When book was issued and reservation fulfilled. |
| cancelled_at | DateTimeField | NULL | When reservation was cancelled. |
| notes | TextField | NOT NULL | Reservation notes. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_libraryfine (Model: LibraryFine)

- **App Domain**: library
- **Table Name**: library_libraryfine
- **Total Columns**: 14

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| loan_id | OneToOneField | UNIQUE, NOT NULL | Related circulation loan. |
| borrower_type | CharField | NOT NULL | borrower type |
| student_id | ForeignKey | NULL, FK -> students_student | student |
| staff_id | ForeignKey | NULL, FK -> staff_staff | staff |
| overdue_days | PositiveIntegerField | NOT NULL | Count of billable overdue days. |
| assessed_amount | DecimalField | NOT NULL | Total calculated fine. |
| waived_amount | DecimalField | NOT NULL | Total authorized waived amount. |
| paid_amount | DecimalField | NOT NULL | Total amount paid to date. |
| balance_amount | DecimalField | NOT NULL | Remaining unpaid balance. |
| status | CharField | NOT NULL | status |
| notes | TextField | NOT NULL | Fine assessment notes. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_finepayment (Model: FinePayment)

- **App Domain**: library
- **Table Name**: library_finepayment
- **Total Columns**: 9

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| fine_id | ForeignKey | NOT NULL, FK -> library_libraryfine | Fine ledger entry. |
| amount | DecimalField | NOT NULL | Amount paid in this transaction. |
| payment_date | DateTimeField | NOT NULL | Timestamp payment was received. |
| payment_method | CharField | NOT NULL | CASH, CARD, BANK_TRANSFER, etc. |
| reference_number | CharField | NOT NULL | Receipt or transaction reference. |
| notes | TextField | NOT NULL | Payment notes. |
| recorded_by_id | ForeignKey | NULL, FK -> accounts_user | User who recorded payment. |
| created_at | DateTimeField | NOT NULL | created at |


##### Table: library_finewaiver (Model: FineWaiver)

- **App Domain**: library
- **Table Name**: library_finewaiver
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| fine_id | ForeignKey | NOT NULL, FK -> library_libraryfine | Fine ledger entry. |
| amount | DecimalField | NOT NULL | Amount waived or reduced. |
| reason | TextField | NOT NULL | Mandatory justification for waiver or reduction. |
| waived_by_id | ForeignKey | NULL, FK -> accounts_user | Authorized user approving waiver. |
| created_at | DateTimeField | NOT NULL | created at |


##### Table: library_bookcopyincident (Model: BookCopyIncident)

- **App Domain**: library
- **Table Name**: library_bookcopyincident
- **Total Columns**: 18

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| copy_id | ForeignKey | NOT NULL, FK -> library_bookcopy | Affected physical copy. |
| incident_type | CharField | NOT NULL | Lost or Damaged. |
| loan_id | ForeignKey | NULL, FK -> library_bookloan | Associated loan if incident occurred during borrowing. |
| responsible_student_id | ForeignKey | NULL, FK -> students_student | Responsible student if known. |
| responsible_staff_id | ForeignKey | NULL, FK -> staff_staff | Responsible staff if known. |
| reported_date | DateTimeField | NOT NULL | Date incident was reported. |
| reason | TextField | NOT NULL | Circumstances or description of loss/damage. |
| replacement_or_compensation_details | TextField | NOT NULL | Replacement copy or compensation arrangements. |
| notes | TextField | NOT NULL | Staff notes. |
| recorded_by_id | ForeignKey | NULL, FK -> accounts_user | recorded by |
| is_resolved | BooleanField | NOT NULL | Whether copy has been recovered, restored, or written off. |
| resolution_type | CharField | NOT NULL | RECOVERED, REPAIRED, REPLACED, WRITTEN_OFF. |
| resolution_date | DateTimeField | NULL | When incident was resolved. |
| resolution_notes | TextField | NOT NULL | Resolution details. |
| resolved_by_id | ForeignKey | NULL, FK -> accounts_user | resolved by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_stockverification (Model: StockVerification)

- **App Domain**: library
- **Table Name**: library_stockverification
- **Total Columns**: 9

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| session_name | CharField | NOT NULL | Descriptive title or reference code for audit. |
| started_at | DateTimeField | NOT NULL | Session start timestamp. |
| completed_at | DateTimeField | NULL | Session finalization timestamp. |
| status | CharField | NOT NULL | status |
| notes | TextField | NOT NULL | Verification session notes. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | Staff member who initiated verification. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: library_stockverificationitem (Model: StockVerificationItem)

- **App Domain**: library
- **Table Name**: library_stockverificationitem
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| verification_id | ForeignKey | NOT NULL, FK -> library_stockverification | verification |
| copy_id | ForeignKey | NULL, FK -> library_bookcopy | copy |
| scanned_barcode | CharField | NOT NULL | Exact barcode read by scanner. |
| scan_time | DateTimeField | NOT NULL | Timestamp copy was scanned. |
| result_status | CharField | NOT NULL | Discrepancy category. |
| notes | TextField | NOT NULL | Discrepancy notes. |


##### Table: library_librarynotification (Model: LibraryNotification)

- **App Domain**: library
- **Table Name**: library_librarynotification
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| user_id | ForeignKey | NOT NULL, FK -> accounts_user | Recipient user account. |
| title | CharField | NOT NULL | Notification heading. |
| message | TextField | NOT NULL | Notification body. |
| notification_type | CharField | NOT NULL | ISSUE, RETURN, DUE_REMINDER, OVERDUE, RESERVATION_READY, RESERVATION_EXPIRY, FINE_ASSESSED, FINE_PAID, GENERAL |
| is_read | BooleanField | NOT NULL | is read |
| data | JSONField | NOT NULL | Contextual payload (loan_id, reservation_id, etc.). |
| created_at | DateTimeField | NOT NULL | created at |


#### 7.6.3.CERTIFICATES Domain: certificates (6 Tables)

##### Table: certificates_certificatetype (Model: CertificateType)

- **App Domain**: certificates
- **Table Name**: certificates_certificatetype
- **Total Columns**: 14

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| code | CharField | UNIQUE, NOT NULL | Unique slug code (e.g. TC, BONAFIDE). |
| display_name | CharField | NOT NULL | Human-readable title. |
| validity_days | PositiveIntegerField | NULL | Validity lifespan in days; null = no expiry. |
| max_per_student_lifetime | BooleanField | NOT NULL | If True, only one non-cancelled certificate of this type can exist for a student. |
| allow_reissue_after_expiry | BooleanField | NOT NULL | If True, an expired certificate of this type may be re-issued. |
| allow_bulk_issue | BooleanField | NOT NULL | If True, permits bulk generation across classes or sections. |
| status_side_effect | CharField | NOT NULL | Automated side-effect on student lifecycle status when issued. |
| requires_inputs | JSONField | NOT NULL | List of required custom input field keys (e.g. ['leaving_date', 'reason_for_leaving']). |
| is_active | BooleanField | NOT NULL | Active status. |
| sequence_prefix | CharField | NOT NULL | Prefix used in sequential numbering (e.g. TC). |
| sequence_padding | PositiveIntegerField | NOT NULL | Digit padding for sequential numbering (e.g. 4 -> 0001). |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: certificates_certificatetemplate (Model: CertificateTemplate)

- **App Domain**: certificates
- **Table Name**: certificates_certificatetemplate
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| certificate_type_id | ForeignKey | NOT NULL, FK -> certificates_certificatetype | Associated certificate type. |
| name | CharField | NOT NULL | Template descriptor / title. |
| is_active | BooleanField | NOT NULL | Only one template may be active per certificate type. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: certificates_certificatetemplateversion (Model: CertificateTemplateVersion)

- **App Domain**: certificates
- **Table Name**: certificates_certificatetemplateversion
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| template_id | ForeignKey | NOT NULL, FK -> certificates_certificatetemplate | template |
| version_number | PositiveIntegerField | NOT NULL | Sequential version number. |
| html_content | TextField | NOT NULL | Full HTML document with Jinja2 placeholders. |
| created_by_id | ForeignKey | NULL, FK -> accounts_user | created by |
| note | CharField | NOT NULL | Optional version change note. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: certificates_certificatenumbersequence (Model: CertificateNumberSequence)

- **App Domain**: certificates
- **Table Name**: certificates_certificatenumbersequence
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| certificate_type_id | ForeignKey | NOT NULL, FK -> certificates_certificatetype | certificate type |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | academic year |
| last_value | PositiveIntegerField | NOT NULL | last value |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: certificates_certificate (Model: Certificate)

- **App Domain**: certificates
- **Table Name**: certificates_certificate
- **Total Columns**: 22

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | student |
| certificate_type_id | ForeignKey | NOT NULL, FK -> certificates_certificatetype | certificate type |
| template_version_id | ForeignKey | NOT NULL, FK -> certificates_certificatetemplateversion | template version |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | academic year |
| number | CharField | UNIQUE, NOT NULL | Institutional certificate number, e.g. TC/2026-27/0001. |
| sequence_value | PositiveIntegerField | NOT NULL | Sequence integer allocated in this academic year. |
| status | CharField | NOT NULL | status |
| verification_code | CharField | UNIQUE, NOT NULL | Short random alphanumeric code for public verification. |
| rendered_html | TextField | NOT NULL | Frozen HTML snapshot with all placeholders rendered. |
| student_snapshot | JSONField | NOT NULL | Frozen student profile data at issue. |
| enrolment_snapshot | JSONField | NOT NULL | Frozen class/section/roll data at issue. |
| custom_snapshot | JSONField | NOT NULL | Frozen custom input key-values at issue. |
| valid_until | DateField | NULL | Expiration date; null = permanent validity. |
| issued_by_id | ForeignKey | NOT NULL, FK -> accounts_user | issued by |
| issued_at | DateTimeField | NOT NULL | issued at |
| reissue_of_id | ForeignKey | NULL, FK -> certificates_certificate | reissue of |
| cancelled_reason | TextField | NOT NULL | cancelled reason |
| cancelled_by_id | ForeignKey | NULL, FK -> accounts_user | cancelled by |
| cancelled_at | DateTimeField | NULL | cancelled at |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: certificates_certificaterequest (Model: CertificateRequest)

- **App Domain**: certificates
- **Table Name**: certificates_certificaterequest
- **Total Columns**: 14

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | student |
| certificate_type_id | ForeignKey | NOT NULL, FK -> certificates_certificatetype | certificate type |
| requested_by_user_id | ForeignKey | NOT NULL, FK -> accounts_user | requested by user |
| requested_by_role | CharField | NOT NULL | requested by role |
| input_values | JSONField | NOT NULL | Key-values supplied by requester for type's required inputs. |
| status | CharField | NOT NULL | status |
| reviewed_by_id | ForeignKey | NULL, FK -> accounts_user | reviewed by |
| reviewed_at | DateTimeField | NULL | reviewed at |
| rejection_reason | TextField | NOT NULL | Mandatory rejection rationale. |
| issued_certificate_id | ForeignKey | NULL, FK -> certificates_certificate | Certificate issued upon request approval. |
| viewed_by_requester | BooleanField | NOT NULL | Track whether student/parent has seen latest status change. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.ALUMNI Domain: alumni (2 Tables)

##### Table: alumni_passingoutbatch (Model: PassingOutBatch)

- **App Domain**: alumni
- **Table Name**: alumni_passingoutbatch
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| name | CharField | UNIQUE, NOT NULL | Unique batch name (e.g. 'Class 12 — 2026'). |
| graduating_academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | Academic year in which this cohort passed out. |
| graduating_class_id | ForeignKey | NOT NULL, FK -> academics_academicclass | Class offering when the batch completed. |
| is_active | BooleanField | NOT NULL | Indicates whether this batch is currently active. |
| created_by_id | ForeignKey | NOT NULL, FK -> accounts_user | Administrator who created this batch record. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: alumni_alumniprofile (Model: AlumniProfile)

- **App Domain**: alumni
- **Table Name**: alumni_alumniprofile
- **Total Columns**: 25

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | OneToOneField | UNIQUE, NOT NULL | Associated student record. |
| batch_id | ForeignKey | NOT NULL, FK -> alumni_passingoutbatch | The passing-out cohort to which this alumnus belongs. |
| contact_mobile | CharField | NULL | Alumni mobile phone number. |
| contact_email | CharField | NULL | Alumni primary email address. |
| current_address | TextField | NULL | Current residential address. |
| current_city | CharField | NULL | Current city of residence. |
| current_country | CharField | NULL | Current country of residence. |
| higher_education_institution | CharField | NULL | University or college name. |
| higher_education_degree | CharField | NULL | Degree (e.g. B.Tech, B.Sc, MBBS). |
| higher_education_field | CharField | NULL | Major / field of study. |
| higher_education_year | PositiveIntegerField | NULL | Graduation year. |
| occupation_title | CharField | NULL | Current job title / designation. |
| occupation_organisation | CharField | NULL | Current employer / organization. |
| linkedin_url | CharField | NULL | LinkedIn profile URL. |
| personal_website | CharField | NULL | Personal website or portfolio URL. |
| bio | TextField | NULL | Brief professional bio or personal summary. |
| achievements | TextField | NULL | Notable achievements, awards, or publications. |
| photo_override | FileField | NULL | Optional updated photo overriding the original student photo. |
| hide_from_directory | BooleanField | NOT NULL | If True, hides this profile from the batchmate directory. |
| do_not_contact | BooleanField | NOT NULL | Administrative DNC / deceased flag. If True, indicates institutional communication should be suppressed. |
| promoted_by_id | ForeignKey | NOT NULL, FK -> accounts_user | Administrator who promoted this student to alumni. |
| promoted_at | DateTimeField | NOT NULL | promoted at |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


#### 7.6.3.NOTICES Domain: notices (3 Tables)

##### Table: notices_notice_target_classes (Model: Notice_target_classes)

- **App Domain**: notices
- **Table Name**: notices_notice_target_classes
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | BigAutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| notice_id | ForeignKey | NOT NULL, FK -> notices_notice | notice |
| academicclass_id | ForeignKey | NOT NULL, FK -> academics_academicclass | academicclass |


##### Table: notices_notice (Model: Notice)

- **App Domain**: notices
- **Table Name**: notices_notice
- **Total Columns**: 13

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| title | CharField | NOT NULL | Headline or title of the notice. |
| body_markdown | TextField | NOT NULL | Markdown formatted announcement content. |
| target_roles | JSONField | NOT NULL | List of target audience roles from NoticeRole (e.g. ['STUDENT', 'PARENT']). |
| publish_at | DateTimeField | NOT NULL | Scheduled or direct publication timestamp. |
| expire_at | DateTimeField | NULL | Optional expiry timestamp. Null means the notice never expires. |
| status | CharField | NOT NULL | Stored status snapshot for admin filtering. Effective status is computed at read time. |
| author_id | ForeignKey | NOT NULL, FK -> accounts_user | User who originally authored this notice. |
| edited_at | DateTimeField | NULL | Timestamp of the most recent post-publish alteration. |
| last_edited_by_id | ForeignKey | NULL, FK -> accounts_user | User who last updated this notice. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |
| None | ManyToManyField | NOT NULL | Optional class-specific targeting (only permitted for Student, Parent, Teacher). |


##### Table: notices_noticeattachment (Model: NoticeAttachment)

- **App Domain**: notices
- **Table Name**: notices_noticeattachment
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| notice_id | ForeignKey | NOT NULL, FK -> notices_notice | notice |
| file | FileField | NOT NULL | file |
| file_type | CharField | NOT NULL | file type |
| original_filename | CharField | NOT NULL | original filename |
| uploaded_at | DateTimeField | NOT NULL | uploaded at |
| order | PositiveIntegerField | NOT NULL | order |


#### 7.6.3.EVENTS Domain: events (3 Tables)

##### Table: events_event_audience_classes (Model: Event_audience_classes)

- **App Domain**: events
- **Table Name**: events_event_audience_classes
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | BigAutoField | **PRIMARY KEY**, UNIQUE, NOT NULL | ID |
| event_id | ForeignKey | NOT NULL, FK -> events_event | event |
| academicclass_id | ForeignKey | NOT NULL, FK -> academics_academicclass | academicclass |


##### Table: events_event (Model: Event)

- **App Domain**: events
- **Table Name**: events_event
- **Total Columns**: 19

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| title | CharField | NOT NULL | Headline or title of the event. |
| description_markdown | TextField | NOT NULL | Markdown formatted detailed description of the event. |
| category | CharField | NOT NULL | Classification category of the event. |
| start_at | DateTimeField | NOT NULL | Event start timestamp. |
| end_at | DateTimeField | NOT NULL | Event end timestamp. |
| is_all_day | BooleanField | NOT NULL | Indicates an all-day event spanning one or more calendar days. |
| location | CharField | NOT NULL | Physical venue, room, or online link. |
| audience_roles | JSONField | NOT NULL | List of target audience roles from AudienceRole (e.g. ['STUDENT', 'PARENT']). |
| status | CharField | NOT NULL | Stored event status: DRAFT, PUBLISHED, or CANCELLED. |
| cancel_reason | TextField | NOT NULL | Mandatory explanation when the event is cancelled. |
| cancelled_at | DateTimeField | NULL | Timestamp when cancellation occurred. |
| cancelled_by_id | ForeignKey | NULL, FK -> accounts_user | User who cancelled the event. |
| author_id | ForeignKey | NOT NULL, FK -> accounts_user | User who originally authored this event. |
| edited_at | DateTimeField | NULL | Timestamp of the most recent modification. |
| last_edited_by_id | ForeignKey | NULL, FK -> accounts_user | User who last updated this event. |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |
| None | ManyToManyField | NOT NULL | Optional class-specific targeting (only permitted for Student, Parent, Teacher). |


##### Table: events_eventattachment (Model: EventAttachment)

- **App Domain**: events
- **Table Name**: events_eventattachment
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| event_id | ForeignKey | NOT NULL, FK -> events_event | event |
| file | FileField | NOT NULL | file |
| file_type | CharField | NOT NULL | file type |
| original_filename | CharField | NOT NULL | original filename |
| uploaded_at | DateTimeField | NOT NULL | uploaded at |
| order | PositiveIntegerField | NOT NULL | order |


#### 7.6.3.FEES Domain: fees (12 Tables)

##### Table: fees_feehead (Model: FeeHead)

- **App Domain**: fees
- **Table Name**: fees_feehead
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| code | SlugField | UNIQUE, NOT NULL | code |
| name | CharField | NOT NULL | name |
| description | TextField | NOT NULL | description |
| is_active | BooleanField | NOT NULL | is active |
| is_system | BooleanField | NOT NULL | is system |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: fees_feestructure (Model: FeeStructure)

- **App Domain**: fees
- **Table Name**: fees_feestructure
- **Total Columns**: 8

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | academic year |
| class_obj_id | ForeignKey | NOT NULL, FK -> academics_academicclass | class obj |
| version | PositiveIntegerField | NOT NULL | version |
| is_active | BooleanField | NOT NULL | is active |
| notes | TextField | NOT NULL | notes |
| created_by_id | ForeignKey | NOT NULL, FK -> accounts_user | created by |
| created_at | DateTimeField | NOT NULL | created at |


##### Table: fees_feestructureitem (Model: FeeStructureItem)

- **App Domain**: fees
- **Table Name**: fees_feestructureitem
- **Total Columns**: 7

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| fee_structure_id | ForeignKey | NOT NULL, FK -> fees_feestructure | fee structure |
| fee_head_id | ForeignKey | NOT NULL, FK -> fees_feehead | fee head |
| amount_paise | BigIntegerField | NOT NULL | amount paise |
| instalments_count | PositiveIntegerField | NOT NULL | instalments count |
| instalment_schedule | JSONField | NOT NULL | List of {sequence: int, due_date: YYYY-MM-DD, amount_paise: int} |
| order | PositiveIntegerField | NOT NULL | order |


##### Table: fees_studentfeelineoverride (Model: StudentFeeLineOverride)

- **App Domain**: fees
- **Table Name**: fees_studentfeelineoverride
- **Total Columns**: 9

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | student |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | academic year |
| fee_head_id | ForeignKey | NOT NULL, FK -> fees_feehead | fee head |
| excluded | BooleanField | NOT NULL | excluded |
| amount_paise_override | BigIntegerField | NULL | amount paise override |
| reason | TextField | NOT NULL | reason |
| created_by_id | ForeignKey | NOT NULL, FK -> accounts_user | created by |
| created_at | DateTimeField | NOT NULL | created at |


##### Table: fees_invoice (Model: Invoice)

- **App Domain**: fees
- **Table Name**: fees_invoice
- **Total Columns**: 12

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | student |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | academic year |
| fee_structure_version_id | ForeignKey | NOT NULL, FK -> fees_feestructure | fee structure version |
| instalment_sequence | PositiveIntegerField | NOT NULL | instalment sequence |
| due_date | DateField | NOT NULL | due date |
| total_paise | BigIntegerField | NOT NULL | total paise |
| late_fee_paise | BigIntegerField | NOT NULL | late fee paise |
| concession_paise | BigIntegerField | NOT NULL | concession paise |
| status | CharField | NOT NULL | Cached status for indexing; authoritative state is computed at read time. |
| cancelled_reason | TextField | NOT NULL | cancelled reason |
| created_at | DateTimeField | NOT NULL | created at |


##### Table: fees_invoiceline (Model: InvoiceLine)

- **App Domain**: fees
- **Table Name**: fees_invoiceline
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| invoice_id | ForeignKey | NOT NULL, FK -> fees_invoice | invoice |
| fee_head_id | ForeignKey | NOT NULL, FK -> fees_feehead | fee head |
| amount_paise | BigIntegerField | NOT NULL | amount paise |
| concession_paise | BigIntegerField | NOT NULL | concession paise |
| net_paise | BigIntegerField | NOT NULL | net paise |


##### Table: fees_concession (Model: Concession)

- **App Domain**: fees
- **Table Name**: fees_concession
- **Total Columns**: 12

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| student_id | ForeignKey | NOT NULL, FK -> students_student | student |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | academic year |
| fee_head_id | ForeignKey | NULL, FK -> fees_feehead | Null applies to all fee heads. |
| type | CharField | NOT NULL | type |
| value | BigIntegerField | NOT NULL | Basis points for PERCENTAGE (0-10000), integer paise for FIXED, ignored for FULL_EXEMPTION. |
| instalment_sequence | PositiveIntegerField | NULL | instalment sequence |
| reason | TextField | NOT NULL | reason |
| applied_by_id | ForeignKey | NOT NULL, FK -> accounts_user | applied by |
| applied_at | DateTimeField | NOT NULL | applied at |
| revoked_at | DateTimeField | NULL | revoked at |
| revoked_reason | TextField | NOT NULL | revoked reason |


##### Table: fees_waiver (Model: Waiver)

- **App Domain**: fees
- **Table Name**: fees_waiver
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| invoice_id | ForeignKey | NOT NULL, FK -> fees_invoice | invoice |
| amount_paise | BigIntegerField | NOT NULL | amount paise |
| reason | TextField | NOT NULL | reason |
| applied_by_id | ForeignKey | NOT NULL, FK -> accounts_user | applied by |
| applied_at | DateTimeField | NOT NULL | applied at |


##### Table: fees_payment (Model: Payment)

- **App Domain**: fees
- **Table Name**: fees_payment
- **Total Columns**: 13

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| invoice_id | ForeignKey | NOT NULL, FK -> fees_invoice | invoice |
| student_id | ForeignKey | NOT NULL, FK -> students_student | student |
| amount_paise | BigIntegerField | NOT NULL | amount paise |
| method | CharField | NOT NULL | method |
| reference | CharField | NOT NULL | reference |
| paid_at | DateTimeField | NOT NULL | paid at |
| recorded_by_id | ForeignKey | NOT NULL, FK -> accounts_user | recorded by |
| note | TextField | NOT NULL | note |
| proof_file | FileField | NULL | proof file |
| provider | CharField | NOT NULL | provider |
| provider_payment_id | CharField | UNIQUE, NULL | provider payment id |
| created_at | DateTimeField | NOT NULL | created at |


##### Table: fees_paymentattempt (Model: PaymentAttempt)

- **App Domain**: fees
- **Table Name**: fees_paymentattempt
- **Total Columns**: 12

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| invoice_id | ForeignKey | NOT NULL, FK -> fees_invoice | invoice |
| student_id | ForeignKey | NOT NULL, FK -> students_student | student |
| amount_paise | BigIntegerField | NOT NULL | amount paise |
| provider | CharField | NOT NULL | provider |
| provider_order_id | CharField | UNIQUE, NOT NULL | provider order id |
| status | CharField | NOT NULL | status |
| created_by_user_id | ForeignKey | NOT NULL, FK -> accounts_user | created by user |
| created_at | DateTimeField | NOT NULL | created at |
| completed_at | DateTimeField | NULL | completed at |
| failure_reason | CharField | NOT NULL | failure reason |
| linked_payment_id | ForeignKey | NULL, FK -> fees_payment | linked payment |


##### Table: fees_receiptsequence (Model: ReceiptSequence)

- **App Domain**: fees
- **Table Name**: fees_receiptsequence
- **Total Columns**: 3

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | OneToOneField | UNIQUE, NOT NULL | academic year |
| last_value | PositiveIntegerField | NOT NULL | last value |


##### Table: fees_receipt (Model: Receipt)

- **App Domain**: fees
- **Table Name**: fees_receipt
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| payment_id | OneToOneField | UNIQUE, NOT NULL | payment |
| receipt_number | CharField | UNIQUE, NOT NULL | receipt number |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | academic year |
| rendered_html | TextField | NOT NULL | rendered html |
| created_at | DateTimeField | NOT NULL | created at |


#### 7.6.3.EXAMS Domain: exams (8 Tables)

##### Table: exams_examtype (Model: ExamType)

- **App Domain**: exams
- **Table Name**: exams_examtype
- **Total Columns**: 9

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| code | SlugField | UNIQUE, NOT NULL | code |
| name | CharField | NOT NULL | name |
| description | TextField | NOT NULL | description |
| is_active | BooleanField | NOT NULL | is active |
| is_system | BooleanField | NOT NULL | is system |
| order | PositiveIntegerField | NOT NULL | order |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: exams_exam (Model: Exam)

- **App Domain**: exams
- **Table Name**: exams_exam
- **Total Columns**: 12

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | academic year |
| exam_type_id | ForeignKey | NOT NULL, FK -> exams_examtype | exam type |
| name | CharField | NOT NULL | name |
| start_date | DateField | NOT NULL | start date |
| end_date | DateField | NOT NULL | end date |
| status | CharField | NOT NULL | status |
| notes | TextField | NOT NULL | notes |
| cancel_reason | TextField | NOT NULL | cancel reason |
| created_by_id | ForeignKey | NOT NULL, FK -> accounts_user | created by |
| created_at | DateTimeField | NOT NULL | created at |
| updated_at | DateTimeField | NOT NULL | updated at |


##### Table: exams_examsubjectschedule (Model: ExamSubjectSchedule)

- **App Domain**: exams
- **Table Name**: exams_examsubjectschedule
- **Total Columns**: 12

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| exam_id | ForeignKey | NOT NULL, FK -> exams_exam | exam |
| class_obj_id | ForeignKey | NOT NULL, FK -> academics_academicclass | class obj |
| subject_id | ForeignKey | NOT NULL, FK -> academics_subject | subject |
| is_counting | BooleanField | NOT NULL | is counting |
| theory_max_marks | PositiveIntegerField | NOT NULL | theory max marks |
| theory_pass_marks | PositiveIntegerField | NOT NULL | theory pass marks |
| practical_max_marks | PositiveIntegerField | NULL | practical max marks |
| practical_pass_marks | PositiveIntegerField | NULL | practical pass marks |
| exam_date | DateField | NOT NULL | exam date |
| duration_minutes | PositiveIntegerField | NULL | duration minutes |
| order | PositiveIntegerField | NOT NULL | order |


##### Table: exams_gradescheme (Model: GradeScheme)

- **App Domain**: exams
- **Table Name**: exams_gradescheme
- **Total Columns**: 10

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| academic_year_id | ForeignKey | NOT NULL, FK -> academics_academicyear | academic year |
| class_obj_id | ForeignKey | NOT NULL, FK -> academics_academicclass | class obj |
| name | CharField | NOT NULL | name |
| is_active | BooleanField | NOT NULL | is active |
| version | PositiveIntegerField | NOT NULL | version |
| show_grades | BooleanField | NOT NULL | show grades |
| show_percentage | BooleanField | NOT NULL | show percentage |
| created_by_id | ForeignKey | NOT NULL, FK -> accounts_user | created by |
| created_at | DateTimeField | NOT NULL | created at |


##### Table: exams_gradeschemeentry (Model: GradeSchemeEntry)

- **App Domain**: exams
- **Table Name**: exams_gradeschemeentry
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| grade_scheme_id | ForeignKey | NOT NULL, FK -> exams_gradescheme | grade scheme |
| grade_letter | CharField | NOT NULL | grade letter |
| description_label | CharField | NOT NULL | description label |
| min_percentage | DecimalField | NOT NULL | min percentage |
| order | PositiveIntegerField | NOT NULL | order |


##### Table: exams_studentmark (Model: StudentMark)

- **App Domain**: exams
- **Table Name**: exams_studentmark
- **Total Columns**: 12

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| exam_id | ForeignKey | NOT NULL, FK -> exams_exam | exam |
| student_id | ForeignKey | NOT NULL, FK -> students_student | student |
| subject_id | ForeignKey | NOT NULL, FK -> academics_subject | subject |
| class_obj_id | ForeignKey | NOT NULL, FK -> academics_academicclass | class obj |
| theory_marks_obtained | DecimalField | NULL | theory marks obtained |
| practical_marks_obtained | DecimalField | NULL | practical marks obtained |
| is_absent | BooleanField | NOT NULL | is absent |
| entered_by_id | ForeignKey | NOT NULL, FK -> accounts_user | entered by |
| entered_at | DateTimeField | NOT NULL | entered at |
| last_edited_by_id | ForeignKey | NULL, FK -> accounts_user | last edited by |
| last_edited_at | DateTimeField | NULL | last edited at |


##### Table: exams_examsectionpublication (Model: ExamSectionPublication)

- **App Domain**: exams
- **Table Name**: exams_examsectionpublication
- **Total Columns**: 12

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| exam_id | ForeignKey | NOT NULL, FK -> exams_exam | exam |
| section_id | ForeignKey | NOT NULL, FK -> academics_section | section |
| class_obj_id | ForeignKey | NOT NULL, FK -> academics_academicclass | class obj |
| status | CharField | NOT NULL | status |
| marked_done_by_id | ForeignKey | NULL, FK -> accounts_user | marked done by |
| marked_done_at | DateTimeField | NULL | marked done at |
| published_by_id | ForeignKey | NULL, FK -> accounts_user | published by |
| published_at | DateTimeField | NULL | published at |
| unpublished_by_id | ForeignKey | NULL, FK -> accounts_user | unpublished by |
| unpublished_at | DateTimeField | NULL | unpublished at |
| unpublish_reason | TextField | NOT NULL | unpublish reason |


##### Table: exams_reportcard (Model: ReportCard)

- **App Domain**: exams
- **Table Name**: exams_reportcard
- **Total Columns**: 6

| Column Name | Internal Type | Constraints / Keys | Description / Role |
| :--- | :--- | :--- | :--- |
| id | UUIDField | **PRIMARY KEY**, UNIQUE, NOT NULL | id |
| exam_id | ForeignKey | NOT NULL, FK -> exams_exam | exam |
| student_id | ForeignKey | NOT NULL, FK -> students_student | student |
| section_publication_id | ForeignKey | NOT NULL, FK -> exams_examsectionpublication | section publication |
| rendered_html | TextField | NOT NULL | rendered html |
| generated_at | DateTimeField | NOT NULL | generated at |

