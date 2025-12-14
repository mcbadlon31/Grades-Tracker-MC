"""
Authentication forms for login and registration.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from app.models import User


class LoginForm(FlaskForm):
    """Login form for teachers and students."""

    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Please enter a valid email address')
    ])

    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required')
    ])

    user_type = SelectField('Login As', choices=[
        ('teacher', 'Teacher'),
        ('student', 'Student')
    ])

    submit = SubmitField('Login')


class TeacherRegistrationForm(FlaskForm):
    """Registration form for teachers."""

    name = StringField('Full Name', validators=[
        DataRequired(message='Name is required'),
        Length(min=2, max=100, message='Name must be between 2 and 100 characters')
    ])

    email = StringField('Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Please enter a valid email address')
    ])

    password = PasswordField('Password', validators=[
        DataRequired(message='Password is required'),
        Length(min=8, message='Password must be at least 8 characters')
    ])

    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(message='Please confirm your password'),
        EqualTo('password', message='Passwords must match')
    ])

    department = StringField('Department (Optional)', validators=[
        Length(max=100, message='Department name too long')
    ])

    submit = SubmitField('Register')

    def validate_email(self, email):
        """Check if email already exists."""
        user = User.query.filter_by(email=email.data.lower().strip()).first()
        if user:
            raise ValidationError('This email is already registered. Please use a different email or login.')


class StudentLoginForm(FlaskForm):
    """Simple login form for students (email only)."""

    email = StringField('Student Email', validators=[
        DataRequired(message='Email is required'),
        Email(message='Please enter a valid email address')
    ])

    submit = SubmitField('Login')
