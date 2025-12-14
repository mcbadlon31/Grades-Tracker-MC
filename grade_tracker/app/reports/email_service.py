"""Email service for sending grade reports to students."""

import time
from flask import current_app, render_template
from flask_mail import Message
from app.extensions import mail, db
from app.models import Student, Report
import logging

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending emails with Gmail SMTP."""

    @staticmethod
    def send_report_email(student, pdf_path=None, jpeg_path=None, subject=None):
        """
        Send a grade report email to a student.

        Args:
            student: Student model instance
            pdf_path: Path to PDF report (optional)
            jpeg_path: Path to JPEG report (optional)
            subject: Email subject (optional)

        Returns:
            tuple: (success: bool, error_message: str or None)
        """
        if not student.email:
            return False, "Student has no email address"

        try:
            # Prepare email subject
            if subject is None:
                subject = f"Your Grade Report - {student.student_name}"

            # Create message
            msg = Message(
                subject=subject,
                sender=current_app.config['MAIL_DEFAULT_SENDER'],
                recipients=[student.email]
            )

            # Render HTML email body
            msg.html = render_template(
                'emails/report_email.html',
                student=student,
                has_pdf=pdf_path is not None,
                has_jpeg=jpeg_path is not None
            )

            # Render plain text version
            msg.body = render_template(
                'emails/report_email.txt',
                student=student
            )

            # Attach PDF if provided
            if pdf_path:
                try:
                    with open(pdf_path, 'rb') as f:
                        msg.attach(
                            f"Grade_Report_{student.student_name.replace(' ', '_')}.pdf",
                            'application/pdf',
                            f.read()
                        )
                except Exception as e:
                    logger.error(f"Error attaching PDF: {str(e)}")

            # Attach JPEG if provided
            if jpeg_path:
                try:
                    with open(jpeg_path, 'rb') as f:
                        msg.attach(
                            f"Grade_Report_{student.student_name.replace(' ', '_')}.jpg",
                            'image/jpeg',
                            f.read()
                        )
                except Exception as e:
                    logger.error(f"Error attaching JPEG: {str(e)}")

            # Send email
            mail.send(msg)
            logger.info(f"Successfully sent email to {student.email}")

            return True, None

        except Exception as e:
            error_msg = f"Failed to send email: {str(e)}"
            logger.error(error_msg)
            return False, error_msg

    @staticmethod
    def send_bulk_reports(students, pdf_paths=None, jpeg_paths=None, delay=2):
        """
        Send reports to multiple students with rate limiting.

        Args:
            students: List of Student model instances
            pdf_paths: Dict mapping student.id to PDF path (optional)
            jpeg_paths: Dict mapping student.id to JPEG path (optional)
            delay: Delay in seconds between emails (default: 2)

        Returns:
            dict: {
                'total': int,
                'sent': int,
                'failed': int,
                'errors': list of (student_name, error_message)
            }
        """
        results = {
            'total': len(students),
            'sent': 0,
            'failed': 0,
            'errors': []
        }

        pdf_paths = pdf_paths or {}
        jpeg_paths = jpeg_paths or {}

        for student in students:
            # Get paths for this student
            pdf_path = pdf_paths.get(student.id)
            jpeg_path = jpeg_paths.get(student.id)

            # Send email
            success, error = EmailService.send_report_email(
                student,
                pdf_path=pdf_path,
                jpeg_path=jpeg_path
            )

            if success:
                results['sent'] += 1

                # Update report record if exists
                report = Report.query.filter_by(student_id=student.id).first()
                if report:
                    report.email_sent = True
                    report.email_sent_at = db.func.now()
                    db.session.commit()
            else:
                results['failed'] += 1
                results['errors'].append((student.student_name, error))

            # Rate limiting: wait between emails to avoid Gmail throttling
            if student != students[-1]:  # Don't delay after last email
                time.sleep(delay)

        return results

    @staticmethod
    def send_test_email(recipient_email):
        """
        Send a test email to verify SMTP configuration.

        Args:
            recipient_email: Email address to send test to

        Returns:
            tuple: (success: bool, error_message: str or None)
        """
        try:
            msg = Message(
                subject="Grade Tracker - Test Email",
                sender=current_app.config['MAIL_DEFAULT_SENDER'],
                recipients=[recipient_email]
            )

            msg.body = """
This is a test email from the Grade Tracker application.

If you received this email, your Gmail SMTP configuration is working correctly!

Best regards,
Grade Tracker System
            """

            msg.html = """
<h2>Grade Tracker - Test Email</h2>
<p>This is a test email from the Grade Tracker application.</p>
<p>If you received this email, your <strong>Gmail SMTP configuration is working correctly!</strong></p>
<br>
<p>Best regards,<br>Grade Tracker System</p>
            """

            mail.send(msg)
            logger.info(f"Test email sent to {recipient_email}")
            return True, None

        except Exception as e:
            error_msg = f"Failed to send test email: {str(e)}"
            logger.error(error_msg)
            return False, error_msg
