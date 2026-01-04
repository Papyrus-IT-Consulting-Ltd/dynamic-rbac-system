"""
Script to execute init_business_tables.sql
Can be run after seeding the database
"""
from app import app, db
from sqlalchemy import text
import os
import re

def execute_sql_file(file_path):
    """Execute SQL commands from a file"""
    with app.app_context():
        with open(file_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # Remove comments (lines starting with --)
        lines = sql_content.split('\n')
        cleaned_lines = []
        for line in lines:
            # Remove inline comments
            if '--' in line:
                line = line[:line.index('--')]
            cleaned_lines.append(line)
        
        sql_content = '\n'.join(cleaned_lines)
        
        # Split by semicolons, but keep multi-line statements together
        statements = [s.strip() for s in sql_content.split(';') if s.strip()]
        
        engine = db.engine
        with engine.connect() as conn:
            for i, statement in enumerate(statements, 1):
                if statement:
                    try:
                        # Execute the statement
                        result = conn.execute(text(statement))
                        conn.commit()
                        # Get first few words for display
                        first_words = ' '.join(statement.split()[:3])
                        print(f"[{i}] Executed: {first_words}...")
                    except Exception as e:
                        error_msg = str(e)
                        print(f"[{i}] Error: {error_msg}")
                        print(f"     Statement preview: {statement[:80]}...")
                        # Continue with next statement
            print("\nBusiness tables initialization completed!")

if __name__ == '__main__':
    sql_file = 'init_business_tables.sql'
    if os.path.exists(sql_file):
        print(f"Executing {sql_file}...\n")
        execute_sql_file(sql_file)
    else:
        print(f"Error: {sql_file} not found!")

