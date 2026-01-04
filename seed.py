"""
Seed script to initialize the RBAC database with:
- Schema creation for core models
- One admin user
- Example roles and permissions
- Example policies
"""
from app import app, db
from models import User, Role, Permission, Policy
from auth import create_user
from config import Config
from werkzeug.security import generate_password_hash
import secrets

def seed_database():
    """Seed the database with initial data"""
    with app.app_context():
        # Create all tables
        print("Creating database tables...")
        db.create_all()
        
        # Check if admin user already exists
        admin = User.query.filter_by(email='admin@example.com').first()
        if admin:
            print("Admin user already exists. Skipping seed.")
            return
        
        # Create admin user
        print("Creating admin user...")
        admin_password = secrets.token_urlsafe(16)
        admin = create_user(
            username='admin',
            email='admin@example.com',
            password=admin_password,
            is_admin=True
        )
        print(f"Admin user created!")
        print(f"  Email: admin@example.com")
        print(f"  Password: {admin_password}")
        print(f"  (Please change this password after first login)")
        
        # Create example roles
        print("\nCreating example roles...")
        manager_role = Role(name='Manager', description='Manager role with full access to business tables')
        employee_role = Role(name='Employee', description='Employee role with limited access')
        db.session.add(manager_role)
        db.session.add(employee_role)
        db.session.commit()
        print(f"Created roles: {manager_role.name}, {employee_role.name}")
        
        # Create permissions for safe tables
        print("\nCreating permissions...")
        for table_name in Config.SAFE_TABLES:
            # Manager: full access
            manager_perm = Permission(
                role_id=manager_role.id,
                table_name=table_name,
                can_read=True,
                can_create=True,
                can_update=True,
                can_delete=True
            )
            db.session.add(manager_perm)
            
            # Employee: read and create only (no update/delete)
            employee_perm = Permission(
                role_id=employee_role.id,
                table_name=table_name,
                can_read=True,
                can_create=True,
                can_update=False,
                can_delete=False
            )
            db.session.add(employee_perm)
        
        db.session.commit()
        print(f"Created permissions for tables: {', '.join(Config.SAFE_TABLES)}")
        
        # Create example policies
        print("\nCreating example policies...")
        
        # IP policy
        ip_policy = Policy(
            name='Local Network Only',
            description='Allow access only from localhost',
            rule_type='ip',
            rule_value={'ips': ['127.0.0.1', '::1']}
        )
        db.session.add(ip_policy)
        
        # Time policy
        time_policy = Policy(
            name='Business Hours',
            description='Allow access only during business hours (9 AM - 5 PM)',
            rule_type='time',
            rule_value={'start': '09:00', 'end': '17:00'}
        )
        db.session.add(time_policy)
        
        # Device policy
        device_policy = Policy(
            name='Web Only',
            description='Allow access only from web browsers (not mobile)',
            rule_type='device',
            rule_value={'device': 'web'}
        )
        db.session.add(device_policy)
        
        db.session.commit()
        print("Created example policies: IP, Time, Device")
        
        # Create a test non-admin user
        print("\nCreating test user...")
        test_password = secrets.token_urlsafe(12)
        test_user = create_user(
            username='testuser',
            email='test@example.com',
            password=test_password,
            role_id=employee_role.id,
            policy_ids=None,
            is_admin=False
        )
        print(f"Test user created!")
        print(f"  Email: test@example.com")
        print(f"  Password: {test_password}")
        print(f"  Role: {employee_role.name}")
        
        print("\n" + "="*50)
        print("Database seeded successfully!")
        print("="*50)
        print(f"\nAdmin credentials:")
        print(f"  Email: admin@example.com")
        print(f"  Password: {admin_password}")
        print(f"\nTest user credentials:")
        print(f"  Email: test@example.com")
        print(f"  Password: {test_password}")
        print("\nPlease change these passwords after first login!")

if __name__ == '__main__':
    seed_database()

