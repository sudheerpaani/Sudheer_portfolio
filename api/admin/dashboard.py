# Vercel Serverless Function - Admin Dashboard Data
from http.server import BaseHTTPRequestHandler
import json
import os


def get_db_connection():
    """Get database connection"""
    database_url = os.environ.get('DATABASE_URL')
    if database_url:
        import psycopg2
        return psycopg2.connect(database_url)
    return None


def verify_admin_token(token):
    """Verify admin session token and return admin info"""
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
        
    except Exception as e:
        print(f"Token verification error: {e}")
        if conn:
            conn.close()
        return None


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.send_header('Access-Control-Allow-Credentials', 'true')
        self.end_headers()
    
    def do_GET(self):
        """Get dashboard statistics - Admin only"""
        try:
            # Get token from Authorization header
            auth_header = self.headers.get('Authorization', '')
            token = auth_header.replace('Bearer ', '') if auth_header.startswith('Bearer ') else ''
            
            # Verify admin
            admin = verify_admin_token(token)
            if not admin:
                self.send_json_response(401, {
                    'success': False,
                    'message': 'Authentication required'
                })
                return
            
            # Get dashboard data
            conn = get_db_connection()
            if not conn:
                self.send_json_response(500, {
                    'success': False,
                    'message': 'Database not available'
                })
                return
            
            try:
                cursor = conn.cursor()
                
                # Total visitors
                cursor.execute('SELECT COUNT(*) FROM visitors')
                total_visitors = cursor.fetchone()[0]
                
                # Unique visitors
                cursor.execute('SELECT COUNT(DISTINCT ip_address) FROM visitors')
                unique_visitors = cursor.fetchone()[0]
                
                # Today's visitors
                cursor.execute('''
                    SELECT COUNT(*) FROM visitors 
                    WHERE DATE(visited_at) = CURRENT_DATE
                ''')
                today_visitors = cursor.fetchone()[0]
                
                # This week's visitors
                cursor.execute('''
                    SELECT COUNT(*) FROM visitors 
                    WHERE visited_at >= NOW() - INTERVAL '7 days'
                ''')
                week_visitors = cursor.fetchone()[0]
                
                # Unread messages
                cursor.execute('SELECT COUNT(*) FROM contact_submissions WHERE is_read = false')
                unread_messages = cursor.fetchone()[0]
                
                # Total messages
                cursor.execute('SELECT COUNT(*) FROM contact_submissions')
                total_messages = cursor.fetchone()[0]
                
                # Recent visitors (last 10)
                cursor.execute('''
                    SELECT id, ip_address, country, city, browser, os, device_type, visited_at
                    FROM visitors
                    ORDER BY visited_at DESC
                    LIMIT 10
                ''')
                recent_visitors = []
                for row in cursor.fetchall():
                    recent_visitors.append({
                        'id': row[0],
                        'ip_address': row[1],
                        'country': row[2],
                        'city': row[3],
                        'browser': row[4],
                        'os': row[5],
                        'device_type': row[6],
                        'visited_at': row[7].isoformat() if row[7] else None
                    })
                
                # Top countries
                cursor.execute('''
                    SELECT country, COUNT(*) as count
                    FROM visitors
                    WHERE country IS NOT NULL AND country != ''
                    GROUP BY country
                    ORDER BY count DESC
                    LIMIT 5
                ''')
                top_countries = [{'country': r[0], 'count': r[1]} for r in cursor.fetchall()]
                
                # Browser stats
                cursor.execute('''
                    SELECT browser, COUNT(*) as count
                    FROM visitors
                    WHERE browser IS NOT NULL
                    GROUP BY browser
                    ORDER BY count DESC
                ''')
                browser_stats = [{'browser': r[0], 'count': r[1]} for r in cursor.fetchall()]
                
                # Device stats
                cursor.execute('''
                    SELECT device_type, COUNT(*) as count
                    FROM visitors
                    GROUP BY device_type
                    ORDER BY count DESC
                ''')
                device_stats = [{'device_type': r[0], 'count': r[1]} for r in cursor.fetchall()]
                
                # Daily visits (last 30 days)
                cursor.execute('''
                    SELECT DATE(visited_at) as date, COUNT(*) as count
                    FROM visitors
                    WHERE visited_at >= NOW() - INTERVAL '30 days'
                    GROUP BY DATE(visited_at)
                    ORDER BY date ASC
                ''')
                daily_visits = [{'date': str(r[0]), 'count': r[1]} for r in cursor.fetchall()]
                
                cursor.close()
                conn.close()
                
                self.send_json_response(200, {
                    'success': True,
                    'stats': {
                        'total_visitors': total_visitors,
                        'unique_visitors': unique_visitors,
                        'today_visitors': today_visitors,
                        'week_visitors': week_visitors,
                        'unread_messages': unread_messages,
                        'total_messages': total_messages
                    },
                    'recent_visitors': recent_visitors,
                    'top_countries': top_countries,
                    'browser_stats': browser_stats,
                    'device_stats': device_stats,
                    'daily_visits': daily_visits
                })
                
            except Exception as db_error:
                print(f"Database error: {db_error}")
                if conn:
                    conn.close()
                self.send_json_response(500, {
                    'success': False,
                    'message': 'Failed to fetch dashboard data'
                })
                
        except Exception as e:
            print(f"Dashboard error: {e}")
            self.send_json_response(500, {
                'success': False,
                'message': 'Failed to fetch dashboard data'
            })
    
    def send_json_response(self, code, data):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Credentials', 'true')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
