import secrets
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.student_profile import StudentProfile
from app.models.user import User

portfolio_bp = Blueprint('portfolio', __name__)

class PortfolioLink(db.Model):
    __tablename__ = 'portfolio_links'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    token = db.Column(db.String(64), unique=True, nullable=False)

@portfolio_bp.route('/link', methods=['GET', 'POST', 'DELETE'])
@jwt_required()
def portfolio_link():
    user_id = int(get_jwt_identity())
    link = db.session.get(PortfolioLink, user_id)
    if request.method == 'POST' and not link:
        link = PortfolioLink(user_id=user_id, token=secrets.token_urlsafe(32))
        db.session.add(link)
        db.session.commit()
    elif request.method == 'DELETE' and link:
        db.session.delete(link)
        db.session.commit()
        link = None
    return jsonify({'token': link.token if link else None})

@portfolio_bp.route('/public/<token>')
def public_portfolio(token):
    link = PortfolioLink.query.filter_by(token=token).first()
    user = db.session.get(User, link.user_id) if link else None
    profile = StudentProfile.query.filter_by(user_id=user.id).first() if user else None
    if not profile:
        return jsonify({'error': 'Portfolio not found'}), 404
    return jsonify({'name': user.full_name, 'bio': profile.bio, 'location': profile.location,
                    'university': profile.university, 'degree': profile.degree,
                    'linkedin_url': profile.linkedin_url, 'github_url': profile.github_url,
                    'skills': [s.skill.name for s in profile.skills if s.skill],
                    'projects': [p.to_dict() for p in profile.projects]})
