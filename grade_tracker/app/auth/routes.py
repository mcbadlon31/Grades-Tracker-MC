"""Authentication routes for login, logout, and registration."""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user, login_required
from urllib.parse import urlparse
from app.extensions import db
from app.models import User, Teacher, Student
from app.auth.forms import LoginForm, TeacherRegistrationForm, StudentLoginForm

bp = Blueprint('auth', __name__, url_prefix='/auth')


@bp.route('/login', methods=['GET', 'POST'])
def login():
    """Unified login route for teachers and students."""
    if current_user.is_authenticated:
        if current_user.user_type == 'teacher':
            return redirect(url_for('teacher.dashboard'))
        else:
            return redirect(url_for('student.dashboard'))

    form = LoginForm()

    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        password = form.password.data
        user_type = form.user_type.data

        # Find user by email and type
        user = User.query.filter_by(email=email, user_type=user_type).first()

        if user is None:
            flash(f'No {user_type} account found with this email.', 'error')
            return redirect(url_for('auth.login'))

        if not user.check_password(password):
            flash('Invalid password. Please try again.', 'error')
            return redirect(url_for('auth.login'))

        if not user.is_active:
            flash('Your account has been deactivated. Please contact an administrator.', 'error')
            return redirect(url_for('auth.login'))

        # Log the user in
        login_user(user, remember=True)
        user.last_login = db.func.now()
        db.session.commit()

        flash(f'Welcome back!', 'success')

        # Redirect to next page or dashboard
        next_page = request.args.get('next')
        if not next_page or urlparse(next_page).netloc != '':
            next_page = url_for('teacher.dashboard') if user.user_type == 'teacher' else url_for('student.dashboard')

        return redirect(next_page)

    return render_template('auth/login.html', form=form)


@bp.route('/student-login', methods=['GET', 'POST'])
def student_login():
    """Simple email-based login for students."""
    if current_user.is_authenticated:
        return redirect(url_for('student.dashboard'))

    form = StudentLoginForm()

    if form.validate_on_submit():
        email = form.email.data.lower().strip()

        # Find student by email
        student = Student.query.filter_by(email=email).first()

        if student is None:
            flash('No student account found with this email.', 'error')
            return redirect(url_for('auth.student_login'))

        # Check if student has a user account
        if student.user_id is None:
            # Create user account for student
            user = User(
                email=email,
                user_type='student',
                is_active=True
            )
            user.set_password(f'student{student.id}')
            db.session.add(user)
            db.session.flush()

            student.user_id = user.id
            db.session.commit()
        else:
            user = student.user

        # Auto-login student
        login_user(user, remember=True)
        user.last_login = db.func.now()
        db.session.commit()

        flash(f'Welcome, {student.student_name}!', 'success')
        return redirect(url_for('student.dashboard'))

    return render_template('auth/student_login.html', form=form)


@bp.route('/register', methods=['GET', 'POST'])
def register():
    """Teacher registration route."""
    if current_user.is_authenticated:
        return redirect(url_for('teacher.dashboard'))

    form = TeacherRegistrationForm()

    if form.validate_on_submit():
        # Create user account
        user = User(
            email=form.email.data.lower().strip(),
            user_type='teacher',
            is_active=True
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        # Create teacher profile
        teacher = Teacher(
            user_id=user.id,
            name=form.name.data.strip(),
            department=form.department.data.strip() if form.department.data else None
        )
        db.session.add(teacher)
        db.session.commit()

        flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html', form=form)


@bp.route('/logout')
@login_required
def logout():
    """Logout route for all users."""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


@bp.route('/')
def index():
    """Redirect root to login."""
    if current_user.is_authenticated:
        if current_user.user_type == 'teacher':
            return redirect(url_for('teacher.dashboard'))
        else:
            return redirect(url_for('student.dashboard'))
    return redirect(url_for('auth.login'))
