import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator
from config.settings import settings
from utils.logger import logger

class DatabaseManager:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.initialize_database()
        self.run_migrations()

    @contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Provides a context manager for sqlite connection."""
        conn = sqlite3.connect(self.db_path)
        # Enable dictionary-like row factory for ease of use
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error occurred: {e}")
            raise e
        finally:
            conn.close()

    def initialize_database(self):
        """Initializes the database schema if tables don't exist."""
        logger.info(f"Initializing SQLite database at: {self.db_path}")
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # 1. User Profile Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_profile (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)

            # 2. Memories Table (Long-term Memory)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fact TEXT UNIQUE,
                    category TEXT DEFAULT 'general',
                    workspace_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(workspace_id) REFERENCES workspaces(id) ON DELETE SET NULL
                )
            """)

            # 3. Notes Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 4. Tasks Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'Pending',
                    due_date TEXT,
                    priority TEXT DEFAULT 'Medium',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 5. Reminders Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message TEXT NOT NULL,
                    trigger_time TEXT NOT NULL,
                    is_triggered INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 6. Study Plans Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS study_plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject TEXT NOT NULL,
                    goal TEXT NOT NULL,
                    scheduled_date TEXT NOT NULL,
                    hours REAL DEFAULT 1.0,
                    status TEXT DEFAULT 'Pending'
                )
            """)

            # 7. Projects Tracker Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'Not Started',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 8. Workspaces Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS workspaces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    summary TEXT,
                    language TEXT,
                    framework TEXT,
                    last_scanned TIMESTAMP
                )
            """)

            # 9. Workspace Files Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS workspace_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    workspace_id INTEGER,
                    file_path TEXT NOT NULL,
                    file_name TEXT NOT NULL,
                    extension TEXT,
                    file_size INTEGER,
                    last_modified TIMESTAMP,
                    indexed_at TIMESTAMP,
                    FOREIGN KEY(workspace_id) REFERENCES workspaces(id) ON DELETE CASCADE
                )
            """)

            # Insert some default user profile settings if empty
            cursor.execute("SELECT COUNT(*) FROM user_profile")
            if cursor.fetchone()[0] == 0:
                default_profile = [
                    ("name", "User"),
                    ("preferred_name", "Friend"),
                    ("study_focus", "General Learning"),
                    ("favorite_coding_language", "Python"),
                    ("ai_relationship", "Companion"),
                ]
                cursor.executemany("INSERT INTO user_profile (key, value) VALUES (?, ?)", default_profile)

            # 10. Conversations Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    summary TEXT,
                    workspace_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(workspace_id) REFERENCES workspaces(id) ON DELETE SET NULL
                )
            """)

            # 11. Conversation Messages Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
                )
            """)

            # 12. Preferences Table (User App Preferences beyond profile)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS preferences (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)

        logger.info("Database initialized successfully.")

    def run_migrations(self):
        """Runs necessary schema migrations for existing databases safely without data loss."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Check for 'memories' table columns
                cursor.execute("PRAGMA table_info(memories)")
                columns = [col['name'] for col in cursor.fetchall()]
                
                if columns:  # Only migrate if table actually exists and was created previously
                    if 'category' not in columns:
                        logger.info("Migrating database: Adding 'category' column to 'memories'")
                        cursor.execute("ALTER TABLE memories ADD COLUMN category TEXT DEFAULT 'general'")
                        
                    if 'workspace_id' not in columns:
                        logger.info("Migrating database: Adding 'workspace_id' column to 'memories'")
                        cursor.execute("ALTER TABLE memories ADD COLUMN workspace_id INTEGER REFERENCES workspaces(id) ON DELETE SET NULL")
                        
        except Exception as e:
            logger.error(f"Migration error: {e}")

# Global database manager instance
db = DatabaseManager(settings.db_path)
