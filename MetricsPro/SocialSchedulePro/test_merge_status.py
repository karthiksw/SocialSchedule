#!/usr/bin/env python3
"""
Test script to check the current merge status of PR Quality and Code Quality UI
"""

import sys
import os

def check_ui_files():
    """Check if the UI files contain the expected merged content"""
    print("🔍 Checking UI merge status...")
    
    # Check main_dashboard_content.html
    try:
        with open('templates/main_dashboard_content.html', 'r', encoding='utf-8') as f:
            content = f.read()
            
        has_pr_quality = 'PR Quality Metrics' in content
        has_code_quality = 'Code Quality & Complexity' in content
        has_gradients = 'bg-gradient-primary' in content
        has_custom_styles = '.metric-card' in content
        
        print(f"📄 main_dashboard_content.html:")
        print(f"   ✅ PR Quality section: {has_pr_quality}")
        print(f"   ✅ Code Quality section: {has_code_quality}")
        print(f"   ✅ Custom gradients: {has_gradients}")
        print(f"   ✅ Custom styles: {has_custom_styles}")
        
        if all([has_pr_quality, has_code_quality, has_gradients, has_custom_styles]):
            print("   🎉 UI merge is COMPLETE!")
            return True
        else:
            print("   ⚠️ UI merge is INCOMPLETE")
            return False
            
    except Exception as e:
        print(f"   ❌ Error reading file: {e}")
        return False

def check_backend_support():
    """Check if the backend provides required variables"""
    print("\n🔍 Checking backend support...")
    
    try:
        with open('routes.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        has_pr_function = 'def process_pr_quality_metrics' in content
        has_code_function = 'def process_code_quality_metrics' in content
        has_pr_variable = 'pr_quality_metrics=' in content
        has_code_variable = 'code_quality_metrics=' in content
        
        print(f"📄 routes.py:")
        print(f"   ✅ PR quality function: {has_pr_function}")
        print(f"   ✅ Code quality function: {has_code_function}")
        print(f"   ✅ PR quality variable passed: {has_pr_variable}")
        print(f"   ✅ Code quality variable passed: {has_code_variable}")
        
        if has_pr_function and has_code_function:
            if has_pr_variable and has_code_variable:
                print("   🎉 Backend support is COMPLETE!")
                return True
            else:
                print("   ⚠️ Functions exist but variables not passed to template")
                return False
        else:
            print("   ❌ Backend functions missing")
            return False
            
    except Exception as e:
        print(f"   ❌ Error reading file: {e}")
        return False

def check_jira_integration():
    """Check if Jira integration is properly added"""
    print("\n🔍 Checking Jira integration...")
    
    try:
        # Check metrics.html for Jira sections
        with open('templates/metrics.html', 'r', encoding='utf-8') as f:
            content = f.read()
            
        has_jira_section = 'Jira Metrics Section' in content
        has_jira_charts = 'issueTypeChart' in content
        has_jira_config = 'Configure Jira' in content
        
        print(f"📄 metrics.html:")
        print(f"   ✅ Jira metrics section: {has_jira_section}")
        print(f"   ✅ Jira charts: {has_jira_charts}")
        print(f"   ✅ Jira configuration: {has_jira_config}")
        
        # Check teams.html for Jira configuration
        with open('templates/teams.html', 'r', encoding='utf-8') as f:
            teams_content = f.read()
            
        has_jira_config_form = 'jira_url' in teams_content
        
        print(f"📄 teams.html:")
        print(f"   ✅ Jira configuration form: {has_jira_config_form}")
        
        if all([has_jira_section, has_jira_charts, has_jira_config, has_jira_config_form]):
            print("   🎉 Jira integration is COMPLETE!")
            return True
        else:
            print("   ⚠️ Jira integration is INCOMPLETE")
            return False
            
    except Exception as e:
        print(f"   ❌ Error reading file: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 SocialSchedule Pro - Merge Status Check")
    print("=" * 50)
    
    ui_status = check_ui_files()
    backend_status = check_backend_support()
    jira_status = check_jira_integration()
    
    print("\n📊 Summary:")
    print("=" * 30)
    print(f"UI Merge: {'✅ Complete' if ui_status else '❌ Incomplete'}")
    print(f"Backend Support: {'✅ Complete' if backend_status else '❌ Incomplete'}")
    print(f"Jira Integration: {'✅ Complete' if jira_status else '❌ Incomplete'}")
    
    if ui_status and backend_status and jira_status:
        print("\n🎉 ALL SYSTEMS READY!")
        print("   Your application has successfully merged:")
        print("   • Working PR Quality & Code Quality UI")
        print("   • New Jira metrics integration")
        print("   • Enhanced backend support")
        print("\n💡 Next steps:")
        print("   1. Start the app: python start_app.py")
        print("   2. Visit: http://127.0.0.1:5000")
        print("   3. Select Team 2 and check metrics")
        return 0
    else:
        print("\n⚠️ MERGE INCOMPLETE")
        print("   Some components need attention.")
        if not backend_status:
            print("   • Backend needs variable passing fix")
        return 1

if __name__ == '__main__':
    sys.exit(main()) 