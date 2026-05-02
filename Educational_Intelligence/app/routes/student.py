"""
app/routes/student.py — Student dashboard, effort log, study session, performance
"""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from datetime import date
from app.db import query
from app.routes.auth import login_required, role_required

student_bp = Blueprint('student', __name__)


@student_bp.route('/dashboard')
@role_required('student')
def dashboard():
    sid = session['reference_id']

    # Summary stats
    report = query(
        "SELECT * FROM Analytics_Report WHERE Student_ID = %s", (sid,), fetchone=True
    )
    enrolled_count = query(
        "SELECT COUNT(*) AS cnt FROM Enrollment WHERE Student_ID = %s AND Status='Active'",
        (sid,), fetchone=True
    )
    recent_logs = query(
        """SELECT el.Date, el.Hours_Studied, el.Difficulty_Level, s.Subject_Name
           FROM Effort_Log el JOIN Subject s ON el.Subject_ID = s.Subject_ID
           WHERE el.Student_ID = %s ORDER BY el.Date DESC LIMIT 5""",
        (sid,), fetchall=True
    )
    recent_perf = query(
        """SELECT p.Marks, p.Exam_Type, p.Exam_Date, s.Subject_Name
           FROM Performance p JOIN Subject s ON p.Subject_ID = s.Subject_ID
           WHERE p.Student_ID = %s ORDER BY p.Exam_Date DESC LIMIT 5""",
        (sid,), fetchall=True
    )
    feedback_list = query(
        """SELECT f.Comments, f.Rating, f.Date, t.Name AS Teacher_Name, sub.Subject_Name
           FROM Feedback f
           JOIN Teacher t ON f.Teacher_ID = t.Teacher_ID
           JOIN Subject sub ON f.Subject_ID = sub.Subject_ID
           WHERE f.Student_ID = %s ORDER BY f.Date DESC LIMIT 3""",
        (sid,), fetchall=True
    )
    return render_template('student/dashboard.html',
                           report=report,
                           enrolled_count=enrolled_count['cnt'] if enrolled_count else 0,
                           recent_logs=recent_logs,
                           recent_perf=recent_perf,
                           feedback_list=feedback_list)


@student_bp.route('/effort', methods=['GET', 'POST'])
@role_required('student')
def effort_log():
    sid = session['reference_id']
    subjects = query(
        """SELECT s.Subject_ID, s.Subject_Name FROM Subject s
           JOIN Enrollment e ON s.Subject_ID = e.Subject_ID
           WHERE e.Student_ID = %s AND e.Status = 'Active'""",
        (sid,), fetchall=True
    )

    if request.method == 'POST':
        subject_id   = request.form.get('subject_id')
        hours        = request.form.get('hours_studied')
        difficulty   = request.form.get('difficulty_level')
        log_date     = request.form.get('date') or str(date.today())

        errors = []
        if not subject_id: errors.append('Please select a subject.')
        if not hours:       errors.append('Please enter hours studied.')
        else:
            try:
                h = float(hours)
                if h < 0 or h > 24: errors.append('Hours must be between 0 and 24.')
            except ValueError:
                errors.append('Invalid hours value.')
        if not difficulty: errors.append('Please select a difficulty level.')

        if errors:
            for e in errors: flash(e, 'danger')
        else:
            query(
                """INSERT INTO Effort_Log
                   (Student_ID, Subject_ID, Date, Hours_Studied, Difficulty_Level)
                   VALUES (%s,%s,%s,%s,%s)""",
                (sid, subject_id, log_date, hours, difficulty),
                commit=True
            )
            flash('Effort logged successfully!', 'success')
            return redirect(url_for('student.effort_log'))

    today = str(date.today())
    return render_template('student/effort_log.html', subjects=subjects, today=today)


@student_bp.route('/session', methods=['GET', 'POST'])
@role_required('student')
def study_session():
    sid = session['reference_id']
    subjects = query(
        """SELECT s.Subject_ID, s.Subject_Name FROM Subject s
           JOIN Enrollment e ON s.Subject_ID = e.Subject_ID
           WHERE e.Student_ID = %s AND e.Status = 'Active'""",
        (sid,), fetchall=True
    )

    if request.method == 'POST':
        subject_id    = request.form.get('subject_id')
        start_time    = request.form.get('start_time')
        end_time      = request.form.get('end_time')
        focus_level   = request.form.get('focus_level')
        distractions  = request.form.get('distraction_count', 0)

        errors = []
        if not subject_id:  errors.append('Please select a subject.')
        if not start_time:  errors.append('Start time is required.')
        if not end_time:    errors.append('End time is required.')
        if not focus_level: errors.append('Focus level is required.')
        else:
            try:
                fl = int(focus_level)
                if fl < 1 or fl > 10: errors.append('Focus level must be 1–10.')
            except ValueError:
                errors.append('Invalid focus level.')

        # Validate end > start BEFORE hitting the DB CHECK constraint
        if start_time and end_time:
            from datetime import datetime
            try:
                st = datetime.strptime(start_time, '%Y-%m-%dT%H:%M')
                et = datetime.strptime(end_time,   '%Y-%m-%dT%H:%M')
                if et <= st:
                    errors.append('End time must be after start time. Please check your session times.')
            except ValueError:
                errors.append('Invalid date/time format. Please use the date-time picker.')

        # Validate distraction count
        try:
            dist = int(distractions)
            if dist < 0: errors.append('Distraction count cannot be negative.')
        except (ValueError, TypeError):
            dist = 0

        if errors:
            for e in errors: flash(e, 'danger')
        else:
            try:
                query(
                    """INSERT INTO Study_Session
                       (Student_ID, Subject_ID, Start_Time, End_Time, Focus_Level, Distraction_Count)
                       VALUES (%s,%s,%s,%s,%s,%s)""",
                    (sid, subject_id, start_time, end_time, focus_level, dist),
                    commit=True
                )
                flash('Study session recorded successfully! ✅', 'success')
                return redirect(url_for('student.study_session'))
            except Exception as db_err:
                flash(f'Could not save session: {str(db_err)[:120]}', 'danger')

    sessions = query(
        """SELECT ss.Start_Time, ss.End_Time, ss.Focus_Level, ss.Distraction_Count,
                  sub.Subject_Name,
                  ROUND(TIMESTAMPDIFF(MINUTE, ss.Start_Time, ss.End_Time)/60.0, 1) AS Duration_Hrs
           FROM Study_Session ss JOIN Subject sub ON ss.Subject_ID = sub.Subject_ID
           WHERE ss.Student_ID = %s ORDER BY ss.Start_Time DESC LIMIT 10""",
        (sid,), fetchall=True
    )
    return render_template('student/study_session.html', subjects=subjects, sessions=sessions)


@student_bp.route('/performance')
@role_required('student')
def performance():
    sid = session['reference_id']
    perf_data = query(
        """SELECT p.Performance_ID, p.Marks, p.Exam_Type, p.Exam_Date,
                  sub.Subject_Name
           FROM Performance p
           JOIN Subject sub ON p.Subject_ID = sub.Subject_ID
           WHERE p.Student_ID = %s ORDER BY p.Exam_Date DESC""",
        (sid,), fetchall=True
    )
    subject_avgs = query(
        """SELECT sub.Subject_Name,
                  ROUND(AVG(p.Marks), 2) AS Avg_Marks,
                  MAX(p.Marks) AS Max_Marks,
                  MIN(p.Marks) AS Min_Marks,
                  COUNT(*) AS Exam_Count
           FROM Performance p
           JOIN Subject sub ON p.Subject_ID = sub.Subject_ID
           WHERE p.Student_ID = %s
           GROUP BY p.Subject_ID, sub.Subject_Name""",
        (sid,), fetchall=True
    )
    return render_template('student/performance.html',
                           perf_data=perf_data,
                           subject_avgs=subject_avgs)
