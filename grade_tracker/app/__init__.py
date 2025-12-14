"""
Flask application factory.

Creates and configures the Flask application instance.
"""

import os
from flask import Flask
from config import config


def create_app(config_name=None):
    """
    Create and configure the Flask application.

    Args:
        config_name: Configuration to use ('development', 'production', 'testing')

    Returns:
        Configured Flask app instance
    """
    # Create Flask app
    app = Flask(__name__)

    # Load configuration
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app.config.from_object(config[config_name])

    # Initialize extensions
    from app.extensions import db, migrate, login_manager, mail, bcrypt

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    mail.init_app(app)
    bcrypt.init_app(app)

    # Register user loader for Flask-Login
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from app.auth import routes as auth_routes
    from app.teacher import routes as teacher_routes
    from app.student import routes as student_routes

    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(teacher_routes.bp)
    app.register_blueprint(student_routes.bp)

    # Add root route
    @app.route('/')
    def index():
        from flask import redirect, url_for
        from flask_login import current_user
        if current_user.is_authenticated:
            if current_user.user_type == 'teacher':
                return redirect(url_for('teacher.dashboard'))
            else:
                return redirect(url_for('student.dashboard'))
        return redirect(url_for('auth.login'))

    # Register error handlers
    register_error_handlers(app)

    # Create necessary directories
    create_directories(app)

    return app


def register_error_handlers(app):
    """Register error handlers for the application."""

    @app.errorhandler(404)
    def not_found_error(error):
        from flask import render_template
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        from flask import render_template
        from app.extensions import db
        db.session.rollback()
        return render_template('errors/500.html'), 500

    @app.errorhandler(403)
    def forbidden_error(error):
        from flask import render_template
        return render_template('errors/403.html'), 403


def create_directories(app):
    """Create necessary directories if they don't exist."""
    directories = [
        app.config['DATA_DIR'],
        app.config['REPORTS_PDF_DIR'],
        app.config['REPORTS_JPEG_DIR'],
        app.config['EXCEL_ORIGINAL_DIR'],
        app.config['EXCEL_ENHANCED_DIR'],
        app.config['BACKUPS_DIR'],
    ]

    for directory in directories:
        os.makedirs(directory, exist_ok=True)
