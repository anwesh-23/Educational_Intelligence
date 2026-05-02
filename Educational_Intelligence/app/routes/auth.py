"""
app/routes/auth.py — Authentication: Login / Logout / Register
"""
from flask import (Blueprint, render_template, request,
                   redirect, url_for, session, flash)
import bcrypt
from app.db import query

auth_bp = Blueprint('auth', __name__)


def login_required(f):
    """Decorator: redirect to login if not authenticated."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    """Decorator: ensure user has one of the given roles."""
    from functools import wraps
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to continue.', 'warning')
                return redirect(url_for('auth.login'))
            if session.get('role') not in roles:
                flash('Access denied.', 'danger')
                return redirect(url_for('main.index'))
            return f(*args, **kwargs)
        return decorated
    return decorator


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return _redirect_by_role(session['role'])

    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').encode()

        if not email or not password:
            flash('Email and password are required.', 'danger')
            return render_template('login.html')

        user = query(
            "SELECT * FROM Users WHERE Email = %s",
            (email,), fetchone=True
        )

        if user and bcrypt.checkpw(password, user['Password_Hash'].encode()):
            session.clear()
            session['user_id']      = user['User_ID']
            session['email']        = user['Email']
            session['role']         = user['Role']
            session['reference_id'] = user['Reference_ID']

            # Load display name
            if user['Role'] == 'student':
                s = query("SELECT Name FROM Student WHERE Student_ID = %s",
                          (user['Reference_ID'],), fetchone=True)
                session['name'] = s['Name'] if s else email
            elif user['Role'] == 'teacher':
                t = query("SELECT Name FROM Teacher WHERE Teacher_ID = %s",
                          (user['Reference_ID'],), fetchone=True)
                session['name'] = t['Name'] if t else email
            else:
                session['name'] = 'Administrator'

            flash(f"Welcome back, {session['name']}!", 'success')
            return _redirect_by_role(user['Role'])
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    name = session.get('name', 'User')
    session.clear()
    flash(f'Goodbye, {name}! You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Student self-registration: creates Student + Users + Enrollment rows."""
    if 'user_id' in session:
        return _redirect_by_role(session['role'])

    # Always fetch subjects for the form
    subjects = query(
        "SELECT Subject_ID, Subject_Name FROM Subject ORDER BY Subject_Name",
        fetchall=True
    )

    if request.method == 'GET':
        return render_template('register.html', subjects=subjects, form_data=None)

    # ── POST: collect and validate ──────────────────────────────────────────
    name       = request.form.get('name', '').strip()
    department = request.form.get('department', '').strip()
    year       = request.form.get('year', '').strip()
    phone      = request.form.get('phone', '').strip() or None
    email      = request.form.get('email', '').strip().lower()
    password   = request.form.get('password', '')
    confirm    = request.form.get('confirm_password', '')
    sub_ids    = request.form.getlist('subjects')  # list of Subject_ID strings

    form_data  = request.form  # preserve for re-rendering on error
    errors     = []

    if not name:             errors.append('Full name is required.')
    if not department:       errors.append('Department is required.')
    if not year or not year.isdigit() or int(year) not in range(1, 5):
        errors.append('Please select a valid year (1–4).')
    if not email:            errors.append('Email address is required.')
    if len(password) < 6:   errors.append('Password must be at least 6 characters.')
    if password != confirm:  errors.append('Passwords do not match.')
    if not sub_ids:          errors.append('Please select at least one subject.')

    if errors:
        for e in errors:
            flash(e, 'danger')
        return render_template('register.html', subjects=subjects, form_data=form_data)

    # Check email not already taken
    existing = query("SELECT User_ID FROM Users WHERE Email = %s", (email,), fetchone=True)
    if existing:
        flash('An account with this email already exists. Please sign in.', 'warning')
        return render_template('register.html', subjects=subjects, form_data=form_data)

    # ── Insert Student row ──────────────────────────────────────────────────
    student_id = query(
        """INSERT INTO Student (Name, Department, Year, Email, Phone)
           VALUES (%s, %s, %s, %s, %s)""",
        (name, department, int(year), email, phone),
        commit=True
    )
    if not student_id:
        flash('Failed to create student profile. Please try again.', 'danger')
        return render_template('register.html', subjects=subjects, form_data=form_data)

    # ── Insert Users row with bcrypt-hashed password ────────────────────────
    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    query(
        """INSERT INTO Users (Email, Password_Hash, Role, Reference_ID)
           VALUES (%s, %s, 'student', %s)""",
        (email, pw_hash, student_id),
        commit=True
    )

    # ── Enroll in selected subjects ─────────────────────────────────────────
    for sid in sub_ids:
        try:
            query(
                """INSERT IGNORE INTO Enrollment
                   (Student_ID, Subject_ID, Semester, Status)
                   VALUES (%s, %s, '2024-S1', 'Active')""",
                (student_id, int(sid)),
                commit=True
            )
        except Exception:
            pass  # skip duplicates silently

    flash(f'Account created successfully! Welcome, {name}. Please log in.', 'success')
    return redirect(url_for('auth.login'))


def _redirect_by_role(role: str):
    routes = {
        'student': 'student.dashboard',
        'teacher': 'teacher.dashboard',
        'admin':   'admin.dashboard',
    }
    return redirect(url_for(routes.get(role, 'main.index')))
