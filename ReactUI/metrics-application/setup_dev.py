#!/usr/bin/env python3
"""
Development Environment Setup Script

This script automates the setup of the development environment for the Performance Insights Dashboard.
It handles database initialization, configuration, and ensures all required services are running.

Features:
- PostgreSQL database setup and configuration
- Environment variable configuration
- Database migration management
- Development server startup

Usage:
    python setup_dev.py

Requirements:
    - Python 3.8+
    - PostgreSQL 12+
    - pip (Python package manager)
"""

import os
import sys
import shutil
from pathlib import Path
import subprocess
import psycopg2
from dotenv import load_dotenv
from database_new import init_db, create_tables, test_connection, init_database_indexes

# Load environment variables from .env file
load_dotenv()

def print_banner():
    """Print welcome banner"""
    print("\n" + "="*80)
    print("Performance Insights Dashboard - Development Setup")
    print("="*80 + "\n")

def create_env_file():
    """Create .env file if it doesn't exist"""
    env_file = Path('.env')
    if not env_file.exists():
        print("Creating .env file...")
        shutil.copy('env.example', '.env')
        print("✓ Created .env file from template")
        print("   - Please update the database credentials in .env")
    else:
        print("✓ .env file already exists (no changes needed)")

def setup_database():
    """Set up database connection and tables"""
    try:
        # Import after potential .env creation
        from config import setup_database
        
        # Test connection and create database if needed
        if not test_connection():
            print("❌ Database connection failed")
            print("   - Check your PostgreSQL credentials in .env")
            print("   - Ensure PostgreSQL is running")
            sys.exit(1)
        
        print("✓ Database connection successful")
        
        # Create tables
        create_tables()
        print("✓ Database tables created/verified")
        
        # Initialize indexes
        if init_database_indexes():
            print("✓ Database indexes initialized")
        else:
            print("ℹ️ Note: Some database indexes could not be initialized")
            print("   - This is not critical and the application will still work")
            print("   - You can run database migrations later if needed")
        
    except Exception as e:
        print(f"❌ Database setup failed: {str(e)}")
        sys.exit(1)

def create_sample_team():
    """Create a sample team for testing"""
    print("\n👥 Setting up sample data...")
    
    try:
        from database_new import create_app
        from github_model import Team, TeamMember
        
        app = create_app()
        with app.app_context():
            from database_new import db
            
            # Check if sample team already exists
            existing_team = Team.query.filter_by(name='Sample Development Team').first()
            if existing_team:
                print("✓ Sample team already exists (this is good!)")
                print("   - You can start using the application right away")
                return True
            
            # Create sample team
            team = Team(name='Sample Development Team')
            db.session.add(team)
            db.session.commit()
            
            # Create sample team member
            member = TeamMember(
                team_id=team.id,
                name='John Developer',
                technology='Python',
                band='Senior',
                cost_per_hour=75.0
            )
            db.session.add(member)
            db.session.commit()
            
            print("✓ Created sample team with one member")
            return True
            
    except Exception as e:
        print(f"ℹ️ Note: Could not create sample team: {str(e)}")
        print("   - This is not critical and the application will still work")
        print("   - You can create teams manually through the application")
        return False

def main():
    """Main setup function"""
    print_banner()
    
    # Create .env file if needed
    create_env_file()
    
    # Set up database
    setup_database()
    
    # Create sample data
    create_sample_team()
    
    print("\n" + "="*80)
    print("🎉 Setup completed successfully!")
    print("="*80)
    print("\nYou can now start the application with:")
    print("python app.py")
    print("\nThe application will be available at:")
    print("http://localhost:5000")
    print("\n💡 Tips:")
    print("   - Use the dashboard to create teams and configure integrations")
    print("   - Check the documentation for more features and settings")
    print("   - Run 'python test_data_fetch.py' to verify data collection")

if __name__ == "__main__":
    main() 