# Grade Tracker Web Application

A modern, feature-rich grade tracking system with PDF/JPEG report generation, email distribution, and student/teacher portals.

## What We've Built So Far

### Phase 1 & 2: Foundation & Excel Enhancement ✅ COMPLETE

**Achievements:**
- ✅ Full Flask web application structure
- ✅ SQLite database with 5 tables (Users, Students, Teachers, Reports, SystemSettings)
- ✅ **Enhanced Excel file with Email column and beautiful formatting**
- ✅ **40 students imported into database**
- ✅ Charts and analytics added to Excel
- ✅ Professional conditional formatting (color-coded grades)
- ✅ Authentication blueprints ready
- ✅ Teacher & Student dashboard templates created

## Project Structure

```
grade_tracker/
├── app/
│   ├── models.py              # Database models
│   ├── extensions.py          # Flask extensions
│   ├── auth/                  # Authentication routes
│   ├── teacher/               # Teacher dashboard
│   ├── student/               # Student portal
│   ├── reports/               # PDF/Email services (to be implemented)
│   ├── excel/
│   │   ├── enhancer.py        # ✅ Excel enhancement
│   │   └── importer.py        # ✅ Excel-to-DB import
│   ├── templates/             # HTML templates
│   └── static/                # CSS, JS, images
├── data/
│   ├── original/              # Grade_Tracker_Ultimate.xlsx
│   ├── enhanced/              # ✅ Grade_Tracker_Enhanced.xlsx
│   └── reports/               # PDF/JPEG storage
├── scripts/
│   └── migrate_from_excel.py  # ✅ Migration script
├── config.py                  # Configuration
├── run.py                     # Application entry point
└── requirements.txt           # Dependencies
```

## Enhanced Excel File Features

Your enhanced Excel file ([Grade_Tracker_Enhanced.xlsx](data/enhanced/Grade_Tracker_Enhanced.xlsx)) includes:

### 1. Email Column
- Added after Student Name column
- Ready for student email addresses

### 2. Professional Formatting
- Color-coded priority status:
  - 🟢 Green: Passing (≥75%)
  - 🟡 Yellow: At Risk (60-74%)
  - 🔴 Red: Critical (<60%)
- Styled headers with blue background
- Gridlines and borders
- Frozen top row for easy scrolling

### 3. New Charts Sheet
- **Grade Distribution** bar chart (5 grade ranges)
- **Priority Distribution** pie chart
- **Class Statistics**:
  - Total students
  - Class average
  - Highest/lowest grades
  - Students by status category

## Database

**Database File:** `grade_tracker_dev.db`
**Status:** ✅ Created and populated with 40 students

### Tables:
1. **users** - Authentication (teachers/students)
2. **teachers** - Teacher profiles
3. **students** - Student data and grades (40 records)
4. **reports** - PDF/email tracking
5. **system_settings** - App configuration

## What's Working Now

### ✅ Completed Features:
1. Enhanced Excel file creation
2. Database initialization
3. Student data import (40 students)
4. Basic Flask app structure
5. Blueprint organization
6. Configuration management

### 🚧 In Progress:
- Authentication system (Phase 3)
- Teacher dashboard UI (Phase 4)
- PDF generation (Phase 5) - *pending library compatibility with Python 3.14*
- Email service (Phase 6)
- Student portal (Phase 7)

## Installation & Setup

### Prerequisites:
- Python 3.14
- pip

### Quick Start:

1. **Install dependencies:**
   ```bash
   cd grade_tracker
   pip install -r requirements.txt
   ```

2. **Create environment file:**
   ```bash
   copy .env.example .env
   ```
   Edit `.env` and add your Gmail credentials (for future email functionality)

3. **Database is already set up!**
   The database with 40 students is already created and ready.

4. **Create an admin teacher account:**
   ```bash
   python run.py create-admin
   ```

5. **Run the application:**
   ```bash
   python run.py
   ```
   Application will be available at: http://localhost:5000

## Enhanced Excel File Location

Find your polished Excel file here:
- **Path:** [data/enhanced/Grade_Tracker_Enhanced.xlsx](data/enhanced/Grade_Tracker_Enhanced.xlsx)
- **Features:** Email column, formatting, charts, statistics

Open it in Excel to see:
- Professional color-coding
- New "Charts" sheet with visualizations
- Email column ready for addresses

## Next Steps (Phases 3-8)

### Phase 3: Authentication System
- Teacher login (email + password)
- Student login (email-based)
- Session management
- Password hashing

### Phase 4: Teacher Dashboard
- View all students
- Edit student information
- Class analytics
- Search and filtering

### Phase 5: PDF Report Generation
- Generate student reports (matching Student Dashboard)
- Convert to JPEG
- Preview before sending
- *Note: Requires WeasyPrint/Pillow which need Python 3.13 or lower*

### Phase 6: Email Integration
- Gmail SMTP setup
- Individual report sending
- Bulk email with rate limiting
- Email status tracking

### Phase 7: Student Portal
- Students view their grades
- Download PDF reports
- What-if simulator
- Class rank (anonymized)

### Phase 8: Testing & Polish
- Unit tests
- Security audit
- Documentation
- Production deployment guide

## Technical Details

### Dependencies (Core - Installed):
- Flask 3.0.0
- Flask-SQLAlchemy 3.1.1
- Flask-Login 0.6.3
- Flask-Mail 0.9.1
- openpyxl 3.1.2
- xlsxwriter 3.1.9
- pandas (already installed)

### Dependencies (Pending - Python 3.14 compatibility):
- WeasyPrint 60.1 (PDF generation)
- Pillow 10.1.0 (image processing)
- pdf2image 1.16.3 (PDF to JPEG)

*These will be installed when needed, potentially requiring Python 3.13*

### Configuration:
- **Development:** SQLite database
- **Production:** PostgreSQL (when deployed)
- **Email:** Gmail SMTP with App Password

## Database Schema

### Student Model
- Personal info: name, email
- Quiz scores: LQ (raw & weighted)
- Exam scores: 4 exams with weighted calculations
- Attendance points
- Current percentage
- Need to pass calculation
- Priority status

### Calculations:
- **Weights:**
  - Long Quiz: 25%
  - Exams 1-4: 22.5% each
  - Attendance: 10%
- **Passing Grade:** 75%

## Commands

```bash
# Create admin teacher
python run.py create-admin

# Initialize database (already done)
python run.py init-db

# Run migration (already done)
python scripts/migrate_from_excel.py

# Start application
python run.py
```

## Files Created/Modified

### Key Files:
1. ✅ [data/enhanced/Grade_Tracker_Enhanced.xlsx](data/enhanced/Grade_Tracker_Enhanced.xlsx) - Enhanced Excel
2. ✅ `grade_tracker_dev.db` - SQLite database with 40 students
3. ✅ [app/models.py](app/models.py) - Database models
4. ✅ [app/excel/enhancer.py](app/excel/enhancer.py) - Excel enhancement logic
5. ✅ [app/excel/importer.py](app/excel/importer.py) - Import from Excel
6. ✅ [scripts/migrate_from_excel.py](scripts/migrate_from_excel.py) - Migration script

## Known Issues

### Unicode Display (Non-Critical):
- Emoji characters (🔴, 🟢) in Priority field may show as `?` in Windows console
- Data is stored correctly in database
- Will display properly in web interface

### Library Compatibility:
- WeasyPrint, Pillow, and pandas 2.1.4 have compilation issues with Python 3.14
- These are only needed for PDF generation (Phase 5-6)
- Current functionality (Excel enhancement, database) works perfectly

## Support

For issues or questions:
1. Check this README
2. Review code comments
3. Check Flask/SQLAlchemy documentation

## License

Internal educational project.

---

## Summary

**Status:** Phases 1 & 2 Complete! 🎉

You now have:
- ✅ Beautiful enhanced Excel file with email column and charts
- ✅ Database with 40 students
- ✅ Working Flask application structure
- ✅ Ready to continue with authentication and dashboards

**Next:** Implement authentication system (Phase 3) or continue with additional features as needed.
