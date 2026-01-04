from flask import Flask, render_template, request, redirect, url_for, flash, make_response
from db import db, get_all_tables, get_table_columns, get_table_primary_key, get_table_row, get_table_rows, count_table_rows, insert_table_row, update_table_row, delete_table_row
from models import User, Role, Permission, Policy
from auth import login_required, admin_required, get_current_user, authenticate_user, generate_token, create_user
from rbac import check_permission, enforce_access
from validators import validate_password, validate_email, get_input_type_for_column
from config import Config
from werkzeug.security import generate_password_hash

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

# Make current_user available in all templates
@app.context_processor
def inject_user():
    return dict(current_user=get_current_user())

# Template filter for input type
@app.template_filter('input_type')
def input_type_filter(column_info):
    # column_info is a dict from information_schema query
    # Convert to dict-like object if needed
    if isinstance(column_info, dict):
        return get_input_type_for_column(column_info)
    # If it's already the right format, use it
    return get_input_type_for_column(column_info)

# ==================== Helper Functions ====================

def get_business_tables():
    """Get only business tables (exclude RBAC system tables)"""
    all_tables = get_all_tables()
    system_tables = ['users', 'roles', 'permissions', 'policies']
    return [t for t in all_tables if t not in system_tables and t in Config.SAFE_TABLES]

def get_user_permissions_for_table(user, table_name):
    """Get effective permissions for a user on a table"""
    if user.is_admin:
        return {'read': True, 'create': True, 'update': True, 'delete': True}
    
    if not user.role:
        return {'read': False, 'create': False, 'update': False, 'delete': False}
    
    permission = Permission.query.filter_by(
        role_id=user.role_id,
        table_name=table_name
    ).first()
    
    if not permission:
        return {'read': False, 'create': False, 'update': False, 'delete': False}
    
    return {
        'read': permission.can_read,
        'create': permission.can_create,
        'update': permission.can_update,
        'delete': permission.can_delete
    }

# ==================== Authentication Routes ====================

@app.route('/')
def index():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    if user.is_admin:
        return redirect(url_for('admin_dashboard'))
    else:
        return redirect(url_for('db_dashboard'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email_or_username = request.form.get('email_or_username', '').strip()
        password = request.form.get('password', '')
        
        if not email_or_username or not password:
            flash('Please provide both email/username and password.', 'error')
            return render_template('login.html')
        
        user = authenticate_user(email_or_username, password)
        
        if user:
            token = generate_token(user.id, user.is_admin)
            response = make_response(redirect(url_for('admin_dashboard' if user.is_admin else 'db_dashboard')))
            response.set_cookie(
                'access_token',
                token,
                httponly=True,
                secure=False,  # Set to True in production with HTTPS
                samesite='Lax',
                max_age=3600 * Config.JWT_EXPIRATION_HOURS
            )
            return response
        else:
            flash('Incorrect email or password. Please try again.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    response = make_response(redirect(url_for('login')))
    response.set_cookie('access_token', '', expires=0)
    return response

# ==================== Admin Routes ====================

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    return render_template('admin/index.html')

# ==================== Admin Users Routes ====================

@app.route('/admin/users')
@login_required
@admin_required
def admin_users_list():
    users = User.query.all()
    return render_template('admin/users/list.html', users=users)

@app.route('/admin/users/create', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_users_create():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        role_id = request.form.get('role_id') or None
        policy_ids = request.form.getlist('policy_ids')  # Get multiple selected policies
        is_admin = request.form.get('is_admin') == 'on'
        
        # Validation
        errors = []
        if not username:
            errors.append('Username is required.')
        elif User.query.filter_by(username=username).first():
            errors.append('Username already exists.')
        
        if not email:
            errors.append('Email is required.')
        elif not validate_email(email):
            errors.append('Invalid email format.')
        elif User.query.filter_by(email=email).first():
            errors.append('Email already exists.')
        
        if not password:
            errors.append('Password is required.')
        else:
            is_valid, error_msg = validate_password(password)
            if not is_valid:
                errors.append(error_msg)
        
        if role_id:
            try:
                role_id = int(role_id)
                if not Role.query.get(role_id):
                    errors.append('Invalid role selected.')
            except ValueError:
                errors.append('Invalid role ID.')
        
        # Validate policy IDs
        policy_id_list = []
        for policy_id_str in policy_ids:
            if policy_id_str:
                try:
                    policy_id = int(policy_id_str)
                    policy = Policy.query.get(policy_id)
                    if not policy:
                        errors.append(f'Invalid policy selected (ID: {policy_id}).')
                    else:
                        policy_id_list.append(policy_id)
                except ValueError:
                    errors.append(f'Invalid policy ID: {policy_id_str}.')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            roles = Role.query.all()
            policies = Policy.query.all()
            return render_template('admin/users/create.html', roles=roles, policies=policies)
        
        try:
            user = create_user(username, email, password, role_id, policy_id_list if policy_id_list else None, is_admin)
            flash(f'User "{username}" created successfully.', 'success')
            return redirect(url_for('admin_users_list'))
        except Exception as e:
            flash(f'Error creating user: {str(e)}', 'error')
    
    roles = Role.query.all()
    policies = Policy.query.all()
    return render_template('admin/users/create.html', roles=roles, policies=policies)

@app.route('/admin/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_users_edit(user_id):
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        role_id = request.form.get('role_id') or None
        policy_ids = request.form.getlist('policy_ids')  # Get multiple selected policies
        is_admin = request.form.get('is_admin') == 'on'
        
        errors = []
        if not username:
            errors.append('Username is required.')
        elif username != user.username and User.query.filter_by(username=username).first():
            errors.append('Username already exists.')
        
        if not email:
            errors.append('Email is required.')
        elif not validate_email(email):
            errors.append('Invalid email format.')
        elif email != user.email and User.query.filter_by(email=email).first():
            errors.append('Email already exists.')
        
        if password:
            is_valid, error_msg = validate_password(password)
            if not is_valid:
                errors.append(error_msg)
        
        if role_id:
            try:
                role_id = int(role_id)
                if not Role.query.get(role_id):
                    errors.append('Invalid role selected.')
            except ValueError:
                errors.append('Invalid role ID.')
        
        # Validate policy IDs
        policy_id_list = []
        for policy_id_str in policy_ids:
            if policy_id_str:
                try:
                    policy_id = int(policy_id_str)
                    policy = Policy.query.get(policy_id)
                    if not policy:
                        errors.append(f'Invalid policy selected (ID: {policy_id}).')
                    else:
                        policy_id_list.append(policy_id)
                except ValueError:
                    errors.append(f'Invalid policy ID: {policy_id_str}.')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            roles = Role.query.all()
            policies = Policy.query.all()
            return render_template('admin/users/edit.html', user=user, roles=roles, policies=policies)
        
        try:
            user.username = username
            user.email = email
            if password:
                user.password_hash = generate_password_hash(password)
            user.role_id = role_id
            user.is_admin = is_admin
            
            # Update policies: clear existing and assign new ones
            # Since policies is a dynamic relationship, we need to remove each one individually
            current_policies = user.policies.all()
            for policy in current_policies:
                user.policies.remove(policy)
            
            # Add new policies
            for policy_id in policy_id_list:
                policy = Policy.query.get(policy_id)
                if policy:
                    user.policies.append(policy)
            
            db.session.commit()
            flash(f'User "{username}" updated successfully.', 'success')
            return redirect(url_for('admin_users_list'))
        except Exception as e:
            flash(f'Error updating user: {str(e)}', 'error')
    
    roles = Role.query.all()
    policies = Policy.query.all()
    return render_template('admin/users/edit.html', user=user, roles=roles, policies=policies)

@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_users_delete(user_id):
    user = User.query.get_or_404(user_id)
    username = user.username
    try:
        db.session.delete(user)
        db.session.commit()
        flash(f'User "{username}" deleted successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting user: {str(e)}', 'error')
    return redirect(url_for('admin_users_list'))

# ==================== Admin Roles Routes ====================

@app.route('/admin/roles')
@login_required
@admin_required
def admin_roles_list():
    roles = Role.query.all()
    return render_template('admin/roles/list.html', roles=roles)

@app.route('/admin/roles/create', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_roles_create():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        
        if not name:
            flash('Role name is required.', 'error')
            return render_template('admin/roles/create.html')
        
        if Role.query.filter_by(name=name).first():
            flash('Role name already exists.', 'error')
            return render_template('admin/roles/create.html')
        
        try:
            role = Role(name=name, description=description)
            db.session.add(role)
            db.session.commit()
            flash(f'Role "{name}" created successfully.', 'success')
            return redirect(url_for('admin_roles_list'))
        except Exception as e:
            flash(f'Error creating role: {str(e)}', 'error')
    
    return render_template('admin/roles/create.html')

@app.route('/admin/roles/<int:role_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_roles_edit(role_id):
    role = Role.query.get_or_404(role_id)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        
        if not name:
            flash('Role name is required.', 'error')
            return render_template('admin/roles/edit.html', role=role)
        
        if name != role.name and Role.query.filter_by(name=name).first():
            flash('Role name already exists.', 'error')
            return render_template('admin/roles/edit.html', role=role)
        
        try:
            role.name = name
            role.description = description
            db.session.commit()
            flash(f'Role "{name}" updated successfully.', 'success')
            return redirect(url_for('admin_roles_list'))
        except Exception as e:
            flash(f'Error updating role: {str(e)}', 'error')
    
    return render_template('admin/roles/edit.html', role=role)

@app.route('/admin/roles/<int:role_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_roles_delete(role_id):
    role = Role.query.get_or_404(role_id)
    name = role.name
    try:
        db.session.delete(role)
        db.session.commit()
        flash(f'Role "{name}" deleted successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting role: {str(e)}', 'error')
    return redirect(url_for('admin_roles_list'))

# ==================== Admin Permissions Routes ====================

@app.route('/admin/permissions')
@login_required
@admin_required
def admin_permissions_list():
    permissions = Permission.query.all()
    return render_template('admin/permissions/list.html', permissions=permissions)

@app.route('/admin/permissions/create', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_permissions_create():
    if request.method == 'POST':
        role_id = request.form.get('role_id')
        table_name = request.form.get('table_name', '').strip()
        can_read = request.form.get('can_read') == 'on'
        can_create = request.form.get('can_create') == 'on'
        can_update = request.form.get('can_update') == 'on'
        can_delete = request.form.get('can_delete') == 'on'
        
        if not role_id:
            flash('Role is required.', 'error')
            roles = Role.query.all()
            tables = get_business_tables()
            return render_template('admin/permissions/create.html', roles=roles, tables=tables)
        
        if not table_name:
            flash('Table name is required.', 'error')
            roles = Role.query.all()
            tables = get_business_tables()
            return render_template('admin/permissions/create.html', roles=roles, tables=tables)
        
        try:
            role_id = int(role_id)
            role = Role.query.get(role_id)
            if not role:
                flash('Invalid role selected.', 'error')
                roles = Role.query.all()
                tables = get_business_tables()
                return render_template('admin/permissions/create.html', roles=roles, tables=tables)
            
            # Check if permission already exists
            existing = Permission.query.filter_by(role_id=role_id, table_name=table_name).first()
            if existing:
                flash(f'Permission for role "{role.name}" on table "{table_name}" already exists.', 'error')
                roles = Role.query.all()
                tables = get_business_tables()
                return render_template('admin/permissions/create.html', roles=roles, tables=tables)
            
            permission = Permission(
                role_id=role_id,
                table_name=table_name,
                can_read=can_read,
                can_create=can_create,
                can_update=can_update,
                can_delete=can_delete
            )
            db.session.add(permission)
            db.session.commit()
            flash(f'Permission created successfully.', 'success')
            return redirect(url_for('admin_permissions_list'))
        except Exception as e:
            flash(f'Error creating permission: {str(e)}', 'error')
    
    roles = Role.query.all()
    tables = get_business_tables()
    return render_template('admin/permissions/create.html', roles=roles, tables=tables)

@app.route('/admin/permissions/<int:permission_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_permissions_edit(permission_id):
    permission = Permission.query.get_or_404(permission_id)
    
    if request.method == 'POST':
        role_id = request.form.get('role_id')
        table_name = request.form.get('table_name', '').strip()
        can_read = request.form.get('can_read') == 'on'
        can_create = request.form.get('can_create') == 'on'
        can_update = request.form.get('can_update') == 'on'
        can_delete = request.form.get('can_delete') == 'on'
        
        if not role_id:
            flash('Role is required.', 'error')
            roles = Role.query.all()
            tables = get_business_tables()
            return render_template('admin/permissions/edit.html', permission=permission, roles=roles, tables=tables)
        
        if not table_name:
            flash('Table name is required.', 'error')
            roles = Role.query.all()
            tables = get_business_tables()
            return render_template('admin/permissions/edit.html', permission=permission, roles=roles, tables=tables)
        
        try:
            role_id = int(role_id)
            role = Role.query.get(role_id)
            if not role:
                flash('Invalid role selected.', 'error')
                roles = Role.query.all()
                tables = get_business_tables()
                return render_template('admin/permissions/edit.html', permission=permission, roles=roles, tables=tables)
            
            # Check if another permission with same role+table exists
            existing = Permission.query.filter_by(role_id=role_id, table_name=table_name).first()
            if existing and existing.id != permission.id:
                flash(f'Permission for role "{role.name}" on table "{table_name}" already exists.', 'error')
                roles = Role.query.all()
                tables = get_business_tables()
                return render_template('admin/permissions/edit.html', permission=permission, roles=roles, tables=tables)
            
            permission.role_id = role_id
            permission.table_name = table_name
            permission.can_read = can_read
            permission.can_create = can_create
            permission.can_update = can_update
            permission.can_delete = can_delete
            db.session.commit()
            flash(f'Permission updated successfully.', 'success')
            return redirect(url_for('admin_permissions_list'))
        except Exception as e:
            flash(f'Error updating permission: {str(e)}', 'error')
    
    roles = Role.query.all()
    tables = get_business_tables()
    return render_template('admin/permissions/edit.html', permission=permission, roles=roles, tables=tables)

@app.route('/admin/permissions/<int:permission_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_permissions_delete(permission_id):
    permission = Permission.query.get_or_404(permission_id)
    try:
        db.session.delete(permission)
        db.session.commit()
        flash('Permission deleted successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting permission: {str(e)}', 'error')
    return redirect(url_for('admin_permissions_list'))

# ==================== Admin Policies Routes ====================

@app.route('/admin/policies')
@login_required
@admin_required
def admin_policies_list():
    policies = Policy.query.all()
    return render_template('admin/policies/list.html', policies=policies)

@app.route('/admin/policies/create', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_policies_create():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        rule_type = request.form.get('rule_type', '').strip()
        
        if not name:
            flash('Policy name is required.', 'error')
            return render_template('admin/policies/create.html')
        
        if not rule_type or rule_type not in ['ip', 'time', 'device']:
            flash('Valid rule type is required.', 'error')
            return render_template('admin/policies/create.html')
        
        rule_value = {}
        if rule_type == 'ip':
            ips_str = request.form.get('ips', '').strip()
            ips = [ip.strip() for ip in ips_str.split(',') if ip.strip()]
            rule_value = {'ips': ips}
        elif rule_type == 'time':
            start = request.form.get('start_time', '').strip()
            end = request.form.get('end_time', '').strip()
            if not start or not end:
                flash('Start and end times are required.', 'error')
                return render_template('admin/policies/create.html')
            rule_value = {'start': start, 'end': end}
        elif rule_type == 'device':
            device = request.form.get('device', '').strip()
            if device not in ['mobile', 'web']:
                flash('Device must be either mobile or web.', 'error')
                return render_template('admin/policies/create.html')
            rule_value = {'device': device}
        
        try:
            policy = Policy(name=name, description=description, rule_type=rule_type, rule_value=rule_value)
            db.session.add(policy)
            db.session.commit()
            flash(f'Policy "{name}" created successfully.', 'success')
            return redirect(url_for('admin_policies_list'))
        except Exception as e:
            flash(f'Error creating policy: {str(e)}', 'error')
    
    return render_template('admin/policies/create.html')

@app.route('/admin/policies/<int:policy_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_policies_edit(policy_id):
    policy = Policy.query.get_or_404(policy_id)
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        rule_type = request.form.get('rule_type', '').strip()
        
        if not name:
            flash('Policy name is required.', 'error')
            return render_template('admin/policies/edit.html', policy=policy)
        
        if not rule_type or rule_type not in ['ip', 'time', 'device']:
            flash('Valid rule type is required.', 'error')
            return render_template('admin/policies/edit.html', policy=policy)
        
        rule_value = {}
        if rule_type == 'ip':
            ips_str = request.form.get('ips', '').strip()
            ips = [ip.strip() for ip in ips_str.split(',') if ip.strip()]
            rule_value = {'ips': ips}
        elif rule_type == 'time':
            start = request.form.get('start_time', '').strip()
            end = request.form.get('end_time', '').strip()
            if not start or not end:
                flash('Start and end times are required.', 'error')
                return render_template('admin/policies/edit.html', policy=policy)
            rule_value = {'start': start, 'end': end}
        elif rule_type == 'device':
            device = request.form.get('device', '').strip()
            if device not in ['mobile', 'web']:
                flash('Device must be either mobile or web.', 'error')
                return render_template('admin/policies/edit.html', policy=policy)
            rule_value = {'device': device}
        
        try:
            policy.name = name
            policy.description = description
            policy.rule_type = rule_type
            policy.rule_value = rule_value
            db.session.commit()
            flash(f'Policy "{name}" updated successfully.', 'success')
            return redirect(url_for('admin_policies_list'))
        except Exception as e:
            flash(f'Error updating policy: {str(e)}', 'error')
    
    return render_template('admin/policies/edit.html', policy=policy)

@app.route('/admin/policies/<int:policy_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_policies_delete(policy_id):
    policy = Policy.query.get_or_404(policy_id)
    name = policy.name
    try:
        db.session.delete(policy)
        db.session.commit()
        flash(f'Policy "{name}" deleted successfully.', 'success')
    except Exception as e:
        flash(f'Error deleting policy: {str(e)}', 'error')
    return redirect(url_for('admin_policies_list'))

# ==================== Database Dashboard Routes ====================

@app.route('/db')
@login_required
def db_dashboard():
    user = get_current_user()
    all_tables = get_all_tables()
    table_permissions = {}
    
    # Calculate permissions for each table based on user's role
    for table in all_tables:
        table_permissions[table] = get_user_permissions_for_table(user, table)
    
    # Filter tables: show only tables user has read permission for (or all for admin)
    if user.is_admin:
        # Admin sees all tables
        accessible_tables = all_tables
    else:
        # Regular users only see tables they have read permission for
        accessible_tables = [table for table in all_tables if table_permissions[table]['read']]
    
    # Sort tables: business tables first, then system tables, alphabetical
    sorted_tables = sorted(accessible_tables, key=lambda t: (
        t not in Config.SAFE_TABLES,  # Business tables first
        t  # Alphabetical
    ))
    
    return render_template('db/index.html', tables=sorted_tables, table_permissions=table_permissions, safe_tables=Config.SAFE_TABLES)

@app.route('/db/<table_name>')
@login_required
def db_table_view(table_name):
    user = get_current_user()
    
    # Check read permission - users can view any table they have read permission for
    has_permission, error_message = check_permission(user, table_name, 'read')
    if not has_permission:
        flash(error_message, 'error')
        return redirect(url_for('db_dashboard'))
    
    # Note: We allow viewing any table with read permission, but CRUD operations are restricted to safe tables
    
    page = request.args.get('page', 1, type=int)
    per_page = 50
    offset = (page - 1) * per_page
    
    try:
        rows = get_table_rows(table_name, limit=per_page, offset=offset)
        total_rows = count_table_rows(table_name)
        total_pages = (total_rows + per_page - 1) // per_page
        
        pk_column = get_table_primary_key(table_name)
        permissions = get_user_permissions_for_table(user, table_name)
        
        return render_template(
            'db/table_view.html',
            table_name=table_name,
            rows=rows,
            pk_column=pk_column,
            permissions=permissions,
            page=page,
            total_pages=total_pages,
            total_rows=total_rows,
            safe_tables=Config.SAFE_TABLES
        )
    except Exception as e:
        flash(f'Error loading table: {str(e)}', 'error')
        return redirect(url_for('db_dashboard'))

@app.route('/db/<table_name>/create', methods=['GET', 'POST'])
@login_required
@enforce_access('table_name', 'create')
def db_table_create(table_name):
    user = get_current_user()
    
    # Double-check permission (decorator handles it, but verify table is safe)
    if table_name not in Config.SAFE_TABLES:
        flash('This table is not available for data operations.', 'error')
        return redirect(url_for('db_dashboard'))
    
    if request.method == 'POST':
        columns = get_table_columns(table_name)
        pk_column = get_table_primary_key(table_name)
        
        data = {}
        for col in columns:
            col_name = col['COLUMN_NAME']
            # Skip auto-increment primary keys
            if col_name == pk_column and col.get('EXTRA', '').lower() == 'auto_increment':
                continue
            
            value = request.form.get(col_name, '').strip()
            
            # Handle empty values for nullable columns
            if not value and col['IS_NULLABLE'] == 'YES':
                data[col_name] = None
            elif not value:
                continue  # Skip required fields that are empty (will cause DB error)
            else:
                # Convert based on data type
                data_type = col['DATA_TYPE'].lower()
                if 'int' in data_type:
                    try:
                        data[col_name] = int(value)
                    except ValueError:
                        flash(f'Invalid value for {col_name}. Must be a number.', 'error')
                        return redirect(url_for('db_table_create', table_name=table_name))
                elif 'decimal' in data_type or 'float' in data_type or 'double' in data_type:
                    try:
                        data[col_name] = float(value)
                    except ValueError:
                        flash(f'Invalid value for {col_name}. Must be a number.', 'error')
                        return redirect(url_for('db_table_create', table_name=table_name))
                else:
                    data[col_name] = value
        
        try:
            insert_table_row(table_name, data)
            flash(f'Row created successfully in {table_name}.', 'success')
            return redirect(url_for('db_table_view', table_name=table_name))
        except Exception as e:
            flash(f'Error creating row: {str(e)}', 'error')
    
    columns = get_table_columns(table_name)
    pk_column = get_table_primary_key(table_name)
    
    # Filter out auto-increment primary keys
    editable_columns = [col for col in columns if not (col['COLUMN_NAME'] == pk_column and col.get('EXTRA', '').lower() == 'auto_increment')]
    
    return render_template('db/table_form.html', table_name=table_name, columns=editable_columns, row=None, pk_column=pk_column)

@app.route('/db/<table_name>/<pk_value>/edit', methods=['GET', 'POST'])
@login_required
@enforce_access('table_name', 'update')
def db_table_edit(table_name, pk_value):
    user = get_current_user()
    
    if table_name not in Config.SAFE_TABLES:
        flash('This table is not available for data operations.', 'error')
        return redirect(url_for('db_dashboard'))
    
    pk_column = get_table_primary_key(table_name)
    if not pk_column:
        flash('Table does not have a primary key.', 'error')
        return redirect(url_for('db_table_view', table_name=table_name))
    
    if request.method == 'POST':
        columns = get_table_columns(table_name)
        data = {}
        
        for col in columns:
            col_name = col['COLUMN_NAME']
            # Skip primary key
            if col_name == pk_column:
                continue
            
            value = request.form.get(col_name, '').strip()
            
            # Handle empty values
            if not value and col['IS_NULLABLE'] == 'YES':
                data[col_name] = None
            elif not value:
                continue
            else:
                # Convert based on data type
                data_type = col['DATA_TYPE'].lower()
                if 'int' in data_type:
                    try:
                        data[col_name] = int(value)
                    except ValueError:
                        flash(f'Invalid value for {col_name}. Must be a number.', 'error')
                        return redirect(url_for('db_table_edit', table_name=table_name, pk_value=pk_value))
                elif 'decimal' in data_type or 'float' in data_type or 'double' in data_type:
                    try:
                        data[col_name] = float(value)
                    except ValueError:
                        flash(f'Invalid value for {col_name}. Must be a number.', 'error')
                        return redirect(url_for('db_table_edit', table_name=table_name, pk_value=pk_value))
                else:
                    data[col_name] = value
        
        try:
            update_table_row(table_name, pk_column, pk_value, data)
            flash(f'Row updated successfully in {table_name}.', 'success')
            return redirect(url_for('db_table_view', table_name=table_name))
        except Exception as e:
            flash(f'Error updating row: {str(e)}', 'error')
    
    row = get_table_row(table_name, pk_column, pk_value)
    if not row:
        flash('Row not found.', 'error')
        return redirect(url_for('db_table_view', table_name=table_name))
    
    columns = get_table_columns(table_name)
    editable_columns = [col for col in columns if col['COLUMN_NAME'] != pk_column]
    
    return render_template('db/table_form.html', table_name=table_name, columns=editable_columns, row=row, pk_column=pk_column, pk_value=pk_value)

@app.route('/db/<table_name>/<pk_value>/delete', methods=['POST'])
@login_required
@enforce_access('table_name', 'delete')
def db_table_delete(table_name, pk_value):
    if table_name not in Config.SAFE_TABLES:
        flash('This table is not available for data operations.', 'error')
        return redirect(url_for('db_dashboard'))
    
    pk_column = get_table_primary_key(table_name)
    if not pk_column:
        flash('Table does not have a primary key.', 'error')
        return redirect(url_for('db_table_view', table_name=table_name))
    
    try:
        delete_table_row(table_name, pk_column, pk_value)
        flash(f'Row deleted successfully from {table_name}.', 'success')
    except Exception as e:
        flash(f'Error deleting row: {str(e)}', 'error')
    
    return redirect(url_for('db_table_view', table_name=table_name))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)

