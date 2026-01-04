import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, redirect, url_for, flash, make_response
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from db import db
from models import User

def generate_token(user_id, is_admin):
    """Generate JWT token for user"""
    payload = {
        'sub': user_id,
        'is_admin': is_admin,
        'iat': datetime.utcnow(),
        'exp': datetime.utcnow() + timedelta(hours=Config.JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm=Config.JWT_ALGORITHM)

def verify_token(token):
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def get_current_user():
    """Get current user from JWT token in cookie"""
    token = request.cookies.get('access_token')
    if not token:
        return None
    
    payload = verify_token(token)
    if not payload:
        return None
    
    user_id = payload.get('sub')
    return User.query.get(user_id)

def login_required(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin privileges"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user:
            return redirect(url_for('login'))
        if not user.is_admin:
            flash('Access denied. Administrator privileges required.', 'error')
            return redirect(url_for('db_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def authenticate_user(email_or_username, password):
    """Authenticate user and return user object or None"""
    user = User.query.filter(
        (User.email == email_or_username) | (User.username == email_or_username)
    ).first()
    
    if user and check_password_hash(user.password_hash, password):
        return user
    return None

def create_user(username, email, password, role_id=None, policy_ids=None, is_admin=False):
    """Create a new user with hashed password and assign policies"""
    from models import Policy
    password_hash = generate_password_hash(password)
    user = User(
        username=username,
        email=email,
        password_hash=password_hash,
        role_id=role_id,
        is_admin=is_admin
    )
    db.session.add(user)
    db.session.flush()  # Flush to get user.id
    
    # Assign policies if provided
    if policy_ids:
        for policy_id in policy_ids:
            policy = Policy.query.get(policy_id)
            if policy:
                user.policies.append(policy)
    
    db.session.commit()
    return user

