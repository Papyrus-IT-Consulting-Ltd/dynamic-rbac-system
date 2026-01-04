import re
from config import Config

def validate_password(password):
    """Validate password strength and return (is_valid, error_message)"""
    if len(password) < Config.MIN_PASSWORD_LENGTH:
        return False, f"Password must be at least {Config.MIN_PASSWORD_LENGTH} characters long."
    
    if Config.REQUIRE_UPPERCASE and not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter."
    
    if Config.REQUIRE_LOWERCASE and not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter."
    
    if Config.REQUIRE_DIGIT and not re.search(r'\d', password):
        return False, "Password must contain at least one digit."
    
    if Config.REQUIRE_SPECIAL and not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character (!@#$%^&*(),.?\":{}|<>)"
    
    return True, None

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def get_input_type_for_column(column_info):
    """Determine HTML input type based on MySQL column type"""
    data_type = column_info['DATA_TYPE'].lower()
    
    if 'int' in data_type:
        return 'number'
    elif 'decimal' in data_type or 'float' in data_type or 'double' in data_type:
        return 'number'
    elif 'date' in data_type and 'time' not in data_type:
        return 'date'
    elif 'time' in data_type:
        return 'datetime-local'
    elif 'text' in data_type or 'blob' in data_type:
        return 'textarea'
    else:
        return 'text'

