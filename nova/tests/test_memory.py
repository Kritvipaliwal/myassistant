import unittest
import os
import sys
from pathlib import Path

# Add project root directory to path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from database.connection import db
from memory.manager import memory_manager
from notes.manager import notes_manager

class TestNOVA AICore(unittest.TestCase):
    def test_database_connection(self):
        """Verifies database tables exist and connections succeed."""
        self.assertTrue(db.db_path.exists())
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row["name"] for row in cursor.fetchall()]
            
            # Check core tables are created
            self.assertIn("user_profile", tables)
            self.assertIn("memories", tables)
            self.assertIn("notes", tables)
            self.assertIn("tasks", tables)

    def test_memory_management(self):
        """Verifies adding, searching, and deleting facts from memory."""
        test_fact = "This is a temporary test memory for unittest."
        
        # Test Add
        success = memory_manager.add_memory(test_fact, category="test")
        self.assertTrue(success)

        # Test Search
        relevant = memory_manager.get_relevant_memories("unittest", limit=5)
        self.assertIn(test_fact, relevant)

        # Test Forget / Delete
        deleted_count = memory_manager.remove_memory_by_text("temporary test memory")
        self.assertGreater(deleted_count, 0)
        
        # Verify it's gone
        relevant_after = memory_manager.get_relevant_memories("unittest", limit=5)
        self.assertNotIn(test_fact, relevant_after)

    def test_notes_creation(self):
        """Verifies saving and deleting a productivity note."""
        title = "Test Note Title"
        content = "Test note body content."
        
        success = notes_manager.add_note(title, content)
        self.assertTrue(success)

        # Retrieve and verify
        all_notes = notes_manager.get_all_notes()
        test_note = [n for n in all_notes if n["title"] == title]
        self.assertEqual(len(test_note), 1)
        self.assertEqual(test_note[0]["content"], content)

        # Delete it
        del_success = notes_manager.delete_note(test_note[0]["id"])
        self.assertTrue(del_success)

if __name__ == "__main__":
    unittest.main()
