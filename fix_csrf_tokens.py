#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
סקריפט לתיקון אוטומטי של בעיות CSRF במערכת BDN-HOST
הסקריפט מוסיף CSRF tokens לכל הטפסים עם method="POST"
"""

import os
import re
import sys
from pathlib import Path


def fix_csrf_tokens(directory):
    """תיקון אוטומטי של CSRF tokens בכל קבצי HTML"""
    template_dir = Path(directory)
    fixed_files = []
    total_forms = 0

    # רגקס למציאת טפסים עם method="POST" שחסרים CSRF
    form_pattern = r'<form[^>]*method=["\']POST["\'][^>]*>(?!\s*<input[^>]*name=["\']csrf_token["\'])'

    for html_file in template_dir.rglob("*.html"):
        try:
            with open(html_file, "r", encoding="utf-8") as f:
                content = f.read()

            original_content = content
            forms_found = re.findall(form_pattern, content, re.IGNORECASE | re.DOTALL)

            if forms_found:
                print(f"🔍 בדיקת {html_file.name}...")

                for i, form_match in enumerate(forms_found, 1):
                    # הוסף CSRF token אחרי תג <form>
                    csrf_line = '            <input type="hidden" name="csrf_token" value="{{ csrf_token() }}"/>\n'
                    new_form = form_match + "\n" + csrf_line
                    content = content.replace(form_match, new_form, 1)
                    print(f"   ✅ טופס #{i} תוקן")
                    total_forms += 1

                # שמור את הקובץ אם היו שינויים
                if content != original_content:
                    with open(html_file, "w", encoding="utf-8") as f:
                        f.write(content)
                    fixed_files.append(str(html_file))
                    print(f"💾 נשמר: {html_file}")

        except Exception as e:
            print(f"❌ שגיאה בקובץ {html_file}: {e}")

    # סיכום
    print(f"\n🎉 התיקון הושלם!")
    print(f"📊 סטטיסטיקות:")
    print(f"   • קבצים מתוקנים: {len(fixed_files)}")
    print(f"   • טפסים מתוקנים: {total_forms}")

    if fixed_files:
        print(f"\n📁 קבצים שתוקנו:")
        for file_path in fixed_files:
            rel_path = os.path.relpath(file_path, directory)
            print(f"   • {rel_path}")

    return len(fixed_files), total_forms


def main():
    """פונקציה ראשית"""
    current_dir = Path(__file__).parent
    templates_dir = current_dir / "templates"

    if not templates_dir.exists():
        print("❌ תיקיית templates לא נמצאה!")
        return False

    print("🚀 מתחיל תיקון אוטומטי של CSRF tokens...")
    print(f"📂 תיקיית templates: {templates_dir}")

    fixed_files, total_forms = fix_csrf_tokens(templates_dir)

    if fixed_files > 0:
        print(f"\n✨ תיקון מוצלח!")
        print(f"בעיות ה-CSRF תוקנו ב-{fixed_files} קבצים")
        return True
    else:
        print(f"\nℹ️  לא נמצאו בעיות CSRF לתיקון")
        return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
