#!/usr/bin/env python3
"""
Quick Start Script: Initialize X-Ray Database
Run this once to set up your database with all tables, indexes, triggers, and views
"""

import sys
import os
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.database_migrations.xray.create_xray_table import init_database
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost:5432/qc_db"
)


def main():
    print("\n" + "=" * 60)
    print("  X-Ray Detection Database Initialization")
    print("=" * 60)
    print(f"\n  Database URL: {DATABASE_URL}")
    print("\n  Initializing database...")
    print("-" * 60)

    try:
        success = init_database(DATABASE_URL)

        if success:
            print("\n" + "-" * 60)
            print("\n  SUCCESS! Database initialized completely!")
            print("\n  What was created:")
            print("    - xray_data table")
            print("    - xray_data_audit table")
            print("    - 9 performance indexes")
            print("    - Automatic timestamp trigger")
            print("    - Formatted view (vw_xray_records)")

            print("\n  Next Steps:")
            print("    1. Start your backend: python main.py")
            print("    2. Go to: http://localhost:3000/documentations/xray/create")
            print("    3. Fill and submit the X-Ray form")
            print("    4. Data will be saved to PostgreSQL automatically!")

            print("\n  Verify with:")
            print("    psql -d your_db -c 'SELECT * FROM xray_data;'")
            print("    psql -d your_db -c 'SELECT * FROM vw_xray_records;'")

            print("\n" + "=" * 60 + "\n")
            return 0

        else:
            print("\n  Database initialization failed!")
            return 1

    except Exception as e:
        print(f"\n  Error: {e}")
        print("\n  Troubleshooting:")
        print("    - Check PostgreSQL is running")
        print("    - Verify DATABASE_URL in .env")
        print("    - Ensure user has CREATE TABLE privileges")
        print("    - Test with: psql <connection-string>")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
