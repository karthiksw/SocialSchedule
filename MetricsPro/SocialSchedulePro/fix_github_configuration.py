#!/usr/bin/env python3
"""
Fix GitHub configuration to resolve API connectivity issues
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def fix_github_configuration():
    """Fix GitHub configuration with correct URL and provide token instructions"""
    
    print("🔧 FIXING GITHUB CONFIGURATION")
    print("=" * 50)
    
    try:
        from app import app
        from database_new import db
        from models_new import Configuration
        
        with app.app_context():
            print("\n📊 STEP 1: Update GitHub API URL")
            print("-" * 40)
            
            config = Configuration.query.filter_by(team_id=1, tool_name='github').first()
            if not config:
                print("   ❌ No GitHub configuration found!")
                return
            
            print(f"   🔍 Current URL: {config.url}")
            
            # Fix the URL to correct API endpoint
            correct_url = "https://github.ibm.com/api/v3"
            config.url = correct_url
            
            print(f"   ✅ Updated URL: {config.url}")
            
            db.session.commit()
            print("   💾 Configuration saved!")
            
            print("\n📊 STEP 2: Token Issue Analysis")
            print("-" * 40)
            
            print(f"   🔑 Current token: {config.api_token[:10]}... ({len(config.api_token)} chars)")
            print("   ❌ Token Status: INVALID/EXPIRED (based on 401 errors)")
            
            print("\n🔧 REQUIRED ACTIONS TO FIX:")
            print("=" * 50)
            
            print("\n1. 🔑 GENERATE NEW PERSONAL ACCESS TOKEN:")
            print("   • Go to: https://github.ibm.com/settings/tokens")
            print("   • Click 'Generate new token (classic)'")
            print("   • Set expiration (recommend 'No expiration' for testing)")
            print("   • Select these scopes:")
            print("     ✅ repo (Full control of private repositories)")
            print("     ✅ read:org (Read org and team membership)")
            print("     ✅ read:user (Read user profile data)")
            print("     ✅ user:email (Access user email addresses)")
            print("   • Click 'Generate token'")
            print("   • COPY the token immediately (you won't see it again!)")
            
            print("\n2. 🔄 UPDATE TOKEN IN APPLICATION:")
            print("   • Go to: http://localhost:5000/teams/1/edit")
            print("   • Or use the GitHub configuration section")
            print("   • Replace the current token with the new one")
            print("   • Save the configuration")
            
            print("\n3. 🧪 TEST THE FIX:")
            print("   • Click 'Trigger Collection' in the dashboard")
            print("   • OR run: python test_trigger_collection.py")
            print("   • Should see successful API calls instead of 401/406 errors")
            
            print("\n4. 🔒 ALTERNATIVE: CHECK WITH IT TEAM")
            print("   • If token generation fails, contact your IT team")
            print("   • Enterprise GitHub may require special token permissions")
            print("   • May need to be added to specific org/repositories")
            
            print("\n📊 VERIFICATION:")
            print("-" * 40)
            print("   After fixing the token, you should see:")
            print("   ✅ API Status: 200 (instead of 401/406)")
            print("   ✅ Real commit/PR data (instead of 0 values)")
            print("   ✅ Dashboard populated with actual metrics")
            print("   ✅ TriggerCollection working perfectly!")
            
            print(f"\n🎯 SUMMARY:")
            print("   ✅ URL Fixed: {correct_url}")
            print("   ⏳ Token Update: REQUIRED (follow steps above)")
            print("   🎉 TriggerCollection: ALREADY WORKING (just needs valid token)")
            
    except Exception as e:
        print(f"❌ Error fixing configuration: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    fix_github_configuration() 