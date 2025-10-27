from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
import pickle
from sklearn.metrics.pairwise import cosine_similarity
from parse_utils import extract_text  # Make sure parse_utils.py exists
from flask_migrate import Migrate  # ✅ Import karna zaruri hai


# ====== Flask App Setup ======
app = Flask(__name__)
app.secret_key = 'supersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///C:/Users/ASUS/OneDrive/Desktop/AI_RESUME_SHORTLISTING/AI_RESUME_SHORTLISTING/database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}

# ====== Database ======
db = SQLAlchemy(app)
migrate = Migrate(app, db)  # ✅ Ye line missing ho sakti thi



# ====== Models ======
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150))
    email = db.Column(db.String(150), unique=True)
    password = db.Column(db.String(150))
    role = db.Column(db.String(50))  # Candidate or HR

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    hr_id = db.Column(db.Integer)
    title = db.Column(db.String(200))
    company = db.Column(db.String(200))
    location = db.Column(db.String(100))
    description = db.Column(db.Text)


class Resume(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer)
    filename = db.Column(db.String(200))
    text = db.Column(db.Text)
    extracted_skills = db.Column(db.String(500))
    hr_status = db.Column(db.String(50), default="Pending")
    hr_feedback = db.Column(db.String(500))




class Match(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer)
    job_id = db.Column(db.Integer)
    score = db.Column(db.Float)
    shortlisted = db.Column(db.Integer)  # 1=accepted, 0=rejected, None=pending
    reason = db.Column(db.String(255))
    applied_date = db.Column(db.DateTime, default=datetime.utcnow)

class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("job.id"), nullable=False)
    resume_id = db.Column(db.Integer, db.ForeignKey("resume.id"), nullable=False)
    match_score = db.Column(db.Float)
    status = db.Column(db.String(20), default="Pending")
    reason = db.Column(db.String(200))
    applied_on = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", backref=db.backref("applications_assoc", lazy=True))
    job = db.relationship("Job", backref=db.backref("applications_assoc", lazy=True))
    resume = db.relationship("Resume", backref=db.backref("applications_assoc", lazy=True))

# ====== Load Vectorizer ======
with open(r"C:\Users\ASUS\OneDrive\Desktop\AI_RESUME_SHORTLISTING\models\vectorizer.pkl", "rb") as f:
    vectorizer = pickle.load(f)

# ====== Helper Functions ======
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

import re

def extract_skills(text):
    text_low = text.lower()

    # Skills with common variations and abbreviations
    skill_keywords = {
        'python': ['python'],
        'java': ['java'],
        'c++': ['c++', 'cpp'],
        'flask': ['flask'],
        'django': ['django'],
        'sql': ['sql', 'mysql', 'postgresql', 'sqlite'],
        'excel': ['excel', 'microsoft excel', 'spreadsheet'],
        'aws': ['aws', 'amazon web services'],
        'machine learning': ['machine learning', 'ml', 'machine-learning'],
        'pandas': ['pandas', 'dataframe', 'pd']
    }

    found_skills = []

    for key, variants in skill_keywords.items():
        for variant in variants:
            # Match whole words or hyphenated forms
            if re.search(r'\b' + re.escape(variant) + r'\b', text_low):
                found_skills.append(key)
                break  # stop after first match for that skill

    return list(set(found_skills))


def compute_match(jd_text, resume_text):
    docs = [jd_text, resume_text]
    X = vectorizer.transform(docs)
    sim = cosine_similarity(X[0], X[1])[0][0]
    skills_jd = extract_skills(jd_text)
    skills_res = extract_skills(resume_text)
    if skills_jd:
        skill_coverage = len(set(skills_jd) & set(skills_res)) / len(skills_jd)
    else:
        skill_coverage = 0.5
    final_score = 0.6 * skill_coverage + 0.4 * sim
    return round(final_score * 100, 2), skills_jd, skills_res

# ====== Routes ======
@app.route('/')
def index():
    return render_template('index.html')

# ====== Auth ======
@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        if User.query.filter_by(email=email).first():
            flash("Email already registered!", "danger")
            return redirect(url_for('signup'))
        password_hash = generate_password_hash(password)
        user = User(name=name, email=email, password=password_hash, role=role)
        db.session.add(user)
        db.session.commit()
        flash("Signup successful! Login now", "success")
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].lower()
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['role'] = user.role
            flash("Logged in successfully", "success")
            if user.role == 'HR':
                return redirect(url_for('hr_dashboard'))

            else:
                return redirect(url_for('candidate_dashboard'))
        else:
            flash("Invalid credentials", "danger")
            return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully", "success")
    return redirect(url_for('index'))

# ====== Candidate Routes ======
@app.route('/candidate-dashboard')
def candidate_dashboard():
    if 'user_id' not in session or session.get('role') != 'Candidate':
        flash("Please login first", "danger")
        return redirect(url_for('login'))
    return render_template('candidate_dashboard.html')

@app.route('/upload-resume', methods=['GET','POST'])
def upload_resume():
    if 'user_id' not in session or session.get('role') != 'Candidate':
        flash("Please login first", "danger")
        return redirect(url_for('login'))
    if request.method == 'POST':
        if 'resume' not in request.files:
            flash("No file selected", "danger")
            return redirect(request.url)
        file = request.files['resume']
        if file.filename == '':
            flash("No file selected", "danger")
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            text = extract_text(filepath)
            skills = extract_skills(text)
            resume = Resume(candidate_id=session['user_id'], filename=filename, text=text, extracted_skills=','.join(skills))
            db.session.add(resume)
            db.session.commit()
            flash("✅ Resume uploaded successfully!", "success")
            return redirect(url_for('candidate_dashboard'))
        else:
            flash("❌ Invalid file type! Only PDF/DOC/DOCX allowed.", "danger")
            return redirect(request.url)
    return render_template('upload_resume.html')

# ==========================
# JOB MATCHES (All jobs view)
# ==========================
@app.route('/candidate/job_matches')
def job_matches():
    if 'user_id' not in session or session.get('role') != 'Candidate':
        flash("Please login first", "danger")
        return redirect(url_for('login'))

    candidate_id = session['user_id']
    resume = Resume.query.filter_by(candidate_id=candidate_id).order_by(Resume.id.desc()).first()
    jobs = Job.query.all()

    match_list = []

    for job in jobs:
        if resume:
            # compute score only if resume exists
            score, skills_jd, skills_res = compute_match(job.description or '', resume.text or '')
            matched_skills = list(set(skills_jd) & set(skills_res))
            missing_skills = [s for s in skills_jd if s not in skills_res]
        else:
            score = None
            matched_skills, missing_skills = [], []

        # check if already applied
        applied = Application.query.filter_by(user_id=candidate_id, job_id=job.id).first()

        match_list.append({
            'job_id': job.id,
            'title': job.title,
            'company': job.company,
            'location': job.location,
            'description': job.description or '',
            'score': score,
            'matched_skills': matched_skills,
            'missing_skills': missing_skills,
            'applied': True if applied else False
        })

    # Sort by score if resume exists
    if resume:
        match_list.sort(key=lambda x: (x['score'] or 0), reverse=True)

    return render_template('job_matches.html', jobs=match_list, has_resume=bool(resume))

@app.route('/candidate/apply/<int:job_id>', methods=['POST'])
def apply_job(job_id):
    if 'user_id' not in session or session.get('role') != 'Candidate':
        flash("Please login first", "danger")
        return redirect(url_for('login'))

    candidate_id = session['user_id']
    resume = Resume.query.filter_by(candidate_id=candidate_id).order_by(Resume.id.desc()).first()

    # ✅ Resume check (exist + text extracted)
    if not resume or not resume.text or resume.text.strip() == "":
        flash("Please upload a valid resume before applying for any job.", "warning")
        return redirect(url_for('upload_resume'))

    job = Job.query.get(job_id)
    if not job:
        flash("Job not found.", "danger")
        return redirect(url_for('job_matches'))

    # ✅ Prevent duplicate apply
    existing_app = Application.query.filter_by(user_id=candidate_id, job_id=job_id).first()
    if existing_app:
        flash("You already applied for this job.", "info")
        return redirect(url_for('job_matches'))

    # ✅ Compute match score (even if 0.0%)
    score, _, _ = compute_match(job.description or '', resume.text or '')

    new_app = Application(
        user_id=candidate_id,
        job_id=job_id,
        resume_id=resume.id,
        match_score=score,
        status='Pending'
    )
    db.session.add(new_app)
    db.session.commit()

    flash("✅ Applied successfully!", "success")
    return redirect(url_for('job_matches'))


@app.route('/candidate/feedback')
def candidate_feedback():
    if 'user_id' not in session or session.get('role') != 'Candidate':
        flash("Please login first", "danger")
        return redirect(url_for('login'))

    user_id = session['user_id']
    resumes = Resume.query.filter_by(candidate_id=user_id).filter(Resume.hr_status != "Pending").all()
    return render_template('candidate_feedback.html', resumes=resumes)


@app.route('/candidate/applied')
def applied_jobs():
    candidate_id = session.get('user_id')
    applications = Application.query.filter_by(user_id=candidate_id).all()
    return render_template('applied_jobs.html', applications=applications)

# ====== HR Routes ======
@app.route('/hr/dashboard')
def hr_dashboard():
    return render_template('hr_dashboard.html')

@app.route('/hr/post_job', methods=['GET','POST'])
def post_job():
    if request.method == 'POST':
        job = Job(hr_id=session['user_id'], title=request.form['title'], company=request.form['company'], location=request.form['location'], description=request.form['description'])
        db.session.add(job)
        db.session.commit()
        flash("Job posted successfully", "success")
        return redirect(url_for('hr_dashboard'))
    return render_template('post_job.html')

@app.route("/hr/applications")
def view_applications():
    hr_id = session.get("user_id")
    jobs = Job.query.filter_by(hr_id=hr_id).all()
    job_ids = [job.id for job in jobs]
    applications = Application.query.filter(Application.job_id.in_(job_ids)).all()
    return render_template("hr_applications.html", applications=applications)

@app.route("/accept_resume/<int:application_id>", methods=["POST"])
def accept_resume(application_id):
    application = Application.query.get(application_id)
    application.status = "Accepted"
    db.session.commit()
    flash("✅ Resume accepted", "success")
    return redirect(url_for("view_applications"))

@app.route("/reject_resume/<int:application_id>", methods=["POST"])
def reject_resume(application_id):
    application = Application.query.get(application_id)
    reason = request.form.get("reason")
    application.status = "Rejected"
    application.reason = reason
    db.session.commit()
    flash("❌ Resume rejected", "danger")
    return redirect(url_for("view_applications"))

@app.route("/hr/view-resumes")
def view_resumes():
    hr_id = session.get("user_id")
    jobs = Job.query.filter_by(hr_id=hr_id).all()
    job_ids = [job.id for job in jobs]
    resumes = db.session.query(Resume, Application, User, Job)\
        .join(Application, Resume.id == Application.resume_id)\
        .join(User, Resume.candidate_id == User.id)\
        .join(Job, Application.job_id == Job.id)\
        .filter(Application.job_id.in_(job_ids)).all()
    return render_template("view_resumes.html", resumes=resumes)

@app.route('/hr/all_resumes')
def all_resumes():
    if 'user_id' not in session or session.get('role') != 'HR':
        flash("Please login as HR first", "danger")
        return redirect(url_for('login'))

    # Fetch all resumes uploaded by any candidate
    resumes = Resume.query.all()

    resume_data = []
    for r in resumes:
        candidate = User.query.filter_by(id=r.candidate_id, role='Candidate').first()
        resume_data.append({
            'candidate_name': candidate.name if candidate else 'Unknown',
            'email': candidate.email if candidate else 'N/A',
            'skills': extract_skills(r.text or ''),
            'resume_text': (r.text[:200] + '...') if r.text and len(r.text) > 200 else (r.text or ''),
            'resume_id': r.id
        })

    return render_template('all_resumes.html', resumes=resume_data)


@app.route("/hr/view_resume/<int:resume_id>", methods=["GET", "POST"])
def view_resume(resume_id):
    if 'user_id' not in session or session.get('role') != 'HR':
        flash("Please login as HR first", "danger")
        return redirect(url_for('login'))

    resume = Resume.query.get(resume_id)
    if not resume:
        flash("Resume not found", "warning")
        return redirect(url_for('all_resumes'))

    # ✅ POST request (Feedback submit)
    if request.method == "POST":
        status = request.form.get("status")
        feedback = request.form.get("feedback")
        resume.hr_status = status
        resume.hr_feedback = feedback
        db.session.commit()
        flash(f"Response submitted successfully ({status})", "success")
        return redirect(url_for("view_resume", resume_id=resume_id))

    candidate = User.query.filter_by(id=resume.candidate_id).first()
    return render_template("view_resume.html", resume=resume, candidate=candidate)



@app.route("/hr/submit_feedback/<int:application_id>", methods=["POST"])
def submit_feedback(application_id):
    if 'user_id' not in session or session.get('role') != 'HR':
        flash("Please login as HR first", "danger")
        return redirect(url_for('login'))

    application = Application.query.get(application_id)
    if not application:
        flash("No application found for this resume.", "warning")
        return redirect(request.referrer)

    status = request.form.get("status")
    feedback = request.form.get("feedback")

    application.status = status
    application.feedback = feedback
    db.session.commit()

    flash(f"Response submitted successfully as {status}.", "success")
    return redirect(url_for('view_resumes'))


@app.route('/hr_analytics')
def hr_analytics():
    # 🟢 Count total records
    total_candidates = db.session.query(Resume.candidate_id).distinct().count()
    total_resumes = Resume.query.count()

    # 🟢 Status counts
    accepted_count = Resume.query.filter_by(hr_status='Accepted').count()
    rejected_count = Resume.query.filter_by(hr_status='Rejected').count()
    pending_count = Resume.query.filter(
        (Resume.hr_status == None) | (Resume.hr_status == 'Pending')
    ).count()

    # 🟢 Top 5 candidates based on extracted skills or match score (example)
    top_candidates = (
        db.session.query(Resume)
        .filter(Resume.extracted_skills.isnot(None))
        .limit(5)
        .all()
    )

    # 🟢 Prepare lists for chart data
    candidate_names = [f"Candidate {r.id}" for r in top_candidates]
    scores = [min(len(r.extracted_skills.split(',')) * 10, 100) for r in top_candidates]  # demo score

    return render_template(
        'hr_analytics.html',
        total_candidates=total_candidates,
        total_resumes=total_resumes,
        accepted_count=accepted_count,
        rejected_count=rejected_count,
        pending_count=pending_count,
        candidate_names=candidate_names,
        scores=scores
    )


@app.route('/download/<filename>')
def download_resume(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

# ====== Run App ======
if __name__ == "__main__":
    with app.app_context():
        db.create_all()  # Ensure tables exist
    app.run(debug=True)
