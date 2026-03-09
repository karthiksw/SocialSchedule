#!/usr/bin/env python3
"""
Test the new application structure
"""

try:
    from app import create_app
    print("✅ App factory imported successfully")
    
    app = create_app('development')
    print("✅ App created successfully")
    
    with app.app_context():
        from app.models.database import db
        print("✅ Database imported successfully")
        
        from app.models.models import Team
        print("✅ Models imported successfully")
        
        from app.views.routes import main_bp
        print("✅ Routes imported successfully")
    
    print("🎉 New structure is working perfectly!")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
except Exception as e:
    print(f"❌ Error: {e}") 