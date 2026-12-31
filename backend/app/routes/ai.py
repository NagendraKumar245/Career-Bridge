from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.job import Job
from app.models.student_profile import StudentProfile
from app.services.job_matcher import get_job_recommendations
from app.services.skill_analyzer import analyze_skill_gap, get_overall_skill_gaps
from app.services.course_recommender import recommend_courses
from app.services.resume_parser import extract_text_from_pdf
from app.models.user import User
from datetime import datetime, timedelta

ai_bp = Blueprint('ai', __name__)

@ai_bp.route('/alerts', methods=['GET'])
@jwt_required()
def job_alerts():
    cutoff = datetime.utcnow() - timedelta(days=7)
    recommendations = get_job_recommendations(int(get_jwt_identity()), limit=100)
    recent_ids = {job.id for job in Job.query.filter(Job.is_active.is_(True), Job.posted_date >= cutoff).all()}
    return jsonify({'alerts': [job for job in recommendations if job['id'] in recent_ids]})

@ai_bp.route('/application-assistant/<int:job_id>', methods=['GET'])
@jwt_required()
def application_assistant(job_id):
    user_id = int(get_jwt_identity())
    job = Job.query.get(job_id)
    if not job or not job.is_active:
        return jsonify({'error': 'Job not found'}), 404
    profile = StudentProfile.query.filter_by(user_id=user_id).first()
    user = User.query.get(user_id)
    text = extract_text_from_pdf(profile.resume_path) if profile and profile.resume_path else ''
    # Check the actual resume text, rather than treating profile skills as resume content.
    required = [item.skill.name for item in job.required_skills if item.skill]
    import re
    present = [skill for skill in required if re.search(r'(?<!\w)' + re.escape(skill) + r'(?!\w)', text, re.I)]
    missing = [skill for skill in required if skill not in present]
    suggestions = []
    if not text:
        suggestions.append('Upload a text-readable PDF resume to check it against this job.')
    else:
        if missing:
            suggestions.append('Consider adding relevant missing skills if you can honestly demonstrate them.')
        if len(text.split()) < 150:
            suggestions.append('Your resume has little extractable text; add relevant project and education details or check the PDF format.')
        if not re.search(r'\b(education|university|college)\b', text, re.I):
            suggestions.append('Consider adding a clearly labelled education section.')
        if not re.search(r'\b(projects?|experience)\b', text, re.I):
            suggestions.append('Consider adding a clearly labelled projects or experience section.')
    skills = [s.skill.name for s in profile.skills if s.skill] if profile else []
    relevant = [s for s in required if s.lower() in {x.lower() for x in skills}]
    evidence = f" My background includes {', '.join(relevant[:4])}." if relevant else ''
    letter = (f'Dear Hiring Manager,\n\nI am interested in the {job.title} position at {job.company}.'
              f'{evidence} I would welcome the opportunity to contribute and continue learning with your team.\n\n'
              f'[Add a specific project or accomplishment relevant to this role.]\n\n'
              f'Thank you for your consideration.\n\nSincerely,\n{user.full_name}')
    return jsonify({'resume_readable': bool(text), 'matched_skills': present, 'missing_skills': missing,
                    'skill_coverage': round(100 * len(present) / len(required)) if text and required else None,
                    'suggestions': suggestions, 'cover_letter': letter})

@ai_bp.route('/recommendations', methods=['GET'])
@jwt_required()
def get_recommendations():
    user_id = int(get_jwt_identity())
    limit = request.args.get('limit', 20, type=int)
    limit = max(1, min(100, limit))

    recommendations = get_job_recommendations(user_id, limit=limit)
    return jsonify({
        'recommendations': recommendations
    }), 200


@ai_bp.route('/skill-gap/<int:job_id>', methods=['GET'])
@jwt_required()
def get_job_skill_gap(job_id):
    user_id = int(get_jwt_identity())
    job = Job.query.get(job_id)
    if not job:
        return jsonify({'error': 'Job not found'}), 404

    profile = StudentProfile.query.filter_by(user_id=user_id).first()
    student_skills = [s.skill.name for s in profile.skills if s.skill] if profile and profile.skills else []

    gap_analysis = analyze_skill_gap(student_skills, job)
    gap_analysis['job_id'] = job.id
    gap_analysis['job_title'] = job.title
    gap_analysis['company'] = job.company

    return jsonify(gap_analysis), 200


@ai_bp.route('/skill-gap', methods=['GET'])
@jwt_required()
def get_overall_skill_gap_analysis():
    user_id = int(get_jwt_identity())
    gaps = get_overall_skill_gaps(user_id)
    return jsonify({
        'skill_gaps': gaps
    }), 200


@ai_bp.route('/courses', methods=['GET'])
@jwt_required()
def get_course_recommendations():
    user_id = int(get_jwt_identity())
    learning_path = recommend_courses(user_id)
    return jsonify({
        'learning_path': learning_path
    }), 200
