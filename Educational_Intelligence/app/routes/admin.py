"""
app/routes/admin.py — Admin dashboard
"""
from flask import Blueprint, render_template, session
from app.db import query
from app.routes.auth import role_required

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/')
@admin_bp.route('/dashboard')
@role_required('admin')
def dashboard():
    students = query("SELECT * FROM Student ORDER BY Name", fetchall=True)
    teachers = query("SELECT * FROM Teacher ORDER BY Name", fetchall=True)
    subjects = query("SELECT * FROM Subject ORDER BY Subject_Name", fetchall=True)
    users    = query("SELECT User_ID, Email, Role, Created_At FROM Users ORDER BY Role", fetchall=True)
    stats = {
        'students': query("SELECT COUNT(*) AS c FROM Student", fetchone=True)['c'],
        'teachers': query("SELECT COUNT(*) AS c FROM Teacher", fetchone=True)['c'],
        'subjects': query("SELECT COUNT(*) AS c FROM Subject", fetchone=True)['c'],
        'enrollments': query("SELECT COUNT(*) AS c FROM Enrollment WHERE Status='Active'", fetchone=True)['c'],
        'effort_logs': query("SELECT COUNT(*) AS c FROM Effort_Log", fetchone=True)['c'],
        'performance_records': query("SELECT COUNT(*) AS c FROM Performance", fetchone=True)['c'],
    }
    return render_template('admin/dashboard.html',
                           students=students,
                           teachers=teachers,
                           subjects=subjects,
                           users=users,
                           stats=stats)
