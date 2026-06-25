import os
import time
from pathlib import Path
from typing import List, Dict, Optional
from database.connection import db
from utils.logger import logger
from memory.rag import rag_manager

IGNORE_DIRS = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', 'env', '.idea', '.vscode'}

class WorkspaceManager:
    def __init__(self):
        pass

    def add_workspace(self, path: str, name: str) -> bool:
        """Adds a new workspace to the database."""
        path_obj = Path(path).resolve()
        if not path_obj.exists() or not path_obj.is_dir():
            logger.error(f"Cannot add workspace. Path is invalid: {path}")
            return False

        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                # Check if already exists
                cursor.execute("SELECT id FROM workspaces WHERE path = ?", (str(path_obj),))
                if cursor.fetchone():
                    logger.info(f"Workspace already exists: {path_obj}")
                    return True
                
                cursor.execute(
                    "INSERT INTO workspaces (path, name, last_scanned, summary, language, framework) VALUES (?, ?, CURRENT_TIMESTAMP, NULL, NULL, NULL)",
                    (str(path_obj), name)
                )
            logger.info(f"Added workspace: {name} at {path_obj}")
            return True
        except Exception as e:
            logger.error(f"Failed to add workspace: {e}")
            return False

    def remove_workspace(self, workspace_id: int):
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM workspaces WHERE id = ?", (workspace_id,))
            logger.info(f"Removed workspace ID: {workspace_id}")
        except Exception as e:
            logger.error(f"Failed to remove workspace: {e}")

    def get_workspaces(self) -> List[dict]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM workspaces")
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get workspaces: {e}")
            return []

    def scan_workspace(self, workspace_id: int) -> int:
        """Scans the workspace directory and caches file paths."""
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT path FROM workspaces WHERE id = ?", (workspace_id,))
                row = cursor.fetchone()
                if not row:
                    logger.error(f"Workspace {workspace_id} not found.")
                    return 0
                
                root_path = Path(row['path'])
                if not root_path.exists():
                    logger.error(f"Workspace path {root_path} no longer exists.")
                    return 0

                # Clear existing files for this workspace
                cursor.execute("DELETE FROM workspace_files WHERE workspace_id = ?", (workspace_id,))

                file_count = 0
                for dirpath, dirnames, filenames in os.walk(root_path):
                    # Filter ignored directories
                    dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]

                    for file in filenames:
                        # Ignore common hidden or compiled files
                        if file.startswith('.') or file.endswith(('.pyc', '.pyo', '.exe', '.dll')):
                            continue
                        
                        full_path = Path(dirpath) / file
                        try:
                            stats = full_path.stat()
                            mtime = stats.st_mtime
                            fsize = stats.st_size
                        except Exception:
                            mtime = time.time()
                            fsize = 0

                        ext = full_path.suffix.lower()
                        
                        cursor.execute(
                            "INSERT INTO workspace_files (workspace_id, file_path, file_name, extension, file_size, last_modified, indexed_at) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
                            (workspace_id, str(full_path), file, ext, fsize, mtime)
                        )
                        file_count += 1
                        
                        # Ingest into RAG Knowledge Base
                        try:
                            rag_manager.ingest_file(str(full_path), workspace_id=workspace_id)
                        except Exception as e:
                            logger.error(f"Failed to ingest {file} into RAG: {e}")
                
                cursor.execute("UPDATE workspaces SET last_scanned = CURRENT_TIMESTAMP WHERE id = ?", (workspace_id,))
                logger.info(f"Scanned workspace {workspace_id}: found {file_count} files.")
                return file_count
        except Exception as e:
            logger.error(f"Failed to scan workspace: {e}")
            return 0

    def get_workspace_files(self, workspace_id: int, query: str = None) -> List[dict]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                if query:
                    cursor.execute(
                        "SELECT * FROM workspace_files WHERE workspace_id = ? AND file_name LIKE ? ORDER BY file_name",
                        (workspace_id, f"%{query}%")
                    )
                else:
                    cursor.execute(
                        "SELECT * FROM workspace_files WHERE workspace_id = ? ORDER BY file_path",
                        (workspace_id,)
                    )
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get workspace files: {e}")
            return []

workspace_manager = WorkspaceManager()
