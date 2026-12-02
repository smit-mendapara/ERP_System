# CHAPTER 4: NON-FUNCTIONAL REQUIREMENTS

## 4.1 Performance Requirements
1. **API Response Latencies**: Standard REST API read operations (`GET` requests for student profiles, class rosters, attendance summaries, notice lists) shall return responses within **200 milliseconds** under normal server load conditions.
2. **Database Query Optimization**: List endpoints across all modules shall enforce database-level pagination (`PageNumberPagination` with default page size of 20 to 50 items) and utilize relational optimizations (`select_related` and `prefetch_related`) to prevent N+1 query degradation.
3. **Complex Aggregations & Report Generation**: Aggregate analytical queries (cross-module reporting, annual fee collection summaries, date-range attendance matrices) shall complete within **1.5 seconds**.
4. **Pure-Python Document Rendering**: Generation and byte-streaming of dynamic PDF certificates via ReportLab shall complete within **800 milliseconds** for single documents and under **3 seconds** for batch operations.
5. **Frontend Asset Delivery & Time to Interactive (TTI)**: The React 19 Single Page Application, bundled via Vite with ESM code-splitting and asset compression, shall achieve a Time to Interactive of less than **1.2 seconds** over broadband local area network connections.

---

## 4.2 Scalability Requirements
1. **Institutional Capacity Sizing**: The database schema and application architecture are designed to effortlessly accommodate an institutional volume of up to:
   - **5,000 Concurrent Active Students** across Pre-Primary to Class 12.
   - **10,000 Parent and Guardian Profiles** linked via many-to-many relationship structures.
   - **500 Faculty, Administrative, and Support Staff Members**.
   - **500,000 Historical Attendance and Exam Score Records** accumulated over a 10-year operational horizon.
2. **Modular Monolith Extensibility**: Clear domain boundaries established under `backend/apps/<domain>/` ensure that high-throughput modules (such as attendance marking or examination grading) can be vertically scaled or isolated into independent microservices if multi-campus expansion is undertaken in future releases.
3. **Relational Partitioning & Indexing**: Database tables incorporate B-tree indexes on foreign keys, status fields, and case-insensitive unique identifiers (`admission_number`, `employee_id`, `code`), maintaining linear query efficiency as table volumes scale.

---

## 4.3 Security Requirements

The K–12 School ERP implements defense-in-depth security principles across transport, application, session, and storage layers:

### 4.3.1 Authentication Architecture & Role Segregation
- **Segregation of Administrative Interfaces**: Superuser accounts (`is_superuser=True`) are strictly reserved for low-level database operations in Django Admin (`/admin/`). The application login endpoint (`POST /api/v1/auth/login/`) explicitly rejects superusers with an HTTP 403 Forbidden response, mitigating frontend credential compromise risks.
- **Role-Based Access Control (RBAC)**: Fine-grained access control is enforced via Django Groups (`School Admin`, `Principal`, `Teacher`, `Accountant`, `Librarian`, `Student`, `Guardian`, `Alumni`). Custom permission classes (e.g., `IsSchoolAdmin`, `IsSchoolAdminOrReadOnly`, `IsAuthenticatedApplicationUser`) guard each API endpoint.

### 4.3.2 Session Management & CSRF Protection
- **HTTP-Only Session Cookies**: Authentication relies on secure HTTP-only session cookies rather than vulnerable client-stored JWT tokens in `localStorage`, eliminating token theft via Cross-Site Scripting (XSS).
- **CSRF Token Synchronization**: All state-modifying requests (`POST`, `PUT`, `PATCH`, `DELETE`) require a valid Cross-Site Request Forgery (`csrftoken`) header initialized via `GET /api/v1/auth/csrf/`.

### 4.3.3 Cryptographic Storage & Password Hashing
- **Password Protection**: Passwords are cryptographically salted and hashed using standard PBKDF2 with SHA-256 (or Argon2), ensuring resistance against dictionary and rainbow-table attacks.
- **Invitation Token Security**: Single-use 24-hour onboarding invitation links (for staff, students, and guardians) store only the SHA-256 cryptographic hash of the random token in the database. Raw tokens are never persisted.

### 4.3.4 Tamper-Proof Audit Logging & Sensitive Data Redaction
- **Automated Data Redaction**: The centralized logging engine (`activity_logs`) automatically scrubs sensitive attributes (passwords, auth tokens, session cookies, payment details) prior to recording JSON change diffs.
- **Append-Only Logging Model**: The `ActivityLog` model overrides `.save()`, `.update()`, and `.delete()` methods to raise `PermissionDenied`, preventing alteration or deletion of audit logs through application endpoints.

### 4.3.5 Secure File Streaming & Injection Defenses
- **Confidential Document Streaming**: Student dossiers and certificates are not exposed via publicly accessible media URLs. Files are strictly served through authenticated, permission-checked Django views streaming bytes via `FileResponse`.
- **Formula Injection Mitigation**: All CSV export routines (attendance, activity logs, admissions, fees) automatically sanitize leading control characters (`=`, `+`, `-`, `@`, `\t`, `\r`) to protect end-users opening exported files in spreadsheet software.

---

## 4.4 Usability Requirements
1. **Responsive Responsive Design**: The UI layout utilizes Tailwind CSS with a collapsible sidebar and fluid grids, ensuring seamless adaptability across desktop workstations (1920x1080), laptops (1366x768), tablets (768x1024), and mobile viewports (375x667).
2. **Keyboard Accessibility & Navigation**: Forms implement logical tab indexing, clear visual focus states, and accessible ARIA attributes across all inputs and modal dialogs.
3. **Feedback & Error Transparency**: The frontend integrates real-time schema validation via Zod and React Hook Form, presenting contextual inline error alerts before network submission.
4. **Data Presentation & Dashboards**: Complex datasets (fee pipelines, attendance trends, admission funnels) are visualized with clear charts using Recharts and Lucide icons.

---

## 4.5 Reliability Requirements
1. **Atomic Transactional Integrity**: Critical operations—such as student admission, roll-number assignment, student promotion, fee allocation, and timetable bulk saves—execute inside Django atomic database transaction blocks (`transaction.atomic()`). If any validation fails, the entire transaction rolls back completely.
2. **Data Consistency Guarantees**: Relational foreign keys employ strict deletion constraints (`on_delete=models.PROTECT`) for master records (Subjects, Classes, Academic Years, Staff) preventing cascading accidental deletion of historical academic data.
3. **Error Handling & Graceful Degradation**: Backend views return uniform JSON error structures with standardized HTTP status codes (400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 409 Conflict, 500 Internal Server Error).

---

## 4.6 Maintainability Requirements
1. **Separation of Concerns**: Each backend domain is structured into uniform architectural layers: `models.py` (ORM), `serializers.py` (DRF validation), `views.py` (endpoints), `services.py` (business transactions), `selectors.py` (queries/filters), and `permissions.py` (access guards).
2. **Frontend Modular Slices**: Frontend code is organized by feature slices under `src/features/<domain>/` with dedicated `api/`, `components/`, and `pages/` subdirectories.
3. **Automated Test Coverage**: The system maintains an automated test suite comprising **272 test cases** covering model integrity, concurrency safety, API permissions, and edge cases across all 20 modules.
4. **Interactive API Documentation**: The backend automatically generates OpenAPI 3.0 schema definitions accessible via Swagger UI (`/api/v1/docs/`) and ReDoc (`/api/v1/redoc/`) via `drf-spectacular`.

---

## 4.7 Compatibility Requirements
1. **Browser Compatibility**: Full functional and visual parity across all major modern web browsers:
   - Google Chrome (version 120+)
   - Mozilla Firefox (version 120+)
   - Microsoft Edge (Chromium, version 120+)
   - Apple Safari (version 17+)
2. **Operating System Agnosticism**: The server application runs seamlessly on modern POSIX Linux distributions (Ubuntu 22.04/24.04 LTS, Debian 12, RHEL 9) and Windows Server environments running Python 3.13+.
3. **Database Portability**: Standard PostgreSQL SQL constraints and psycopg drivers guarantee compatibility across on-premise PostgreSQL servers and managed cloud database offerings (AWS RDS, GCP Cloud SQL, Azure Database for PostgreSQL).

---

## 4.8 Availability Requirements
1. **Operational Uptime Target**: The system is designed to achieve **99.5% operational availability** during standard institutional hours (07:00 to 19:00 local time).
2. **Graceful Maintenance Windows**: Routine system maintenance, database backups, and schema migrations can be executed outside school operating hours without affecting historical record integrity.
3. **Stateless Backend Tier**: The Django application layer is stateless, allowing seamless restarts and rolling updates behind a reverse proxy (e.g., NGINX or Caddy) with zero downtime.

---

## 4.9 Data Integrity Requirements
1. **Uniqueness & Referential Constraints**: Case-insensitive uniqueness constraints (`UniqueConstraint(Lower('name'))`) prevent duplicate subjects, class grades, departments, and designations.
2. **Composite Relational Uniqueness**: The schema enforces compound database constraints, including:
   - Single active academic year (`UniqueConstraint(fields=['is_active'], condition=Q(is_active=True))`).
   - Unique student enrolment per year `(student, academic_year)`.
   - Unique roll numbers per class-section `(academic_class, section, roll_number)`.
   - Single primary guardian per student `(student, condition=Q(is_primary_contact=True))`.
   - Unique class teacher per section per year `(academic_year, section)`.
3. **Date Range Sanity Checks**: Database check constraints enforce logical chronology, such as `end_date > start_date` for academic sessions, terms, and holidays.

---

## 4.10 Network Requirements
1. **Bandwidth Efficiency**: All static assets (JavaScript, CSS, fonts) are bundled, minified, and fingerprinted for persistent client-side caching.
2. **Payload Compression**: API responses utilize compact JSON payloads; typical list endpoints transfer less than **50 KB** per request.
3. **Local Area Network (LAN) Operability**: The system is fully operational over local campus intranet networks without requiring external cloud connectivity, except when processing third-party payment gateways.
