"""
app/routes/teacher.py — Teacher dashboard, feedback, performance entry
"""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from datetime import date
from app.db import query
from app.routes.auth import role_required

teacher_bp = Blueprint('teacher', __name__)


@teacher_bp.route('/dashboard')
@role_required('teacher')
def dashboard():
    tid = session['reference_id']

    # Subjects taught by this teacher
    subjects = query(
        """SELECT s.Subject_ID, s.Subject_Name FROM Subject s
           JOIN Teacher_Subject ts ON s.Subject_ID = ts.Subject_ID
           WHERE ts.Teacher_ID = %s""",
        (tid,), fetchall=True
    )

    selected_subject_id = request.args.get('subject_id', type=int)
    if not selected_subject_id and subjects:
        selected_subject_id = subjects[0]['Subject_ID']

    class_overview = None
    student_table  = []
    alerts         = []

    if selected_subject_id:
        class_overview = query(
            """SELECT Class_Avg_Marks, Class_Avg_Effort, Student_Count
               FROM v_teacher_class_overview
               WHERE Teacher_ID = %s AND Subject_ID = %s""",
            (tid, selected_subject_id), fetchone=True
        )

        # Per-student effort-outcome table
        student_table = query(
            """SELECT s.Name AS Student_Name, s.Student_ID,
                      ROUND(COALESCE(AVG(el.Hours_Studied),0),1) AS Effort,
                      ROUND(COALESCE(AVG(p.Marks),0),1)          AS Outcome
               FROM Enrollment e
               JOIN Student s   ON e.Student_ID  = s.Student_ID
               LEFT JOIN Effort_Log  el ON el.Student_ID = s.Student_ID AND el.Subject_ID = %s
               LEFT JOIN Performance p  ON p.Student_ID  = s.Student_ID AND p.Subject_ID  = %s
               WHERE e.Subject_ID = %s AND e.Status = 'Active'
               GROUP BY s.Student_ID, s.Name
               ORDER BY s.Name""",
            (selected_subject_id, selected_subject_id, selected_subject_id),
            fetchall=True
        )

        # Build traffic-light gap status
        for row in student_table:
            effort  = float(row['Effort'] or 0)
            outcome = float(row['Outcome'] or 0)
            # Gap = outcome - (effort * 7)  [normalized]
            gap = outcome - (effort * 7)
            if outcome >= 75 and gap > -20:
                row['gap_status'] = 'green'
            elif outcome >= 55 or gap > -40:
                row['gap_status'] = 'yellow'
            else:
                row['gap_status'] = 'red'

        # Efficiency alerts
        for row in student_table:
            if row['gap_status'] == 'red':
                alerts.append({
                    'name':    row['Student_Name'],
                    'type':    'danger',
                    'message': f"High effort, low outcome — needs targeted support"
                    if float(row['Effort']) > 6 else "Low effort, dropping score"
                })

    selected_subject_name = next(
        (s['Subject_Name'] for s in subjects if s['Subject_ID'] == selected_subject_id), ''
    )

    return render_template('teacher/dashboard.html',
                           subjects=subjects,
                           selected_subject_id=selected_subject_id,
                           selected_subject_name=selected_subject_name,
                           class_overview=class_overview,
                           student_table=student_table,
                           alerts=alerts)


@teacher_bp.route('/feedback', methods=['GET', 'POST'])
@role_required('teacher')
def feedback():
    tid = session['reference_id']

    subjects = query(
        """SELECT s.Subject_ID, s.Subject_Name FROM Subject s
           JOIN Teacher_Subject ts ON s.Subject_ID = ts.Subject_ID
           WHERE ts.Teacher_ID = %s""",
        (tid,), fetchall=True
    )

    if request.method == 'POST':
        student_id  = request.form.get('student_id')
        subject_id  = request.form.get('subject_id')
        comments    = request.form.get('comments', '').strip()
        rating      = request.form.get('rating')
        fb_date     = request.form.get('date') or str(date.today())

        errors = []
        if not student_id: errors.append('Please select a student.')
        if not subject_id: errors.append('Please select a subject.')
        if not rating:     errors.append('Rating is required.')
        else:
            try:
                r = int(rating)
                if r < 1 or r > 5: errors.append('Rating must be between 1 and 5.')
            except ValueError:
                errors.append('Invalid rating.')

        if errors:
            for e in errors: flash(e, 'danger')
        else:
            try:
                query(
                    """INSERT INTO Feedback
                       (Student_ID, Teacher_ID, Subject_ID, Comments, Rating, Date)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (student_id, tid, subject_id, comments, rating, fb_date),
                    commit=True
                )
                flash('Feedback submitted successfully! ✅', 'success')
                return redirect(url_for('teacher.feedback'))
            except Exception as db_err:
                flash(f'Could not submit feedback: {str(db_err)[:120]}', 'danger')

    # Load students enrolled in teacher's subjects
    students = query(
        """SELECT DISTINCT s.Student_ID, s.Name FROM Student s
           JOIN Enrollment e ON s.Student_ID = e.Student_ID
           JOIN Teacher_Subject ts ON e.Subject_ID = ts.Subject_ID
           WHERE ts.Teacher_ID = %s AND e.Status = 'Active'
           ORDER BY s.Name""",
        (tid,), fetchall=True
    )
    past_feedback = query(
        """SELECT f.Comments, f.Rating, f.Date, s.Name AS Student_Name, sub.Subject_Name
           FROM Feedback f
           JOIN Student s ON f.Student_ID = s.Student_ID
           JOIN Subject sub ON f.Subject_ID = sub.Subject_ID
           WHERE f.Teacher_ID = %s ORDER BY f.Date DESC LIMIT 10""",
        (tid,), fetchall=True
    )
    today = str(date.today())
    return render_template('teacher/feedback.html',
                           subjects=subjects,
                           students=students,
                           past_feedback=past_feedback,
                           today=today)


@teacher_bp.route('/performance', methods=['GET', 'POST'])
@role_required('teacher')
def add_performance():
    tid = session['reference_id']

    subjects = query(
        """SELECT s.Subject_ID, s.Subject_Name FROM Subject s
           JOIN Teacher_Subject ts ON s.Subject_ID = ts.Subject_ID
           WHERE ts.Teacher_ID = %s""",
        (tid,), fetchall=True
    )
    students = query(
        """SELECT DISTINCT s.Student_ID, s.Name FROM Student s
           JOIN Enrollment e ON s.Student_ID = e.Student_ID
           JOIN Teacher_Subject ts ON e.Subject_ID = ts.Subject_ID
           WHERE ts.Teacher_ID = %s AND e.Status = 'Active'
           ORDER BY s.Name""",
        (tid,), fetchall=True
    )

    if request.method == 'POST':
        student_id = request.form.get('student_id')
        subject_id = request.form.get('subject_id')
        marks      = request.form.get('marks')
        exam_type  = request.form.get('exam_type')
        exam_date  = request.form.get('exam_date') or str(date.today())

        errors = []
        if not student_id: errors.append('Select a student.')
        if not subject_id: errors.append('Select a subject.')
        if not marks:      errors.append('Enter marks.')
        else:
            try:
                m = float(marks)
                if m < 0 or m > 100: errors.append('Marks must be 0–100.')
            except ValueError:
                errors.append('Invalid marks.')
        if not exam_type: errors.append('Select exam type.')

        if errors:
            for e in errors: flash(e, 'danger')
        else:
            query(
                """INSERT INTO Performance
                   (Student_ID, Subject_ID, Marks, Exam_Type, Exam_Date)
                   VALUES (%s,%s,%s,%s,%s)""",
                (student_id, subject_id, marks, exam_type, exam_date),
                commit=True
            )
            flash('Performance record added!', 'success')
            return redirect(url_for('teacher.add_performance'))

    today = str(date.today())
    return render_template('teacher/add_performance.html',
                           subjects=subjects, students=students, today=today)
