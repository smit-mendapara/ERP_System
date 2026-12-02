# CHAPTER 9: USER INTERFACE & INTERACTION DESIGN

## 9.1 UI Architecture & Layout System

The frontend user interface of the K–12 School ERP System is developed as a modern Single Page Application (SPA) using **React 19**, **Vite**, **Tailwind CSS 4**, and **Lucide React**. The application layout is structured around a centralized layout shell (`AppShell`) providing:
1. **Collapsible Navigation Sidebar**: Featuring grouped domain links, badge counts, and dynamic item visibility based on user roles (`School Admin`, `Principal`, `Teacher`, `Accountant`, `Librarian`, `Student`, `Guardian`, `Alumni`).
2. **Top Application Header**: Displaying real-time breadcrumbs, active academic session indicator, user profile badge, role indicators, and quick-action logout controls.
3. **Responsive Mobile Drawer**: Providing full navigation parity for mobile and tablet touchscreens.
4. **Contextual Action Modals**: Utilizing accessible dialogs for rapid data entry (e.g., student enrolment, leave applications, holiday copying, attendance overrides).

Below is the comprehensive catalog of application pages and routes implemented in `frontend/src/router/index.jsx`.

---

## 9.2 Route Inventory and Screen Guide

### 9.2.1 Authentication & Onboarding Screens

#### 1. Login Page (`/login`)
- **Route Path**: `/login`
- **Access Level**: Public (Unauthenticated)
- **Screen Description**: Clean, centered login card with school institutional branding, username and password input fields with a toggleable show/hide password visibility icon, client-side validation via Zod, and clear error alerts for invalid credentials or rejected superuser accounts.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|                       [Insert Screenshot of Login Page]               |
|                                                                       |
|  Caption: Institutional Login Screen with CSRF & Role Verification   |
+-----------------------------------------------------------------------+
```

#### 2. Staff Invitation Acceptance Page (`/staff-invite/:token`)
- **Route Path**: `/staff-invite/:token`
- **Access Level**: Public with single-use cryptographic token
- **Screen Description**: Public account activation screen allowing newly onboarded staff to inspect their assigned employee ID and designation, set their account password, and establish their user account within the 24-hour token validity window.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|            [Insert Screenshot of Staff Invitation Acceptance Page]     |
|                                                                       |
|  Caption: 24-Hour Cryptographic Staff Account Activation Screen       |
+-----------------------------------------------------------------------+
```

#### 3. Student & Guardian Invite Acceptance Pages (`/student-invite/:token`, `/guardian-invite/:token`)
- **Route Path**: `/student-invite/:token`, `/guardian-invite/:token`
- **Access Level**: Public with single-use cryptographic token
- **Screen Description**: Stakeholder portal onboarding screens allowing newly admitted students and parents to activate credentials linked directly to their permanent student or guardian profiles.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|       [Insert Screenshot of Student/Guardian Invitation Page]          |
|                                                                       |
|  Caption: Secure Stakeholder Portal Account Provisioning Interface    |
+-----------------------------------------------------------------------+
```

---

### 9.2.2 Public Admissions & Verification Portals

#### 4. Public Admission Enquiry & Application Pages (`/admissions/enquiry`, `/admissions/apply`)
- **Route Path**: `/admissions/enquiry`, `/admissions/apply`
- **Access Level**: Public
- **Screen Description**: Responsive public intake forms allowing prospective parents to submit admission enquiries and formal multi-step admission applications, including applicant demographics, previous school records, parent contact details, and document uploads.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|         [Insert Screenshot of Public Admission Application Page]      |
|                                                                       |
|  Caption: Public Multi-Step Admission Intake & Application Portal     |
+-----------------------------------------------------------------------+
```

#### 5. Public Certificate Verification Portal (`/verify/:code`)
- **Route Path**: `/verify/:code`
- **Access Level**: Public
- **Screen Description**: Clean public attestation page displaying the verification status of issued student credentials (Transfer Certificates, Bonafide Certificates). Displays student name, admission number, certificate type, issuance date, and institutional digital verification stamp.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|         [Insert Screenshot of Public Certificate Verification Page]   |
|                                                                       |
|  Caption: Public QR Certificate Attestation & Verification Screen     |
+-----------------------------------------------------------------------+
```

---

### 9.2.3 Administrative & Core Governance Interfaces

#### 6. Institutional Overview Dashboard (`/`)
- **Route Path**: `/`
- **Access Level**: Authenticated Application Users
- **Screen Description**: Role-tailored administrative overview dashboard displaying real-time operational KPI cards (Total Active Students, Teaching Faculty Count, Daily Student Attendance Rate, Fee Collection Percentage), visual attendance distribution charts via Recharts, recent admission activity feeds, and quick navigation shortcuts.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|           [Insert Screenshot of Institutional Overview Dashboard]     |
|                                                                       |
|  Caption: Executive Dashboard with KPI Cards & Analytics Charts       |
+-----------------------------------------------------------------------+
```

#### 7. Institutional Settings Page (`/settings`)
- **Route Path**: `/settings`
- **Access Level**: School Admin, Admin
- **Screen Description**: Multi-tab configuration center managing the singleton School Profile (branding, address, logo uploads), 7-day weekly operating schedule (working vs non-working day toggles), automated identifier generation rules (admission numbers, employee IDs, roll-number sorting preferences), and certificate template designers with dynamic placeholder previews.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|            [Insert Screenshot of School Settings Management Page]     |
|                                                                       |
|  Caption: School Profile, Weekly Schedule & Template Configurations   |
+-----------------------------------------------------------------------+
```

#### 8. Academic Management Page (`/academics`)
- **Route Path**: `/academics`
- **Access Level**: School Admin, Admin, Principal
- **Screen Description**: Hierarchical management interface for academic sessions, non-overlapping terms, reusable class grades, academic class offerings, section divisions, and global subject catalogues with core versus elective curriculum allocations.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|           [Insert Screenshot of Academic Management Screen]           |
|                                                                       |
|  Caption: Academic Hierarchy, Class-Section Structure & Curriculum    |
+-----------------------------------------------------------------------+
```

---

### 9.2.4 Student & Family Management Screens

#### 9. Student Directory & Profile Dossier (`/students`, `/students/:id`)
- **Route Path**: `/students`, `/students/:id`, `/students/new`, `/students/:id/edit`
- **Access Level**: School Admin, Admin, Principal, Teacher
- **Screen Description**: Filterable student roster with full-text search by admission number and name, class/section dropdown filters, and status badges. The detailed dossier view (`/students/:id`) features a comprehensive student profile header, academic enrolment history table, confidential document vault with ReportLab PDF generation controls, and linked guardian cards.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|             [Insert Screenshot of Student Dossier View Page]          |
|                                                                       |
|  Caption: Student Information Dossier with Document Vault & History   |
+-----------------------------------------------------------------------+
```

#### 10. Guardian Management Directory & Details (`/guardians`, `/guardians/:id`)
- **Route Path**: `/guardians`, `/guardians/:id`
- **Access Level**: School Admin, Admin, Principal, Teacher
- **Screen Description**: Dedicated directory of parents and legal guardians showing primary mobile numbers, email addresses, and linked enrolled wards (siblings). The detail view allows designating primary legal contacts with atomic switching.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|            [Insert Screenshot of Guardian Management Directory]       |
|                                                                       |
|  Caption: Family Network, Sibling Mapping & Primary Contact Manager   |
+-----------------------------------------------------------------------+
```

---

### 9.2.5 Human Resources, Faculty & Operations Screens

#### 11. Staff Directory & Teacher Allocations (`/staff`, `/staff/:id`)
- **Route Path**: `/staff`, `/staff/new`, `/staff/:id`, `/staff/:id/edit`
- **Access Level**: School Admin, Admin, Principal
- **Screen Description**: Comprehensive employee directory categorized by teaching and non-teaching departments and designations. Features staff profile management, sequential employee ID allocation, single-click 24-hour invitation generation, and academic class/subject teacher allocation matrices.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|             [Insert Screenshot of Staff Directory Management]         |
|                                                                       |
|  Caption: Employee Directory, Onboarding Invitations & Assignments   |
+-----------------------------------------------------------------------+
```

#### 12. Daily Attendance Governance Screen (`/attendance`)
- **Route Path**: `/attendance`
- **Access Level**: School Admin, Admin, Principal, Teacher
- **Screen Description**: Tabbed attendance interface supporting daily student attendance rosters by class and section, staff attendance rosters, working-day validation alerts, declared holiday override prompts, and append-only attendance correction logs. Includes date-range percentage summaries and CSV exports.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|           [Insert Screenshot of Attendance Recording Interface]       |
|                                                                       |
|  Caption: Daily Attendance Register with Bulk Submit & Override Rules |
+-----------------------------------------------------------------------+
```

#### 13. Holidays & Leave Management (`/holidays`, `/leaves`)
- **Route Path**: `/holidays`, `/leaves`
- **Access Level**: School Admin, Admin, Principal, Staff, Teachers
- **Screen Description**: The Holidays page displays institutional holiday calendars, categories, and cross-year copying workflows. The Leaves page features an employee leave application form with live chargeable working-day calculations, quota balance progress bars, and an administrative approval queue.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|           [Insert Screenshot of Leaves & Quota Management Page]       |
|                                                                       |
|  Caption: Leave Applications, Quota Balance Ledger & Approval Queue   |
+-----------------------------------------------------------------------+
```

#### 14. Timetable Builder & Room Scheduling (`/timetables`)
- **Route Path**: `/timetables`
- **Access Level**: School Admin, Admin, Principal, Teacher, Student, Parent
- **Screen Description**: Interactive weekly timetable grid displaying daily period slots, assigned subjects, faculty, and room allocations. Implements real-time double-booking conflict alerts and supports print-friendly schedule exports.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|           [Insert Screenshot of Timetable Builder Interface]          |
|                                                                       |
|  Caption: Interactive Weekly Schedule Grid with Conflict Prevention   |
+-----------------------------------------------------------------------+
```

---

### 9.2.6 Pipeline, Transition & Financial Screens

#### 15. Admissions Management & Pipeline (`/admissions`, `/admissions/enquiries`, `/admissions/applications`)
- **Route Path**: `/admissions`, `/admissions/enquiries`, `/admissions/applications`, `/admissions/applications/:id`
- **Access Level**: School Admin, Admin
- **Screen Description**: End-to-end admissions pipeline dashboard tracking lead conversion funnels, enquiry queues, application reviews, document checklists, interview scores, class capacity utilization bars, and the atomic admission conversion button.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|           [Insert Screenshot of Admissions Pipeline Dashboard]        |
|                                                                       |
|  Caption: Admission Funnel, Capacity Tracker & Enrolment Conversion   |
+-----------------------------------------------------------------------+
```

#### 16. Academic Promotions & Transitions (`/promotions`, `/promotions/process`, `/promotions/history`)
- **Route Path**: `/promotions`, `/promotions/process`, `/promotions/history`
- **Access Level**: School Admin, Admin
- **Screen Description**: Year-end cohort transition workbench enabling class-wise student placement reviews (Promoted, Retained, Transferred Out, Withdrawn), preview of bulk roll-number reshuffling, atomic confirmation, and historical decision alteration audit trails.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|          [Insert Screenshot of Student Promotion Workbench]           |
|                                                                       |
|  Caption: End-of-Year Promotion Decisions & Roll Reshuffle Workbench  |
+-----------------------------------------------------------------------+
```

#### 17. Library Circulation & Cataloging (`/library`, `/my-library`)
- **Route Path**: `/library`, `/my-library`
- **Access Level**: School Admin, Admin, Librarian, Teacher, Student, Staff
- **Screen Description**: Comprehensive library catalogue searching books by ISBN, title, or author; tracking physical copy barcode inventories; managing check-out/check-in circulation desks; and computing overdue fines.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|           [Insert Screenshot of Library Circulation Management]       |
|                                                                       |
|  Caption: Book Cataloguing, Barcode Tracking & Circulation Desk       |
+-----------------------------------------------------------------------+
```

#### 18. Fees Management & Parent Payment Portal (`/fees`, `/portal/fees`)
- **Route Path**: `/fees`, `/portal/fees`
- **Access Level**: School Admin, Admin, Principal, Accountant, Guardian, Parent
- **Screen Description**: Administrative fee structure setup, invoice generation, payment receipting with partial payments, and parent billing portal with integrated mock payment gateway (`/mock-gateway/:order_id`).
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|            [Insert Screenshot of Fee Billing & Payments Page]         |
|                                                                       |
|  Caption: Fee Invoicing, Payment Collection & Mock Gateway Interface  |
+-----------------------------------------------------------------------+
```

#### 19. Examinations, Gradebook & Result Portals (`/exams`, `/teacher/exams`, `/portal/results`)
- **Route Path**: `/exams`, `/teacher/exams`, `/portal/results`
- **Access Level**: School Admin, Admin, Principal, Teacher, Student, Guardian
- **Screen Description**: Exam schedule configuration, teacher marks entry with validation constraints, section result publication controls, and student/parent report cards with GPA and grade conversions.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|         [Insert Screenshot of Examination Marks & Gradebook Page]     |
|                                                                       |
|  Caption: Teacher Marks Entry Grid, Gradebook & Student Report Cards  |
+-----------------------------------------------------------------------+
```

#### 20. Activity Logs & Regulatory Audit Trail (`/activity-logs`)
- **Route Path**: `/activity-logs`
- **Access Level**: School Admin, Admin
- **Screen Description**: Security audit console displaying an immutable log of system actions. Features filtering by actor, module, action verb, and date range, alongside a change diff modal showing field-level before/after JSON diffs with sensitive credentials redacted.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|            [Insert Screenshot of Activity Logs Audit Console]         |
|                                                                       |
|  Caption: Centralized Immutable Audit Console with Before/After Diffs |
+-----------------------------------------------------------------------+
```

#### 21. Cross-Module Operational Reporting (`/reports`, `/reports/:reportSlug`)
- **Route Path**: `/reports`, `/reports/:reportSlug`
- **Access Level**: School Admin, Admin, Principal, Accountant, Teacher
- **Screen Description**: Centralized analytics index aggregating institutional metrics across attendance, finances, student demographics, examination performance, and staff workloads, with dynamic filters and formula-injection-safe CSV export routines.
- **Visual Placeholder**:
```
+-----------------------------------------------------------------------+
|             [Insert Screenshot of Cross-Module Reporting Page]        |
|                                                                       |
|  Caption: Institutional Analytics Index & Filterable Export Tables   |
+-----------------------------------------------------------------------+
```
