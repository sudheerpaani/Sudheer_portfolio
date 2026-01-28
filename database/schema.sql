-- =============================================
-- Sudheer Portfolio Database Schema
-- =============================================

-- Create database (run this separately if needed)
-- CREATE DATABASE portfolio_db;

-- =============================================
-- 1. ADMINS TABLE - Store admin users
-- =============================================
CREATE TABLE IF NOT EXISTS admins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL
);

-- Create index for faster lookups
CREATE INDEX IF NOT EXISTS idx_admins_username ON admins(username);
CREATE INDEX IF NOT EXISTS idx_admins_email ON admins(email);

-- =============================================
-- 2. VISITORS TABLE - Track all site visitors
-- =============================================
CREATE TABLE IF NOT EXISTS visitors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip_address VARCHAR(45) NOT NULL,
    user_agent TEXT,
    referrer TEXT,
    page_visited VARCHAR(255) DEFAULT '/',
    country VARCHAR(100),
    city VARCHAR(100),
    region VARCHAR(100),
    device_type VARCHAR(50),
    browser VARCHAR(100),
    os VARCHAR(100),
    screen_resolution VARCHAR(20),
    language VARCHAR(10),
    timezone VARCHAR(50),
    visit_duration INTEGER DEFAULT 0,
    visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for analytics queries
CREATE INDEX IF NOT EXISTS idx_visitors_ip ON visitors(ip_address);
CREATE INDEX IF NOT EXISTS idx_visitors_date ON visitors(visited_at);
CREATE INDEX IF NOT EXISTS idx_visitors_country ON visitors(country);

-- =============================================
-- 3. CONTACT_SUBMISSIONS TABLE - Store contact form data
-- =============================================
CREATE TABLE IF NOT EXISTS contact_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    ip_address VARCHAR(45),
    user_agent TEXT,
    is_read BOOLEAN DEFAULT FALSE,
    is_replied BOOLEAN DEFAULT FALSE,
    admin_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    read_at TIMESTAMP NULL,
    replied_at TIMESTAMP NULL
);

-- Index for unread messages
CREATE INDEX IF NOT EXISTS idx_contacts_unread ON contact_submissions(is_read);
CREATE INDEX IF NOT EXISTS idx_contacts_date ON contact_submissions(created_at);

-- =============================================
-- 4. PAGE_VIEWS TABLE - Detailed page analytics
-- =============================================
CREATE TABLE IF NOT EXISTS page_views (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visitor_id INTEGER,
    page_url VARCHAR(255) NOT NULL,
    page_title VARCHAR(255),
    time_on_page INTEGER DEFAULT 0,
    scroll_depth INTEGER DEFAULT 0,
    clicked_elements TEXT,
    viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (visitor_id) REFERENCES visitors(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_pageviews_visitor ON page_views(visitor_id);
CREATE INDEX IF NOT EXISTS idx_pageviews_url ON page_views(page_url);

-- =============================================
-- 5. ADMIN_SESSIONS TABLE - Track admin login sessions
-- =============================================
CREATE TABLE IF NOT EXISTS admin_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id INTEGER NOT NULL,
    session_token VARCHAR(255) UNIQUE NOT NULL,
    ip_address VARCHAR(45),
    user_agent TEXT,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (admin_id) REFERENCES admins(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sessions_token ON admin_sessions(session_token);
CREATE INDEX IF NOT EXISTS idx_sessions_admin ON admin_sessions(admin_id);

-- =============================================
-- 6. ADMIN_ACTIVITY_LOG - Audit trail for admin actions
-- =============================================
CREATE TABLE IF NOT EXISTS admin_activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id INTEGER NOT NULL,
    action VARCHAR(100) NOT NULL,
    details TEXT,
    ip_address VARCHAR(45),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (admin_id) REFERENCES admins(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_activity_admin ON admin_activity_log(admin_id);
CREATE INDEX IF NOT EXISTS idx_activity_date ON admin_activity_log(created_at);

-- =============================================
-- VIEWS FOR ANALYTICS (Optional - for easier querying)
-- =============================================

-- Daily visitor statistics
CREATE VIEW IF NOT EXISTS daily_visitor_stats AS
SELECT 
    DATE(visited_at) as visit_date,
    COUNT(*) as total_visits,
    COUNT(DISTINCT ip_address) as unique_visitors,
    COUNT(DISTINCT country) as countries
FROM visitors
GROUP BY DATE(visited_at)
ORDER BY visit_date DESC;

-- Top countries
CREATE VIEW IF NOT EXISTS top_countries AS
SELECT 
    country,
    COUNT(*) as visit_count,
    COUNT(DISTINCT ip_address) as unique_visitors
FROM visitors
WHERE country IS NOT NULL
GROUP BY country
ORDER BY visit_count DESC
LIMIT 20;

-- Browser statistics
CREATE VIEW IF NOT EXISTS browser_stats AS
SELECT 
    browser,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM visitors), 2) as percentage
FROM visitors
WHERE browser IS NOT NULL
GROUP BY browser
ORDER BY count DESC;

-- =============================================
-- INSERT DEFAULT ADMIN (Change password after first login!)
-- Password: admin123 (hashed with bcrypt)
-- =============================================
-- Note: Generate a new hash using Python:
-- import bcrypt
-- bcrypt.hashpw('your_password'.encode(), bcrypt.gensalt()).decode()

INSERT OR IGNORE INTO admins (username, email, password_hash) 
VALUES (
    'admin', 
    'sudheerpaani2426@gmail.com',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.VTtYqjL4A9QLWK'
);
