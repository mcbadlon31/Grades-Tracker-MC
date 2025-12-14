"""Teacher dashboard routes."""

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, send_file
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Student, User, Report
from app.reports.email_service import EmailService
from app.reports.pdf_generator import PDFGenerator
from sqlalchemy import func
import os

bp = Blueprint('teacher', __name__, url_prefix='/teacher')


def require_teacher(f):
    """Decorator to require teacher access."""
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.user_type != 'teacher':
            flash('Access denied. Teacher privileges required.', 'error')
            return redirect(url_for('student.dashboard'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function


@bp.route('/dashboard')
@require_teacher
def dashboard():
    """Teacher dashboard with overview and quick stats."""
    # Get class statistics
    total_students = Student.query.count()
    avg_grade = db.session.query(func.avg(Student.current_percent)).scalar() or 0

    passing_students = Student.query.filter(Student.current_percent >= 75).count()
    at_risk = Student.query.filter(
        Student.current_percent >= 60,
        Student.current_percent < 75
    ).count()
    critical = Student.query.filter(Student.current_percent < 60).count()

    # Get top 5 and bottom 5 students
    top_students = Student.query.order_by(Student.current_percent.desc()).limit(5).all()
    bottom_students = Student.query.order_by(Student.current_percent.asc()).limit(5).all()

    # Recent students (last 10)
    recent_students = Student.query.order_by(Student.updated_at.desc()).limit(10).all()

    stats = {
        'total': total_students,
        'avg_grade': round(avg_grade, 2),
        'passing': passing_students,
        'at_risk': at_risk,
        'critical': critical,
        'passing_pct': round((passing_students / total_students * 100) if total_students > 0 else 0, 1)
    }

    return render_template('teacher/dashboard.html',
                         stats=stats,
                         top_students=top_students,
                         bottom_students=bottom_students,
                         recent_students=recent_students)


@bp.route('/students')
@require_teacher
def students():
    """Student list with search and filter."""
    # Get search and filter parameters
    search = request.args.get('search', '')
    priority_filter = request.args.get('priority', 'all')
    sort_by = request.args.get('sort', 'name')
    order = request.args.get('order', 'asc')

    # Base query
    query = Student.query

    # Apply search
    if search:
        query = query.filter(
            (Student.student_name.ilike(f'%{search}%')) |
            (Student.email.ilike(f'%{search}%'))
        )

    # Apply priority filter
    if priority_filter and priority_filter != 'all':
        if priority_filter == 'passing':
            query = query.filter(Student.current_percent >= 75)
        elif priority_filter == 'at_risk':
            query = query.filter(Student.current_percent >= 60, Student.current_percent < 75)
        elif priority_filter == 'critical':
            query = query.filter(Student.current_percent < 60)

    # Apply sorting
    if sort_by == 'name':
        sort_column = Student.student_name
    elif sort_by == 'grade':
        sort_column = Student.current_percent
    elif sort_by == 'email':
        sort_column = Student.email
    else:
        sort_column = Student.student_name

    if order == 'desc':
        sort_column = sort_column.desc()

    query = query.order_by(sort_column)

    # Get all students
    students_list = query.all()

    return render_template('teacher/students.html',
                         students=students_list,
                         search=search,
                         priority_filter=priority_filter,
                         sort_by=sort_by,
                         order=order,
                         total=len(students_list))


@bp.route('/student/<int:student_id>')
@require_teacher
def student_detail(student_id):
    """Individual student detail page."""
    student = Student.query.get_or_404(student_id)

    # Calculate class rank
    rank = student.calculate_class_rank()
    total_students = Student.query.count()

    # Calculate vs class average
    vs_class_avg = student.calculate_vs_class_avg()

    # Calculate what-if scenarios for 4th exam
    scenarios = calculate_what_if_scenarios(student)

    return render_template('teacher/student_detail.html',
                         student=student,
                         rank=rank,
                         total_students=total_students,
                         vs_class_avg=vs_class_avg,
                         scenarios=scenarios)


@bp.route('/student/<int:student_id>/edit', methods=['GET', 'POST'])
@require_teacher
def edit_student(student_id):
    """Edit student information and grades."""
    student = Student.query.get_or_404(student_id)

    if request.method == 'POST':
        try:
            # Update student information
            student.student_name = request.form.get('student_name', '').strip()
            student.email = request.form.get('email', '').strip() or None

            # Update grades
            student.lq = float(request.form.get('lq', 0))
            student.lq_weighted = student.lq * 0.25

            student.exam1_raw = float(request.form.get('exam1_raw', 0))
            student.exam1_weighted = student.exam1_raw * 0.75 * 0.225
            student.exam1_final = student.exam1_weighted

            student.exam2_raw = float(request.form.get('exam2_raw', 0))
            student.exam2_weighted = student.exam2_raw * 0.225

            student.exam3_raw = float(request.form.get('exam3_raw', 0))
            student.exam3_weighted = student.exam3_raw * 0.225

            student.exam4_raw = float(request.form.get('exam4_raw', 0))
            student.exam4_weighted = student.exam4_raw * 0.225

            student.attendance = float(request.form.get('attendance', 0))

            # Recalculate current percentage
            student.calculate_current_percent()
            student.calculate_need_to_pass()
            student.update_priority()

            db.session.commit()

            flash(f'Successfully updated {student.student_name}', 'success')
            return redirect(url_for('teacher.student_detail', student_id=student.id))

        except ValueError as e:
            flash('Invalid grade value. Please enter numbers only.', 'error')
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating student: {str(e)}', 'error')

    return render_template('teacher/edit_student.html', student=student)


@bp.route('/analytics')
@require_teacher
def analytics():
    """Class analytics and statistics page."""
    # Overall statistics
    total_students = Student.query.count()
    avg_grade = db.session.query(func.avg(Student.current_percent)).scalar() or 0

    # Grade distribution
    grade_ranges = {
        'Excellent (90-100)': Student.query.filter(Student.current_percent >= 90).count(),
        'Good (80-89)': Student.query.filter(Student.current_percent >= 80, Student.current_percent < 90).count(),
        'Passing (75-79)': Student.query.filter(Student.current_percent >= 75, Student.current_percent < 80).count(),
        'At Risk (60-74)': Student.query.filter(Student.current_percent >= 60, Student.current_percent < 75).count(),
        'Critical (<60)': Student.query.filter(Student.current_percent < 60).count(),
    }

    # Component averages
    component_avgs = {
        'Long Quiz': db.session.query(func.avg(Student.lq)).scalar() or 0,
        '1st Exam': db.session.query(func.avg(Student.exam1_raw)).scalar() or 0,
        '2nd Exam': db.session.query(func.avg(Student.exam2_raw)).scalar() or 0,
        '3rd Exam': db.session.query(func.avg(Student.exam3_raw)).scalar() or 0,
        '4th Exam': db.session.query(func.avg(Student.exam4_raw)).scalar() or 0,
        'Attendance': db.session.query(func.avg(Student.attendance)).scalar() or 0,
    }

    # Highest and lowest
    highest = Student.query.order_by(Student.current_percent.desc()).first()
    lowest = Student.query.order_by(Student.current_percent.asc()).first()

    stats = {
        'total': total_students,
        'avg_grade': round(avg_grade, 2),
        'grade_ranges': grade_ranges,
        'component_avgs': {k: round(v, 2) for k, v in component_avgs.items()},
        'highest': highest,
        'lowest': lowest
    }

    return render_template('teacher/analytics.html', stats=stats)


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


@bp.route('/send-reports')
@require_teacher
def send_reports_page():
    """Page for sending email reports to students."""
    students = Student.query.all()
    students_with_email = [s for s in students if s.email]
    students_without_email = [s for s in students if not s.email]

    return render_template('teacher/send_reports.html',
                         students=students,
                         students_with_email=students_with_email,
                         students_without_email=students_without_email,
                         total=len(students),
                         with_email_count=len(students_with_email))


@bp.route('/generate-report/<int:student_id>', methods=['POST'])
@require_teacher
def generate_report(student_id):
    """Generate PDF and JPEG report for a student."""
    student = Student.query.get_or_404(student_id)

    # Generate reports
    pdf_path, jpeg_path = PDFGenerator.generate_student_report(student)

    if pdf_path and jpeg_path:
        # Create or update report record
        report = Report.query.filter_by(student_id=student.id).first()
        if not report:
            report = Report(student_id=student.id)
            db.session.add(report)

        report.pdf_path = pdf_path
        report.jpeg_path = jpeg_path
        db.session.commit()

        flash(f'Report generated successfully for {student.student_name}!', 'success')
    else:
        flash(f'Failed to generate report for {student.student_name}.', 'error')

    return redirect(url_for('teacher.student_detail', student_id=student_id))


@bp.route('/download-report/<int:student_id>/<format>')
@require_teacher
def download_report(student_id, format):
    """Download PDF or JPEG report for a student."""
    student = Student.query.get_or_404(student_id)
    report = Report.query.filter_by(student_id=student.id).first()

    if not report:
        flash('No report found for this student. Generate one first.', 'error')
        return redirect(url_for('teacher.student_detail', student_id=student_id))

    if format == 'pdf' and report.pdf_path and os.path.exists(report.pdf_path):
        return send_file(report.pdf_path, as_attachment=True, download_name=f"report_{student.student_name}.pdf")
    elif format == 'jpeg' and report.jpeg_path and os.path.exists(report.jpeg_path):
        return send_file(report.jpeg_path, as_attachment=True, download_name=f"report_{student.student_name}.jpg")
    else:
        flash(f'Report file not found. Please generate a new report.', 'error')
        return redirect(url_for('teacher.student_detail', student_id=student_id))


@bp.route('/send-email/<int:student_id>', methods=['POST'])
@require_teacher
def send_email_single(student_id):
    """Send email report to a single student with PDF/JPEG attachments."""
    student = Student.query.get_or_404(student_id)

    if not student.email:
        flash(f'{student.student_name} has no email address.', 'error')
        return redirect(url_for('teacher.student_detail', student_id=student_id))

    # Generate reports first
    pdf_path, jpeg_path = PDFGenerator.generate_student_report(student)

    if not pdf_path or not jpeg_path:
        flash(f'Failed to generate reports for {student.student_name}.', 'error')
        return redirect(url_for('teacher.student_detail', student_id=student_id))

    # Save report paths
    report = Report.query.filter_by(student_id=student.id).first()
    if not report:
        report = Report(student_id=student.id)
        db.session.add(report)

    report.pdf_path = pdf_path
    report.jpeg_path = jpeg_path
    db.session.commit()

    # Send email with attachments
    success, error = EmailService.send_report_email(student, pdf_path=pdf_path, jpeg_path=jpeg_path)

    if success:
        report.email_sent = True
        report.email_sent_at = db.func.now()
        db.session.commit()
        flash(f'Email with PDF/JPEG reports sent successfully to {student.email}!', 'success')
    else:
        flash(f'Failed to send email: {error}', 'error')

    return redirect(url_for('teacher.student_detail', student_id=student_id))


@bp.route('/send-emails-bulk', methods=['POST'])
@require_teacher
def send_emails_bulk():
    """Send email reports to multiple students with PDF/JPEG attachments."""
    # Get selected student IDs from form
    student_ids = request.form.getlist('student_ids')

    if not student_ids:
        flash('No students selected.', 'warning')
        return redirect(url_for('teacher.send_reports_page'))

    # Get students
    students = Student.query.filter(Student.id.in_(student_ids)).all()
    students_with_email = [s for s in students if s.email]

    if not students_with_email:
        flash('None of the selected students have email addresses.', 'warning')
        return redirect(url_for('teacher.send_reports_page'))

    # Generate PDF/JPEG reports for all students
    flash(f'Generating reports for {len(students_with_email)} students... Please wait.', 'info')
    pdf_paths = {}
    jpeg_paths = {}

    for student in students_with_email:
        pdf_path, jpeg_path = PDFGenerator.generate_student_report(student)
        if pdf_path and jpeg_path:
            pdf_paths[student.id] = pdf_path
            jpeg_paths[student.id] = jpeg_path

            # Save report record
            report = Report.query.filter_by(student_id=student.id).first()
            if not report:
                report = Report(student_id=student.id)
                db.session.add(report)

            report.pdf_path = pdf_path
            report.jpeg_path = jpeg_path
            db.session.commit()

    # Send emails with attachments
    results = EmailService.send_bulk_reports(students_with_email, pdf_paths=pdf_paths, jpeg_paths=jpeg_paths)

    # Flash results
    flash(f'Emails sent: {results["sent"]} successful, {results["failed"]} failed out of {results["total"]} total.',
          'success' if results['failed'] == 0 else 'warning')

    if results['errors']:
        for student_name, error in results['errors'][:5]:  # Show first 5 errors
            flash(f'{student_name}: {error}', 'error')

    return redirect(url_for('teacher.send_reports_page'))


@bp.route('/test-email', methods=['POST'])
@require_teacher
def test_email():
    """Send a test email to verify SMTP configuration."""
    email = request.form.get('test_email', current_user.email)

    if not email:
        flash('Please provide an email address.', 'error')
        return redirect(url_for('teacher.send_reports_page'))

    success, error = EmailService.send_test_email(email)

    if success:
        flash(f'Test email sent successfully to {email}!', 'success')
    else:
        flash(f'Failed to send test email: {error}', 'error')

    return redirect(url_for('teacher.send_reports_page'))
