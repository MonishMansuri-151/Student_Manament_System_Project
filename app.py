from flask import Flask, render_template, request, jsonify, redirect, url_for
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), 'students.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            class TEXT NOT NULL,
            section TEXT NOT NULL,
            dob TEXT,
            gender TEXT,
            address TEXT,
            photo_url TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT UNIQUE NOT NULL,
            class TEXT NOT NULL,
            teacher TEXT
        );

        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL,
            exam_type TEXT NOT NULL,
            marks_obtained REAL NOT NULL,
            total_marks REAL NOT NULL,
            exam_date TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (subject_id) REFERENCES subjects(id)
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL,
            subject_id INTEGER,
            FOREIGN KEY (student_id) REFERENCES students(id)
        );
    ''')

    # Seed demo data
    cur.execute("SELECT COUNT(*) FROM students")
    if cur.fetchone()[0] == 0:
        students = [
            ('R001', 'Arjun Sharma', 'arjun@school.com', '9876543210', '10th', 'A', '2008-05-12', 'Male', 'Jaipur, Rajasthan'),
            ('R002', 'Priya Verma', 'priya@school.com', '9876543211', '10th', 'A', '2008-08-22', 'Female', 'Jodhpur, Rajasthan'),
            ('R003', 'Rahul Singh', 'rahul@school.com', '9876543212', '10th', 'B', '2007-11-03', 'Male', 'Udaipur, Rajasthan'),
            ('R004', 'Kavya Patel', 'kavya@school.com', '9876543213', '9th', 'A', '2009-02-18', 'Female', 'Kota, Rajasthan'),
            ('R005', 'Aman Gupta', 'aman@school.com', '9876543214', '9th', 'B', '2009-07-30', 'Male', 'Bikaner, Rajasthan'),
        ]
        cur.executemany("INSERT INTO students (roll_no, name, email, phone, class, section, dob, gender, address) VALUES (?,?,?,?,?,?,?,?,?)", students)
        
        subjects = [
            ('Mathematics', 'MATH10', '10th', 'Mr. Ramesh Kumar'),
            ('Science', 'SCI10', '10th', 'Mrs. Sunita Joshi'),
            ('English', 'ENG10', '10th', 'Mr. Vikas Mehta'),
            ('Hindi', 'HIN10', '10th', 'Mrs. Rekha Sharma'),
            ('Mathematics', 'MATH9', '9th', 'Mr. Ramesh Kumar'),
            ('Science', 'SCI9', '9th', 'Mrs. Sunita Joshi'),
        ]
        cur.executemany("INSERT INTO subjects (name, code, class, teacher) VALUES (?,?,?,?)", subjects)
        
        marks_data = [
            (1, 1, 'Unit Test 1', 88, 100, '2024-09-15'),
            (1, 2, 'Unit Test 1', 92, 100, '2024-09-16'),
            (1, 3, 'Unit Test 1', 78, 100, '2024-09-17'),
            (2, 1, 'Unit Test 1', 95, 100, '2024-09-15'),
            (2, 2, 'Unit Test 1', 87, 100, '2024-09-16'),
            (3, 1, 'Unit Test 1', 72, 100, '2024-09-15'),
            (3, 2, 'Unit Test 1', 65, 100, '2024-09-16'),
            (4, 5, 'Unit Test 1', 90, 100, '2024-09-15'),
            (5, 5, 'Unit Test 1', 83, 100, '2024-09-15'),
        ]
        cur.executemany("INSERT INTO marks (student_id, subject_id, exam_type, marks_obtained, total_marks, exam_date) VALUES (?,?,?,?,?,?)", marks_data)
        
        import random
        from datetime import date, timedelta
        base = date(2024, 9, 1)
        attendance_data = []
        for student_id in range(1, 6):
            for day in range(30):
                d = base + timedelta(days=day)
                if d.weekday() < 5:
                    status = 'Present' if random.random() > 0.15 else 'Absent'
                    attendance_data.append((student_id, d.isoformat(), status))
        cur.executemany("INSERT INTO attendance (student_id, date, status) VALUES (?,?,?)", attendance_data)

    conn.commit()
    conn.close()

# ─── ROUTES ──────────────────────────────────────────────────────────────────

@app.route('/')
def dashboard():
    conn = get_db()
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_subjects = conn.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]
    today = datetime.today().strftime('%Y-%m-%d')
    present_today = conn.execute("SELECT COUNT(*) FROM attendance WHERE date=? AND status='Present'", (today,)).fetchone()[0]
    avg_marks = conn.execute("SELECT AVG(marks_obtained*100.0/total_marks) FROM marks").fetchone()[0]
    
    recent_students = conn.execute("SELECT * FROM students ORDER BY created_at DESC LIMIT 5").fetchall()
    
    # Class distribution
    class_data = conn.execute("SELECT class, COUNT(*) as cnt FROM students GROUP BY class").fetchall()
    
    # Top performers
    top_students = conn.execute("""
        SELECT s.name, s.roll_no, s.class, 
               ROUND(AVG(m.marks_obtained*100.0/m.total_marks),1) as avg_pct
        FROM students s JOIN marks m ON s.id=m.student_id
        GROUP BY s.id ORDER BY avg_pct DESC LIMIT 5
    """).fetchall()
    
    conn.close()
    return render_template('dashboard.html',
        total_students=total_students,
        total_subjects=total_subjects,
        present_today=present_today,
        avg_marks=round(avg_marks or 0, 1),
        recent_students=recent_students,
        class_data=class_data,
        top_students=top_students
    )

@app.route('/students')
def students():
    conn = get_db()
    q = request.args.get('q', '')
    cls = request.args.get('class', '')
    section = request.args.get('section', '')
    
    query = "SELECT * FROM students WHERE 1=1"
    params = []
    if q:
        query += " AND (name LIKE ? OR roll_no LIKE ? OR email LIKE ?)"
        params += [f'%{q}%', f'%{q}%', f'%{q}%']
    if cls:
        query += " AND class=?"
        params.append(cls)
    if section:
        query += " AND section=?"
        params.append(section)
    query += " ORDER BY name"
    
    all_students = conn.execute(query, params).fetchall()
    classes = conn.execute("SELECT DISTINCT class FROM students ORDER BY class").fetchall()
    conn.close()
    return render_template('students.html', students=all_students, classes=classes, q=q, sel_class=cls, sel_section=section)

@app.route('/student/add', methods=['GET', 'POST'])
def add_student():
    if request.method == 'POST':
        data = request.form
        conn = get_db()
        try:
            conn.execute("""INSERT INTO students (roll_no, name, email, phone, class, section, dob, gender, address)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (data['roll_no'], data['name'], data['email'], data['phone'],
                 data['class'], data['section'], data['dob'], data['gender'], data['address']))
            conn.commit()
            conn.close()
            return jsonify({'success': True, 'message': 'Student added successfully!'})
        except sqlite3.IntegrityError as e:
            conn.close()
            return jsonify({'success': False, 'message': str(e)})
    return render_template('add_student.html')

@app.route('/student/<int:sid>')
def student_detail(sid):
    conn = get_db()
    student = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    marks = conn.execute("""
        SELECT m.*, sub.name as subject_name FROM marks m 
        JOIN subjects sub ON m.subject_id=sub.id
        WHERE m.student_id=? ORDER BY m.exam_date DESC
    """, (sid,)).fetchall()
    
    attendance = conn.execute("""
        SELECT COUNT(*) as total,
               SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) as present
        FROM attendance WHERE student_id=?
    """, (sid,)).fetchone()
    
    conn.close()
    return render_template('student_detail.html', student=student, marks=marks, attendance=attendance)

@app.route('/student/<int:sid>/edit', methods=['GET', 'POST'])
def edit_student(sid):
    conn = get_db()
    if request.method == 'POST':
        data = request.form
        try:
            conn.execute("""UPDATE students SET name=?, email=?, phone=?, class=?, section=?, 
                dob=?, gender=?, address=? WHERE id=?""",
                (data['name'], data['email'], data['phone'], data['class'],
                 data['section'], data['dob'], data['gender'], data['address'], sid))
            conn.commit()
            conn.close()
            return jsonify({'success': True, 'message': 'Student updated!'})
        except Exception as e:
            conn.close()
            return jsonify({'success': False, 'message': str(e)})
    student = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    conn.close()
    return render_template('add_student.html', student=student)

@app.route('/student/<int:sid>/delete', methods=['POST'])
def delete_student(sid):
    conn = get_db()
    conn.execute("DELETE FROM attendance WHERE student_id=?", (sid,))
    conn.execute("DELETE FROM marks WHERE student_id=?", (sid,))
    conn.execute("DELETE FROM students WHERE id=?", (sid,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/marks')
def marks():
    conn = get_db()
    all_marks = conn.execute("""
        SELECT m.*, s.name as student_name, s.roll_no, sub.name as subject_name
        FROM marks m JOIN students s ON m.student_id=s.id
        JOIN subjects sub ON m.subject_id=sub.id
        ORDER BY m.exam_date DESC
    """).fetchall()
    students_list = conn.execute("SELECT id, name, roll_no FROM students ORDER BY name").fetchall()
    subjects_list = conn.execute("SELECT id, name, code FROM subjects ORDER BY name").fetchall()
    conn.close()
    return render_template('marks.html', marks=all_marks, students=students_list, subjects=subjects_list)

@app.route('/marks/add', methods=['POST'])
def add_marks():
    data = request.form
    conn = get_db()
    try:
        conn.execute("""INSERT INTO marks (student_id, subject_id, exam_type, marks_obtained, total_marks, exam_date)
            VALUES (?,?,?,?,?,?)""",
            (data['student_id'], data['subject_id'], data['exam_type'],
             data['marks_obtained'], data['total_marks'], data['exam_date']))
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'message': 'Marks added!'})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'message': str(e)})

@app.route('/attendance')
def attendance():
    conn = get_db()
    date_filter = request.args.get('date', datetime.today().strftime('%Y-%m-%d'))
    records = conn.execute("""
        SELECT s.id, s.name, s.roll_no, s.class, s.section,
               COALESCE(a.status, 'Not Marked') as status
        FROM students s
        LEFT JOIN attendance a ON s.id=a.student_id AND a.date=?
        ORDER BY s.class, s.section, s.name
    """, (date_filter,)).fetchall()
    
    stats = conn.execute("""
        SELECT 
            SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) as present,
            SUM(CASE WHEN status='Absent' THEN 1 ELSE 0 END) as absent,
            COUNT(*) as total
        FROM attendance WHERE date=?
    """, (date_filter,)).fetchone()
    conn.close()
    return render_template('attendance.html', records=records, date=date_filter, stats=stats)

@app.route('/attendance/mark', methods=['POST'])
def mark_attendance():
    data = request.json
    conn = get_db()
    for record in data['records']:
        conn.execute("""INSERT OR REPLACE INTO attendance (student_id, date, status)
            VALUES (?,?,?)""", (record['student_id'], data['date'], record['status']))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': f"Attendance saved for {data['date']}!"})

@app.route('/reports')
def reports():
    conn = get_db()
    subject_avg = conn.execute("""
        SELECT sub.name, ROUND(AVG(m.marks_obtained*100.0/m.total_marks),1) as avg_pct, COUNT(*) as cnt
        FROM marks m JOIN subjects sub ON m.subject_id=sub.id
        GROUP BY sub.id ORDER BY avg_pct DESC
    """).fetchall()
    
    class_avg = conn.execute("""
        SELECT s.class, ROUND(AVG(m.marks_obtained*100.0/m.total_marks),1) as avg_pct
        FROM students s JOIN marks m ON s.id=m.student_id
        GROUP BY s.class ORDER BY s.class
    """).fetchall()
    
    attendance_summary = conn.execute("""
        SELECT s.name, s.roll_no, s.class,
               COUNT(a.id) as total,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as present,
               ROUND(100.0*SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END)/COUNT(a.id),1) as pct
        FROM students s LEFT JOIN attendance a ON s.id=a.student_id
        GROUP BY s.id HAVING total > 0
        ORDER BY pct DESC
    """).fetchall()
    conn.close()
    return render_template('reports.html', subject_avg=subject_avg, class_avg=class_avg, attendance_summary=attendance_summary)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
