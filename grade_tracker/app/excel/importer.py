"""
Excel Importer Module

Imports student data from the Grade Tracker Excel file into the database.
"""

import openpyxl
from app.models import Student
from app.extensions import db


class ExcelImporter:
    """Import student data from Excel to database."""

    def __init__(self, excel_path):
        """
        Initialize the Excel Importer.

        Args:
            excel_path: Path to Excel file
        """
        self.excel_path = excel_path
        self.workbook = None
        self.stats = {
            'total': 0,
            'created': 0,
            'updated': 0,
            'skipped': 0,
            'errors': []
        }

    def import_students(self, sheet_name='Student Data', update_existing=False):
        """
        Import students from Excel to database.

        Args:
            sheet_name: Name of the sheet containing student data
            update_existing: Whether to update existing students

        Returns:
            Dictionary with import statistics
        """
        print(f"Loading workbook from: {self.excel_path}")
        self.workbook = openpyxl.load_workbook(self.excel_path)

        if sheet_name not in self.workbook.sheetnames:
            raise ValueError(f"Sheet '{sheet_name}' not found in workbook")

        ws = self.workbook[sheet_name]

        # Get column mappings
        column_map = self._get_column_mappings(ws)

        # Import each student
        for row_num in range(2, ws.max_row + 1):  # Skip header row
            try:
                self._import_student_row(ws, row_num, column_map, update_existing)
            except Exception as e:
                error_msg = f"Error importing row {row_num}: {str(e)}"
                print(error_msg)
                self.stats['errors'].append(error_msg)

        # Commit all changes
        db.session.commit()

        print("\nImport Summary:")
        print(f"  Total rows processed: {self.stats['total']}")
        print(f"  Students created: {self.stats['created']}")
        print(f"  Students updated: {self.stats['updated']}")
        print(f"  Students skipped: {self.stats['skipped']}")
        print(f"  Errors: {len(self.stats['errors'])}")

        return self.stats

    def _get_column_mappings(self, ws):
        """Get column index mappings from header row."""
        column_map = {}
        header_row = ws[1]

        for idx, cell in enumerate(header_row, 1):
            if cell.value:
                column_map[cell.value] = idx

        required_columns = ['Student Name', 'Current %']
        missing = [col for col in required_columns if col not in column_map]
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing)}")

        return column_map

    def _import_student_row(self, ws, row_num, column_map, update_existing):
        """Import a single student row."""
        self.stats['total'] += 1

        # Get student name (required)
        name_col = column_map.get('Student Name')
        student_name = ws.cell(row_num, name_col).value

        if not student_name or str(student_name).strip() == '':
            self.stats['skipped'] += 1
            return

        student_name = str(student_name).strip()

        # Check if student exists
        existing_student = Student.query.filter_by(student_name=student_name).first()

        if existing_student and not update_existing:
            self.stats['skipped'] += 1
            return

        # Create or update student
        student = existing_student if existing_student else Student()

        # Set student data
        student.student_name = student_name

        # Email
        if 'Email' in column_map:
            email = ws.cell(row_num, column_map['Email']).value
            student.email = str(email).strip() if email else None

        # Long Quiz
        student.lq = self._get_float_value(ws, row_num, column_map.get('LQ'))
        student.lq_weighted = self._get_float_value(ws, row_num, column_map.get('LQ Wtd'))

        # 1st Exam
        student.exam1_raw = self._get_float_value(ws, row_num, column_map.get('1E'))
        student.exam1_weighted = self._get_float_value(ws, row_num, column_map.get('1E Wtd'))
        student.exam1_combined = self._get_float_value(ws, row_num, column_map.get('1E Comb'))
        student.exam1_final = self._get_float_value(ws, row_num, column_map.get('1E Final'))

        # 2nd Exam
        student.exam2_raw = self._get_float_value(ws, row_num, column_map.get('2E'))
        student.exam2_weighted = self._get_float_value(ws, row_num, column_map.get('2E Wtd'))

        # 3rd Exam
        student.exam3_raw = self._get_float_value(ws, row_num, column_map.get('3E'))
        student.exam3_weighted = self._get_float_value(ws, row_num, column_map.get('3E Wtd'))

        # 4th Exam
        student.exam4_raw = self._get_float_value(ws, row_num, column_map.get('4E'))
        student.exam4_weighted = self._get_float_value(ws, row_num, column_map.get('4E Wtd'))

        # Attendance
        student.attendance = self._get_float_value(ws, row_num, column_map.get('Attend'))

        # Current %
        student.current_percent = self._get_float_value(ws, row_num, column_map.get('Current %'))

        # Need to Pass
        student.need_to_pass = self._get_float_value(ws, row_num, column_map.get('Need to Pass'))

        # Priority
        if 'Priority' in column_map:
            priority = ws.cell(row_num, column_map['Priority']).value
            student.priority = str(priority).strip() if priority else 'Normal'

        # Add to session if new
        if not existing_student:
            db.session.add(student)
            self.stats['created'] += 1
            print(f"Creating student: {student_name}")
        else:
            self.stats['updated'] += 1
            print(f"Updating student: {student_name}")

    def _get_float_value(self, ws, row, col):
        """Safely get a float value from a cell."""
        if col is None:
            return 0.0

        value = ws.cell(row, col).value

        if value is None or value == '':
            return 0.0

        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0


def import_from_excel(excel_path, sheet_name='Student Data', update_existing=False):
    """
    Convenience function to import students from Excel.

    Args:
        excel_path: Path to Excel file
        sheet_name: Name of the sheet containing student data
        update_existing: Whether to update existing students

    Returns:
        Dictionary with import statistics
    """
    importer = ExcelImporter(excel_path)
    return importer.import_students(sheet_name, update_existing)


if __name__ == '__main__':
    # For testing
    import sys
    if len(sys.argv) > 1:
        import_from_excel(sys.argv[1])
    else:
        print("Usage: python importer.py <excel_file>")
