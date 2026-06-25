from typing import List, Dict, Any, Optional
from database.connection import db
from utils.logger import logger
import datetime

class NotesManager:
    # --- Notes ---
    def add_note(self, title: str, content: str) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO notes (title, content) VALUES (?, ?)",
                    (title, content)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error adding note: {e}")
            return False

    def get_all_notes(self) -> List[Dict[str, Any]]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, title, content, created_at, updated_at FROM notes ORDER BY updated_at DESC")
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error fetching notes: {e}")
            return []

    def update_note(self, note_id: int, title: str, content: str) -> bool:
        try:
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE notes SET title = ?, content = ?, updated_at = ? WHERE id = ?",
                    (title, content, now, note_id)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating note: {e}")
            return False

    def delete_note(self, note_id: int) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM notes WHERE id = ?", (note_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting note: {e}")
            return False

    # --- Tasks ---
    def add_task(self, title: str, description: str = "", due_date: str = "", priority: str = "Medium") -> bool:
        try:
            due_date = due_date or (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO tasks (title, description, status, due_date, priority) VALUES (?, ?, 'Pending', ?, ?)",
                    (title, description, due_date, priority)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error adding task: {e}")
            return False

    def get_all_tasks(self) -> List[Dict[str, Any]]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, title, description, status, due_date, priority, created_at FROM tasks ORDER BY due_date ASC")
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error fetching tasks: {e}")
            return []

    def update_task_status(self, task_id: int, status: str) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating task status: {e}")
            return False

    def delete_task(self, task_id: int) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting task: {e}")
            return False

    # --- Study Plans ---
    def add_study_plan(self, subject: str, goal: str, scheduled_date: str = "", hours: float = 1.0) -> bool:
        try:
            scheduled_date = scheduled_date or datetime.date.today().strftime("%Y-%m-%d")
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO study_plans (subject, goal, scheduled_date, hours, status) VALUES (?, ?, ?, ?, 'Pending')",
                    (subject, goal, scheduled_date, hours)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error adding study plan: {e}")
            return False

    def get_all_study_plans(self) -> List[Dict[str, Any]]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, subject, goal, scheduled_date, hours, status FROM study_plans ORDER BY scheduled_date ASC")
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error fetching study plans: {e}")
            return []

    def update_study_plan_status(self, plan_id: int, status: str) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE study_plans SET status = ? WHERE id = ?", (status, plan_id))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating study plan status: {e}")
            return False

    def delete_study_plan(self, plan_id: int) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM study_plans WHERE id = ?", (plan_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting study plan: {e}")
            return False

    # --- Projects ---
    def add_project(self, name: str, description: str = "", status: str = "Not Started") -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO projects (name, description, status) VALUES (?, ?, ?)",
                    (name, description, status)
                )
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error adding project: {e}")
            return False

    def get_all_projects(self) -> List[Dict[str, Any]]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, name, description, status, created_at FROM projects ORDER BY created_at DESC")
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error fetching projects: {e}")
            return []

    def update_project_status(self, project_id: int, status: str) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE projects SET status = ? WHERE id = ?", (status, project_id))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating project status: {e}")
            return False

    def delete_project(self, project_id: int) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting project: {e}")
            return False

# Global instance
notes_manager = NotesManager()
