from functools import wraps
from flask import request, flash, redirect, url_for
from models import User, Permission
from policies import evaluate_policy

def check_permission(user, table_name, action):
    """
    Check if user has permission for action on table_name.
    Returns (has_permission, error_message)
    """
    # Admin has all permissions
    if user.is_admin:
        return True, None
    
    # User must have a role
    if not user.role:
        return False, f"You don't have a role assigned. Please contact an administrator."
    
    # Check role permissions
    permission = Permission.query.filter_by(
        role_id=user.role_id,
        table_name=table_name
    ).first()
    
    if not permission:
        return False, f"You don't have permission to access the '{table_name}' table."
    
    # Map action to permission field
    action_map = {
        'read': 'can_read',
        'create': 'can_create',
        'update': 'can_update',
        'delete': 'can_delete'
    }
    
    if action not in action_map:
        return False, f"Invalid action: {action}"
    
    has_permission = getattr(permission, action_map[action])
    
    if not has_permission:
        return False, f"You don't have permission to {action} rows in the '{table_name}' table."
    
    # Check all policies if user has any (all must pass)
    if user.policies.count() > 0:
        for policy in user.policies:
            policy_allowed, policy_message = evaluate_policy(policy, request)
            if not policy_allowed:
                return False, policy_message or f"Your access policy '{policy.name}' does not allow this action."
    
    return True, None

def enforce_access(table_name_param, action):
    """Decorator to enforce access control for database operations"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            from auth import get_current_user
            user = get_current_user()
            
            if not user:
                return redirect(url_for('login'))
            
            # Extract table_name from kwargs (route parameter)
            table_name = kwargs.get(table_name_param)
            if not table_name:
                flash('Table name not found in request.', 'error')
                return redirect(url_for('db_dashboard'))
            
            has_permission, error_message = check_permission(user, table_name, action)
            
            if not has_permission:
                flash(error_message or f"You don't have permission to perform this action on '{table_name}'. If you think this is a mistake, please contact an administrator.", 'error')
                return redirect(url_for('db_dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

