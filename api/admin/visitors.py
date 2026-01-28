# Vercel Serverless Function - Get Visitors List (Admin Only)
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
        """Get all visitors with pagination - Admin only"""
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
            per_page = min(int(params.get('per_page', [50])[0]), 100)
            offset = (page - 1) * per_page
            
            conn = get_db_connection()
            if not conn:
                self.send_json_response(500, {'success': False, 'message': 'Database not available'})
                return
            
            try:
                cursor = conn.cursor()
                
                # Get total count
                cursor.execute('SELECT COUNT(*) FROM visitors')
                total = cursor.fetchone()[0]
                
                # Get visitors
                cursor.execute('''
                    SELECT id, ip_address, user_agent, referrer, page_visited,
                           country, city, region, device_type, browser, os,
                           screen_resolution, language, timezone, visited_at
                    FROM visitors
                    ORDER BY visited_at DESC
                    LIMIT %s OFFSET %s
                ''', (per_page, offset))
                
                visitors = []
                for row in cursor.fetchall():
                    visitors.append({
                        'id': row[0],
                        'ip_address': row[1],
                        'user_agent': row[2],
                        'referrer': row[3],
                        'page_visited': row[4],
                        'country': row[5],
                        'city': row[6],
                        'region': row[7],
                        'device_type': row[8],
                        'browser': row[9],
                        'os': row[10],
                        'screen_resolution': row[11],
                        'language': row[12],
                        'timezone': row[13],
                        'visited_at': row[14].isoformat() if row[14] else None
                    })
                
                cursor.close()
                conn.close()
                
                self.send_json_response(200, {
                    'success': True,
                    'visitors': visitors,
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
                self.send_json_response(500, {'success': False, 'message': 'Failed to fetch visitors'})
                
        except Exception as e:
            print(f"Get visitors error: {e}")
            self.send_json_response(500, {'success': False, 'message': 'Failed to fetch visitors'})
    
    def send_json_response(self, code, data):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
