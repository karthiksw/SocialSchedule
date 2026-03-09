#!/usr/bin/env python3
"""
Performance Insights Dashboard - Developer Setup Script

This script helps new developers set up the application quickly by:
1. Creating a .env file with default settings
2. Testing database connectivity
3. Creating the database if it doesn't exist
4. Setting up initial tables
5. Providing helpful next steps

Run this before starting development:
    python setup_dev.py
"""

import os
import sys
import shutil
from pathlib import Path

def print_banner():
    """Print setup banner"""
    print("🚀 Performance Insights Dashboard - Developer Setup")
    print("=" * 60)
    print()

def setup_env_file():
    """Create .env file from example if it doesn't exist"""
    env_file = Path('.env')
    example_file = Path('env.example')
    
    if env_file.exists():
        print("✅ .env file already exists")
        return True
    
    if not example_file.exists():
        print("❌ env.example file not found")
        return False
    
    try:
        shutil.copy(example_file, env_file)
        print("✅ Created .env file from env.example")
        print("💡 Edit .env file to customize database settings")
        return True
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False

def test_database_setup():
    """Test database connectivity and setup"""
    print("\n🔧 Testing database setup...")
    
    try:
        # Import after potential .env creation
        from config import setup_database, test_database_connection
        
        # Test connection and create database if needed
        if setup_database():
            print("✅ Database connection successful")
            return True
        else:
            print("❌ Database setup failed")
            return False
            
    except Exception as e:
        print(f"❌ Database setup error: {e}")
        print("\n💡 Common solutions:")
        print("   1. Make sure PostgreSQL is running")
        print("   2. Update database credentials in .env file")
        print("   3. Create database manually: createdb demoinsightsdb")
        return False

def setup_database_tables():
    """Create database tables"""
    print("\n📊 Setting up database tables...")
    
    try:
        from database_new import create_app
        from models_new import Team, TeamMember, Configuration, Repository, Metric, DataRefresh, BatchJobAudit, BatchJobConfig, MetricEnhanced
        
        app = create_app()
        with app.app_context():
            from database_new import db
            db.create_all()
            print("✅ Database tables created successfully")
            return True
            
    except Exception as e:
        print(f"❌ Failed to create database tables: {e}")
        return False

def check_dependencies():
    """Check if required dependencies are installed"""
    print("\n📦 Checking dependencies...")
    
    required_packages = [
        'flask', 'sqlalchemy', 'psycopg2', 'requests', 
        'python-dotenv', 'flask-sqlalchemy'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n💡 Install missing packages:")
        print(f"   pip install {' '.join(missing_packages)}")
        return False
    
    return True

def create_sample_team():
    """Create a sample team for testing"""
    print("\n👥 Creating sample team...")
    
    try:
        from database_new import create_app
        from models_new import Team, TeamMember
        
        app = create_app()
        with app.app_context():
            from database_new import db
            
            # Check if sample team already exists
            existing_team = Team.query.filter_by(name='Sample Development Team').first()
            if existing_team:
                print("✅ Sample team already exists")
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
            
            print("✅ Created sample team with one member")
            return True
            
    except Exception as e:
        print(f"❌ Failed to create sample team: {e}")
        return False

def print_next_steps():
    """Print helpful next steps for developers"""
    print("\n🎯 Next Steps:")
    print("=" * 40)
    print("1. Start the application:")
    print("   python app.py")
    print()
    print("2. Open your browser:")
    print("   http://localhost:5000")  # Keep as-is for development instructions
    print()
    print("3. Configure external tools (optional):")
    print("   - Go to Teams tab")
    print("   - Add GitHub, Jira, or SonarCube URLs and tokens")
    print("   - Scan repositories and fetch metrics")
    print()
    print("4. Test the application:")
    print("   python test_data_fetch.py")
    print()
    print("💡 Tips:")
    print("   - Edit .env file to customize settings")
    print("   - Check config.py for all configuration options")
    print("   - Use 'Seed Test Data' button for demo data")
    print("   - Check logs if you encounter issues")

def main():
    """Main setup function"""
    print_banner()
    
    success_count = 0
    total_steps = 5
    
    # Step 1: Check dependencies
    if check_dependencies():
        success_count += 1
    
    # Step 2: Setup .env file
    if setup_env_file():
        success_count += 1
    
    # Step 3: Test database
    if test_database_setup():
        success_count += 1
    
    # Step 4: Setup tables
    if setup_database_tables():
        success_count += 1
    
    # Step 5: Create sample data
    if create_sample_team():
        success_count += 1
    
    # Summary
    print(f"\n📋 Setup Summary: {success_count}/{total_steps} steps completed")
    
    if success_count == total_steps:
        print("🎉 Setup completed successfully!")
        print_next_steps()
    else:
        print("⚠️  Setup completed with some issues.")
        print("💡 Fix the issues above and run 'python setup_dev.py' again")
        print("   or manually start with 'python app.py'")

if __name__ == "__main__":
    main() 