# Vercel Serverless Function - Admin Login
from http.server import BaseHTTPRequestHandler
import json
import os
import secrets
from datetime import datetime, timedelta

# Note: Install bcrypt in Vercel: add to requirements.txt
try:
    import bcrypt
    BCRYPT_AVAILABLE = True
except ImportError:
    BCRYPT_AVAILABLE = False


def get_db_connection():
    """Get database connection"""
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        import psycopg2
        return psycopg2.connect(database_url)
    return None


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Access-Control-Allow-Credentials', 'true')
        self.end_headers()
    
    def do_POST(self):
        """Handle admin login"""
        try:
            # Check if bcrypt is available
            if not BCRYPT_AVAILABLE:
                self.send_error(500, 'Server configuration error')
                return
            
            # Read request body
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body) if body else {}
            
            username = data.get('username', '').strip()
            password = data.get('password', '')
            
            if not username or not password:
                self.send_json_response(400, {
                    'success': False,
                    'message': 'Username and password are required'
                })
                return
            
            # Connect to database
            conn = get_db_connection()
            if not conn:
                self.send_json_response(500, {
                    'success': False,
                    'message': 'Database not configured'
                })
                return
            
            try:
                cursor = conn.cursor()
                
                # Find admin
                cursor.execute('''
                    SELECT id, username, email, password_hash
                    FROM admins
                    WHERE (username = %s OR email = %s) AND is_active = true
                ''', (username, username))
                
                admin = cursor.fetchone()
                
                if not admin:
                    self.send_json_response(401, {
                        'success': False,
                        'message': 'Invalid credentials'
                    })
                    cursor.close()
                    conn.close()
                    return
                
                admin_id, admin_username, admin_email, password_hash = admin
                
                # Verify password
                if not bcrypt.checkpw(password.encode(), password_hash.encode()):
                    self.send_json_response(401, {
                        'success': False,
                        'message': 'Invalid credentials'
                    })
                    cursor.close()
                    conn.close()
                    return
                
                # Create session token
                session_token = secrets.token_urlsafe(32)
                expires_at = datetime.now() + timedelta(hours=24)
                
                ip = self.headers.get('X-Forwarded-For', 'unknown').split(',')[0].strip()
                ua = self.headers.get('User-Agent', '')
                
                # Store session
                cursor.execute('''
                    INSERT INTO admin_sessions (admin_id, session_token, ip_address, user_agent, expires_at)
                    VALUES (%s, %s, %s, %s, %s)
                ''', (admin_id, session_token, ip, ua, expires_at))
                
                # Update last login
                cursor.execute('''
                    UPDATE admins SET last_login = NOW() WHERE id = %s
                ''', (admin_id,))
                
                # Log activity
                cursor.execute('''
                    INSERT INTO admin_activity_log (admin_id, action, details, ip_address)
                    VALUES (%s, %s, %s, %s)
                ''', (admin_id, 'LOGIN', f'Logged in from {ip}', ip))
                
                conn.commit()
                cursor.close()
                conn.close()
                
                # Send success response
                self.send_json_response(200, {
                    'success': True,
                    'message': 'Login successful',
                    'token': session_token,
                    'admin': {
                        'id': admin_id,
                        'username': admin_username,
                        'email': admin_email
                    },
                    'expires_at': expires_at.isoformat()
                })
                
            except Exception as db_error:
                print(f"Database error: {db_error}")
                if conn:
                    conn.close()
                self.send_json_response(500, {
                    'success': False,
                    'message': 'Login failed. Please try again.'
                })
                
        except Exception as e:
            print(f"Login error: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': 'Login failed. Please try again.'
            })
    
    def send_json_response(self, code, data):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Credentials', 'true')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
