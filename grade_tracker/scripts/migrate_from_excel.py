"""
Migration Script: Excel to Database

This script:
1. Initializes the database
2. Creates tables
3. Imports student data from the enhanced Excel file
"""

import sys
import os

# Add parent directory to path to import app modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from app.extensions import db
from app.excel.importer import import_from_excel


def migrate_from_excel():
    """Main migration function."""
    print("=" * 60)
    print("Grade Tracker: Excel to Database Migration")
    print("=" * 60)

    # Create Flask app
    print("\n1. Creating Flask application...")
    app = create_app('development')

    with app.app_context():
        # Create database tables
        print("\n2. Creating database tables...")
        db.create_all()
        print("   [OK] Database tables created successfully!")

        # Import students from Excel
        print("\n3. Importing students from Excel...")
        excel_path = os.path.join(
            app.config['EXCEL_ENHANCED_DIR'],
            'Grade_Tracker_Enhanced.xlsx'
        )

        if not os.path.exists(excel_path):
            print(f"\n   ERROR: Excel file not found at: {excel_path}")
            print("   Please run the Excel enhancer first:")
            print("   python -m app.excel.enhancer")
            return False

        stats = import_from_excel(excel_path, update_existing=False)

        print("\n" + "=" * 60)
        print("Migration Complete!")
        print("=" * 60)
        print(f"\nResults:")
        print(f"  [+] Students created: {stats['created']}")
        print(f"  [+] Students updated: {stats['updated']}")
        print(f"  [-] Students skipped: {stats['skipped']}")
        if stats['errors']:
            print(f"\n  [!] Errors encountered: {len(stats['errors'])}")
            for error in stats['errors'][:5]:  # Show first 5 errors
                print(f"    - {error}")
            if len(stats['errors']) > 5:
                print(f"    ... and {len(stats['errors']) - 5} more errors")

        print("\n" + "=" * 60)
        print("Database is ready to use!")
        print("=" * 60)
        print("\nNext steps:")
        print("  1. Create an admin teacher account:")
        print("     python run.py create-admin")
        print("  2. Start the Flask application:")
        print("     python run.py")
        print("=" * 60)

        return True


if __name__ == '__main__':
    success = migrate_from_excel()
    sys.exit(0 if success else 1)
