# Vercel Serverless Function - Visitor Tracking
from http.server import BaseHTTPRequestHandler
import json
import os
import re
from datetime import datetime


def get_db_connection():
    """Get database connection"""
    database_url = os.environ.get('DATABASE_URL')
    
    if database_url:
        import psycopg2
        return psycopg2.connect(database_url)
    
    return None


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


def sanitize(text, max_len=255):
    if not text:
        return ''
    return re.sub(r'<[^>]+>', '', str(text)).strip()[:max_len]


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        """Handle CORS preflight"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_POST(self):
        """Track visitor"""
        try:
            # Read request body
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body) if body else {}
            
            # Get client info
            ip = self.headers.get('X-Forwarded-For', 'unknown').split(',')[0].strip()
            ua = self.headers.get('User-Agent', '')
            browser, os_name, device = parse_user_agent(ua)
            
            visitor_id = None
            
            # Save to database
            conn = get_db_connection()
            if conn:
                try:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO visitors (
                            ip_address, user_agent, referrer, page_visited,
                            device_type, browser, os, screen_resolution,
                            language, timezone
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                    ''', (
                        ip,
                        ua,
                        sanitize(data.get('referrer'), 500),
                        sanitize(data.get('page', '/')),
                        device,
                        browser,
                        os_name,
                        sanitize(data.get('screen'), 20),
                        sanitize(data.get('language'), 10),
                        sanitize(data.get('timezone'), 50)
                    ))
                    visitor_id = cursor.fetchone()[0]
                    conn.commit()
                    cursor.close()
                    conn.close()
                except Exception as db_error:
                    print(f"Database error: {db_error}")
            
            # Send response
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({
                'success': True,
                'visitor_id': visitor_id
            }).encode())
            
        except Exception as e:
            print(f"Track visitor error: {e}")
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'success': False}).encode())
