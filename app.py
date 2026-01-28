# Portfolio Backend - Main Application
# Python Flask API for visitor tracking and admin dashboard

from flask import Flask, request, jsonify, session, g, send_from_directory, send_file
from flask_cors import CORS
from functools import wraps
import sqlite3
import bcrypt
import secrets
import os
from datetime import datetime, timedelta
import json
import re

# Initialize Flask app - serve static files from current directory
app = Flask(__name__, static_folder='.', static_url_path='')
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))

# Enable CORS for frontend
CORS(app, supports_credentials=True, origins=['*'])


# =============================================
# STATIC FILE ROUTES
# =============================================

@app.route('/')
def serve_index():
    """Serve the main portfolio page"""
    return send_file('index.html')


@app.route('/admin')
@app.route('/admin.html')
def serve_admin():
    """Serve the admin dashboard page"""
    return send_file('admin.html')


@app.route('/assets/<path:filename>')
def serve_assets(filename):
    """Serve static assets (images, resume, etc.)"""
    return send_from_directory('assets', filename)

# Database configuration
DATABASE = os.environ.get('DATABASE_PATH', 'database/portfolio.db')


# =============================================
# DATABASE HELPERS
# =============================================

def get_db():
    """Get database connection"""
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(e=None):
    """Close database connection"""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    """Initialize database with schema"""
    db = get_db()
    with open('database/schema.sql', 'r') as f:
        db.executescript(f.read())
    db.commit()
    print("Database initialized successfully!")


@app.teardown_appcontext
def teardown_db(exception):
    close_db()


# =============================================
# AUTHENTICATION DECORATOR
# =============================================

def admin_required(f):
    """Decorator to protect admin-only routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check for session token in header or cookie
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        
        if not token:
            token = request.cookies.get('admin_token')
        
        if not token:
            return jsonify({
                'success': False,
                'message': 'Authentication required'
            }), 401
        
        db = get_db()
        cursor = db.execute('''
            SELECT a.id, a.username, a.email 
            FROM admin_sessions s
            JOIN admins a ON s.admin_id = a.id
            WHERE s.session_token = ? 
            AND s.expires_at > datetime('now')
            AND a.is_active = 1
        ''', (token,))
        
        admin = cursor.fetchone()
        
        if not admin:
            return jsonify({
                'success': False,
                'message': 'Invalid or expired session'
            }), 401
        
        # Attach admin info to request
        g.admin = dict(admin)
        return f(*args, **kwargs)
    
    return decorated_function


# =============================================
# UTILITY FUNCTIONS
# =============================================

def get_client_ip():
    """Get client IP address"""
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0].strip()
    return request.remote_addr or 'unknown'


def parse_user_agent(ua_string):
    """Parse user agent to extract browser, OS, device"""
    ua = ua_string.lower() if ua_string else ''
    
    # Detect browser
    browser = 'Unknown'
    if 'firefox' in ua:
        browser = 'Firefox'
    elif 'edg' in ua:
        browser = 'Edge'
    elif 'chrome' in ua:
        browser = 'Chrome'
    elif 'safari' in ua:
        browser = 'Safari'
    elif 'opera' in ua or 'opr' in ua:
        browser = 'Opera'
    
    # Detect OS
    os_name = 'Unknown'
    if 'windows' in ua:
        os_name = 'Windows'
    elif 'mac' in ua:
        os_name = 'macOS'
    elif 'linux' in ua:
        os_name = 'Linux'
    elif 'android' in ua:
        os_name = 'Android'
    elif 'iphone' in ua or 'ipad' in ua:
        os_name = 'iOS'
    
    # Detect device type
    device = 'Desktop'
    if 'mobile' in ua or 'android' in ua or 'iphone' in ua:
        device = 'Mobile'
    elif 'tablet' in ua or 'ipad' in ua:
        device = 'Tablet'
    
    return browser, os_name, device


def sanitize_input(text, max_length=1000):
    """Sanitize user input"""
    if not text:
        return ''
    # Remove any HTML tags
    text = re.sub(r'<[^>]+>', '', str(text))
    # Limit length
    return text.strip()[:max_length]


def log_admin_activity(admin_id, action, details=None):
    """Log admin activity for audit trail"""
    db = get_db()
    db.execute('''
        INSERT INTO admin_activity_log (admin_id, action, details, ip_address)
        VALUES (?, ?, ?, ?)
    ''', (admin_id, action, details, get_client_ip()))
    db.commit()


# =============================================
# PUBLIC API ROUTES
# =============================================

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'Portfolio API'
    })


@app.route('/api/track', methods=['POST'])
def track_visitor():
    """Track visitor details - called from frontend"""
    try:
        data = request.get_json() or {}
        
        ip = get_client_ip()
        ua = request.headers.get('User-Agent', '')
        browser, os_name, device = parse_user_agent(ua)
        
        db = get_db()
        cursor = db.execute('''
            INSERT INTO visitors (
                ip_address, user_agent, referrer, page_visited,
                device_type, browser, os, screen_resolution,
                language, timezone
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            ip,
            ua,
            sanitize_input(data.get('referrer', request.referrer), 500),
            sanitize_input(data.get('page', '/'), 255),
            device,
            browser,
            os_name,
            sanitize_input(data.get('screen'), 20),
            sanitize_input(data.get('language'), 10),
            sanitize_input(data.get('timezone'), 50)
        ))
        
        db.commit()
        visitor_id = cursor.lastrowid
        
        return jsonify({
            'success': True,
            'visitor_id': visitor_id
        })
    
    except Exception as e:
        print(f"Track visitor error: {e}")
        return jsonify({'success': False}), 500


@app.route('/api/contact', methods=['POST'])
def submit_contact():
    """Handle contact form submission"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400
        
        name = sanitize_input(data.get('name'), 100)
        email = sanitize_input(data.get('email'), 100)
        message = sanitize_input(data.get('message'), 2000)
        
        # Validate required fields
        if not name or not email or not message:
            return jsonify({
                'success': False,
                'message': 'Please fill in all required fields'
            }), 400
        
        # Validate email format
        email_regex = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
        if not re.match(email_regex, email):
            return jsonify({
                'success': False,
                'message': 'Please provide a valid email address'
            }), 400
        
        # Store in database
        db = get_db()
        db.execute('''
            INSERT INTO contact_submissions (name, email, message, ip_address, user_agent)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            name,
            email.lower(),
            message,
            get_client_ip(),
            request.headers.get('User-Agent', '')
        ))
        db.commit()
        
        return jsonify({
            'success': True,
            'message': 'Thank you for your message! I will get back to you soon.'
        })
    
    except Exception as e:
        print(f"Contact form error: {e}")
        return jsonify({
            'success': False,
            'message': 'Something went wrong. Please try again later.'
        }), 500


# =============================================
# ADMIN AUTHENTICATION ROUTES
# =============================================

@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    """Admin login endpoint"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'No credentials provided'
            }), 400
        
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({
                'success': False,
                'message': 'Username and password are required'
            }), 400
        
        db = get_db()
        cursor = db.execute('''
            SELECT id, username, email, password_hash
            FROM admins
            WHERE (username = ? OR email = ?) AND is_active = 1
        ''', (username, username))
        
        admin = cursor.fetchone()
        
        if not admin:
            return jsonify({
                'success': False,
                'message': 'Invalid credentials'
            }), 401
        
        # Verify password
        if not bcrypt.checkpw(password.encode(), admin['password_hash'].encode()):
            return jsonify({
                'success': False,
                'message': 'Invalid credentials'
            }), 401
        
        # Create session token
        session_token = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(hours=24)
        
        # Store session
        db.execute('''
            INSERT INTO admin_sessions (admin_id, session_token, ip_address, user_agent, expires_at)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            admin['id'],
            session_token,
            get_client_ip(),
            request.headers.get('User-Agent', ''),
            expires_at.isoformat()
        ))
        
        # Update last login
        db.execute('''
            UPDATE admins SET last_login = datetime('now') WHERE id = ?
        ''', (admin['id'],))
        
        db.commit()
        
        # Log activity
        log_admin_activity(admin['id'], 'LOGIN', f'Logged in from {get_client_ip()}')
        
        response = jsonify({
            'success': True,
            'message': 'Login successful',
            'token': session_token,
            'admin': {
                'id': admin['id'],
                'username': admin['username'],
                'email': admin['email']
            },
            'expires_at': expires_at.isoformat()
        })
        
        # Set cookie as well
        response.set_cookie(
            'admin_token',
            session_token,
            httponly=True,
            secure=True,
            samesite='Lax',
            max_age=86400  # 24 hours
        )
        
        return response
    
    except Exception as e:
        print(f"Login error: {e}")
        return jsonify({
            'success': False,
            'message': 'Login failed. Please try again.'
        }), 500


@app.route('/api/admin/logout', methods=['POST'])
@admin_required
def admin_logout():
    """Admin logout endpoint"""
    try:
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            token = request.cookies.get('admin_token')
        
        db = get_db()
        db.execute('DELETE FROM admin_sessions WHERE session_token = ?', (token,))
        db.commit()
        
        log_admin_activity(g.admin['id'], 'LOGOUT', 'Logged out')
        
        response = jsonify({
            'success': True,
            'message': 'Logged out successfully'
        })
        response.delete_cookie('admin_token')
        
        return response
    
    except Exception as e:
        print(f"Logout error: {e}")
        return jsonify({'success': False}), 500


@app.route('/api/admin/me', methods=['GET'])
@admin_required
def get_admin_profile():
    """Get current admin profile"""
    return jsonify({
        'success': True,
        'admin': g.admin
    })


# =============================================
# ADMIN DASHBOARD ROUTES (Protected)
# =============================================

@app.route('/api/admin/dashboard', methods=['GET'])
@admin_required
def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        db = get_db()
        
        # Total visitors
        total_visitors = db.execute('SELECT COUNT(*) as count FROM visitors').fetchone()['count']
        
        # Unique visitors (by IP)
        unique_visitors = db.execute('SELECT COUNT(DISTINCT ip_address) as count FROM visitors').fetchone()['count']
        
        # Today's visitors
        today_visitors = db.execute('''
            SELECT COUNT(*) as count FROM visitors 
            WHERE DATE(visited_at) = DATE('now')
        ''').fetchone()['count']
        
        # This week visitors
        week_visitors = db.execute('''
            SELECT COUNT(*) as count FROM visitors 
            WHERE visited_at >= datetime('now', '-7 days')
        ''').fetchone()['count']
        
        # Unread messages
        unread_messages = db.execute('''
            SELECT COUNT(*) as count FROM contact_submissions WHERE is_read = 0
        ''').fetchone()['count']
        
        # Total messages
        total_messages = db.execute('SELECT COUNT(*) as count FROM contact_submissions').fetchone()['count']
        
        # Recent visitors (last 10)
        recent_visitors = db.execute('''
            SELECT id, ip_address, country, city, browser, os, device_type, visited_at
            FROM visitors
            ORDER BY visited_at DESC
            LIMIT 10
        ''').fetchall()
        
        # Top countries
        top_countries = db.execute('''
            SELECT country, COUNT(*) as count
            FROM visitors
            WHERE country IS NOT NULL AND country != ''
            GROUP BY country
            ORDER BY count DESC
            LIMIT 5
        ''').fetchall()
        
        # Browser stats
        browser_stats = db.execute('''
            SELECT browser, COUNT(*) as count
            FROM visitors
            WHERE browser IS NOT NULL
            GROUP BY browser
            ORDER BY count DESC
        ''').fetchall()
        
        # Device stats
        device_stats = db.execute('''
            SELECT device_type, COUNT(*) as count
            FROM visitors
            GROUP BY device_type
            ORDER BY count DESC
        ''').fetchall()
        
        # Daily visits (last 30 days)
        daily_visits = db.execute('''
            SELECT DATE(visited_at) as date, COUNT(*) as count
            FROM visitors
            WHERE visited_at >= datetime('now', '-30 days')
            GROUP BY DATE(visited_at)
            ORDER BY date ASC
        ''').fetchall()
        
        return jsonify({
            'success': True,
            'stats': {
                'total_visitors': total_visitors,
                'unique_visitors': unique_visitors,
                'today_visitors': today_visitors,
                'week_visitors': week_visitors,
                'unread_messages': unread_messages,
                'total_messages': total_messages
            },
            'recent_visitors': [dict(v) for v in recent_visitors],
            'top_countries': [dict(c) for c in top_countries],
            'browser_stats': [dict(b) for b in browser_stats],
            'device_stats': [dict(d) for d in device_stats],
            'daily_visits': [dict(d) for d in daily_visits]
        })
    
    except Exception as e:
        print(f"Dashboard error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to fetch dashboard data'
        }), 500


@app.route('/api/admin/visitors', methods=['GET'])
@admin_required
def get_visitors():
    """Get all visitors with pagination"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        offset = (page - 1) * per_page
        
        db = get_db()
        
        # Get total count
        total = db.execute('SELECT COUNT(*) as count FROM visitors').fetchone()['count']
        
        # Get visitors
        visitors = db.execute('''
            SELECT * FROM visitors
            ORDER BY visited_at DESC
            LIMIT ? OFFSET ?
        ''', (per_page, offset)).fetchall()
        
        return jsonify({
            'success': True,
            'visitors': [dict(v) for v in visitors],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            }
        })
    
    except Exception as e:
        print(f"Get visitors error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to fetch visitors'
        }), 500


@app.route('/api/admin/messages', methods=['GET'])
@admin_required
def get_messages():
    """Get all contact messages"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        unread_only = request.args.get('unread', 'false').lower() == 'true'
        offset = (page - 1) * per_page
        
        db = get_db()
        
        # Build query
        where_clause = 'WHERE is_read = 0' if unread_only else ''
        
        # Get total count
        total = db.execute(f'SELECT COUNT(*) as count FROM contact_submissions {where_clause}').fetchone()['count']
        
        # Get messages
        messages = db.execute(f'''
            SELECT * FROM contact_submissions
            {where_clause}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        ''', (per_page, offset)).fetchall()
        
        return jsonify({
            'success': True,
            'messages': [dict(m) for m in messages],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            }
        })
    
    except Exception as e:
        print(f"Get messages error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to fetch messages'
        }), 500


@app.route('/api/admin/messages/<int:message_id>', methods=['GET'])
@admin_required
def get_message(message_id):
    """Get single message and mark as read"""
    try:
        db = get_db()
        
        message = db.execute('''
            SELECT * FROM contact_submissions WHERE id = ?
        ''', (message_id,)).fetchone()
        
        if not message:
            return jsonify({
                'success': False,
                'message': 'Message not found'
            }), 404
        
        # Mark as read
        if not message['is_read']:
            db.execute('''
                UPDATE contact_submissions 
                SET is_read = 1, read_at = datetime('now')
                WHERE id = ?
            ''', (message_id,))
            db.commit()
            
            log_admin_activity(g.admin['id'], 'READ_MESSAGE', f'Read message #{message_id}')
        
        return jsonify({
            'success': True,
            'message': dict(message)
        })
    
    except Exception as e:
        print(f"Get message error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to fetch message'
        }), 500


@app.route('/api/admin/messages/<int:message_id>', methods=['DELETE'])
@admin_required
def delete_message(message_id):
    """Delete a message"""
    try:
        db = get_db()
        
        db.execute('DELETE FROM contact_submissions WHERE id = ?', (message_id,))
        db.commit()
        
        log_admin_activity(g.admin['id'], 'DELETE_MESSAGE', f'Deleted message #{message_id}')
        
        return jsonify({
            'success': True,
            'message': 'Message deleted successfully'
        })
    
    except Exception as e:
        print(f"Delete message error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to delete message'
        }), 500


@app.route('/api/admin/activity', methods=['GET'])
@admin_required
def get_activity_log():
    """Get admin activity log"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        offset = (page - 1) * per_page
        
        db = get_db()
        
        total = db.execute('SELECT COUNT(*) as count FROM admin_activity_log').fetchone()['count']
        
        activities = db.execute('''
            SELECT l.*, a.username
            FROM admin_activity_log l
            JOIN admins a ON l.admin_id = a.id
            ORDER BY l.created_at DESC
            LIMIT ? OFFSET ?
        ''', (per_page, offset)).fetchall()
        
        return jsonify({
            'success': True,
            'activities': [dict(a) for a in activities],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            }
        })
    
    except Exception as e:
        print(f"Get activity log error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to fetch activity log'
        }), 500


# =============================================
# ADMIN MANAGEMENT (Super Admin Only)
# =============================================

@app.route('/api/admin/change-password', methods=['POST'])
@admin_required
def change_password():
    """Change admin password"""
    try:
        data = request.get_json()
        
        current_password = data.get('current_password', '')
        new_password = data.get('new_password', '')
        
        if not current_password or not new_password:
            return jsonify({
                'success': False,
                'message': 'Current and new password are required'
            }), 400
        
        if len(new_password) < 8:
            return jsonify({
                'success': False,
                'message': 'New password must be at least 8 characters'
            }), 400
        
        db = get_db()
        
        # Verify current password
        admin = db.execute('''
            SELECT password_hash FROM admins WHERE id = ?
        ''', (g.admin['id'],)).fetchone()
        
        if not bcrypt.checkpw(current_password.encode(), admin['password_hash'].encode()):
            return jsonify({
                'success': False,
                'message': 'Current password is incorrect'
            }), 400
        
        # Update password
        new_hash = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
        
        db.execute('''
            UPDATE admins SET password_hash = ? WHERE id = ?
        ''', (new_hash, g.admin['id']))
        db.commit()
        
        log_admin_activity(g.admin['id'], 'CHANGE_PASSWORD', 'Password changed')
        
        return jsonify({
            'success': True,
            'message': 'Password changed successfully'
        })
    
    except Exception as e:
        print(f"Change password error: {e}")
        return jsonify({
            'success': False,
            'message': 'Failed to change password'
        }), 500


# =============================================
# CLI COMMANDS
# =============================================

@app.cli.command('init-db')
def init_db_command():
    """Initialize the database."""
    init_db()
    print('Initialized the database.')


@app.cli.command('create-admin')
def create_admin_command():
    """Create a new admin user."""
    import click
    
    username = click.prompt('Username')
    email = click.prompt('Email')
    password = click.prompt('Password', hide_input=True, confirmation_prompt=True)
    
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    
    db = get_db()
    try:
        db.execute('''
            INSERT INTO admins (username, email, password_hash)
            VALUES (?, ?, ?)
        ''', (username, email, password_hash))
        db.commit()
        print(f'Admin user "{username}" created successfully!')
    except sqlite3.IntegrityError:
        print('Error: Username or email already exists.')


# =============================================
# RUN APPLICATION
# =============================================

if __name__ == '__main__':
    # Create database directory if it doesn't exist
    os.makedirs('database', exist_ok=True)
    
    # Initialize database if it doesn't exist
    if not os.path.exists(DATABASE):
        with app.app_context():
            init_db()
    
    # Run the application
    app.run(
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 5000)),
        debug=os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    )
