"""
Database models for Grade Tracker application.

Defines User, Teacher, Student, Report, and SystemSettings models.
"""

from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class User(UserMixin, db.Model):
    """Base user model for authentication."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    user_type = db.Column(db.String(20), nullable=False)  # 'teacher' or 'student'
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)

    # Relationships
    student = db.relationship('Student', backref='user', uselist=False, cascade='all, delete-orphan')
    teacher = db.relationship('Teacher', backref='user', uselist=False, cascade='all, delete-orphan')

    def set_password(self, password):
        """Hash and set password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify password against hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.email} ({self.user_type})>'


class Teacher(db.Model):
    """Teacher profile."""
    __tablename__ = 'teachers'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(100))
    phone = db.Column(db.String(20))

    # Relationships
    # generated_reports = db.relationship('Report', backref='generator', lazy='dynamic')

    def __repr__(self):
        return f'<Teacher {self.name}>'


class Student(db.Model):
    """Student profile and grades."""
    __tablename__ = 'students'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=True)

    # Student Information
    student_name = db.Column(db.String(100), nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=True)

    # Grade Components
    lq = db.Column(db.Float, default=0)  # Long Quiz raw score
    lq_weighted = db.Column(db.Float, default=0)  # LQ weighted (25%)

    exam1_raw = db.Column(db.Float, default=0)  # 1st Exam raw
    exam1_weighted = db.Column(db.Float, default=0)  # 1st Exam weighted (75% of 22.5% = 16.875%)
    exam1_combined = db.Column(db.Float, default=0)  # Combined score
    exam1_final = db.Column(db.Float, default=0)  # Final contribution (22.5%)

    exam2_raw = db.Column(db.Float, default=0)  # 2nd Exam
    exam2_weighted = db.Column(db.Float, default=0)  # 2nd Exam weighted (22.5%)

    exam3_raw = db.Column(db.Float, default=0)  # 3rd Exam
    exam3_weighted = db.Column(db.Float, default=0)  # 3rd Exam weighted (22.5%)

    exam4_raw = db.Column(db.Float, default=0)  # 4th Exam
    exam4_weighted = db.Column(db.Float, default=0)  # 4th Exam weighted (22.5%)

    attendance = db.Column(db.Float, default=0)  # Attendance (out of 10)

    # Calculated Fields
    current_percent = db.Column(db.Float, default=0)  # Current total percentage
    need_to_pass = db.Column(db.Float, default=0)  # Score needed on final exam to pass
    priority = db.Column(db.String(20), default='Normal')  # Passing, Critical, etc.

    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    reports = db.relationship('Report', backref='student', lazy='dynamic', cascade='all, delete-orphan')

    def calculate_current_percent(self):
        """Calculate current percentage based on all completed components."""
        total = (
            self.lq_weighted +
            self.exam1_final +
            self.exam2_weighted +
            self.exam3_weighted +
            self.exam4_weighted +
            self.attendance
        )
        self.current_percent = round(total, 2)
        return self.current_percent

    def calculate_need_to_pass(self, passing_grade=75):
        """Calculate score needed on 4th exam to reach passing grade."""
        # If exam 4 is already taken, return 0
        if self.exam4_raw > 0:
            return 0

        # Calculate current total without exam 4
        current_no_exam4 = (
            self.lq_weighted +
            self.exam1_final +
            self.exam2_weighted +
            self.exam3_weighted +
            self.attendance
        )

        # Calculate needed score (exam4_weight is 0.225 = 22.5%)
        exam4_weight = 0.225
        needed = (passing_grade - current_no_exam4) / exam4_weight

        # Can't score more than 100 or less than 0
        needed = max(0, min(100, needed))
        self.need_to_pass = round(needed, 2)
        return self.need_to_pass

    def update_priority(self):
        """Update priority status based on current performance."""
        if self.current_percent >= 75:
            self.priority = 'Passing'
        elif self.current_percent >= 60:
            self.priority = 'At Risk'
        else:
            self.priority = '🔴 Critical'
        return self.priority

    def calculate_class_rank(self):
        """Calculate student's rank in class based on current_percent."""
        # Query all students ordered by current_percent descending
        all_students = Student.query.order_by(Student.current_percent.desc()).all()
        rank = next((i + 1 for i, s in enumerate(all_students) if s.id == self.id), 0)
        return rank

    def calculate_vs_class_avg(self):
        """Calculate difference from class average."""
        class_avg = db.session.query(db.func.avg(Student.current_percent)).scalar() or 0
        return round(self.current_percent - class_avg, 2)

    def to_dict(self):
        """Convert student data to dictionary for JSON storage."""
        return {
            'id': self.id,
            'student_name': self.student_name,
            'email': self.email,
            'lq': self.lq,
            'lq_weighted': self.lq_weighted,
            'exam1_raw': self.exam1_raw,
            'exam1_weighted': self.exam1_weighted,
            'exam1_combined': self.exam1_combined,
            'exam1_final': self.exam1_final,
            'exam2_raw': self.exam2_raw,
            'exam2_weighted': self.exam2_weighted,
            'exam3_raw': self.exam3_raw,
            'exam3_weighted': self.exam3_weighted,
            'exam4_raw': self.exam4_raw,
            'exam4_weighted': self.exam4_weighted,
            'attendance': self.attendance,
            'current_percent': self.current_percent,
            'need_to_pass': self.need_to_pass,
            'priority': self.priority,
        }

    def __repr__(self):
        return f'<Student {self.student_name} - {self.current_percent}%>'


class Report(db.Model):
    """Track generated reports for students."""
    __tablename__ = 'reports'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)

    # File paths
    pdf_path = db.Column(db.String(255))
    jpeg_path = db.Column(db.String(255))

    # Email tracking
    email_sent = db.Column(db.Boolean, default=False)
    email_sent_at = db.Column(db.DateTime)
    email_error = db.Column(db.Text)

    # Report metadata
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    generated_by = db.Column(db.Integer, db.ForeignKey('users.id'))

    # Snapshot of data at report generation (JSON)
    data_snapshot = db.Column(db.JSON)

    def __repr__(self):
        return f'<Report {self.id} for Student {self.student_id}>'


class SystemSettings(db.Model):
    """System-wide settings and configuration."""
    __tablename__ = 'system_settings'

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    description = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @staticmethod
    def get_setting(key, default=None):
        """Get a setting value by key."""
        setting = SystemSettings.query.filter_by(key=key).first()
        return setting.value if setting else default

    @staticmethod
    def set_setting(key, value, description=None):
        """Set a setting value."""
        setting = SystemSettings.query.filter_by(key=key).first()
        if setting:
            setting.value = value
            if description:
                setting.description = description
        else:
            setting = SystemSettings(key=key, value=value, description=description)
            db.session.add(setting)
        db.session.commit()
        return setting

    def __repr__(self):
        return f'<SystemSettings {self.key}={self.value}>'
