"""
Configuration settings for Grade Tracker application.

Provides different configuration classes for development, testing, and production.
"""

import os
from datetime import timedelta

# Base directory of the application
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration with default settings."""

    # Flask secret key for sessions
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-CHANGE-IN-PRODUCTION'

    # Database
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session configuration
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # Email Configuration (Gmail)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('GMAIL_EMAIL')
    MAIL_PASSWORD = os.environ.get('GMAIL_APP_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('GMAIL_EMAIL')

    # File Paths
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    REPORTS_PDF_DIR = os.path.join(DATA_DIR, 'reports', 'pdf')
    REPORTS_JPEG_DIR = os.path.join(DATA_DIR, 'reports', 'jpeg')
    EXCEL_ORIGINAL_DIR = os.path.join(DATA_DIR, 'original')
    EXCEL_ENHANCED_DIR = os.path.join(DATA_DIR, 'enhanced')
    BACKUPS_DIR = os.path.join(DATA_DIR, 'backups')

    # Report Settings
    REPORT_RETENTION_DAYS = int(os.environ.get('REPORT_RETENTION_DAYS', 90))

    # Email Settings
    EMAIL_BATCH_DELAY = int(os.environ.get('EMAIL_BATCH_DELAY', 2))  # seconds
    EMAIL_MAX_RETRIES = 3

    # Pagination
    STUDENTS_PER_PAGE = 20

    # Grade calculation weights
    GRADE_WEIGHTS = {
        'lq': 0.25,  # 25%
        'exam1': 0.225,  # 22.5%
        'exam2': 0.225,  # 22.5%
        'exam3': 0.225,  # 22.5%
        'exam4': 0.225,  # 22.5%
        'attendance': 0.10,  # 10%
    }

    # Passing grade threshold
    PASSING_GRADE = 75


class DevelopmentConfig(Config):
    """Development environment configuration."""

    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('DEV_DATABASE_URL') or \
        f'sqlite:///{os.path.join(BASE_DIR, "grade_tracker_dev.db")}'
    SQLALCHEMY_ECHO = True  # Log SQL queries


class ProductionConfig(Config):
    """Production environment configuration."""

    DEBUG = False
    TESTING = False

    # Use PostgreSQL in production
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')

    # Enhanced security for production
    SESSION_COOKIE_SECURE = True  # HTTPS only
    PREFERRED_URL_SCHEME = 'https'

    # Stronger session protection
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Strict'


class TestingConfig(Config):
    """Testing environment configuration."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'  # In-memory database for tests
    WTF_CSRF_ENABLED = False  # Disable CSRF for testing


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
