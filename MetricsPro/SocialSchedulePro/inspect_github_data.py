#!/usr/bin/env python3
"""
Inspect actual GitHub metrics data structure
"""

import sys
import os
import json
from datetime import datetime

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def inspect_github_data():
    """Inspect the actual structure of GitHub metrics data"""
    
    print("🔍 INSPECTING GITHUB METRICS DATA STRUCTURE")
    print("=" * 60)
    
    try:
        from database_new import create_app
        from models_new import MetricEnhanced
        from services.postgresql_metrics_service import postgresql_metrics_service
        
        app = create_app()
        
        with app.app_context():
            # Get Team 1 GitHub metrics (the one with processing issues)
            print("\n📊 TEAM 1 GITHUB METRICS (Processing Issues)")
            print("-" * 50)
            
            team1_metrics = postgresql_metrics_service.get_team_metrics(
                team_id=1,
                source='github',
                days=365
            )
            
            print(f"Total GitHub metrics for Team 1: {len(team1_metrics)}")
            
            for i, metric in enumerate(team1_metrics):
                print(f"\n🔹 METRIC {i+1}:")
                print(f"   Type: {metric.get('metric_type', 'Unknown')}")
                print(f"   Timestamp: {metric.get('timestamp', 'Unknown')}")
                
                # Parse the value
                value = metric.get('value', '{}')
                if isinstance(value, str):
                    try:
                        parsed_value = json.loads(value)
                        print(f"   Value (parsed JSON):")
                        print(f"      {json.dumps(parsed_value, indent=6)}")
                    except:
                        print(f"   Value (raw string): {value}")
                else:
                    print(f"   Value (direct): {value}")
                
                metadata = metric.get('metadata', {})
                print(f"   Metadata: {metadata}")
            
            # Now check Team 6 (the one with some success)
            print(f"\n📊 TEAM 6 GITHUB METRICS (Some Success)")
            print("-" * 50)
            
            team6_metrics = postgresql_metrics_service.get_team_metrics(
                team_id=6,
                source='github',
                days=365
            )
            
            print(f"Total GitHub metrics for Team 6: {len(team6_metrics)}")
            
            for i, metric in enumerate(team6_metrics[:2]):  # Show first 2
                print(f"\n🔹 METRIC {i+1}:")
                print(f"   Type: {metric.get('metric_type', 'Unknown')}")
                print(f"   Timestamp: {metric.get('timestamp', 'Unknown')}")
                
                # Parse the value
                value = metric.get('value', '{}')
                if isinstance(value, str):
                    try:
                        parsed_value = json.loads(value)
                        print(f"   Value (parsed JSON):")
                        print(f"      {json.dumps(parsed_value, indent=6)}")
                    except:
                        print(f"   Value (raw string): {value}")
                else:
                    print(f"   Value (direct): {value}")
                
                metadata = metric.get('metadata', {})
                print(f"   Metadata: {metadata}")
            
            # Test the specific problematic logic
            print(f"\n🚨 TESTING PROBLEMATIC LOGIC")
            print("-" * 50)
            
            for metric in team1_metrics:
                metric_type = metric.get('metric_type', '')
                if metric_type == 'languages':
                    print(f"\n🔹 Found 'languages' metric:")
                    
                    value = metric.get('value', '{}')
                    if isinstance(value, str):
                        try:
                            metric_data = json.loads(value)
                        except:
                            metric_data = {}
                    else:
                        metric_data = value
                    
                    print(f"   metric_data type: {type(metric_data)}")
                    print(f"   metric_data: {metric_data}")
                    
                    # Test the problematic logic
                    languages = metric_data if isinstance(metric_data, dict) else {}
                    print(f"   languages type: {type(languages)}")
                    print(f"   languages: {languages}")
                    
                    for lang, lines in languages.items():
                        print(f"   🔸 Language: {lang}, Lines type: {type(lines)}, Value: {lines}")
                        
                        # This is where the error occurs
                        if not isinstance(lines, (int, float)):
                            print(f"   ❌ ERROR! 'lines' is not a number: {lines}")
                            print(f"      Type: {type(lines)}")
                            print(f"      This will cause: 'int' += 'dict' error")
                        else:
                            print(f"   ✅ OK! 'lines' is a number: {lines}")
            
            print(f"\n🎯 SUMMARY:")
            print("The dashboard processing fails because GitHub language data")
            print("contains nested dictionaries instead of simple integer values.")
            print("We need to fix the processing logic to handle this correctly.")
                    
    except Exception as e:
        print(f"❌ Inspect script failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    inspect_github_data() 