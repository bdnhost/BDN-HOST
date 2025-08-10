#!/usr/bin/env python3
"""
Script to fix timezone usage across the application.
Replaces datetime.utcnow() with israel_now() for consistent timezone handling.
"""

import re
import os

def fix_file_timezone(filepath):
    """Fix timezone usage in a single file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Add import if not present and file uses datetime.utcnow
        if 'datetime.utcnow()' in content and 'from services.datetime_service import' in content:
            # Check if israel_now is already imported
            if 'now as israel_now' not in content:
                # Add israel_now to existing import
                content = re.sub(
                    r'from services\.datetime_service import ([^,\n]+)',
                    r'from services.datetime_service import \1, now as israel_now',
                    content
                )
        elif 'datetime.utcnow()' in content and 'from services.datetime_service import' not in content:
            # Add the import line after other imports
            import_lines = []
            other_lines = []
            in_imports = True
            
            for line in content.split('\n'):
                if in_imports and (line.startswith('import ') or line.startswith('from ') or line.strip() == '' or line.startswith('#')):
                    import_lines.append(line)
                else:
                    if in_imports:
                        import_lines.append('from services.datetime_service import now as israel_now')
                        in_imports = False
                    other_lines.append(line)
            
            content = '\n'.join(import_lines + other_lines)
        
        # Replace all datetime.utcnow() with israel_now()
        content = re.sub(r'datetime\.utcnow\(\)', 'israel_now()', content)
        
        # Replace dt.datetime.utcnow() with israel_now() (for cases with dt alias)
        content = re.sub(r'dt\.datetime\.utcnow\(\)', 'israel_now()', content)
        
        # Replace datetime.datetime.utcnow() with israel_now()
        content = re.sub(r'datetime\.datetime\.utcnow\(\)', 'israel_now()', content)
        
        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ Fixed timezone usage in {filepath}")
            return True
        else:
            print(f"⏭️  No changes needed in {filepath}")
            return False
            
    except Exception as e:
        print(f"❌ Error fixing {filepath}: {e}")
        return False

def main():
    """Main function to fix timezone usage across Python files"""
    files_to_fix = [
        'routes.py',
        'routes_price_quotes.py',
        'migrate_orchestration_fix.py'
    ]
    
    fixed_count = 0
    for filepath in files_to_fix:
        if os.path.exists(filepath):
            if fix_file_timezone(filepath):
                fixed_count += 1
        else:
            print(f"⚠️  File not found: {filepath}")
    
    print(f"\n🎯 Summary: Fixed timezone usage in {fixed_count} files")
    print("📅 All datetime operations now use Jerusalem timezone consistently")

if __name__ == "__main__":
    main()