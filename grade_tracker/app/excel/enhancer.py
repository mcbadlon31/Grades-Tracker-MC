"""
Excel Enhancer Module

Creates an enhanced copy of the Grade Tracker Excel file with:
- Email column added to Student Data
- Professional formatting and styling
- Conditional formatting for grades
- Charts and visualizations
"""

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule
from openpyxl.chart import BarChart, Reference, PieChart
from openpyxl.utils import get_column_letter
import os


class ExcelEnhancer:
    """Enhance the Grade Tracker Excel file with formatting and features."""

    def __init__(self, source_path, dest_path):
        """
        Initialize the Excel Enhancer.

        Args:
            source_path: Path to original Excel file
            dest_path: Path for enhanced Excel file
        """
        self.source_path = source_path
        self.dest_path = dest_path
        self.workbook = None

    def create_enhanced_copy(self):
        """Create an enhanced copy of the Excel file."""
        print("Loading original workbook...")
        self.workbook = openpyxl.load_workbook(self.source_path)

        print("Enhancing Student Data sheet...")
        self._enhance_student_data()

        print("Enhancing Student Dashboard sheet...")
        self._enhance_student_dashboard()

        print("Creating Charts sheet...")
        self._create_charts_sheet()

        print("Saving enhanced workbook...")
        self.workbook.save(self.dest_path)
        print(f"Enhanced Excel file saved to: {self.dest_path}")

        return self.dest_path

    def _enhance_student_data(self):
        """Enhance the Student Data sheet."""
        ws = self.workbook['Student Data']

        # Insert Email column after Student Name (column B)
        ws.insert_cols(2)
        ws.cell(1, 2, 'Email')

        # Apply header formatting
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=12)
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # Format all headers
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = border

        # Auto-adjust column widths
        ws.column_dimensions['A'].width = 30  # Student Name
        ws.column_dimensions['B'].width = 35  # Email
        for col in range(3, ws.max_column + 1):
            ws.column_dimensions[get_column_letter(col)].width = 12

        # Find Current % column (should be column 16 after email insertion)
        current_percent_col = None
        priority_col = None
        for idx, cell in enumerate(ws[1], 1):
            if cell.value == 'Current %':
                current_percent_col = idx
            elif cell.value == 'Priority':
                priority_col = idx

        # Apply conditional formatting to Current % column
        if current_percent_col:
            col_letter = get_column_letter(current_percent_col)

            # Green for >=75 (Passing)
            ws.conditional_formatting.add(
                f'{col_letter}2:{col_letter}{ws.max_row}',
                CellIsRule(
                    operator='greaterThanOrEqual',
                    formula=['75'],
                    fill=PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"),
                    font=Font(color="006100", bold=True)
                )
            )

            # Yellow for 60-74 (At Risk)
            ws.conditional_formatting.add(
                f'{col_letter}2:{col_letter}{ws.max_row}',
                CellIsRule(
                    operator='between',
                    formula=['60', '74.99'],
                    fill=PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid"),
                    font=Font(color="9C6500")
                )
            )

            # Red for <60 (Critical)
            ws.conditional_formatting.add(
                f'{col_letter}2:{col_letter}{ws.max_row}',
                CellIsRule(
                    operator='lessThan',
                    formula=['60'],
                    fill=PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid"),
                    font=Font(color="9C0006", bold=True)
                )
            )

        # Apply borders to all data cells
        thin_border = Border(
            left=Side(style='thin', color='D3D3D3'),
            right=Side(style='thin', color='D3D3D3'),
            top=Side(style='thin', color='D3D3D3'),
            bottom=Side(style='thin', color='D3D3D3')
        )

        for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
            for cell in row:
                cell.border = thin_border
                # Center align numbers
                if isinstance(cell.value, (int, float)):
                    cell.alignment = Alignment(horizontal='center', vertical='center')

        # Freeze top row
        ws.freeze_panes = 'A2'

    def _enhance_student_dashboard(self):
        """Enhance the Student Dashboard sheet."""
        ws = self.workbook['Student Dashboard']

        # Apply title formatting
        title_font = Font(bold=True, size=16, color="1F4E78")
        title_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")

        # Format the title
        if ws['A1'].value:
            ws['A1'].font = title_font
            ws['A1'].fill = title_fill
            ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

        # Add note about enhanced version
        last_row = ws.max_row + 2
        ws.cell(last_row, 1, "Enhanced Version - Grade Tracker v2.0")
        ws.cell(last_row, 1).font = Font(italic=True, size=10, color="7F7F7F")

    def _create_charts_sheet(self):
        """Create a new Charts sheet with visualizations."""
        # Create new sheet
        if 'Charts' in self.workbook.sheetnames:
            del self.workbook['Charts']

        charts_ws = self.workbook.create_sheet('Charts')
        charts_ws.sheet_properties.tabColor = "1F4E78"

        # Add title
        charts_ws['A1'] = 'Grade Tracker Analytics'
        charts_ws['A1'].font = Font(bold=True, size=18, color="1F4E78")
        charts_ws['A1'].alignment = Alignment(horizontal='center')
        charts_ws.merge_cells('A1:H1')

        # Get Student Data sheet
        student_ws = self.workbook['Student Data']

        # Create Grade Distribution Chart
        self._create_grade_distribution_chart(charts_ws, student_ws)

        # Create Priority Distribution Chart
        self._create_priority_distribution(charts_ws, student_ws)

        # Add summary statistics
        self._add_summary_statistics(charts_ws, student_ws)

    def _create_grade_distribution_chart(self, charts_ws, student_ws):
        """Create a bar chart showing grade distribution."""
        # Find Current % column
        current_percent_col = None
        for idx, cell in enumerate(student_ws[1], 1):
            if cell.value == 'Current %':
                current_percent_col = idx
                break

        if not current_percent_col:
            return

        # Create grade ranges
        charts_ws['A4'] = 'Grade Range'
        charts_ws['B4'] = 'Count'
        charts_ws['A4'].font = Font(bold=True)
        charts_ws['B4'].font = Font(bold=True)

        grade_ranges = [
            ('90-100 (Excellent)', 90, 100),
            ('80-89 (Good)', 80, 89),
            ('75-79 (Passing)', 75, 79),
            ('60-74 (At Risk)', 60, 74),
            ('Below 60 (Critical)', 0, 59)
        ]

        row = 5
        col_letter = get_column_letter(current_percent_col)

        for label, min_grade, max_grade in grade_ranges:
            charts_ws.cell(row, 1, label)

            # Count students in range
            count = 0
            for cell in student_ws[f'{col_letter}2:{col_letter}{student_ws.max_row}'][0]:
                if cell.value and min_grade <= cell.value <= max_grade:
                    count += 1

            charts_ws.cell(row, 2, count)
            row += 1

        # Create bar chart
        chart = BarChart()
        chart.title = "Grade Distribution"
        chart.x_axis.title = "Grade Range"
        chart.y_axis.title = "Number of Students"
        chart.height = 10
        chart.width = 20

        data = Reference(charts_ws, min_col=2, min_row=4, max_row=9)
        cats = Reference(charts_ws, min_col=1, min_row=5, max_row=9)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)

        charts_ws.add_chart(chart, "D4")

    def _create_priority_distribution(self, charts_ws, student_ws):
        """Create a pie chart showing priority distribution."""
        # Find Priority column
        priority_col = None
        for idx, cell in enumerate(student_ws[1], 1):
            if cell.value == 'Priority':
                priority_col = idx
                break

        if not priority_col:
            return

        # Count priorities
        charts_ws['A15'] = 'Priority Status'
        charts_ws['B15'] = 'Count'
        charts_ws['A15'].font = Font(bold=True)
        charts_ws['B15'].font = Font(bold=True)

        priority_counts = {}
        col_letter = get_column_letter(priority_col)

        for cell in student_ws[f'{col_letter}2:{col_letter}{student_ws.max_row}'][0]:
            if cell.value:
                status = str(cell.value).strip()
                priority_counts[status] = priority_counts.get(status, 0) + 1

        row = 16
        for priority, count in priority_counts.items():
            charts_ws.cell(row, 1, priority)
            charts_ws.cell(row, 2, count)
            row += 1

        # Create pie chart
        pie = PieChart()
        pie.title = "Student Priority Distribution"
        pie.height = 10
        pie.width = 15

        data = Reference(charts_ws, min_col=2, min_row=15, max_row=row-1)
        labels = Reference(charts_ws, min_col=1, min_row=16, max_row=row-1)
        pie.add_data(data, titles_from_data=True)
        pie.set_categories(labels)

        charts_ws.add_chart(pie, "D15")

    def _add_summary_statistics(self, charts_ws, student_ws):
        """Add summary statistics to the Charts sheet."""
        # Find Current % column
        current_percent_col = None
        for idx, cell in enumerate(student_ws[1], 1):
            if cell.value == 'Current %':
                current_percent_col = idx
                break

        if not current_percent_col:
            return

        # Calculate statistics
        col_letter = get_column_letter(current_percent_col)
        grades = []
        for cell in student_ws[f'{col_letter}2:{col_letter}{student_ws.max_row}'][0]:
            if cell.value:
                grades.append(cell.value)

        if not grades:
            return

        # Add statistics
        charts_ws['A30'] = 'Class Statistics'
        charts_ws['A30'].font = Font(bold=True, size=14, color="1F4E78")

        stats = [
            ('Total Students', len(grades)),
            ('Class Average', f"{sum(grades) / len(grades):.2f}%"),
            ('Highest Grade', f"{max(grades):.2f}%"),
            ('Lowest Grade', f"{min(grades):.2f}%"),
            ('Students Passing (≥75)', sum(1 for g in grades if g >= 75)),
            ('Students At Risk (60-74)', sum(1 for g in grades if 60 <= g < 75)),
            ('Students Critical (<60)', sum(1 for g in grades if g < 60)),
        ]

        row = 31
        for label, value in stats:
            charts_ws.cell(row, 1, label)
            charts_ws.cell(row, 1).font = Font(bold=True)
            charts_ws.cell(row, 2, value)
            if isinstance(value, str) and '%' in value:
                charts_ws.cell(row, 2).alignment = Alignment(horizontal='right')
            row += 1

        # Format the statistics area
        fill = PatternFill(start_color="E7E6E6", end_color="E7E6E6", fill_type="solid")
        for r in range(31, row):
            charts_ws.cell(r, 1).fill = fill
            charts_ws.cell(r, 2).fill = fill


def enhance_excel_file(source_path, dest_path):
    """
    Convenience function to enhance an Excel file.

    Args:
        source_path: Path to original Excel file
        dest_path: Path for enhanced Excel file

    Returns:
        Path to enhanced Excel file
    """
    enhancer = ExcelEnhancer(source_path, dest_path)
    return enhancer.create_enhanced_copy()


if __name__ == '__main__':
    # For testing
    import sys
    if len(sys.argv) > 2:
        enhance_excel_file(sys.argv[1], sys.argv[2])
    else:
        print("Usage: python enhancer.py <source_file> <dest_file>")
