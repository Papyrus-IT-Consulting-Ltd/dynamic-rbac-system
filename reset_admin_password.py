"""
Script to reset the admin user's password
"""
from app import app, db
from models import User
from werkzeug.security import generate_password_hash

def reset_admin_password():
    """Reset admin password to a default value"""
    with app.app_context():
        admin = User.query.filter_by(email='admin@example.com').first()
        
        if not admin:
            print("Admin user not found!")
            return
        
        # Set a default password
        new_password = "Admin@123456"
        admin.password_hash = generate_password_hash(new_password)
        db.session.commit()
        
        print("="*50)
        print("Admin password reset successfully!")
        print("="*50)
        print(f"\nAdmin credentials:")
        print(f"  Email: admin@example.com")
        print(f"  Password: {new_password}")
        print(f"\nPlease change this password after logging in!")

if __name__ == '__main__':
    reset_admin_password()

