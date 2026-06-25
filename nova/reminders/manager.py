import time
import datetime
import threading
from typing import List, Dict, Any, Callable, Optional
from database.connection import db
from utils.logger import logger

class RemindersManager:
    def add_reminder(self, message: str, trigger_time_str: str) -> bool:
        """
        Adds a reminder. 
        trigger_time_str can be:
        1. Exact ISO: "YYYY-MM-DD HH:MM:SS"
        2. Time only (assumes today): "HH:MM:SS" or "HH:MM"
        """
        try:
            # Parse and standardise trigger time
            trigger_time = self.standardise_time(trigger_time_str)
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO reminders (message, trigger_time, is_triggered) VALUES (?, ?, 0)",
                    (message, trigger_time)
                )
                logger.info(f"Reminder set for {trigger_time}: {message}")
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error adding reminder: {e}")
            return False

    def standardise_time(self, time_str: str) -> str:
        """Converts user input time strings to standardized 'YYYY-MM-DD HH:MM:SS' format."""
        time_str = time_str.strip()
        now = datetime.datetime.now()
        
        # 1. Try YYYY-MM-DD HH:MM:SS
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M"):
            try:
                dt = datetime.datetime.strptime(time_str, fmt)
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue

        # 2. Try HH:MM:SS or HH:MM (adds today's date)
        for fmt in ("%H:%M:%S", "%H:%M"):
            try:
                t = datetime.datetime.strptime(time_str, fmt).time()
                dt = datetime.datetime.combine(now.date(), t)
                # If time is in the past today, assume tomorrow
                if dt < now:
                    dt += datetime.timedelta(days=1)
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue

        # Fallback: if we can't parse it, default to 5 minutes from now to prevent crash
        fallback_dt = now + datetime.timedelta(minutes=5)
        logger.warning(f"Could not parse reminder time format '{time_str}'. Defaulting to {fallback_dt}")
        return fallback_dt.strftime("%Y-%m-%d %H:%M:%S")

    def get_pending_reminders(self) -> List[Dict[str, Any]]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, message, trigger_time, is_triggered FROM reminders WHERE is_triggered = 0 ORDER BY trigger_time ASC")
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error fetching pending reminders: {e}")
            return []

    def get_all_reminders(self) -> List[Dict[str, Any]]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, message, trigger_time, is_triggered, created_at FROM reminders ORDER BY trigger_time ASC")
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error fetching reminders: {e}")
            return []

    def mark_as_triggered(self, reminder_id: int) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE reminders SET is_triggered = 1 WHERE id = ?", (reminder_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error marking reminder as triggered: {e}")
            return False

    def delete_reminder(self, reminder_id: int) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting reminder: {e}")
            return False

class ReminderScheduler(threading.Thread):
    def __init__(self, check_interval_sec: int = 10):
        super().__init__()
        self.check_interval = check_interval_sec
        self.running = False
        self.callbacks: List[Callable[[Dict[str, Any]], None]] = []
        self.daemon = True # Keep as daemon thread so it shuts down when app closes

    def register_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Registers a function to be called when a reminder triggers."""
        self.callbacks.append(callback)

    def start_scheduler(self):
        self.running = True
        self.start()
        logger.info("Reminder scheduler background thread started.")

    def stop_scheduler(self):
        self.running = False
        logger.info("Reminder scheduler background thread stopped.")

    def run(self):
        reminders_mgr = RemindersManager()
        while self.running:
            try:
                now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                # Fetch pending reminders
                pending = reminders_mgr.get_pending_reminders()
                
                for rem in pending:
                    # Check if trigger time has passed
                    if rem["trigger_time"] <= now_str:
                        # Mark as triggered immediately to avoid double firing
                        reminders_mgr.mark_as_triggered(rem["id"])
                        logger.info(f"Triggering reminder ID {rem['id']}: {rem['message']}")
                        
                        # Fire callbacks
                        for callback in self.callbacks:
                            try:
                                callback(rem)
                            except Exception as cb_err:
                                logger.error(f"Error executing reminder callback: {cb_err}")
                                
            except Exception as e:
                logger.error(f"Error in reminder scheduler thread loop: {e}")
                
            time.sleep(self.check_interval)

# Global instances
reminders_manager = RemindersManager()
reminder_scheduler = ReminderScheduler()
