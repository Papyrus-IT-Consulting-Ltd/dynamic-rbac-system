# Dynamic Role-Based Access Control (RBAC) Web Application

A degree-level Flask web application implementing dynamic RBAC with policy-based access control.

## Features

- **Authentication**: Email/username + password login with JWT tokens
- **Role-Based Access Control**: Users inherit permissions through roles
- **Policy-Based Access Control**: IP, time, and device-based restrictions
- **Admin Panel**: Manage users, roles, permissions, and policies
- **Database Dashboard**: View and manage database tables with permission-based CRUD operations

## Tech Stack

- **Backend**: Flask with Jinja2 templates
- **Database**: MySQL with SQLAlchemy ORM and PyMySQL driver
- **Authentication**: PyJWT for token-based auth
- **Frontend**: Plain HTML, CSS, and vanilla JavaScript

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Database

Edit `config.py` or set environment variables:
- `DB_HOST`: MySQL host (default: localhost)
- `DB_USER`: MySQL username (default: root)
- `DB_PASSWORD`: MySQL password
- `DB_NAME`: Database name (default: db_rbac)

### 3. Create Database

```sql
CREATE DATABASE db_rbac;
```

### 4. (Optional) Create Business Tables

If you want example business tables, run:

```bash
mysql -u root -p db_rbac < init_business_tables.sql
```

### 5. Seed Database

Run the seed script to create initial data:

```bash
python seed.py
```

This will create:
- An admin user (credentials printed to console)
- Example roles (Manager, Employee)
- Permissions for safe tables
- Example policies (IP, Time, Device)
- A test user

### 6. Run Application

```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Usage

### Login

- Admin users are redirected to the Admin Panel
- Non-admin users are redirected to the Database Dashboard

### Admin Panel

Accessible only to admin users:
- **Users**: Create, edit, delete users. Assign roles and policies.
- **Roles**: Create and manage roles.
- **Permissions**: Configure table-level permissions (read/create/update/delete) for roles.
- **Policies**: Create IP, time, or device-based access policies.
- **Database Dashboard**: Access to all database tables.

### Database Dashboard

Available to all authenticated users:
- View all tables in the database
- See effective permissions for each table
- Perform CRUD operations based on role permissions
- Only safe tables (configured in `config.py`) allow data operations

### Password Policy

Passwords must:
- Be at least 12 characters long
- Include uppercase letter
- Include lowercase letter
- Include digit
- Include special character

### Policies

Three types of policies are supported:

1. **IP Policy**: Restrict access to specific IP addresses or CIDR ranges
2. **Time Policy**: Restrict access to specific time windows (e.g., 9 AM - 5 PM)
3. **Device Policy**: Restrict access to mobile or web devices

## Project Structure

```
rbac/
├── app.py                 # Main Flask application
├── config.py              # Configuration
├── db.py                  # Database helpers
├── models.py              # SQLAlchemy models
├── auth.py                # Authentication logic
├── rbac.py                # Permission checking
├── policies.py            # Policy evaluation
├── validators.py          # Validation helpers
├── seed.py                # Database seeding script
├── requirements.txt       # Python dependencies
├── init_business_tables.sql  # Optional business tables
├── templates/             # Jinja2 templates
│   ├── base.html
│   ├── login.html
│   ├── admin/
│   └── db/
└── static/                # Static files
    ├── css/
    └── js/
```

## Security Notes

- JWT tokens are stored in HttpOnly cookies
- Passwords are hashed using Werkzeug
- SQL injection protection via parameterized queries
- Only whitelisted tables allow data operations
- No table creation or schema alteration from the app

## License

This is an educational project for degree-level coursework.

