import mysql.connector, os
from dotenv import load_dotenv
load_dotenv()
conn = mysql.connector.connect(
    host=os.getenv('DB_HOST'), port=int(os.getenv('DB_PORT', 3306)),
    user=os.getenv('DB_USER'), password=os.getenv('DB_PASSWORD'),
    database=os.getenv('DB_NAME')
)
cur = conn.cursor()

# --- Stored Function ---
cur.execute("DROP FUNCTION IF EXISTS fn_get_grade")
conn.commit()
fn_sql = (
    "CREATE FUNCTION fn_get_grade(p_marks DECIMAL(5,2)) "
    "RETURNS VARCHAR(2) DETERMINISTIC "
    "BEGIN "
    "DECLARE v_grade VARCHAR(2); "
    "IF p_marks >= 90 THEN SET v_grade = 'A+'; "
    "ELSEIF p_marks >= 80 THEN SET v_grade = 'A'; "
    "ELSEIF p_marks >= 70 THEN SET v_grade = 'B'; "
    "ELSEIF p_marks >= 60 THEN SET v_grade = 'C'; "
    "ELSEIF p_marks >= 50 THEN SET v_grade = 'D'; "
    "ELSE SET v_grade = 'F'; "
    "END IF; "
    "RETURN v_grade; "
    "END"
)
cur.execute(fn_sql)
conn.commit()
print("fn_get_grade created OK")

cur.execute("SELECT fn_get_grade(88), fn_get_grade(72), fn_get_grade(45)")
print("Grade test (88,72,45):", cur.fetchone())

# --- Cursor Procedure ---
cur.execute("DROP PROCEDURE IF EXISTS sp_update_all_efficiency")
conn.commit()
proc_sql = (
    "CREATE PROCEDURE sp_update_all_efficiency() "
    "BEGIN "
    "DECLARE v_student_id INT; "
    "DECLARE v_done INT DEFAULT 0; "
    "DECLARE v_processed INT DEFAULT 0; "
    "DECLARE v_errors INT DEFAULT 0; "
    "DECLARE cur_students CURSOR FOR SELECT Student_ID FROM Student ORDER BY Student_ID; "
    "DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_done = 1; "
    "DECLARE CONTINUE HANDLER FOR SQLEXCEPTION SET v_errors = v_errors + 1; "
    "OPEN cur_students; "
    "student_loop: LOOP "
    "FETCH cur_students INTO v_student_id; "
    "IF v_done THEN LEAVE student_loop; END IF; "
    "CALL sp_calculate_efficiency(v_student_id); "
    "SET v_processed = v_processed + 1; "
    "END LOOP; "
    "CLOSE cur_students; "
    "SELECT v_processed AS Students_Processed, v_errors AS Errors_Encountered; "
    "END"
)
cur.execute(proc_sql)
conn.commit()
print("sp_update_all_efficiency created OK")

# --- Before Effort Trigger ---
cur.execute("DROP TRIGGER IF EXISTS trg_before_effort_insert")
conn.commit()
trig_sql = (
    "CREATE TRIGGER trg_before_effort_insert "
    "BEFORE INSERT ON Effort_Log "
    "FOR EACH ROW "
    "BEGIN "
    "IF NEW.Hours_Studied > 18 THEN "
    "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Hours_Studied cannot exceed 18 hours per day'; "
    "END IF; "
    "IF NEW.Hours_Studied >= 10 AND NEW.Difficulty_Level = 'Easy' THEN "
    "SET NEW.Difficulty_Level = 'Challenging'; "
    "END IF; "
    "END"
)
cur.execute(trig_sql)
conn.commit()
print("trg_before_effort_insert created OK")

# Run the cursor procedure
cur.callproc("sp_update_all_efficiency")
for result in cur.stored_results():
    print("Cursor proc result:", result.fetchall())

cur.close()
conn.close()
print("All done!")
