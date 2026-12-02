# CHAPTER 5: SYSTEM PLANNING & FEASIBILITY STUDY

## 5.1 Technical Feasibility

The technical feasibility study evaluates whether the chosen hardware, software, and networking technologies can support the project's functional and non-functional requirements within practical institutional constraints.

### 5.1.1 Evaluation of the Technology Stack
1. **Python 3.13 & Django 6.1**:
   - Python is renowned for its readability, robust standard libraries, and enterprise reliability.
   - Django 6.1 provides an established Object-Relational Mapping (ORM) layer, transactional migration engine, native CSRF protection, and robust security middleware.
   - Django REST Framework (DRF 3.15) provides high-speed serialization, schema introspection, and flexible authentication hooks.
2. **PostgreSQL 18 Relational Engine**:
   - PostgreSQL provides rock-solid ACID compliance, concurrency-safe row-level locking (`select_for_update()`), partial conditional unique constraints, and high-performance JSONB querying.
3. **React 19 & Vite**:
   - React 19 provides declarative component rendering, high-efficiency virtual DOM reconciliation, and seamless single-page application interactivity.
   - Vite delivers near-instantaneous Hot Module Replacement (HMR) and optimized Rollup production builds.
   - Tailwind CSS 4 provides a modern utility-first design system with zero runtime overhead.
   - TanStack Query 5 simplifies server-state management with automatic cache invalidation and background refetching.
4. **Pure-Python PDF Generation (ReportLab & xhtml2pdf)**:
   - Eliminates heavy external headless browser dependencies (like Puppeteer or Chromium), allowing dynamic PDF certificates and fee receipts to be generated directly on modest server hardware.

### 5.1.2 Hardware and Development Environment Feasibility
- **Developer Workstations**: The entire stack runs comfortably on modest developer machines (e.g., 8 GB RAM, dual-core CPU, Windows or Linux OS).
- **Target Institutional Server**: A standard entry-level on-premise server or cloud virtual machine (4 vCPU, 8 GB RAM, 100 GB SSD storage) is fully adequate to host the backend API, PostgreSQL database, and static frontend assets for up to 5,000 active students.

### 5.1.3 Conclusion on Technical Feasibility
The technical architecture demonstrates **high feasibility**. It relies entirely on mature, well-documented, open-source technologies with extensive community support, eliminating proprietary lock-in risks.

---

## 5.2 Operational Feasibility

Operational feasibility examines how well the software solves user problems, aligns with institutional workflows, and fits into the daily routines of diverse educational stakeholders.

### 5.2.1 Stakeholder Alignment & Usability
1. **School Administrators**:
   - Automates labor-intensive processes: admission number generation, roll number sorting, end-of-year class promotions, and timetable scheduling.
   - Centralized dashboards provide instant institutional visibility over enrolment counts, attendance rates, fee collection figures, and staff allocations.
2. **Faculty & Teaching Staff**:
   - Intuitive, single-click daily attendance marking eliminates manual paper register roll-calls.
   - Scoped examination gradebook views allow teachers to submit and review marks only for their assigned subjects and classes.
   - Streamlined leave application workflows provide instant feedback on remaining quota balances and transparent approval tracking.
3. **Accountants & Office Clerks**:
   - Automated fee structure assignment and invoice generation prevent billing oversights.
   - Instant receipt generation and partial payment tracking reduce fee reconciliation disputes with parents.
4. **Parents & Guardians**:
   - Transparent access to student attendance, timetables, fee invoices, payment receipts, exam report cards, and official school announcements.
   - Multi-student linking allows parents with multiple enrolled children to manage all wards from a single unified portal.
5. **Students & Alumni**:
   - Direct access to daily class schedules, published examination results, library borrowings, and digital verifiable certificates.

### 5.2.2 Training and Change Management
- The interface adheres to modern SaaS design patterns with consistent navigation, breadcrumbs, search filters, and responsive tables.
- Administrative workflows incorporate confirmation modals and explanatory validation messages, minimizing training overhead for non-technical office staff.

### 5.2.3 Conclusion on Operational Feasibility
The system exhibits **exceptional operational feasibility**. It directly mirrors established school governance structures while removing administrative friction through intelligent automation.

---

## 5.3 Economic Feasibility

Economic feasibility analyzes the development costs, deployment expenses, operational overhead, and long-term financial benefits of the software.

### 5.3.1 Cost Analysis

| Cost Category | Open-Source ERP System (Proposed) | Commercial SaaS ERP Alternative |
| :--- | :--- | :--- |
| **Software Licensing** | **$0 / Free** (Open-source MIT / BSD libraries) | $2 to $5 per student / month ($12,000 – $30,000/yr for 500 students) |
| **Database Licensing** | **$0 / Free** (PostgreSQL 18 open-source) | Often bundled into recurring subscription or enterprise SQL fees |
| **Server Infrastructure**| Dedicated entry-level server or low-cost cloud VM ($20–$50/mo) | Mandatory ongoing proprietary cloud subscription |
| **User Seat Licenses** | **Unlimited** (no per-user or per-role fees) | Restricted tiers based on administrator or teacher seat counts |
| **Customization Costs** | In-house / developer customized via modular Django code | High professional service charges for proprietary modifications |
| **Data Migration & Lock-In** | Total data ownership; standard PostgreSQL dumps | High vendor lock-in; proprietary export formats |

### 5.3.2 Tangible and Intangible Benefits
1. **Direct Cost Savings**: Eliminates thousands of dollars in annual recurring software subscriptions by utilizing an open-source, self-hosted modular monolithic architecture.
2. **Paperless Administrative Savings**: Drastically reduces physical paper and printing costs for attendance registers, admission forms, fee receipts, report cards, and transfer certificates.
3. **Staff Time Savings**: Eliminates dozens of administrative hours spent manually sorting roll numbers, recalculating leave balances, generating fee receipts, and collating attendance statistics.
4. **Data Sovereignty**: Complete ownership and on-premise control over sensitive student records, financial transactions, and academic marks without third-party vendor access.

### 5.3.3 Conclusion on Economic Feasibility
The economic evaluation demonstrates **overwhelming economic feasibility**. The proposed system delivers enterprise-grade school management capabilities at a fraction of the cost of commercial alternatives while ensuring total institutional data sovereignty.
