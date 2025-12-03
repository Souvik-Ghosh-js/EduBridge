import os
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file
import pandas as pd
from werkzeug.utils import secure_filename
from supabase import create_client, Client
from datetime import datetime
import traceback

from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Initialize Supabase
supabase: Client = create_client(app.config['SUPABASE_URL'], app.config['SUPABASE_KEY'])

# Kolkata areas for dropdown
KOLKATA_AREAS = [
    "Alipore", "Ballygunge", "Baranagar", "Behala", "Belgachia", "Bhowanipore", 
    "Bowbazar", "Burrabazar", "Chandni Chowk", "Chowringhee", "Cossipore", 
    "Dhakuria", "Dum Dum", "Esplanade", "Gariahat", "Garden Reach", "Girish Park",
    "Hatibagan", "Jadavpur", "Kalighat", "Kankurgachi", "Kasba", "Kidderpore",
    "Lake Town", "Maniktala", "New Alipore", "New Town", "Park Street", 
    "Rashbehari", "Salt Lake", "Santoshpur", "Sealdah", "Shyambazar", 
    "Sovabazar", "Tangra", "Tollygunge", "Ultadanga"
]

# Preferred Boards
BOARDS = ["CBSE", "ICSE", "ISC", "WBCHSE", "WBBSE", "IB", "Other"]

# Classes
CLASSES = [f"Class {i}" for i in range(1, 13)]

# Subjects
SUBJECTS = [
    "Mathematics", "Physics", "Chemistry", "Biology", "English", "Hindi",
    "Bengali", "History", "Geography", "Political Science", "Economics",
    "Computer Science", "Information Technology", "Accountancy", "Business Studies",
    "Physical Education", "Sanskrit", "French", "German", "Psychology", "Sociology"
]

# Qualifications
QUALIFICATIONS = ["B.A.", "B.Sc.", "B.Com.", "B.Ed.", "M.A.", "M.Sc.", "M.Com.", "M.Ed.", "Ph.D."]

@app.route('/')
def index():
    return render_template('index.html', areas=KOLKATA_AREAS, boards=BOARDS, classes=CLASSES, subjects=SUBJECTS)

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == app.config['ADMIN_USERNAME'] and password == app.config['ADMIN_PASSWORD']:
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials', 'error')
    
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    # Get total teacher count
    try:
        response = supabase.table("teachers").select("*").execute()
        total_teachers = len(response.data) if response.data else 0
    except:
        total_teachers = 0
    
    return render_template('admin_dashboard.html', total_teachers=total_teachers)

@app.route('/admin/add-teacher', methods=['GET', 'POST'])
def add_teacher():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    if request.method == 'POST':
        try:
            # Get form data - handle checkbox arrays
            data = {
                "full_name": request.form.get('full_name'),
                "address": request.form.get('address'),
                "age": int(request.form.get('age')) if request.form.get('age') else None,
                "gender": request.form.get('gender'),
                "qualification": request.form.get('qualification'),
                "school": request.form.get('school'),
                "college": request.form.get('college'),
                "graduation_subject": request.form.get('graduation_subject'),
                "preferred_teaching_area": request.form.get('preferred_teaching_area'),
                "subjects_taught": request.form.get('subjects_taught', ''),
                "preferred_board": request.form.get('preferred_board'),
                "preferred_classes": request.form.get('preferred_classes', ''),
                "experience_years": int(request.form.get('experience_years')) if request.form.get('experience_years') else 0,
                "teachers_board": request.form.get('teachers_board'),
                "phone": request.form.get('phone'),
                "email": request.form.get('email'),
                "areas": request.form.get('areas', ''),
                "created_at": datetime.now().isoformat()
            }
            
            # Handle file uploads
            aadhaar_front = request.files.get('aadhaar_front')
            aadhaar_back = request.files.get('aadhaar_back')
            
            if aadhaar_front:
                filename = secure_filename(f"{data['full_name'].replace(' ', '_')}_front_{datetime.now().timestamp()}.{aadhaar_front.filename.split('.')[-1]}")
                supabase.storage.from_('aadhaar-documents').upload(filename, aadhaar_front.read())
                data['aadhaar_front_url'] = filename
            
            if aadhaar_back:
                filename = secure_filename(f"{data['full_name'].replace(' ', '_')}_back_{datetime.now().timestamp()}.{aadhaar_back.filename.split('.')[-1]}")
                supabase.storage.from_('aadhaar-documents').upload(filename, aadhaar_back.read())
                data['aadhaar_back_url'] = filename
            
            # Insert into database
            response = supabase.table("teachers").insert(data).execute()
            
            flash('Teacher added successfully!', 'success')
            return redirect(url_for('add_teacher'))
            
        except Exception as e:
            flash(f'Error adding teacher: {str(e)}', 'error')
            print(traceback.format_exc())
    
    return render_template('add_teacher.html', 
                         areas=KOLKATA_AREAS, 
                         boards=BOARDS, 
                         classes=CLASSES, 
                         subjects=SUBJECTS,
                         qualifications=QUALIFICATIONS)
@app.route('/admin/bulk-upload', methods=['GET', 'POST'])
def bulk_upload():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        try:
            if file.filename.endswith('.csv'):
                df = pd.read_csv(file)
            elif file.filename.endswith(('.xls', '.xlsx')):
                df = pd.read_excel(file)
            else:
                flash('Invalid file format. Please upload CSV or Excel file.', 'error')
                return redirect(request.url)
            
            # Process each row
            success_count = 0
            error_count = 0
            
            for _, row in df.iterrows():
                try:
                    teacher_data = {
                        "full_name": str(row.get('Full Name', '')),
                        "address": str(row.get('Address', '')),
                        "age": int(row['Age']) if pd.notna(row.get('Age')) else None,
                        "gender": str(row.get('Gender', '')),
                        "qualification": str(row.get('Qualification', '')),
                        "school": str(row.get('School', '')),
                        "college": str(row.get('College', '')),
                        "graduation_subject": str(row.get('Subject in Graduation', '')),
                        "preferred_teaching_area": str(row.get('Preferred Teaching Area', '')),
                        "subjects_taught": str(row.get('Subjects You Teach', '')),
                        "preferred_board": str(row.get('Preferred Board', '')),
                        "preferred_classes": str(row.get('Preferred Classes', '')),
                        "experience_years": int(row['Experience (Years)']) if pd.notna(row.get('Experience (Years)')) else 0,
                        "teachers_board": str(row.get("Teacher's Board", '')),
                        "phone": str(row.get('Phone', '')),
                        "email": str(row.get('Email', '')),
                        "areas": str(row.get('Areas', '')),
                        "created_at": datetime.now().isoformat()
                    }
                    
                    supabase.table("teachers").insert(teacher_data).execute()
                    success_count += 1
                    
                except Exception as e:
                    error_count += 1
                    print(f"Error processing row: {e}")
            
            flash(f'Bulk upload completed! Success: {success_count}, Errors: {error_count}', 'success')
            
        except Exception as e:
            flash(f'Error processing file: {str(e)}', 'error')
    
    return render_template('bulk_upload.html')

def search_teachers_supabase(areas=None, subjects=None, board=None, min_experience=0, qualification=None, classes=None):
    """Search teachers using Supabase with proper query building"""
    try:
        # Start with base query
        query = supabase.table("teachers").select("*")
        
        # Apply filters if provided
        if areas:
            # Since areas is stored as comma-separated string, we need to check for each area
            teachers = query.execute().data
            if teachers:
                # Filter in Python for area matching
                filtered_teachers = []
                for teacher in teachers:
                    teacher_areas = [a.strip().lower() for a in teacher.get('areas', '').split(',')]
                    # Check if any selected area matches teacher's areas
                    if any(selected_area.lower() in teacher_areas for selected_area in areas):
                        filtered_teachers.append(teacher)
                return filtered_teachers
        
        if board:
            query = query.eq('preferred_board', board)
        
        if min_experience:
            query = query.gte('experience_years', int(min_experience))
        
        if qualification:
            query = query.ilike('qualification', f'%{qualification}%')
        
        # Execute query
        response = query.execute()
        teachers = response.data
        
        # Apply additional filters in Python
        if subjects:
            filtered_teachers = []
            for teacher in teachers:
                teacher_subjects = [s.strip().lower() for s in teacher.get('subjects_taught', '').split(',')]
                if any(subject.lower() in teacher_subjects for subject in subjects):
                    filtered_teachers.append(teacher)
            teachers = filtered_teachers
        
        if classes:
            filtered_teachers = []
            for teacher in teachers:
                teacher_classes = [c.strip().lower() for c in teacher.get('preferred_classes', '').split(',')]
                if any(cls.lower() in teacher_classes for cls in classes):
                    filtered_teachers.append(teacher)
            teachers = filtered_teachers
        
        return teachers
        
    except Exception as e:
        print(f"Search error: {e}")
        return []

@app.route('/search', methods=['GET', 'POST'])
def search_teachers():
    if request.method == 'POST':
        # Get all filter values
        areas = request.form.getlist('areas')
        subjects = request.form.getlist('subjects')
        board = request.form.getlist('board')
        min_experience = request.form.get('min_experience')
        qualification = request.form.getlist('qualification')
        classes = request.form.getlist('classes')
        
        # Convert empty strings to None
        min_experience = int(min_experience) if min_experience else 0
        
        # Get all teachers
        response = supabase.table("teachers").select("*").execute()
        all_teachers = response.data if response.data else []
        
        # Apply filters
        filtered_teachers = all_teachers
        
        # Filter by areas
        if areas:
            filtered_teachers = [
                t for t in filtered_teachers 
                if any(area.lower() in (t.get('areas', '') or '').lower() for area in areas)
            ]
        
        # Filter by subjects
        if subjects:
            filtered_teachers = [
                t for t in filtered_teachers 
                if any(subject.lower() in (t.get('subjects_taught', '') or '').lower() for subject in subjects)
            ]
        
        # Filter by board (can select multiple)
        if board:
            filtered_teachers = [
                t for t in filtered_teachers 
                if any(b.lower() in (t.get('preferred_board', '') or '').lower() for b in board)
            ]
        
        # Filter by minimum experience
        if min_experience > 0:
            filtered_teachers = [
                t for t in filtered_teachers 
                if t.get('experience_years', 0) >= min_experience
            ]
        
        # Filter by qualification (can select multiple)
        if qualification:
            filtered_teachers = [
                t for t in filtered_teachers 
                if any(q.lower() in (t.get('qualification', '') or '').lower() for q in qualification)
            ]
        
        # Filter by classes
        if classes:
            filtered_teachers = [
                t for t in filtered_teachers 
                if any(cls.lower() in (t.get('preferred_classes', '') or '').lower() for cls in classes)
            ]
        
        return render_template('search.html', 
                             teachers=filtered_teachers, 
                             areas=KOLKATA_AREAS,
                             boards=BOARDS,
                             classes=CLASSES,
                             subjects=SUBJECTS,
                             qualifications=QUALIFICATIONS,
                             search_results=True)
    
    return render_template('search.html',
                         areas=KOLKATA_AREAS,
                         boards=BOARDS,
                         classes=CLASSES,
                         subjects=SUBJECTS,
                         qualifications=QUALIFICATIONS,
                         search_results=False)



@app.route('/api/teachers')
def api_teachers():
    try:
        response = supabase.table("teachers").select("*").execute()
        return jsonify(response.data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/download-template')
def download_template():
    # Create a sample template CSV
    template_data = {
        'Full Name': ['John Doe'],
        'Address': ['123 Main St, Kolkata'],
        'Age': [30],
        'Gender': ['Male'],
        'Qualification': ['M.Sc.'],
        'School': ['Sample School'],
        'College': ['Sample College'],
        'Subject in Graduation': ['Physics'],
        'Preferred Teaching Area': ['Science'],
        'Subjects You Teach': ['Physics, Mathematics'],
        'Preferred Board': ['CBSE'],
        'Preferred Classes': ['Class 11, Class 12'],
        'Experience (Years)': [5],
        "Teacher's Board": ['WBCHSE'],
        'Phone': ['+911234567890'],
        'Email': ['john@example.com'],
        'Areas': ['Salt Lake, New Town']
    }
    
    df = pd.DataFrame(template_data)
    df.to_csv('teacher_template.csv', index=False)
    
    return send_file('teacher_template.csv', as_attachment=True)

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)