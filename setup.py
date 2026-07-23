# -*- coding: utf-8 -*-
"""
setup.py -- Smart Attendance System
Auto-creates required directories and initializes the SQLite database.
Run once before starting the application.
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DIRS = [
    'database',
    'face_data',
    'uploads/students',
    'alerts/unknown',
    'static/css',
    'static/js',
    'static/assets',
    'templates',
    'modules',
]

print("=" * 55)
print("  Smart Attendance System — Setup")
print("  Author: Shivam Kumar | GEC Bhubaneswar")
print("=" * 55)

# ── Create Directories ────────────────────────────────────────────────────────
print("\n[1/3] Creating directories...")
for d in DIRS:
    path = os.path.join(BASE_DIR, d)
    os.makedirs(path, exist_ok=True)
    print(f"  [OK]  {d}/")

# ── Initialize Database ───────────────────────────────────────────────────────
print("\n[2/3] Initializing database...")
try:
    sys.path.insert(0, BASE_DIR)
    from modules.db import init_db
    init_db()
    print("  [OK] Database created at database/attendance.db")
    print("  [OK] Default admin account: admin / admin123")
except Exception as e:
    print(f"  [ERR] Database error: {e}")
    print("     Make sure Flask and other dependencies are installed.")

# ── Check Dependencies ────────────────────────────────────────────────────────
print("\n[3/3] Checking dependencies...")
deps = {
    'flask':            'Flask',
    'cv2':              'OpenCV (opencv-python)',
    'numpy':            'NumPy',
    'pandas':           'Pandas',
    'openpyxl':         'OpenPyXL',
    'PIL':              'Pillow',
    'face_recognition': 'face_recognition (AI mode)',
}

for module, label in deps.items():
    try:
        __import__(module)
        print(f"  [OK]  {label}")
    except ImportError:
        if module == 'face_recognition':
            print(f"  [WARN] {label} -- NOT INSTALLED (Demo/OpenCV mode will be used)")
            print(f"     To install: pip install face-recognition")
            print(f"     Requires: CMake + Visual C++ Build Tools on Windows")
        else:
            print(f"  [ERR] {label} -- NOT INSTALLED")
            print(f"     Run: pip install -r requirements.txt")

print("\n" + "=" * 55)
print("  Setup complete! Start the server with:")
print("    python app.py")
print("  Then open: http://127.0.0.1:5000")
print("  Login with: admin / admin123")
print("=" * 55)
