import ipaddress
from datetime import datetime
from flask import request

def evaluate_policy(policy, request_obj):
    """
    Evaluate a policy against the current request.
    Returns (allowed, error_message)
    """
    rule_type = policy.rule_type
    rule_value = policy.rule_value
    
    if rule_type == 'ip':
        return evaluate_ip_policy(rule_value, request_obj)
    elif rule_type == 'time':
        return evaluate_time_policy(rule_value)
    elif rule_type == 'device':
        return evaluate_device_policy(rule_value, request_obj)
    else:
        return False, "Unknown policy rule type."

def evaluate_ip_policy(rule_value, request_obj):
    """Check if request IP is in allowed list"""
    allowed_ips = rule_value.get('ips', [])
    if not allowed_ips:
        return True, None  # No restrictions if empty
    
    client_ip = request_obj.remote_addr
    
    for allowed_ip in allowed_ips:
        try:
            # Check if it's a CIDR or exact IP
            if '/' in allowed_ip:
                # CIDR notation
                network = ipaddress.ip_network(allowed_ip, strict=False)
                if ipaddress.ip_address(client_ip) in network:
                    return True, None
            else:
                # Exact IP match
                if client_ip == allowed_ip:
                    return True, None
        except (ValueError, ipaddress.AddressValueError):
            continue
    
    return False, f"Access denied. Your IP address ({client_ip}) is not allowed by your access policy."

def evaluate_time_policy(rule_value):
    """Check if current time is within allowed window"""
    start_time_str = rule_value.get('start', '00:00')
    end_time_str = rule_value.get('end', '23:59')
    
    try:
        start_hour, start_min = map(int, start_time_str.split(':'))
        end_hour, end_min = map(int, end_time_str.split(':'))
        
        now = datetime.now()
        current_time = now.hour * 60 + now.minute
        start_time = start_hour * 60 + start_min
        end_time = end_hour * 60 + end_min
        
        # Handle time windows that cross midnight
        if start_time <= end_time:
            allowed = start_time <= current_time <= end_time
        else:
            allowed = current_time >= start_time or current_time <= end_time
        
        if not allowed:
            return False, f"Access denied. Your access policy only allows access between {start_time_str} and {end_time_str}."
        
        return True, None
    except (ValueError, AttributeError):
        return False, "Invalid time policy configuration."

def evaluate_device_policy(rule_value, request_obj):
    """Check if user agent matches allowed device type"""
    allowed_device = rule_value.get('device', 'web')
    user_agent = request_obj.headers.get('User-Agent', '').lower()
    
    is_mobile = 'mobile' in user_agent or 'android' in user_agent or 'iphone' in user_agent
    
    if allowed_device == 'mobile':
        if not is_mobile:
            return False, "Access denied. Your access policy only allows access from mobile devices."
    elif allowed_device == 'web':
        if is_mobile:
            return False, "Access denied. Your access policy only allows access from web browsers."
    
    return True, None

