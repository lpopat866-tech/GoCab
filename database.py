"""Database initialization and management for GoCab taxi system.

Handles SQLite database operations including user management, ride tracking,
and password hashing with bcrypt.
"""
import sqlite3
import os
import bcrypt

DB_NAME = "gocab.db"

def get_db_connection():
    """Establish a connection to the SQLite database with row factory for dict-like access."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Enable column access by name
    return conn

def init_db():
    """Initialize database schema: create users and rides tables if they don't exist.
    
    Creates:
    - users table with unique username constraint
    - rides table with foreign keys to users
    - default admin user (hashed password)
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        
        # Users Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL, -- 'admin', 'passenger', 'driver'
                email TEXT,
                phone TEXT,
                car_model TEXT,
                car_number TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Rides Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rides (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                passenger_id INTEGER,
                driver_id INTEGER,
                source TEXT NOT NULL,
                destination TEXT NOT NULL,
                status TEXT DEFAULT 'requested', -- 'requested', 'accepted', 'in_progress', 'completed'
                cost REAL,
                scheduled_time TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (passenger_id) REFERENCES users (id),
                FOREIGN KEY (driver_id) REFERENCES users (id)
            )
        ''')

        # Ensure migration: add scheduled_time column if missing (works on existing DBs)
        try:
            cols = [row[1] for row in cursor.execute("PRAGMA table_info(rides)").fetchall()]
            if 'scheduled_time' not in cols:
                cursor.execute("ALTER TABLE rides ADD COLUMN scheduled_time TEXT")
        except Exception:
            # If pragma/alter not supported or already present, ignore
            pass
        # Ensure migration: add car fields to users table if missing
        try:
            user_cols = [row[1] for row in cursor.execute("PRAGMA table_info(users)").fetchall()]
            if 'car_model' not in user_cols:
                cursor.execute("ALTER TABLE users ADD COLUMN car_model TEXT")
            if 'car_number' not in user_cols:
                cursor.execute("ALTER TABLE users ADD COLUMN car_number TEXT")
        except Exception:
            pass
        
        # Check if admin exists, if not create default admin
        cursor.execute("SELECT * FROM users WHERE role = 'admin'")
        if not cursor.fetchone():
            # Hash default admin password using bcrypt for security
            admin_pw = 'admin123'
            try:
                hashed = bcrypt.hashpw(admin_pw.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            except Exception:
                # If bcrypt fails for any reason, fall back to plaintext (not ideal)
                hashed = admin_pw
            cursor.execute('''
                INSERT INTO users (full_name, username, password, role)
                VALUES (?, ?, ?, ?)
            ''', ('Admin User', 'admin', hashed, 'admin'))
            print("Default admin user created: admin / admin123")

        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")

def clear_all_data():
    """Delete all rows from main tables (users and rides). Use with caution during testing.
    
    Temporarily disables foreign key constraints to ensure clean deletion.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        # Disable foreign keys temporarily to ensure clean truncation
        cursor.execute('PRAGMA foreign_keys = OFF')
        cursor.execute('DELETE FROM rides')
        cursor.execute('DELETE FROM users')
        conn.commit()
        # Re-enable foreign keys
        cursor.execute('PRAGMA foreign_keys = ON')
    finally:
        conn.close()

def hash_existing_passwords():
    """Hash any plaintext passwords in the users table using bcrypt.
    
    Skips entries that already look like bcrypt hashes (start with $2).
    Used for migration when switching from plaintext to bcrypt storage.
    """
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        rows = cur.execute("SELECT id, password FROM users").fetchall()
        for r in rows:
            pw = r['password']
            if not isinstance(pw, str) or not pw.startswith('$2'):
                new = bcrypt.hashpw(str(pw).encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                cur.execute("UPDATE users SET password = ? WHERE id = ?", (new, r['id']))
        conn.commit()
    finally:
        conn.close()
