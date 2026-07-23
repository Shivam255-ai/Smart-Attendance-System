"""
Smart Attendance System — Flask Application
Author: Shivam Kumar | GEC Bhubaneswar
"""

import os
import uuid
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, send_file, abort
)
from werkzeug.utils import secure_filename

from modules.db import (
    init_db, add_student, get_all_students, get_student_by_id,
    delete_student, update_student_encoding, mark_attendance,
    get_attendance, get_today_stats, get_weekly_stats,
    get_recent_attendance, get_marked_today,
    add_alert, get_all_alerts, delete_alert, verify_user
)
from modules.face_engine import (
    encode_face_from_path, encode_face_from_base64,
    recognize_from_base64, get_mode
)
from modules.reports import generate_csv, generate_excel, get_summary_stats

import io

# ── App Setup ─────────────────────────────────────────────────────────────────

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR  = os.path.join(BASE_DIR, 'uploads', 'students')
ALERTS_DIR  = os.path.join(BASE_DIR, 'alerts',  'unknown')

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(ALERTS_DIR, exist_ok=True)

ALLOWED_EXT = {'png', 'jpg', 'jpeg', 'webp'}

app = Flask(__name__)
app.secret_key = 'smart_attendance_secret_key_2024'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

# Init database on startup
init_db()


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT


# ── Auth Decorator ────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ── Auth Routes ───────────────────────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        user = verify_user(username, password)
        if user:
            session['user'] = user['username']
            session['role'] = user['role']
            flash('Welcome back, ' + user['username'] + '!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ── Dashboard ─────────────────────────────────────────────────────────────────

@app.route('/')
@login_required
def dashboard():
    stats   = get_today_stats()
    weekly  = get_weekly_stats()
    recent  = get_recent_attendance(10)
    mode    = get_mode()
    return render_template('index.html',
                           stats=stats, weekly=weekly,
                           recent=recent, mode=mode)


# ── Student Registration ──────────────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
@login_required
def register():
    students = get_all_students()
    if request.method == 'POST':
        action = request.form.get('action', 'register')

        if action == 'delete':
            sid = request.form.get('student_id')
            delete_student(sid)
            flash(f'Student {sid} deleted.', 'warning')
            return redirect(url_for('register'))

        # Registration
        student_id = request.form.get('student_id', '').strip().upper()
        name       = request.form.get('name', '').strip()
        department = request.form.get('department', '').strip()

        if not all([student_id, name, department]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('register'))

        photo_path    = None
        encoding_ok   = False
        encoding_msg  = ''

        # Handle file upload
        if 'photo' in request.files and request.files['photo'].filename:
            file = request.files['photo']
            if allowed_file(file.filename):
                filename   = secure_filename(f'{student_id}_{uuid.uuid4().hex[:6]}.jpg')
                save_path  = os.path.join(UPLOAD_DIR, filename)
                file.save(save_path)
                photo_path = f'students/{filename}'
                ok, msg    = encode_face_from_path(save_path, student_id)
                encoding_ok, encoding_msg = ok, msg
            else:
                flash('Invalid file type. Use JPG, PNG, or WEBP.', 'danger')
                return redirect(url_for('register'))

        # Handle webcam capture
        elif request.form.get('webcam_image'):
            b64 = request.form.get('webcam_image')
            ok, msg = encode_face_from_base64(b64, student_id)
            encoding_ok, encoding_msg = ok, msg
            if ok:
                # Save webcam image
                import base64, cv2
                try:
                    header, data = b64.split(',', 1)
                    img_bytes = base64.b64decode(data)
                    import numpy as np
                    np_arr  = np.frombuffer(img_bytes, np.uint8)
                    img_bgr = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
                    filename  = secure_filename(f'{student_id}_{uuid.uuid4().hex[:6]}.jpg')
                    save_path = os.path.join(UPLOAD_DIR, filename)
                    cv2.imwrite(save_path, img_bgr)
                    photo_path = f'students/{filename}'
                except Exception:
                    pass

        success, reg_msg = add_student(student_id, name, department, photo_path)
        if success:
            if encoding_ok:
                flash(f'Student {name} registered successfully. {encoding_msg}', 'success')
            else:
                flash(f'Student {name} registered (no face encoding: {encoding_msg}).', 'warning')
        else:
            flash(reg_msg, 'danger')

        return redirect(url_for('register'))

    return render_template('register.html', students=students)


# ── Live Attendance ───────────────────────────────────────────────────────────

@app.route('/attendance')
@login_required
def attendance():
    mode     = get_mode()
    students = get_all_students()
    return render_template('attendance.html', mode=mode, students=students)


@app.route('/api/recognize', methods=['POST'])
@login_required
def api_recognize():
    """Process a webcam frame and return recognition result."""
    data = request.get_json()
    if not data or 'frame' not in data:
        return jsonify({'error': 'No frame data'}), 400

    marked_today = get_marked_today()
    result = recognize_from_base64(data['frame'], marked_today)

    # Auto-mark attendance if recognized
    if result.get('recognized') and not result.get('already_marked'):
        sid = result['student_id']
        student = get_student_by_id(sid)
        ok, msg = mark_attendance(sid, result.get('confidence', 0) / 100)
        result['marked']   = ok
        result['mark_msg'] = msg
        result['name']     = student['name'] if student else sid
        result['department'] = student['department'] if student else ''

    elif result.get('already_marked'):
        sid     = result['student_id']
        student = get_student_by_id(sid)
        result['name']       = student['name'] if student else sid
        result['department'] = student['department'] if student else ''

    # Save unknown face alert
    if result.get('unknown_saved') and result.get('unknown_path'):
        add_alert(
            image_path=result['unknown_path'],
            alert_type='Unknown Face',
            note='Detected during live attendance session'
        )

    return jsonify(result)


@app.route('/api/mark-manual', methods=['POST'])
@login_required
def api_mark_manual():
    """Manual attendance marking by student ID."""
    data = request.get_json()
    sid  = (data.get('student_id') or '').strip().upper()
    if not sid:
        return jsonify({'success': False, 'message': 'Student ID required'}), 400

    student = get_student_by_id(sid)
    if not student:
        return jsonify({'success': False, 'message': 'Student not found'}), 404

    ok, msg = mark_attendance(sid, confidence=1.0)
    return jsonify({'success': ok, 'message': msg, 'name': student['name']})


# ── Attendance Records ────────────────────────────────────────────────────────

@app.route('/records')
@login_required
def records():
    date_f    = request.args.get('date', '')
    student_f = request.args.get('student', '')
    status_f  = request.args.get('status', '')
    rows      = get_attendance(date_f or None, student_f or None, status_f or None)
    students  = get_all_students()
    return render_template('records.html',
                           rows=rows, students=students,
                           date_f=date_f, student_f=student_f, status_f=status_f)


# ── Alerts ────────────────────────────────────────────────────────────────────

@app.route('/alerts')
@login_required
def alerts():
    all_alerts = get_all_alerts()
    return render_template('alerts.html', alerts=all_alerts)


@app.route('/alerts/delete/<int:alert_id>', methods=['POST'])
@login_required
def delete_alert_route(alert_id):
    delete_alert(alert_id)
    flash('Alert dismissed.', 'info')
    return redirect(url_for('alerts'))


# ── Reports ───────────────────────────────────────────────────────────────────

@app.route('/reports')
@login_required
def reports():
    date_f    = request.args.get('date', '')
    student_f = request.args.get('student', '')
    status_f  = request.args.get('status', '')
    stats     = get_summary_stats(date_f or None)
    rows      = get_attendance(date_f or None, student_f or None, status_f or None)
    students  = get_all_students()
    return render_template('reports.html',
                           stats=stats, rows=rows, students=students,
                           date_f=date_f, student_f=student_f, status_f=status_f)


@app.route('/api/export/csv')
@login_required
def export_csv():
    date_f    = request.args.get('date', '') or None
    student_f = request.args.get('student', '') or None
    status_f  = request.args.get('status', '') or None
    csv_bytes = generate_csv(date_f, student_f, status_f)
    return send_file(
        io.BytesIO(csv_bytes),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'attendance_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )


@app.route('/api/export/excel')
@login_required
def export_excel():
    date_f    = request.args.get('date', '') or None
    student_f = request.args.get('student', '') or None
    status_f  = request.args.get('status', '') or None
    xl_bytes  = generate_excel(date_f, student_f, status_f)
    return send_file(
        io.BytesIO(xl_bytes),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'attendance_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    )


# ── Static File Serving ───────────────────────────────────────────────────────

@app.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    return send_file(os.path.join(BASE_DIR, 'uploads', filename))


@app.route('/alerts/img/<path:filename>')
@login_required
def alert_image(filename):
    return send_file(os.path.join(ALERTS_DIR, filename))


# ── API: Stats ────────────────────────────────────────────────────────────────

@app.route('/api/stats')
@login_required
def api_stats():
    return jsonify(get_today_stats())


@app.route('/api/weekly')
@login_required
def api_weekly():
    return jsonify(get_weekly_stats())


# ── Run ───────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 60)
    print(" Smart Attendance System — Starting Server")
    print(f" Recognition Mode : {get_mode()}")
    print(" URL              : http://127.0.0.1:5000")
    print(" Default Login    : admin / admin123")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
