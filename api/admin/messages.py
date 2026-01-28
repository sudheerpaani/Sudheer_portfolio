# Vercel Serverless Function - Get Messages (Admin Only)
from http.server import BaseHTTPRequestHandler
import json
import os
from urllib.parse import parse_qs, urlparse


def get_db_connection():
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        import psycopg2
        return psycopg2.connect(database_url)
    return None


def verify_admin_token(token):
    if not token:
        return None
    
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT a.id, a.username, a.email 
            FROM admin_sessions s
            JOIN admins a ON s.admin_id = a.id
            WHERE s.session_token = %s 
            AND s.expires_at > NOW()
            AND a.is_active = true
        ''', (token,))
        
        admin = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if admin:
            return {'id': admin[0], 'username': admin[1], 'email': admin[2]}
        return None
        
    except Exception:
        if conn:
            conn.close()
        return None


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
    
    def do_GET(self):
        """Get all contact messages - Admin only"""
        try:
            # Verify admin
            auth_header = self.headers.get('Authorization', '')
            token = auth_header.replace('Bearer ', '') if auth_header.startswith('Bearer ') else ''
            
            admin = verify_admin_token(token)
            if not admin:
                self.send_json_response(401, {'success': False, 'message': 'Authentication required'})
                return
            
            # Parse query params
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            page = int(params.get('page', [1])[0])
            per_page = min(int(params.get('per_page', [20])[0]), 50)
            unread_only = params.get('unread', ['false'])[0].lower() == 'true'
            offset = (page - 1) * per_page
            
            conn = get_db_connection()
            if not conn:
                self.send_json_response(500, {'success': False, 'message': 'Database not available'})
                return
            
            try:
                cursor = conn.cursor()
                
                # Build query
                where_clause = 'WHERE is_read = false' if unread_only else ''
                
                # Get total count
                cursor.execute(f'SELECT COUNT(*) FROM contact_submissions {where_clause}')
                total = cursor.fetchone()[0]
                
                # Get messages
                cursor.execute(f'''
                    SELECT id, name, email, message, ip_address, is_read, 
                           is_replied, admin_notes, created_at, read_at, replied_at
                    FROM contact_submissions
                    {where_clause}
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                ''', (per_page, offset))
                
                messages = []
                for row in cursor.fetchall():
                    messages.append({
                        'id': row[0],
                        'name': row[1],
                        'email': row[2],
                        'message': row[3],
                        'ip_address': row[4],
                        'is_read': row[5],
                        'is_replied': row[6],
                        'admin_notes': row[7],
                        'created_at': row[8].isoformat() if row[8] else None,
                        'read_at': row[9].isoformat() if row[9] else None,
                        'replied_at': row[10].isoformat() if row[10] else None
                    })
                
                cursor.close()
                conn.close()
                
                self.send_json_response(200, {
                    'success': True,
                    'messages': messages,
                    'pagination': {
                        'page': page,
                        'per_page': per_page,
                        'total': total,
                        'pages': (total + per_page - 1) // per_page
                    }
                })
                
            except Exception as db_error:
                print(f"Database error: {db_error}")
                if conn:
                    conn.close()
                self.send_json_response(500, {'success': False, 'message': 'Failed to fetch messages'})
                
        except Exception as e:
            print(f"Get messages error: {e}")
            self.send_json_response(500, {'success': False, 'message': 'Failed to fetch messages'})
    
    def send_json_response(self, code, data):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
