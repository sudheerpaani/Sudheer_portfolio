# Vercel Serverless Function - Contact Form Handler with Database
from http.server import BaseHTTPRequestHandler
import json
import os
import re
from datetime import datetime

# For Vercel, we'll use a hosted database (Vercel Postgres, Supabase, or PlanetScale)
# This example shows the structure - configure your database connection

def get_db_connection():
    """
    Get database connection based on environment
    Configure one of these in Vercel Environment Variables:
    - DATABASE_URL for PostgreSQL (Vercel Postgres, Supabase, Neon)
    - MYSQL_URL for MySQL (PlanetScale)
    """
    database_url = os.environ.get('DATABASE_URL')
    
    if database_url:
        # PostgreSQL connection
        import psycopg2
        return psycopg2.connect(database_url)
    
    # Fallback: Return None if no database configured
    return None


def sanitize_input(text, max_length=1000):
    """Sanitize user input"""
    if not text:
        return ''
    text = re.sub(r'<[^>]+>', '', str(text))
    return text.strip()[:max_length]


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        """Handle CORS preflight"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_POST(self):
        """Handle contact form submission"""
        try:
            # Read request body
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body) if body else {}
            
            # Validate required fields
            name = sanitize_input(data.get('name'), 100)
            email = sanitize_input(data.get('email'), 100)
            message = sanitize_input(data.get('message'), 2000)
            
            if not name or not email or not message:
                self.send_error_response(400, 'Please fill in all required fields')
                return
            
            # Validate email
            email_regex = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
            if not re.match(email_regex, email):
                self.send_error_response(400, 'Please provide a valid email address')
                return
            
            # Get client info
            ip = self.headers.get('X-Forwarded-For', 'unknown').split(',')[0].strip()
            user_agent = self.headers.get('User-Agent', '')
            
            # Try to save to database
            conn = get_db_connection()
            if conn:
                try:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO contact_submissions (name, email, message, ip_address, user_agent)
                        VALUES (%s, %s, %s, %s, %s)
                    ''', (name, email.lower(), message, ip, user_agent))
                    conn.commit()
                    cursor.close()
                    conn.close()
                except Exception as db_error:
                    print(f"Database error: {db_error}")
            
            # Log the submission
            print(f"Contact submission: {name} <{email}> - {len(message)} chars")
            
            # Send success response
            self.send_success_response({
                'success': True,
                'message': 'Thank you for your message! I will get back to you soon.'
            })
            
        except Exception as e:
            print(f"Contact handler error: {e}")
            self.send_error_response(500, 'Something went wrong. Please try again later.')
    
    def send_success_response(self, data):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def send_error_response(self, code, message):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps({
            'success': False,
            'message': message
        }).encode())
