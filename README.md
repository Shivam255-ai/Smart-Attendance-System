# Smart Attendance System

> AI-powered attendance management using face recognition — B.Tech CSE Final Year Project  
> **Author:** Shivam Kumar | **Institution:** Gandhi Engineering College (GEC), Bhubaneswar

---

## Features

- 🎓 **Face Recognition Attendance** — Real-time AI-powered face detection via webcam
- 🛡️ **Proxy Prevention** — Confidence thresholds reject low-quality matches  
- 🚨 **Unknown Face Alerts** — Unregistered faces trigger alerts and are saved as snapshots  
- 📊 **Dashboard** — Live stats, weekly chart, and recent activity feed  
- 📋 **Attendance Records** — Filter by date, student, or status  
- 📤 **Export Reports** — Download attendance data as CSV or Excel  
- ✍️ **Manual Mode** — Fallback manual attendance entry by Student ID  
- 🔐 **Admin Login** — Secure session-based authentication  

---

## Technology Stack

| Layer            | Technology                           |
|------------------|--------------------------------------|
| Backend          | Python 3.8+ · Flask                  |
| Face Recognition | face_recognition · dlib · OpenCV     |
| Database         | SQLite (via Python sqlite3)           |
| Frontend         | HTML5 · Vanilla CSS · JavaScript     |
| Data Processing  | NumPy · Pandas · OpenPyXL · Pillow   |
| Charts           | Chart.js (CDN)                       |

---

## Installation

### Step 1 — Prerequisites

- Python 3.8 or higher
- pip
- A webcam
- **For full AI mode (face_recognition):** CMake + Visual C++ Build Tools

Install CMake for Windows: https://cmake.org/download/

### Step 2 — Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note:** If `face_recognition` fails to install, the system will automatically run in **Demo Mode** using OpenCV Haar cascades. All other features work identically.

### Step 3 — Run Setup

```bash
python setup.py
```

This creates required directories, initializes the database, and verifies all dependencies.

### Step 4 — Start the Server

```bash
python app.py
```

Open your browser: **http://127.0.0.1:5000**

---

## Default Login

| Username | Password  |
|----------|-----------|
| `admin`  | `admin123`|

---

## Usage Guide

### Register Students
1. Go to **Register Students** in the sidebar
2. Fill in Student ID, Name, and Department
3. Either **upload a photo** or **capture from webcam**
4. Click **Register Student** — face encoding is generated automatically

### Mark Attendance
1. Go to **Live Attendance**
2. Click **▶ Start Session**
3. Students enter the camera frame — recognized students are automatically marked present
4. Use **Manual Attendance** at the bottom as a fallback

### Export Reports
1. Go to **Reports & Export**
2. Apply filters (date/student/status) if needed
3. Click **Download CSV** or **Download Excel**

---

## Recognition Modes

| Mode       | Accuracy | Requirement                      |
|------------|----------|----------------------------------|
| AI Mode    | 90%+     | `face_recognition` + dlib + CMake|
| Demo Mode  | —        | OpenCV only (auto-fallback)      |

The active mode is shown in the top-right badge on every page.

---

## Project Structure

```
smart attendance/
├── app.py               # Flask application & routes
├── setup.py             # Setup script
├── requirements.txt     # Python dependencies
├── modules/
│   ├── db.py            # SQLite database helpers
│   ├── face_engine.py   # Face recognition engine
│   └── reports.py       # CSV/Excel export
├── templates/           # Jinja2 HTML templates
├── static/
│   ├── css/style.css    # Global stylesheet
│   └── js/              # JavaScript modules
├── database/            # SQLite database (auto-created)
├── face_data/           # Facial encodings pickle file
├── uploads/students/    # Student photos
└── alerts/unknown/      # Unknown face snapshots
```

---

## Database Schema

| Table        | Key Fields                                          |
|--------------|-----------------------------------------------------|
| `students`   | student_id, name, department, photo_path, encoding_path |
| `attendance` | student_id, date, time, status, confidence          |
| `alerts`     | image_path, timestamp, alert_type, note             |
| `users`      | username, password, role                            |

---

## License

MIT License — Free to use for educational purposes.

---

*Smart Attendance System v1.0 · GEC Bhubaneswar · B.Tech CSE 3rd Year*
