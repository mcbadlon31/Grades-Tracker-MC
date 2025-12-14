"""PDF report generation for student grade reports."""

import os
from datetime import datetime
from flask import render_template, current_app
from weasyprint import HTML, CSS
from pdf2image import convert_from_path
from PIL import Image
import logging

logger = logging.getLogger(__name__)


class PDFGenerator:
    """Service for generating PDF and JPEG reports."""

    @staticmethod
    def generate_student_report(student, output_dir=None):
        """
        Generate PDF and JPEG reports for a student.

        Args:
            student: Student model instance
            output_dir: Output directory (optional, uses config if not provided)

        Returns:
            tuple: (pdf_path: str, jpeg_path: str) or (None, None) on error
        """
        try:
            # Get output directories
            if output_dir is None:
                pdf_dir = current_app.config.get('REPORTS_PDF_DIR')
                jpeg_dir = current_app.config.get('REPORTS_JPEG_DIR')
            else:
                pdf_dir = jpeg_dir = output_dir

            # Create directories if they don't exist
            os.makedirs(pdf_dir, exist_ok=True)
            os.makedirs(jpeg_dir, exist_ok=True)

            # Generate unique filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            student_name_safe = student.student_name.replace(' ', '_').replace('/', '_')
            base_filename = f"report_{student_name_safe}_{timestamp}"

            pdf_path = os.path.join(pdf_dir, f"{base_filename}.pdf")
            jpeg_path = os.path.join(jpeg_dir, f"{base_filename}.jpg")

            # Calculate statistics for the report
            from app.models import Student as StudentModel
            from app.extensions import db
            from sqlalchemy import func

            rank = student.calculate_class_rank()
            total_students = StudentModel.query.count()
            vs_class_avg = student.calculate_vs_class_avg()
            class_avg = db.session.query(func.avg(StudentModel.current_percent)).scalar() or 0

            # Calculate what-if scenarios
            scenarios = PDFGenerator._calculate_scenarios(student)

            # Prepare grade components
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

            # Render HTML template
            html_content = render_template(
                'reports/student_report_pdf.html',
                student=student,
                rank=rank,
                total_students=total_students,
                vs_class_avg=vs_class_avg,
                class_avg=round(class_avg, 2),
                scenarios=scenarios,
                components=components,
                generated_date=datetime.now().strftime('%B %d, %Y at %I:%M %p')
            )

            # Generate PDF
            HTML(string=html_content, base_url=current_app.root_path).write_pdf(pdf_path)
            logger.info(f"Generated PDF report: {pdf_path}")

            # Convert PDF to JPEG
            PDFGenerator._pdf_to_jpeg(pdf_path, jpeg_path)
            logger.info(f"Generated JPEG report: {jpeg_path}")

            return pdf_path, jpeg_path

        except Exception as e:
            logger.error(f"Error generating report for {student.student_name}: {str(e)}")
            return None, None

    @staticmethod
    def _pdf_to_jpeg(pdf_path, jpeg_path, dpi=200):
        """
        Convert PDF to JPEG image.

        Args:
            pdf_path: Path to PDF file
            jpeg_path: Output JPEG path
            dpi: Resolution for conversion (default: 200)
        """
        try:
            # Convert PDF to images
            images = convert_from_path(pdf_path, dpi=dpi)

            if images:
                # Save first page as JPEG
                images[0].save(jpeg_path, 'JPEG', quality=95, optimize=True)
                logger.info(f"Converted PDF to JPEG: {jpeg_path}")
            else:
                logger.error("No images generated from PDF")

        except Exception as e:
            logger.error(f"Error converting PDF to JPEG: {str(e)}")
            # If conversion fails, we still have the PDF
            pass

    @staticmethod
    def _calculate_scenarios(student):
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

            # Determine grade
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

    @staticmethod
    def generate_bulk_reports(students, output_dir=None):
        """
        Generate reports for multiple students.

        Args:
            students: List of Student model instances
            output_dir: Output directory (optional)

        Returns:
            dict: {
                'total': int,
                'success': int,
                'failed': int,
                'reports': list of (student_id, pdf_path, jpeg_path)
            }
        """
        results = {
            'total': len(students),
            'success': 0,
            'failed': 0,
            'reports': []
        }

        for student in students:
            pdf_path, jpeg_path = PDFGenerator.generate_student_report(student, output_dir)

            if pdf_path and jpeg_path:
                results['success'] += 1
                results['reports'].append((student.id, pdf_path, jpeg_path))
            else:
                results['failed'] += 1

        return results
