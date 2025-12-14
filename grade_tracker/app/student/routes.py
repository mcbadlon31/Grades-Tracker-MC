"""Student portal routes."""

from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Student
from sqlalchemy import func


bp = Blueprint('student', __name__, url_prefix='/student')


def require_student(f):
    """Decorator to require student access."""
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.user_type != 'student':
            flash('Access denied. Student account required.', 'error')
            return redirect(url_for('teacher.dashboard'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function


@bp.route('/dashboard')
@require_student
def dashboard():
    """Student dashboard with personal grades and statistics."""
    # Get the student record associated with current user
    student = Student.query.filter_by(user_id=current_user.id).first()

    if not student:
        flash('Student record not found. Please contact your teacher.', 'error')
        return redirect(url_for('auth.login'))

    # Calculate class rank
    rank = student.calculate_class_rank()
    total_students = Student.query.count()

    # Calculate vs class average
    vs_class_avg = student.calculate_vs_class_avg()

    # Get class average for comparison
    class_avg = db.session.query(func.avg(Student.current_percent)).scalar() or 0

    # Calculate what-if scenarios for 4th exam
    scenarios = calculate_what_if_scenarios(student)

    # Get grade components for display
    components = {
        'Long Quiz': {
            'raw': student.lq,
            'weight': 25,
            'weighted': student.lq_weighted
        },
        '1st Exam (Adjusted)': {
            'raw': student.exam1_raw,
            'weight': 16.875,
            'weighted': student.exam1_final
        },
        '2nd Exam': {
            'raw': student.exam2_raw,
            'weight': 22.5,
            'weighted': student.exam2_weighted
        },
        '3rd Exam': {
            'raw': student.exam3_raw,
            'weight': 22.5,
            'weighted': student.exam3_weighted
        },
        '4th Exam': {
            'raw': student.exam4_raw,
            'weight': 22.5,
            'weighted': student.exam4_weighted
        },
        'Attendance': {
            'raw': student.attendance,
            'weight': 10,
            'weighted': student.attendance
        }
    }

    return render_template('student/dashboard.html',
                         student=student,
                         rank=rank,
                         total_students=total_students,
                         vs_class_avg=vs_class_avg,
                         class_avg=round(class_avg, 2),
                         scenarios=scenarios,
                         components=components)


def calculate_what_if_scenarios(student):
    """Calculate what-if scenarios for 4th exam."""
    scenarios = []

    # Current total without 4th exam
    current_no_exam4 = (
        student.lq_weighted +
        student.exam1_final +
        student.exam2_weighted +
        student.exam3_weighted +
        student.attendance
    )

    # Test different 4th exam scores
    for exam4_score in [0, 25, 50, 60, 70, 75, 80, 90, 100]:
        exam4_weighted = exam4_score * 0.225
        final_percent = current_no_exam4 + exam4_weighted

        # Determine grade (simplified - 75% is passing)
        if final_percent >= 90:
            grade = '1.0'
            result = 'Excellent'
        elif final_percent >= 85:
            grade = '1.5'
            result = 'Very Good'
        elif final_percent >= 80:
            grade = '2.0'
            result = 'Good'
        elif final_percent >= 75:
            grade = '2.5-3.0'
            result = 'Pass'
        else:
            grade = '5.0'
            result = 'Fail'

        scenarios.append({
            'exam4_score': exam4_score,
            'final_percent': round(final_percent, 2),
            'grade': grade,
            'result': result,
            'pass': final_percent >= 75
        })

    return scenarios
