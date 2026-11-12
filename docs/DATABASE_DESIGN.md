# Database Design & Modeling Specification — School ERP

## 1. Core Principles & Philosophy

1. **Academic Immutability & History Preservation**:
   - Academic history must never be destroyed upon student promotion or class graduation.
   - A student maintains a single permanent `Student` record and multiple `StudentEnrolment` records representing participation in specific classes across different academic years.
2. **Single-School Context & Board Agnosticism**:
   - The database models a single institution (singleton `SchoolProfile`).
   - The schema does not hardcode board-specific rules (CBSE, GSEB, ICSE). Grading scales, assessment patterns, and curriculum configurations are stored as flexible configurations.
3. **Class Definition Decoupling**:
   - `ClassGrade` represents an abstract, reusable grade standard (e.g. "Grade 1", "KG", "Class 10").
   - `AcademicClass` represents an active grade offered during a specific `AcademicYear`.
   - `Section` belongs to an `AcademicClass` (e.g., "Class 10 - Section A" in Academic Year 2026–2027).
   - *Requirement Enforced*: When creating a class, the administrator provides only the Class/Grade name; no redundant academic level field is required.
4. **Soft Deactivation vs Hard Deletion**:
   - Foreign keys to historical academic, attendance, and exam records use `on_delete=models.PROTECT` or deactivation flags (`is_active = False`) to prevent accidental cascading deletion.

---

## 2. Implemented Entity-Relationship Diagram

```mermaid
erDiagram
    User ||--o{ accounts_user_groups : "member of"
    Group ||--o{ accounts_user_groups : "assigned to"
    Group ||--o{ auth_group_permissions : "holds"
    Permission ||--o{ auth_group_permissions : "granted to"

    SchoolProfile {
        uuid id PK
        string name
        string logo
        text address
        string contact_number
        string email
        string website
        text description
    }

    WorkingDay {
        uuid id PK
        int day "0=Mon .. 6=Sun"
        bool is_working_day
    }

    AcademicYear ||--o{ AcademicTerm : "contains"
    AcademicYear ||--o{ AcademicClass : "offers"
    ClassGrade ||--o{ AcademicClass : "instantiates"
    AcademicClass ||--o{ Section : "subdivides into"
    AcademicClass ||--o{ ClassSubject : "allocates"
    Subject ||--o{ ClassSubject : "offered through"

    AcademicYear {
        uuid id PK
        string name UK
        date start_date
        date end_date
        bool is_active "conditional unique for True"
    }

    AcademicTerm {
        uuid id PK
        uuid academic_year_id FK
        string name
        date start_date
        date end_date
        int display_order
    }

    ClassGrade {
        uuid id PK
        string name UK
        int display_order
        bool is_active
    }

    AcademicClass {
        uuid id PK
        uuid academic_year_id FK
        uuid class_grade_id FK
    }

    Section {
        uuid id PK
        uuid academic_class_id FK
        string name
    }

    Subject {
        uuid id PK
        string name "CI unique"
        string code "CI unique"
        text description
        bool is_active
    }

    ClassSubject {
        uuid id PK
        uuid academic_class_id FK
        uuid subject_id FK
        string subject_type "CORE or ELECTIVE"
        int display_order
        bool is_active
    }

    Student ||--o{ StudentEnrolment : "enrolled in"
    Student ||--o{ StudentDocument : "has"
    AcademicYear ||--o{ StudentEnrolment : "hosts"
    AcademicClass ||--o{ StudentEnrolment : "contains"
    Section ||--o{ StudentEnrolment : "allocates"

    Student {
        uuid id PK
        string admission_number "CI unique"
        string first_name
        string middle_name
        string last_name
        date date_of_birth
        string gender
        string blood_group
        string photo
        string email
        string mobile_number
        string status "ACTIVE, INACTIVE, GRADUATED"
    }

    StudentEnrolment {
        uuid id PK
        uuid student_id FK
        uuid academic_year_id FK
        uuid academic_class_id FK
        uuid section_id FK
        string roll_number
        date enrolment_date
        string status "ACTIVE, PROMOTED, etc."
    }

    StudentDocument {
        uuid id PK
        uuid student_id FK
        string document_type
        string title
        string file
        string original_filename
        int file_size
        string mime_type
        bool is_generated
        string certificate_type
        int template_version
        json generation_metadata
        datetime uploaded_at
    }

    AdmissionNumberConfig {
        uuid id PK
        string prefix
        int sequence_length
    }

    RollNumberConfig {
        uuid id PK
        string sort_by "FIRST_NAME or LAST_NAME"
    }

    CertificateTemplate {
        uuid id PK
        string certificate_type
        string title
        int version
        string heading
        string subheading
        text body_content
        text footer_content
        string signature_title
        bool include_school_logo
        bool is_active
    }

    AcademicYear ||--|| AcademicYearAdmissionSequence : "counter"
    AcademicYearAdmissionSequence {
        uuid id PK
        uuid academic_year_id FK
        int last_sequence
    }
```

---

## 3. Applied Database Tables (PostgreSQL `erp_system`)

| Table Name | Description | Key Constraints |
| :--- | :--- | :--- |
| `accounts_user` | Custom User model extending `AbstractUser` | `id` (UUID PK), `username` (VARCHAR 150 UNIQUE) |
| `SchoolAdmin` (Proxy) | Dedicated Django Admin interface for Super Admins to manage School Admins | Proxies `User`, automatically assigned to `'School Admin'` Group, `is_staff=False, is_superuser=False` |
| `auth_group` | Django Groups (User Roles: School Admin, Principal, Teacher, etc.) | `id` (INT PK), `name` (VARCHAR 150 UNIQUE) |
| `school_settings_schoolprofile` | Institutional profile & branding (singleton) | `id` (UUID PK), logo path validation |
| `school_settings_workingday` | 7-day weekly operational schedule | `id` (UUID PK), `day` (INT 0-6 UNIQUE) |
| `school_settings_admissionnumberconfig` | Automatic sequential admission number rules (singleton) | `id` (UUID PK), `prefix` (alphanumeric), `sequence_length` (3-8) |
| `school_settings_rollnumberconfig` | Bulk roll-number sorting criteria (singleton) | `id` (UUID PK), `sort_by` (`FIRST_NAME` / `LAST_NAME`) |
| `school_settings_certificatetemplate` | Certificate templates with dynamic placeholders and versioning | `id` (UUID PK), single active template per certificate type |
| `academics_academicyear` | Academic year sessions | `id` (UUID PK), `name` UNIQUE, Check: `end_date > start_date`, Unique: `is_active=True` |
| `academics_academicterm` | Terms/semesters under academic year | `id` (UUID PK), Unique: `(academic_year, name)`, Check: `end_date > start_date`, non-overlapping dates |
| `academics_classgrade` | Master reusable class/grade definitions | `id` (UUID PK), `name` UNIQUE, `display_order` |
| `academics_academicclass` | Class offered in an academic year | `id` (UUID PK), Unique: `(academic_year, class_grade)` |
| `academics_section` | Section divisions under an offered class | `id` (UUID PK), Unique: `(academic_class, name)` |
| `academics_subject` | Reusable subject catalogue | `id` (UUID PK), `code` UNIQUE (CI), `name` UNIQUE (CI) |
| `academics_classsubject` | Class-subject allocations per academic class | `id` (UUID PK), Unique: `(academic_class, subject)`, FK to Subject (`PROTECT`) |
| `students_student` | Permanent student profile identity | `id` (UUID PK), `admission_number` UNIQUE (CI), protected from deletion with history |
| `students_studentenrolment` | Academic year placement records | `id` (UUID PK), Unique: `(student, academic_year)`, class/year consistency checks |
| `students_studentdocument` | Confidential uploaded files and generated certificates | `id` (UUID PK), FK to Student (`CASCADE`), secure authorized download streaming |
| `students_academicyearadmissionsequence` | Concurrency-safe admission counter per academic year | `id` (UUID PK), One-to-One with `academics_academicyear` |

---

## 4. Parent / Guardian Entity Design (Task 006)

### `Guardian` (`parents_guardian`)
Represents an independent family contact, parent, or legal guardian. Decoupled from student identity to eliminate duplicate profiles for siblings and wards.
- `id`: `UUID` (PK, auto-generated)
- `full_name`: `VARCHAR(255)` (NOT NULL)
- `mobile_number`: `VARCHAR(32)` (NOT NULL)
- `email`: `VARCHAR(254)` (blank allowed)
- `occupation`: `VARCHAR(128)` (blank allowed)
- `address`: `TEXT` (blank allowed)
- `user_id`: `UUID` (FK to `accounts_user`, NULL allowed, unique one-to-one, on_delete=SET_NULL; decoupled, not auto-generated)
- `is_active`: `BOOLEAN` (default=TRUE)
- `created_at`: `TIMESTAMPTZ`
- `updated_at`: `TIMESTAMPTZ`

### `StudentGuardian` (`parents_studentguardian`)
Many-to-many relationship mapping students to guardians.
- `id`: `UUID` (PK, auto-generated)
- `student_id`: `UUID` (FK to `students_student`, on_delete=CASCADE, related_name=`guardian_relationships`)
- `guardian_id`: `UUID` (FK to `parents_guardian`, on_delete=CASCADE, related_name=`student_relationships`)
- `relationship_type`: `VARCHAR(32)` (`FATHER`, `MOTHER`, `GUARDIAN`, `OTHER`)
- `is_primary_contact`: `BOOLEAN` (default=FALSE)
- `created_at`: `TIMESTAMPTZ`
- `updated_at`: `TIMESTAMPTZ`

#### Constraints
1. **Relationship Uniqueness**: `unique_student_guardian_relationship` (`UniqueConstraint(fields=['student', 'guardian'])`) prevents duplicate mappings between the same student and guardian.
2. **Single Primary Guardian**: `unique_primary_guardian_per_student` (`UniqueConstraint(fields=['student'], condition=Q(is_primary_contact=True))`) guarantees at the database level that a student can have at most one primary contact.

---

## 5. Staff Management Entity Design (Task 007)

### `StaffCategory` (`staff_staffcategory`)
Configurable roles (e.g. Teacher, Principal, Accountant, Librarian, Receptionist, Support Staff) with teaching/non-teaching classification.
- `id`: `UUID` (PK, auto-generated)
- `name`: `VARCHAR(128)` (CI Unique)
- `code`: `VARCHAR(64)` (CI Unique)
- `is_teaching`: `BOOLEAN` (default=False)
- `description`: `TEXT` (blank allowed)
- `is_active`: `BOOLEAN` (default=True)
- `created_at`, `updated_at`: `TIMESTAMPTZ`

### `Department` (`staff_department`)
School departments (e.g. Mathematics, Science, Administration, Sports, Accounts).
- `id`: `UUID` (PK, auto-generated)
- `name`: `VARCHAR(128)` (CI Unique)
- `code`: `VARCHAR(64)` (CI Unique)
- `description`: `TEXT` (blank allowed)
- `is_active`: `BOOLEAN` (default=True)
- `created_at`, `updated_at`: `TIMESTAMPTZ`

### `Designation` (`staff_designation`)
Staff job titles (e.g. Senior Teacher, Head of Department, Principal, Accountant).
- `id`: `UUID` (PK, auto-generated)
- `name`: `VARCHAR(128)` (CI Unique)
- `code`: `VARCHAR(64)` (blank allowed)
- `department_id`: `UUID` (FK to `staff_department`, null allowed, on_delete=PROTECT)
- `description`: `TEXT` (blank allowed)
- `is_active`: `BOOLEAN` (default=True)
- `created_at`, `updated_at`: `TIMESTAMPTZ`

### `EmployeeIDConfig` (`school_settings_employeeidconfig`)
Singleton configuration for automated sequential employee ID generation.
- `id`: `UUID` (PK, auto-generated)
- `prefix`: `VARCHAR(16)` (default='EMP')
- `sequence_length`: `INT` (default=4, range 3–8)
- `updated_at`: `TIMESTAMPTZ`

### `EmployeeIDSequence` (`staff_employeeidsequence`)
Concurrency-safe sequence counter per calendar year utilizing `select_for_update()`.
- `id`: `UUID` (PK, auto-generated)
- `year`: `INT` (Unique)
- `last_sequence`: `INT` (default=0)
- `updated_at`: `TIMESTAMPTZ`

### `Staff` (`staff_staff`)
Independent staff profile record decoupled from the User authentication model.
- `id`: `UUID` (PK, auto-generated)
- `employee_id`: `VARCHAR(64)` (CI Unique, indexed)
- `full_name`: `VARCHAR(255)` (NOT NULL)
- `category_id`: `UUID` (FK to `staff_staffcategory`, on_delete=PROTECT)
- `department_id`: `UUID` (FK to `staff_department`, null allowed, on_delete=PROTECT)
- `designation_id`: `UUID` (FK to `staff_designation`, null allowed, on_delete=PROTECT)
- `gender`: `VARCHAR(16)` (`MALE`, `FEMALE`, `OTHER`, `NOT_SPECIFIED`)
- `date_of_birth`: `DATE` (null allowed)
- `joining_date`: `DATE` (NOT NULL)
- `employment_type`: `VARCHAR(32)` (`PERMANENT`, `CONTRACT`, `PART_TIME`, `TEMPORARY`)
- `employment_status`: `VARCHAR(32)` (`ACTIVE`, `ON_LEAVE`, `RESIGNED`, `TERMINATED`)
- `qualification`: `VARCHAR(255)` (blank allowed)
- `experience`: `VARCHAR(255)` (blank allowed)
- `mobile_number`: `VARCHAR(32)` (NOT NULL)
- `email`: `VARCHAR(254)` (blank allowed)
- `address`: `TEXT` (blank allowed)
- `photo`: `VARCHAR(100)` (ImageField, max 2MB)
- `emergency_contact_name`: `VARCHAR(255)` (blank allowed)
- `emergency_contact_number`: `VARCHAR(32)` (blank allowed)
- `user_id`: `UUID` (OneToOneField to `accounts_user`, null allowed, on_delete=SET_NULL)
- `is_active`: `BOOLEAN` (default=True)
- `created_at`, `updated_at`: `TIMESTAMPTZ`

### `StaffInvitation` (`staff_staffinvitation`)
Single-use cryptographically secure invitation tokens for optional staff login onboarding.
- `id`: `UUID` (PK, auto-generated)
- `staff_id`: `UUID` (FK to `staff_staff`, on_delete=CASCADE)
- `token_hash`: `VARCHAR(128)` (SHA-256 hash, Unique, indexed)
- `role_group_name`: `VARCHAR(64)` (default='Staff')
- `status`: `VARCHAR(16)` (`PENDING`, `ACCEPTED`, `EXPIRED`, `REVOKED`)
- `expires_at`: `TIMESTAMPTZ` (24-hour cutoff)
- `accepted_at`: `TIMESTAMPTZ` (null allowed)
- `created_at`, `updated_at`: `TIMESTAMPTZ`

### `ClassTeacherAssignment` (`staff_classteacherassignment`)
Academic-year-specific Class Teacher assignment for a section.
- `id`: `UUID` (PK, auto-generated)
- `academic_year_id`: `UUID` (FK to `academics_academicyear`, on_delete=PROTECT)
- `section_id`: `UUID` (FK to `academics_section`, on_delete=PROTECT)
- `teacher_id`: `UUID` (FK to `staff_staff`, on_delete=PROTECT)
- `created_at`, `updated_at`: `TIMESTAMPTZ`
- Constraints: `unique_class_teacher_per_section` (`UniqueConstraint(fields=['section'])`) enforces at most one Class Teacher per section. Validated for teaching staff only.

### `SubjectTeacherAssignment` (`staff_subjectteacherassignment`)
Academic-year-specific subject teacher allocation for a class and section.
- `id`: `UUID` (PK, auto-generated)
- `academic_year_id`: `UUID` (FK to `academics_academicyear`, on_delete=PROTECT)
- `academic_class_id`: `UUID` (FK to `academics_academicclass`, on_delete=PROTECT)
- `section_id`: `UUID` (FK to `academics_section`, on_delete=PROTECT)
- `subject_id`: `UUID` (FK to `academics_subject`, on_delete=PROTECT)
- `teacher_id`: `UUID` (FK to `staff_staff`, on_delete=PROTECT)
- `created_at`, `updated_at`: `TIMESTAMPTZ`
- Constraints: `unique_teacher_per_section_subject` (`UniqueConstraint(fields=['section', 'subject'])`) prevents duplicate assignments. Validated for teaching staff and active curriculum offering.

---

## 6. Attendance Domain Entities (`apps/attendance`)

### `StudentAttendance` (`attendance_studentattendance`)
Daily student attendance record scoped to student, academic year, class, and section.
- `id`: `UUID` (PK, auto-generated)
- `student_id`: `UUID` (FK to `students_student`, on_delete=PROTECT)
- `academic_year_id`: `UUID` (FK to `academics_academicyear`, on_delete=PROTECT)
- `academic_class_id`: `UUID` (FK to `academics_academicclass`, on_delete=PROTECT)
- `section_id`: `UUID` (FK to `academics_section`, on_delete=PROTECT)
- `date`: `DATE` (db_index=True)
- `status`: `VARCHAR(16)` (`PRESENT`, `ABSENT` only)
- `remarks`: `TEXT` (optional notes or absence reason)
- `is_override`: `BOOLEAN` (default=False, True if marked on non-working day)
- `override_reason`: `VARCHAR(255)` (mandatory justification when `is_override=True`)
- `created_by_id`, `updated_by_id`: `UUID` (FK to `accounts_user`, SET_NULL)
- `created_at`, `updated_at`: `TIMESTAMPTZ`
- Constraints: `unique_student_attendance_per_date` (`UniqueConstraint(fields=['student', 'date'])`).
- Indexes: `(section, date)`, `(academic_year, section, date)`, `(student, date)`.

### `StudentAttendanceCorrection` (`attendance_studentattendancecorrection`)
Immutable audit log recording every status modification to a student's attendance record.
- `id`: `UUID` (PK, auto-generated)
- `attendance_id`: `UUID` (FK to `attendance_studentattendance`, on_delete=CASCADE)
- `previous_status`: `VARCHAR(16)`
- `new_status`: `VARCHAR(16)`
- `reason`: `TEXT`
- `changed_by_id`: `UUID` (FK to `accounts_user`, SET_NULL)
- `created_at`: `TIMESTAMPTZ`

### `StaffAttendance` (`attendance_staffattendance`)
Daily attendance record for active institutional staff members.
- `id`: `UUID` (PK, auto-generated)
- `staff_id`: `UUID` (FK to `staff_staff`, on_delete=PROTECT)
- `date`: `DATE` (db_index=True)
- `status`: `VARCHAR(16)` (`PRESENT`, `ABSENT`, `HALF_DAY`, `ON_LEAVE`)
- `remarks`: `TEXT`
- `is_override`: `BOOLEAN` (default=False)
- `override_reason`: `VARCHAR(255)`
- `created_by_id`, `updated_by_id`: `UUID` (FK to `accounts_user`, SET_NULL)
- `created_at`, `updated_at`: `TIMESTAMPTZ`
- Constraints: `unique_staff_attendance_per_date` (`UniqueConstraint(fields=['staff', 'date'])`).
- Indexes: `(date, status)`, `(staff, date)`.

### `StaffAttendanceCorrection` (`attendance_staffattendancecorrection`)
Immutable audit log recording every status modification to a staff member's attendance record.
- `id`: `UUID` (PK, auto-generated)
- `attendance_id`: `UUID` (FK to `attendance_staffattendance`, on_delete=CASCADE)
- `previous_status`: `VARCHAR(16)`
- `new_status`: `VARCHAR(16)`
- `reason`: `TEXT`
- `changed_by_id`: `UUID` (FK to `accounts_user`, SET_NULL)
- `created_at`: `TIMESTAMPTZ`

---

## 7. Planned Future Domain Entities (Sprint 3+)

### Examination Management (`apps/examinations`)
- Exam schedules, grade allocations, marks entry, and report card generation.
