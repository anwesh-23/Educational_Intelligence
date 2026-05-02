-- ============================================================
-- Educational Intelligence System — MySQL Schema
-- Project: Effort-Outcome Gap Analyzer | DBMS Mini Project
-- ============================================================

DROP DATABASE IF EXISTS educational_intelligence;
CREATE DATABASE educational_intelligence CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE educational_intelligence;

-- ============================================================
-- CORE TABLES
-- ============================================================

CREATE TABLE Student (
    Student_ID   INT AUTO_INCREMENT PRIMARY KEY,
    Name         VARCHAR(100) NOT NULL,
    Department   VARCHAR(100) NOT NULL,
    Year         TINYINT      NOT NULL CHECK (Year BETWEEN 1 AND 5),
    Email        VARCHAR(150) UNIQUE NOT NULL,
    Phone        VARCHAR(15),
    Created_At   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE Teacher (
    Teacher_ID   INT AUTO_INCREMENT PRIMARY KEY,
    Name         VARCHAR(100) NOT NULL,
    Department   VARCHAR(100) NOT NULL,
    Email        VARCHAR(150) UNIQUE NOT NULL,
    Created_At   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE Subject (
    Subject_ID   INT AUTO_INCREMENT PRIMARY KEY,
    Subject_Name VARCHAR(150) NOT NULL,
    Credits      TINYINT NOT NULL CHECK (Credits BETWEEN 1 AND 6)
);

CREATE TABLE Teacher_Subject (
    Teacher_ID   INT NOT NULL,
    Subject_ID   INT NOT NULL,
    PRIMARY KEY (Teacher_ID, Subject_ID),
    FOREIGN KEY (Teacher_ID) REFERENCES Teacher(Teacher_ID) ON DELETE CASCADE,
    FOREIGN KEY (Subject_ID) REFERENCES Subject(Subject_ID)  ON DELETE CASCADE
);

CREATE TABLE Enrollment (
    Enrollment_ID INT AUTO_INCREMENT PRIMARY KEY,
    Student_ID    INT NOT NULL,
    Subject_ID    INT NOT NULL,
    Semester      VARCHAR(20) NOT NULL,
    Status        ENUM('Active','Completed','Dropped') DEFAULT 'Active',
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE CASCADE,
    FOREIGN KEY (Subject_ID) REFERENCES Subject(Subject_ID) ON DELETE CASCADE,
    UNIQUE KEY uq_enrollment (Student_ID, Subject_ID, Semester)
);

CREATE TABLE Performance (
    Performance_ID INT AUTO_INCREMENT PRIMARY KEY,
    Student_ID     INT NOT NULL,
    Subject_ID     INT NOT NULL,
    Marks          DECIMAL(5,2) NOT NULL CHECK (Marks BETWEEN 0 AND 100),
    Exam_Type      ENUM('Internal','Midterm','Final','Quiz') NOT NULL,
    Exam_Date      DATE NOT NULL,
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE CASCADE,
    FOREIGN KEY (Subject_ID) REFERENCES Subject(Subject_ID) ON DELETE CASCADE
);

CREATE TABLE Effort_Log (
    Log_ID          INT AUTO_INCREMENT PRIMARY KEY,
    Student_ID      INT NOT NULL,
    Subject_ID      INT NOT NULL,
    Date            DATE NOT NULL,
    Hours_Studied   DECIMAL(4,1) NOT NULL CHECK (Hours_Studied >= 0),
    Difficulty_Level ENUM('Easy','Moderate','Challenging','Hard','Extreme') NOT NULL,
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE CASCADE,
    FOREIGN KEY (Subject_ID) REFERENCES Subject(Subject_ID) ON DELETE CASCADE
);

CREATE TABLE Study_Session (
    Session_ID        INT AUTO_INCREMENT PRIMARY KEY,
    Student_ID        INT NOT NULL,
    Subject_ID        INT NOT NULL,
    Start_Time        DATETIME NOT NULL,
    End_Time          DATETIME NOT NULL,
    Focus_Level       TINYINT NOT NULL CHECK (Focus_Level BETWEEN 1 AND 10),
    Distraction_Count TINYINT DEFAULT 0 CHECK (Distraction_Count >= 0),
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE CASCADE,
    FOREIGN KEY (Subject_ID) REFERENCES Subject(Subject_ID) ON DELETE CASCADE,
    CHECK (End_Time > Start_Time)
);

CREATE TABLE Feedback (
    Feedback_ID INT AUTO_INCREMENT PRIMARY KEY,
    Student_ID  INT NOT NULL,
    Teacher_ID  INT NOT NULL,
    Subject_ID  INT NOT NULL,
    Comments    TEXT,
    Rating      TINYINT NOT NULL CHECK (Rating BETWEEN 1 AND 5),
    Date        DATE NOT NULL,
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE CASCADE,
    FOREIGN KEY (Teacher_ID) REFERENCES Teacher(Teacher_ID) ON DELETE CASCADE,
    FOREIGN KEY (Subject_ID) REFERENCES Subject(Subject_ID) ON DELETE CASCADE
);

CREATE TABLE Analytics_Report (
    Report_ID          INT AUTO_INCREMENT PRIMARY KEY,
    Student_ID         INT NOT NULL UNIQUE,
    Avg_Hours          DECIMAL(5,2) DEFAULT 0,
    Avg_Marks          DECIMAL(5,2) DEFAULT 0,
    Effort_Outcome_Gap DECIMAL(6,2) DEFAULT 0,
    Efficiency_Score   DECIMAL(5,2) DEFAULT 0,
    Last_Updated       TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (Student_ID) REFERENCES Student(Student_ID) ON DELETE CASCADE
);

-- Authentication table
CREATE TABLE Users (
    User_ID       INT AUTO_INCREMENT PRIMARY KEY,
    Email         VARCHAR(150) UNIQUE NOT NULL,
    Password_Hash VARCHAR(255) NOT NULL,
    Role          ENUM('student','teacher','admin') NOT NULL,
    Reference_ID  INT NOT NULL,
    Created_At    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- INDEXES
-- ============================================================
CREATE INDEX idx_effort_student   ON Effort_Log(Student_ID);
CREATE INDEX idx_effort_subject   ON Effort_Log(Subject_ID);
CREATE INDEX idx_effort_date      ON Effort_Log(Date);
CREATE INDEX idx_perf_student     ON Performance(Student_ID);
CREATE INDEX idx_perf_subject     ON Performance(Subject_ID);
CREATE INDEX idx_enroll_student   ON Enrollment(Student_ID);
CREATE INDEX idx_session_student  ON Study_Session(Student_ID);
CREATE INDEX idx_feedback_student ON Feedback(Student_ID);
CREATE INDEX idx_feedback_teacher ON Feedback(Teacher_ID);

-- ============================================================
-- VIEWS
-- ============================================================

-- View 1: Per-student effort-outcome summary (used in analytics)
CREATE OR REPLACE VIEW v_effort_outcome_summary AS
SELECT
    s.Student_ID,
    s.Name,
    s.Department,
    s.Year,
    ROUND(COALESCE(AVG(el.Hours_Studied), 0), 2)  AS Avg_Hours,
    ROUND(COALESCE(AVG(p.Marks), 0), 2)           AS Avg_Marks,
    ROUND(COALESCE(AVG(p.Marks), 0)
          - (COALESCE(AVG(el.Hours_Studied), 0) * 7), 2) AS Effort_Outcome_Gap,
    ROUND(
        LEAST(
            CASE
                WHEN COALESCE(AVG(el.Hours_Studied), 0) = 0 THEN 0
                ELSE (COALESCE(AVG(p.Marks), 0) / COALESCE(AVG(el.Hours_Studied), 0)) * 10
            END,
            100
        ), 2
    ) AS Efficiency_Score
FROM Student s
LEFT JOIN Effort_Log  el ON s.Student_ID = el.Student_ID
LEFT JOIN Performance p  ON s.Student_ID = p.Student_ID
GROUP BY s.Student_ID, s.Name, s.Department, s.Year;

-- View 2: Teacher class overview
CREATE OR REPLACE VIEW v_teacher_class_overview AS
SELECT
    t.Teacher_ID,
    t.Name              AS Teacher_Name,
    sub.Subject_ID,
    sub.Subject_Name,
    COUNT(DISTINCT e.Student_ID)                  AS Student_Count,
    ROUND(COALESCE(AVG(p.Marks), 0), 2)           AS Class_Avg_Marks,
    ROUND(COALESCE(AVG(el.Hours_Studied), 0), 2)  AS Class_Avg_Effort
FROM Teacher t
JOIN Teacher_Subject ts ON t.Teacher_ID   = ts.Teacher_ID
JOIN Subject sub         ON ts.Subject_ID  = sub.Subject_ID
LEFT JOIN Enrollment  e  ON sub.Subject_ID = e.Subject_ID
LEFT JOIN Performance p  ON e.Student_ID   = p.Student_ID  AND p.Subject_ID  = sub.Subject_ID
LEFT JOIN Effort_Log  el ON e.Student_ID   = el.Student_ID AND el.Subject_ID = sub.Subject_ID
GROUP BY t.Teacher_ID, t.Name, sub.Subject_ID, sub.Subject_Name;

-- View 3: Student enrollment with subject detail
CREATE OR REPLACE VIEW v_student_enrollment_detail AS
SELECT
    e.Enrollment_ID,
    s.Student_ID,
    s.Name             AS Student_Name,
    s.Department,
    sub.Subject_ID,
    sub.Subject_Name,
    sub.Credits,
    e.Semester,
    e.Status,
    ROUND(COALESCE(AVG(p.Marks), 0), 2)          AS Current_Marks,
    ROUND(COALESCE(AVG(el.Hours_Studied), 0), 2) AS Avg_Hours
FROM Enrollment e
JOIN Student  s   ON e.Student_ID  = s.Student_ID
JOIN Subject  sub ON e.Subject_ID  = sub.Subject_ID
LEFT JOIN Performance p  ON s.Student_ID = p.Student_ID  AND p.Subject_ID  = sub.Subject_ID
LEFT JOIN Effort_Log  el ON s.Student_ID = el.Student_ID AND el.Subject_ID = sub.Subject_ID
GROUP BY e.Enrollment_ID, s.Student_ID, s.Name, s.Department,
         sub.Subject_ID, sub.Subject_Name, sub.Credits, e.Semester, e.Status;

-- View 4: Weekly effort per student-subject
CREATE OR REPLACE VIEW v_weekly_effort AS
SELECT
    el.Student_ID,
    sub.Subject_Name,
    YEARWEEK(el.Date, 1)           AS Study_Week,
    ROUND(SUM(el.Hours_Studied), 2) AS Weekly_Hours,
    ROUND(AVG(p.Marks), 2)          AS Avg_Marks_That_Week
FROM Effort_Log el
JOIN Subject sub ON el.Subject_ID = sub.Subject_ID
LEFT JOIN Performance p ON el.Student_ID = p.Student_ID AND el.Subject_ID = p.Subject_ID
GROUP BY el.Student_ID, el.Subject_ID, sub.Subject_Name, YEARWEEK(el.Date, 1);

-- ============================================================
-- STORED PROCEDURE
-- ============================================================
DELIMITER //

CREATE PROCEDURE sp_calculate_efficiency(IN p_student_id INT)
BEGIN
    DECLARE v_avg_hours  DECIMAL(5,2) DEFAULT 0;
    DECLARE v_avg_marks  DECIMAL(5,2) DEFAULT 0;
    DECLARE v_gap        DECIMAL(6,2) DEFAULT 0;
    DECLARE v_efficiency DECIMAL(5,2) DEFAULT 0;

    SELECT COALESCE(AVG(Hours_Studied), 0) INTO v_avg_hours
    FROM Effort_Log WHERE Student_ID = p_student_id;

    SELECT COALESCE(AVG(Marks), 0) INTO v_avg_marks
    FROM Performance WHERE Student_ID = p_student_id;

    -- Gap: positive means marks > expected from effort (good); negative = underperforming
    SET v_gap = ROUND(v_avg_marks - (v_avg_hours * 7), 2);

    -- Efficiency = MIN( (Avg_Marks / Avg_Hours) * 10 , 100 ) — always 0 to 100
    IF v_avg_hours > 0 THEN
        SET v_efficiency = ROUND(LEAST((v_avg_marks / v_avg_hours) * 10, 100), 2);
    ELSE
        SET v_efficiency = 0;
    END IF;

    INSERT INTO Analytics_Report
        (Student_ID, Avg_Hours, Avg_Marks, Effort_Outcome_Gap, Efficiency_Score)
    VALUES
        (p_student_id, v_avg_hours, v_avg_marks, v_gap, v_efficiency)
    ON DUPLICATE KEY UPDATE
        Avg_Hours          = v_avg_hours,
        Avg_Marks          = v_avg_marks,
        Effort_Outcome_Gap = v_gap,
        Efficiency_Score   = v_efficiency;
END //

DELIMITER ;

-- ============================================================
-- TRIGGERS
-- ============================================================
DELIMITER //

CREATE TRIGGER trg_after_performance_insert
AFTER INSERT ON Performance
FOR EACH ROW
BEGIN
    CALL sp_calculate_efficiency(NEW.Student_ID);
END //

CREATE TRIGGER trg_after_effort_insert
AFTER INSERT ON Effort_Log
FOR EACH ROW
BEGIN
    CALL sp_calculate_efficiency(NEW.Student_ID);
END //

-- Trigger: validate Rating on Feedback insert
CREATE TRIGGER trg_before_feedback_insert
BEFORE INSERT ON Feedback
FOR EACH ROW
BEGIN
    IF NEW.Rating < 1 OR NEW.Rating > 5 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Rating must be between 1 and 5';
    END IF;
END //

DELIMITER ;

-- ============================================================
-- SEED DATA
-- ============================================================

INSERT INTO Student (Name, Department, Year, Email, Phone) VALUES
('Alice Smith',   'Computer Science', 3, 'alice@university.edu',   '9876543210'),
('Bob Johnson',   'Electronics',      2, 'bob@university.edu',     '9876543211'),
('Charlie Davis', 'Computer Science', 4, 'charlie@university.edu', '9876543212'),
('David Lee',     'Mechanical',       1, 'david@university.edu',   '9876543213'),
('Eva Green',     'Computer Science', 3, 'eva@university.edu',     '9876543214'),
('Frank Wilson',  'Electronics',      2, 'frank@university.edu',   '9876543215');

INSERT INTO Teacher (Name, Department, Email) VALUES
('Jane Doe',    'Computer Science', 'jane@university.edu'),
('Prof. Kumar', 'Mathematics',      'kumar@university.edu'),
('Dr. Patel',   'Electronics',      'patel@university.edu');

INSERT INTO Subject (Subject_Name, Credits) VALUES
('Data Structures & Algorithms', 4),
('Database Management Systems',  4),
('Web Technologies',             3),
('AI & Machine Learning',        4),
('Advanced Mathematics',         3),
('Digital Electronics',          3);

INSERT INTO Teacher_Subject VALUES
(1,1),(1,2),(1,3),(2,4),(2,5),(3,6);

INSERT INTO Enrollment (Student_ID, Subject_ID, Semester, Status) VALUES
(1,1,'2024-S1','Active'),(1,2,'2024-S1','Active'),(1,3,'2024-S1','Active'),
(2,1,'2024-S1','Active'),(2,6,'2024-S1','Active'),
(3,2,'2024-S1','Active'),(3,4,'2024-S1','Active'),
(4,5,'2024-S1','Active'),(4,6,'2024-S1','Active'),
(5,1,'2024-S1','Active'),(5,3,'2024-S1','Active'),(5,4,'2024-S1','Active'),
(6,1,'2024-S1','Active'),(6,2,'2024-S1','Active');

INSERT INTO Performance (Student_ID, Subject_ID, Marks, Exam_Type, Exam_Date) VALUES
(1,1,88,'Midterm','2024-03-15'),(1,2,75,'Midterm','2024-03-16'),(1,3,91,'Midterm','2024-03-17'),
(2,1,72,'Midterm','2024-03-15'),(2,6,65,'Midterm','2024-03-18'),
(3,2,60,'Midterm','2024-03-16'),(3,4,78,'Midterm','2024-03-19'),
(4,5,55,'Midterm','2024-03-20'),(4,6,70,'Midterm','2024-03-18'),
(5,1,92,'Midterm','2024-03-15'),(5,3,85,'Midterm','2024-03-17'),(5,4,80,'Midterm','2024-03-19'),
(6,1,68,'Midterm','2024-03-15'),(6,2,74,'Midterm','2024-03-16'),
(1,1,85,'Final','2024-05-10'),(1,2,78,'Final','2024-05-11'),
(5,1,94,'Final','2024-05-10'),(3,2,62,'Final','2024-05-11'),
(1,1,92,'Quiz','2024-02-10'),(5,1,96,'Quiz','2024-02-10');

INSERT INTO Effort_Log (Student_ID, Subject_ID, Date, Hours_Studied, Difficulty_Level) VALUES
(1,1,'2024-03-01',3.0,'Moderate'),(1,1,'2024-03-02',4.5,'Hard'),(1,1,'2024-03-03',2.0,'Easy'),
(1,2,'2024-03-01',2.5,'Moderate'),(1,2,'2024-03-04',3.0,'Challenging'),
(2,1,'2024-03-01',7.5,'Hard'),(2,1,'2024-03-02',6.0,'Hard'),
(3,2,'2024-03-01',10.5,'Extreme'),(3,4,'2024-03-02',5.0,'Hard'),
(4,5,'2024-03-01',6.0,'Challenging'),(4,6,'2024-03-02',4.0,'Moderate'),
(5,1,'2024-03-01',8.0,'Moderate'),(5,1,'2024-03-03',7.5,'Easy'),(5,4,'2024-03-02',6.0,'Challenging'),
(6,1,'2024-03-01',5.0,'Hard'),(6,2,'2024-03-03',4.0,'Moderate'),
(1,1,'2024-04-01',3.5,'Moderate'),(1,1,'2024-04-05',4.0,'Hard'),
(5,1,'2024-04-02',8.5,'Easy'),(3,2,'2024-04-10',9.0,'Extreme');

INSERT INTO Study_Session (Student_ID, Subject_ID, Start_Time, End_Time, Focus_Level, Distraction_Count) VALUES
(1,1,'2024-03-01 09:00:00','2024-03-01 12:00:00',8,2),
(1,2,'2024-03-02 14:00:00','2024-03-02 16:30:00',7,3),
(2,1,'2024-03-01 10:00:00','2024-03-01 17:30:00',6,5),
(3,2,'2024-03-01 08:00:00','2024-03-01 18:30:00',5,8),
(5,1,'2024-03-01 08:00:00','2024-03-01 16:00:00',9,1),
(5,4,'2024-03-03 19:00:00','2024-03-03 22:00:00',8,2),
(1,3,'2024-04-10 10:00:00','2024-04-10 13:00:00',9,1),
(6,1,'2024-04-01 18:00:00','2024-04-01 21:00:00',7,4);

INSERT INTO Feedback (Student_ID, Teacher_ID, Subject_ID, Comments, Rating, Date) VALUES
(1,1,1,'Alice is doing well but needs more practice on graph algorithms.',4,'2024-03-20'),
(2,1,1,'Bob struggles with time complexity analysis. Needs improvement.',3,'2024-03-20'),
(3,2,2,'Charlie needs to focus on normalization concepts.',3,'2024-03-21'),
(5,1,1,'Eva is an exceptional student. Consistently high performance!',5,'2024-03-20'),
(4,2,5,'David needs to revise calculus fundamentals urgently.',2,'2024-03-22'),
(6,1,2,'Frank shows improvement but needs consistent effort.',3,'2024-03-23');

-- NOTE: Users table is populated by init_db.py with bcrypt-hashed passwords

-- ============================================================
-- CHAPTER 3.1 — AGGREGATE FUNCTIONS, CONSTRAINTS & SET OPERATIONS
-- ============================================================

-- 3.1.A  Aggregate functions: total effort hours per student
-- Shows COUNT, SUM, AVG, MAX, MIN usage with GROUP BY and HAVING
/*
SELECT
    s.Name,
    s.Department,
    COUNT(el.Log_ID)                AS Total_Sessions,
    ROUND(SUM(el.Hours_Studied), 2) AS Total_Hours,
    ROUND(AVG(el.Hours_Studied), 2) AS Avg_Hours_Per_Session,
    MAX(el.Hours_Studied)           AS Max_Hours_In_One_Day,
    MIN(el.Hours_Studied)           AS Min_Hours_In_One_Day
FROM Student s
JOIN Effort_Log el ON s.Student_ID = el.Student_ID
GROUP BY s.Student_ID, s.Name, s.Department
HAVING SUM(el.Hours_Studied) > 5        -- HAVING filters aggregated groups
ORDER BY Total_Hours DESC;
*/

-- 3.1.B  SET Operation – UNION
-- Students who either have an effort log OR a performance record (or both)
/*
SELECT Student_ID, 'Has Effort Log' AS Source FROM Effort_Log
UNION
SELECT Student_ID, 'Has Performance' AS Source FROM Performance;
*/

-- 3.1.C  SET Operation – INTERSECT (students with BOTH effort logs AND performance records)
-- MySQL does not have native INTERSECT; simulated with INNER JOIN / IN subquery
/*
SELECT DISTINCT s.Student_ID, s.Name
FROM Student s
WHERE s.Student_ID IN (SELECT Student_ID FROM Effort_Log)
  AND s.Student_ID IN (SELECT Student_ID FROM Performance);
*/

-- 3.1.D  SET Operation – EXCEPT / MINUS
-- Students enrolled but who have NEVER submitted an effort log (at risk students)
/*
SELECT DISTINCT s.Student_ID, s.Name, s.Department
FROM Student s
JOIN Enrollment e ON s.Student_ID = e.Student_ID
WHERE s.Student_ID NOT IN (SELECT DISTINCT Student_ID FROM Effort_Log);
*/

-- ============================================================
-- CHAPTER 3.2 — SUBQUERIES, JOINS & VIEWS
-- ============================================================

-- 3.2.A  Correlated Subquery: students scoring above class average
/*
SELECT s.Name, p.Marks, sub.Subject_Name
FROM Performance p
JOIN Student s ON p.Student_ID = s.Student_ID
JOIN Subject sub ON p.Subject_ID = sub.Subject_ID
WHERE p.Marks > (
    SELECT AVG(p2.Marks)
    FROM Performance p2
    WHERE p2.Subject_ID = p.Subject_ID   -- correlated: compares per subject
);
*/

-- 3.2.B  Multi-table JOIN: full student report with effort, marks, feedback
/*
SELECT
    s.Name               AS Student,
    sub.Subject_Name,
    ROUND(AVG(el.Hours_Studied), 2) AS Avg_Effort_Hours,
    ROUND(AVG(p.Marks), 2)          AS Avg_Marks,
    f.Comments                       AS Teacher_Feedback,
    f.Rating
FROM Student s
JOIN Enrollment   e   ON s.Student_ID  = e.Student_ID
JOIN Subject      sub ON e.Subject_ID  = sub.Subject_ID
LEFT JOIN Effort_Log  el ON el.Student_ID = s.Student_ID AND el.Subject_ID = sub.Subject_ID
LEFT JOIN Performance  p ON  p.Student_ID = s.Student_ID AND  p.Subject_ID = sub.Subject_ID
LEFT JOIN Feedback     f ON  f.Student_ID = s.Student_ID AND  f.Subject_ID = sub.Subject_ID
WHERE e.Status = 'Active'
GROUP BY s.Student_ID, sub.Subject_ID, f.Comments, f.Rating
ORDER BY s.Name, sub.Subject_Name;
*/

-- 3.2.C  Nested subquery + EXISTS: teachers who have given at least one feedback
/*
SELECT t.Name, t.Department
FROM Teacher t
WHERE EXISTS (
    SELECT 1 FROM Feedback f WHERE f.Teacher_ID = t.Teacher_ID
);
*/

-- ============================================================
-- CHAPTER 3.3 — STORED FUNCTION, CURSORS & EXCEPTION HANDLING
-- ============================================================

-- Already present: Stored Procedure sp_calculate_efficiency (see above)
-- Already present: Triggers trg_after_performance_insert, trg_after_effort_insert

-- 3.3.A  STORED FUNCTION: fn_get_grade
-- Returns a letter grade for any marks value (used in reporting)
DELIMITER //
CREATE FUNCTION fn_get_grade(p_marks DECIMAL(5,2))
RETURNS VARCHAR(2)
DETERMINISTIC
BEGIN
    DECLARE v_grade VARCHAR(2);
    IF     p_marks >= 90 THEN SET v_grade = 'A+';
    ELSEIF p_marks >= 80 THEN SET v_grade = 'A';
    ELSEIF p_marks >= 70 THEN SET v_grade = 'B';
    ELSEIF p_marks >= 60 THEN SET v_grade = 'C';
    ELSEIF p_marks >= 50 THEN SET v_grade = 'D';
    ELSE                       SET v_grade = 'F';
    END IF;
    RETURN v_grade;
END //
DELIMITER ;

-- Usage: SELECT Name, Marks, fn_get_grade(Marks) AS Grade FROM Performance JOIN Student ...

-- 3.3.B  CURSOR + EXCEPTION HANDLING: sp_update_all_efficiency
-- Iterates over every student using a CURSOR and recalculates their analytics.
-- Demonstrates: CURSOR, OPEN, FETCH, CLOSE, DECLARE HANDLER (exception handling).
DELIMITER //
CREATE PROCEDURE sp_update_all_efficiency()
BEGIN
    -- Variable declarations (must come first)
    DECLARE v_student_id INT;
    DECLARE v_done       INT DEFAULT 0;
    DECLARE v_processed  INT DEFAULT 0;
    DECLARE v_errors     INT DEFAULT 0;

    -- CURSOR: iterates over every student in the system
    DECLARE cur_students CURSOR FOR
        SELECT Student_ID FROM Student ORDER BY Student_ID;

    -- EXCEPTION HANDLER: catches NOT FOUND (end of cursor) and other SQL errors
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_done = 1;
    DECLARE CONTINUE HANDLER FOR SQLEXCEPTION SET v_errors = v_errors + 1;

    OPEN cur_students;                      -- Open the cursor

    student_loop: LOOP
        FETCH cur_students INTO v_student_id;  -- Get next student

        IF v_done THEN                         -- No more rows: exit loop
            LEAVE student_loop;
        END IF;

        -- Call the efficiency stored procedure for this student
        CALL sp_calculate_efficiency(v_student_id);
        SET v_processed = v_processed + 1;
    END LOOP;

    CLOSE cur_students;                     -- Release cursor resources

    -- Report summary
    SELECT v_processed AS Students_Processed, v_errors AS Errors_Encountered;
END //
DELIMITER ;

-- Usage: CALL sp_update_all_efficiency();
-- This recalculates Analytics_Report for EVERY student in one call.

-- 3.3.C  Additional TRIGGER: validate effort hours before insert (BEFORE trigger)
DELIMITER //
CREATE TRIGGER trg_before_effort_insert
BEFORE INSERT ON Effort_Log
FOR EACH ROW
BEGIN
    -- Exception handling via SIGNAL: prevent unrealistic hours
    IF NEW.Hours_Studied > 18 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Hours_Studied cannot exceed 18 hours per day';
    END IF;
    -- Auto-correct difficulty level if hours are extreme
    IF NEW.Hours_Studied >= 10 AND NEW.Difficulty_Level = 'Easy' THEN
        SET NEW.Difficulty_Level = 'Challenging';
    END IF;
END //
DELIMITER ;

-- ============================================================
-- CHAPTER 4 — NORMALIZATION (1NF → 5NF) VERIFICATION QUERIES
-- ============================================================

-- 4.1  1NF: All attributes are atomic (no repeating groups)
-- Verify: every column holds a single value, no arrays or lists
-- PROOF: The Subject column is NOT stored as "DSA, DBMS" in one cell.
-- Instead, each enrollment is a separate row.
/*
SELECT e.Student_ID, sub.Subject_Name
FROM Enrollment e JOIN Subject sub ON e.Subject_ID = sub.Subject_ID
ORDER BY e.Student_ID;   -- Each student-subject pair is its own atomic row → 1NF ✔
*/

-- 4.1  2NF: No partial dependencies (every non-key attribute fully depends on the whole PK)
-- The Enrollment table PK is (Student_ID, Subject_ID, Semester).
-- Student.Name depends only on Student_ID (not Subject_ID) → moved to Student table → 2NF ✔
-- Subject.Subject_Name depends only on Subject_ID → moved to Subject table → 2NF ✔

-- 4.1  3NF: No transitive dependencies
-- Analytics_Report: Efficiency_Score depends on Avg_Hours & Avg_Marks, not directly on Student_ID.
-- This is allowed here because it is a COMPUTED/derived summary table (materialized for performance),
-- not a core data table. All core tables are in 3NF. ✔

-- 4.2  4NF: No multi-valued dependencies
-- A student can study many subjects AND have many effort logs.
-- These are stored in SEPARATE tables (Enrollment, Effort_Log) → no MVD → 4NF ✔
-- PROOF query: a student's subjects and effort logs are independent facts:
/*
SELECT s.Name, sub.Subject_Name, el.Date, el.Hours_Studied
FROM Student s
JOIN Enrollment  e  ON s.Student_ID = e.Student_ID
JOIN Subject     sub ON e.Subject_ID = sub.Subject_ID
JOIN Effort_Log  el  ON el.Student_ID = s.Student_ID AND el.Subject_ID = sub.Subject_ID
WHERE s.Student_ID = 1;   -- No MVD: effort is always tied to a specific subject → 4NF ✔
*/

-- 4.2  5NF (PJNF): No join dependencies beyond primary keys
-- Teacher_Subject (Teacher_ID, Subject_ID) is a pure junction/association table.
-- Lossless decomposition: JOIN Teacher ⋈ Teacher_Subject ⋈ Subject reconstructs original relation.
/*
SELECT t.Name AS Teacher, sub.Subject_Name
FROM Teacher t
JOIN Teacher_Subject ts ON t.Teacher_ID  = ts.Teacher_ID
JOIN Subject sub         ON ts.Subject_ID = sub.Subject_ID;   -- Lossless join → 5NF ✔
*/

-- ============================================================
-- CHAPTER 5 — CONCURRENCY CONTROL & RECOVERY MECHANISMS
-- ============================================================

-- 5.A  TRANSACTION with COMMIT: safe batch enrollment
-- Both inserts succeed together, or neither is saved.
/*
START TRANSACTION;
    INSERT INTO Enrollment (Student_ID, Subject_ID, Semester, Status)
    VALUES (1, 4, '2024-S2', 'Active');

    INSERT INTO Effort_Log (Student_ID, Subject_ID, Date, Hours_Studied, Difficulty_Level)
    VALUES (1, 4, CURDATE(), 2.0, 'Moderate');
COMMIT;   -- Both records persisted atomically
*/

-- 5.B  TRANSACTION with ROLLBACK: undo on error
/*
START TRANSACTION;
    UPDATE Performance SET Marks = 95 WHERE Student_ID = 1 AND Subject_ID = 1;
    -- Simulated error check:
    -- ROLLBACK;  -- Un-comment to undo the update completely
COMMIT;
*/

-- 5.C  SAVEPOINT: partial rollback within a transaction
/*
START TRANSACTION;

    SAVEPOINT sp_before_feedback;

    INSERT INTO Feedback (Student_ID, Teacher_ID, Subject_ID, Comments, Rating, Date)
    VALUES (2, 1, 1, 'Needs improvement in algorithms.', 3, CURDATE());

    -- If feedback is wrong, roll back only to the savepoint (keep earlier work)
    -- ROLLBACK TO SAVEPOINT sp_before_feedback;

    INSERT INTO Performance (Student_ID, Subject_ID, Marks, Exam_Type, Exam_Date)
    VALUES (2, 1, 78, 'Quiz', CURDATE());

COMMIT;   -- Everything after the savepoint is committed
*/

-- 5.D  LOCKING (Concurrency Control)
-- Prevents two teachers from updating the same student's record simultaneously
/*
START TRANSACTION;
    SELECT * FROM Analytics_Report WHERE Student_ID = 1 FOR UPDATE;  -- Exclusive row lock
    -- Safe to update: no other session can modify this row until COMMIT
    UPDATE Analytics_Report SET Efficiency_Score = 85.00 WHERE Student_ID = 1;
COMMIT;   -- Lock released automatically on COMMIT
*/

-- 5.E  READ-ONLY transaction (for consistent reporting snapshots)
/*
SET TRANSACTION READ ONLY;
START TRANSACTION;
    SELECT * FROM v_effort_outcome_summary;   -- Consistent snapshot, no dirty reads
COMMIT;
*/

