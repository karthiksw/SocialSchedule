#!/usr/bin/env python3
"""
Quick fix for data processing issue
The problem is that PostgreSQL JSONB data is already parsed but the function expects JSON strings
"""

def fix_routes_data_parsing():
    """Apply quick fix to routes.py for PostgreSQL JSONB data handling"""
    
    print("🔧 APPLYING QUICK DATA PARSING FIX")
    print("="*50)
    
    # Read the file with proper encoding
    try:
        with open('routes.py', 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
    except Exception as e:
        print(f"❌ Could not read routes.py: {e}")
        return False
    
    # Find the problematic lines and fix them
    old_line = "metric_data = json.loads(metric.value) if metric.value else {}"
    new_line = """# Handle different value formats (PostgreSQL JSONB vs JSON string)
                if metric.value is None:
                    metric_data = {}
                elif isinstance(metric.value, (dict, list)):
                    # Already parsed (PostgreSQL JSONB)
                    metric_data = metric.value
                elif isinstance(metric.value, str):
                    try:
                        metric_data = json.loads(metric.value)
                    except:
                        metric_data = {}
                else:
                    metric_data = {}"""
    
    # Replace all occurrences
    if old_line in content:
        new_content = content.replace(old_line, new_line)
        
        # Also fix the language processing to skip invalid keys
        old_lang_check = "if lang == 'total_lines_of_code' or not isinstance(lang, str):"
        new_lang_check = "if (lang in ['total_lines_of_code', 'total_bytes', 'language_count'] or not isinstance(lang, str) or not isinstance(lines, (int, float))):"
        
        if old_lang_check in new_content:
            new_content = new_content.replace(old_lang_check, new_lang_check)
            print("✅ Fixed language processing check")
        
        # Write back with proper encoding
        try:
            with open('routes.py', 'w', encoding='utf-8') as f:
                f.write(new_content)
            print("✅ Applied data parsing fix to routes.py")
            return True
        except Exception as e:
            print(f"❌ Could not write routes.py: {e}")
            return False
    else:
        print("❌ Could not find target line to replace")
        return False

if __name__ == '__main__':
    fix_routes_data_parsing() 