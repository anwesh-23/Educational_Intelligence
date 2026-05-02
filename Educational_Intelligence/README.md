# Educational Intelligence System

## Effort-Outcome Gap Analyzer

The **Educational Intelligence System** is a web-based platform designed to track student study habits, monitor academic performance, and calculate an "Effort-Outcome Gap" to determine student learning efficiency. It provides specialized dashboards for Students, Teachers, and Administrators.

---

## 🛠️ Technology Stack

### Frontend
*   **HTML5 / Jinja2:** Page structure and dynamic server-side rendering.
*   **Vanilla CSS:** Custom styling without heavy external frameworks.
*   **Vanilla JavaScript:** Client-side interactivity.
*   **Chart.js:** Data visualization for analytics dashboards.

### Backend
*   **Python 3 / Flask:** Core web framework and routing.
*   **Werkzeug:** WSGI web application utility.
*   **Bcrypt:** Cryptographic password hashing for security.
*   **Python-dotenv:** Environment variable management.

### Database
*   **MySQL 8.0+:** Relational database management system.
*   **MySQL-Connector-Python:** Python driver for MySQL.

---

## 🗄️ Database Schema & Tables

The system utilizes a fully normalized relational database schema named `educational_intelligence`.

### Core Entity Tables
1.  **`Student`**: Stores student profiles (Name, Department, Year, Email).
2.  **`Teacher`**: Stores teacher profiles.
3.  **`Subject`**: Stores course details and credit hours.
4.  **`Users`**: The central authentication table holding emails, bcrypt-hashed passwords, and user roles (`student`, `teacher`, `admin`). It links to `Student` or `Teacher` tables via a `Reference_ID`.

### Relationship & Transaction Tables
5.  **`Teacher_Subject`**: Maps which teachers teach which subjects.
6.  **`Enrollment`**: Tracks which students are actively enrolled in which subjects for a given semester.
7.  **`Performance`**: Records exam marks (Midterm, Final, Quiz) for students in specific subjects.
8.  **`Effort_Log`**: The core tracking table where students log their daily study hours and perceived difficulty level.
9.  **`Study_Session`**: Tracks detailed session metrics including start/end times, focus levels (1-10), and distraction counts.
10. **`Feedback`**: Stores qualitative feedback and ratings given by teachers to specific students.

### Analytics Tables
11. **`Analytics_Report`**: A highly optimized summary table storing the calculated `Avg_Hours`, `Avg_Marks`, `Effort_Outcome_Gap`, and `Efficiency_Score` for every student.

---

## ⚡ Advanced MySQL Operations Performed

Rather than relying entirely on the Python backend for data processing, this project leverages advanced MySQL engine features for performance and data integrity:

### 1. Stored Procedures
*   **`sp_calculate_efficiency(p_student_id)`**: A complex stored procedure that takes a student ID, aggregates all their total hours studied and average marks, calculates the mathematical Effort-Outcome Gap, and calculates an Efficiency Score percentage. It then executes an `INSERT ... ON DUPLICATE KEY UPDATE` statement to instantly update the `Analytics_Report` table.

### 2. Database Triggers (Automation)
The database automatically maintains the `Analytics_Report` table without backend intervention using triggers:
*   **`trg_after_performance_insert`**: Every time a teacher inserts new marks into the `Performance` table, this trigger automatically calls `sp_calculate_efficiency` to recalculate that student's analytics in real-time.
*   **`trg_after_effort_insert`**: Every time a student logs new study hours, this trigger recalculates their analytics.
*   **`trg_before_feedback_insert`**: Acts as a data validation constraint, blocking any INSERT into the Feedback table if the rating is not between 1 and 5.

### 3. Virtual Views (Data Aggregation)
To simplify complex backend queries, the database provides pre-compiled Views:
*   **`v_effort_outcome_summary`**: Joins Student, Effort_Log, and Performance tables to provide a clean summary of effort vs. outcome.
*   **`v_teacher_class_overview`**: Groups enrollment, performance, and effort data by teacher and subject, giving teachers an instant look at their class average marks and study hours.
*   **`v_student_enrollment_detail`**: A comprehensive join showing a student's current status and performance per enrolled subject.
*   **`v_weekly_effort`**: Aggregates study hours using MySQL's `YEARWEEK()` function to show time-series trends.

### 4. Referential Integrity
*   Extensive use of **`FOREIGN KEY ... ON DELETE CASCADE`**. If a student or subject is deleted, all associated performance records, effort logs, and enrollments are automatically cleaned up to prevent orphaned data.
*   Use of **`CHECK` constraints** at the database level (e.g., ensuring study hours cannot be negative, and focus levels must be exactly between 1 and 10).

---

## 🚀 How to Run Locally

1. Ensure MySQL Server is running.
2. Configure `.env` with your `DB_PASSWORD`.
3. Run `python init_db.py` to build the schema, stored procedures, triggers, and seed data.
4. Run `python run.py` to start the Flask web server.
5. Open `http://localhost:5000` in your browser.
