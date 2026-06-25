from typing import List, Dict, Any, Optional
from database.connection import db
from utils.logger import logger

class MemoryManager:
    # ==================== MEMORIES (Long-Term) ====================
    def add_memory(self, fact: str, category: str = "general", workspace_id: Optional[int] = None) -> bool:
        """Stores a new fact in the database. Returns True if successful."""
        fact = fact.strip()
        if not fact:
            return False
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT OR IGNORE INTO memories (fact, category, workspace_id) VALUES (?, ?, ?)",
                    (fact, category, workspace_id)
                )
                success = cursor.rowcount > 0
                if success:
                    logger.info(f"Memory added: {fact}")
                return success
        except Exception as e:
            logger.error(f"Error adding memory: {e}")
            return False

    def remove_memory(self, memory_id: int) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
                success = cursor.rowcount > 0
                if success:
                    logger.info(f"Memory ID {memory_id} deleted.")
                return success
        except Exception as e:
            logger.error(f"Error deleting memory ID {memory_id}: {e}")
            return False

    def get_all_memories(self, limit: int = 100, workspace_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Retrieves all memories up to a limit, newest first."""
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                if workspace_id is not None:
                    cursor.execute(
                        "SELECT id, fact, category, workspace_id, created_at FROM memories WHERE workspace_id = ? OR workspace_id IS NULL ORDER BY created_at DESC LIMIT ?",
                        (workspace_id, limit)
                    )
                else:
                    cursor.execute(
                        "SELECT id, fact, category, workspace_id, created_at FROM memories ORDER BY created_at DESC LIMIT ?",
                        (limit,)
                    )
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error fetching memories: {e}")
            return []

    def get_relevant_memories(self, query: str, limit: int = 10, workspace_id: Optional[int] = None) -> List[str]:
        """Simple keyword-matching retrieval for conversational relevance."""
        try:
            words = [w.lower() for w in query.split() if len(w) > 3]
            if not words:
                memories = self.get_all_memories(limit=5, workspace_id=workspace_id)
                return [m["fact"] for m in memories]

            conditions = " OR ".join(["fact LIKE ?" for _ in words])
            params = [f"%{word}%" for word in words]

            with db.get_connection() as conn:
                cursor = conn.cursor()
                if workspace_id is not None:
                    query_sql = f"SELECT fact FROM memories WHERE ({conditions}) AND (workspace_id = ? OR workspace_id IS NULL) ORDER BY created_at DESC LIMIT ?"
                    params.extend([workspace_id, limit])
                else:
                    query_sql = f"SELECT fact FROM memories WHERE {conditions} ORDER BY created_at DESC LIMIT ?"
                    params.append(limit)

                cursor.execute(query_sql, params)
                results = [row["fact"] for row in cursor.fetchall()]

                if len(results) < limit:
                    all_m = self.get_all_memories(limit=limit, workspace_id=workspace_id)
                    for m in all_m:
                        if m["fact"] not in results:
                            results.append(m["fact"])
                            if len(results) >= limit:
                                break
                return results
        except Exception as e:
            logger.error(f"Error getting relevant memories: {e}")
            return []

    # ==================== PREFERENCES & PROFILE ====================
    def get_user_profile(self) -> Dict[str, str]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT key, value FROM user_profile")
                return {row["key"]: row["value"] for row in cursor.fetchall()}
        except Exception as e:
            logger.error(f"Error fetching user profile: {e}")
            return {}

    def update_profile_value(self, key: str, value: str) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT OR REPLACE INTO user_profile (key, value) VALUES (?, ?)", (key, value))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating profile value ({key}: {value}): {e}")
            return False

    def get_preferences(self) -> Dict[str, str]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT key, value FROM preferences")
                return {row["key"]: row["value"] for row in cursor.fetchall()}
        except Exception as e:
            logger.error(f"Error fetching preferences: {e}")
            return {}

    def update_preference(self, key: str, value: str) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT OR REPLACE INTO preferences (key, value) VALUES (?, ?)", (key, value))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating preference ({key}: {value}): {e}")
            return False

    # ==================== CONVERSATIONS (Memory 2.0) ====================
    def create_conversation(self, title: str, workspace_id: Optional[int] = None) -> int:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO conversations (title, workspace_id) VALUES (?, ?)",
                    (title, workspace_id)
                )
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"Error creating conversation: {e}")
            return -1

    def add_message(self, conversation_id: int, role: str, content: str) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO conversation_messages (conversation_id, role, content) VALUES (?, ?, ?)",
                    (conversation_id, role, content)
                )
                cursor.execute("UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (conversation_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error adding message to conv {conversation_id}: {e}")
            return False

    def get_conversations(self, limit: int = 50) -> List[Dict[str, Any]]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ?", (limit,))
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error fetching conversations: {e}")
            return []

    def get_messages(self, conversation_id: int) -> List[Dict[str, Any]]:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT role, content, timestamp FROM conversation_messages WHERE conversation_id = ? ORDER BY timestamp ASC", (conversation_id,))
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error fetching messages for conv {conversation_id}: {e}")
            return []

    def search_conversations(self, query: str) -> List[Dict[str, Any]]:
        """Full-text search on conversations."""
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT DISTINCT c.* 
                    FROM conversations c
                    JOIN conversation_messages m ON c.id = m.conversation_id
                    WHERE m.content LIKE ? OR c.title LIKE ?
                    ORDER BY c.updated_at DESC
                """, (f"%{query}%", f"%{query}%"))
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error searching conversations: {e}")
            return []

    def update_conversation_summary(self, conversation_id: int, summary: str) -> bool:
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE conversations SET summary = ? WHERE id = ?", (summary, conversation_id))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating conversation summary: {e}")
            return False

memory_manager = MemoryManager()
