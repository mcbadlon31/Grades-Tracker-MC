"""
Application entry point for Grade Tracker.

Run this file to start the Flask development server.
"""

import os
from app import create_app
from app.extensions import db
from app.models import User, Student, Teacher, Report, SystemSettings

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Create app instance
app = create_app(os.environ.get('FLASK_ENV', 'development'))


@app.shell_context_processor
def make_shell_context():
    """Make database models available in Flask shell."""
    return {
        'db': db,
        'User': User,
        'Student': Student,
        'Teacher': Teacher,
        'Report': Report,
        'SystemSettings': SystemSettings
    }


@app.cli.command()
def init_db():
    """Initialize the database."""
    db.create_all()
    print('Database tables created successfully!')


@app.cli.command()
def create_admin():
    """Create an admin teacher user."""
    email = input('Enter admin email: ')
    password = input('Enter admin password: ')
    name = input('Enter admin name: ')

    # Check if user already exists
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        print(f'User with email {email} already exists!')
        return

    # Create user
    user = User(email=email, user_type='teacher')
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    # Create teacher profile
    teacher = Teacher(user_id=user.id, name=name)
    db.session.add(teacher)

    db.session.commit()
    print(f'Admin teacher created successfully! Email: {email}')


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
