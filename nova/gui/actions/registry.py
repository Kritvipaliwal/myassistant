from typing import Dict, Any, List, Optional, Callable
from utils.logger import logger
from memory.manager import memory_manager
from notes.manager import notes_manager
from reminders.manager import reminders_manager
from gui.actions import desktop
from gui.actions import coding

class ActionRegistry:
    def __init__(self):
        self._confirmation_callback: Optional[Callable[[str], bool]] = None

    def register_confirmation_callback(self, callback: Callable[[str], bool]):
        """Registers a GUI callback for user confirmation of sensitive actions."""
        self._confirmation_callback = callback

    def execute_action(self, action_dict: Dict[str, Any]) -> str:
        """
        Executes a structured action dictionary and returns a user-facing status message.
        """
        action_name = action_dict.get("action", "").lower().strip()
        logger.info(f"Executing action: {action_name} with params {action_dict}")

        if not action_name:
            return "Error: Action name is empty."

        requires_confirmation = action_dict.get("requires_confirmation", False)
        if requires_confirmation:
            if not self._confirmation_callback:
                return "Action requires confirmation but no confirmation callback is available."
            confirmed = self._confirmation_callback(action_dict.get(
                "confirmation_message",
                "NOVA AI wants to perform a sensitive action. Do you allow this?"
            ))
            if not confirmed:
                return "Action cancelled by user."

        def record_usage(fact: str):
            if fact:
                memory_manager.add_memory(fact, "frequently_used")

        try:
            # 1. Memory Actions
            if action_name == "remember":
                fact = action_dict.get("fact", "")
                category = action_dict.get("category", "general")
                if memory_manager.add_memory(fact, category):
                    return f"I have committed this to my long-term memory: '{fact}'."
                return "I couldn't save that memory, it might be a duplicate."

            elif action_name == "forget":
                substr = action_dict.get("fact_substr", "")
                count = memory_manager.remove_memory_by_text(substr)
                if count > 0:
                    return f"I have forgotten {count} memory records matching '{substr}'."
                return f"I couldn't find any memory records matching '{substr}' to forget."

            # 2. Desktop Automation Actions
            elif action_name == "open_app":
                app_name = action_dict.get("app_name", "")
                result = desktop.open_app(app_name)
                if not result.lower().startswith("failed") and "error" not in result.lower():
                    record_usage(f"Frequently opened app: {app_name}")
                return result

            elif action_name == "open_path":
                path = action_dict.get("path", "")
                result = desktop.open_path(path)
                if not result.lower().startswith("failed") and "error" not in result.lower():
                    record_usage(f"Frequently opened folder: {path}")
                return result

            elif action_name == "open_url":
                url = action_dict.get("url", "")
                result = desktop.open_url(url)
                if not result.lower().startswith("failed") and "error" not in result.lower():
                    record_usage(f"Frequently opened website: {url}")
                return result

            elif action_name == "open_in_vscode":
                path = action_dict.get("path", "")
                result = desktop.open_in_vscode(path)
                if not result.lower().startswith("failed") and "error" not in result.lower():
                    record_usage(f"Frequently opened workspace: {path}")
                return result

            elif action_name == "search_files":
                return desktop.search_files(action_dict.get("directory", ""), action_dict.get("query", ""))
            elif action_name == "create_file":
                return desktop.create_file(action_dict.get("path", ""), action_dict.get("content", ""))
            elif action_name == "rename_file":
                return desktop.rename_file(action_dict.get("old_path", ""), action_dict.get("new_name", ""))
            elif action_name == "move_file":
                return desktop.move_file(action_dict.get("old_path", ""), action_dict.get("new_dir", ""))
            elif action_name == "delete_file":
                return desktop.delete_file(action_dict.get("path", ""))
            elif action_name == "take_screenshot":
                return desktop.take_screenshot(action_dict.get("save_path", ""))

            # 3. Coding Actions
            elif action_name == "write_code":
                filepath = action_dict.get("filepath", "")
                code = action_dict.get("code", "")
                return coding.write_code_file(filepath, code, self._confirmation_callback)

            # 4. Productivity System Actions
            elif action_name == "add_task":
                title = action_dict.get("title", "")
                description = action_dict.get("description", "")
                due_date = action_dict.get("due_date", "")
                priority = action_dict.get("priority", "Medium")
                if notes_manager.add_task(title, description, due_date, priority):
                    return f"Task added: '{title}' (Due: {due_date or 'tomorrow'}, Priority: {priority})."
                return "Failed to add task."

            elif action_name == "add_note":
                title = action_dict.get("title", "")
                content = action_dict.get("content", "")
                if notes_manager.add_note(title, content):
                    return f"Note saved: '{title}'."
                return "Failed to save note."

            elif action_name == "add_reminder":
                message = action_dict.get("message", "")
                trigger_time = action_dict.get("trigger_time", "")
                if reminders_manager.add_reminder(message, trigger_time):
                    # Return trigger time format back to make it clear when it is scheduled
                    scheduled_time = reminders_manager.standardise_time(trigger_time)
                    return f"Reminder set for {scheduled_time}: '{message}'."
                return "Failed to set reminder."

            elif action_name == "add_study_plan":
                subject = action_dict.get("subject", "")
                goal = action_dict.get("goal", "")
                date = action_dict.get("scheduled_date", "")
                hours = float(action_dict.get("hours", 1.0))
                if notes_manager.add_study_plan(subject, goal, date, hours):
                    return f"Study plan added for {subject}: '{goal}' on {date or 'today'} for {hours} hours."
                return "Failed to add study plan."

            elif action_name == "add_project":
                name = action_dict.get("name", "")
                description = action_dict.get("description", "")
                if notes_manager.add_project(name, description):
                    return f"Project created: '{name}'."
                return "Failed to create project."

            elif action_name == "scan_project":
                path = action_dict.get("path", "")
                from memory.rag import rag_manager
                import os
                
                count = 0
                if os.path.exists(path) and os.path.isdir(path):
                    for root, dirs, files in os.walk(path):
                        if ".git" in root or "__pycache__" in root or "node_modules" in root:
                            continue
                        for file in files:
                            if file.endswith(('.py', '.js', '.ts', '.java', '.cpp', '.html', '.css', '.json', '.yaml', '.yml', '.md', '.txt')):
                                filepath = os.path.join(root, file)
                                try:
                                    with open(filepath, "r", encoding="utf-8") as f:
                                        content = f.read()
                                    rag_manager.add_document(filepath, content, {"source": "project_scan", "path": filepath})
                                    count += 1
                                except:
                                    pass
                    return f"Successfully scanned {count} files in project {path} and added to knowledge base."
                return f"Path {path} is not a valid directory."

            elif action_name == "read_document":
                path = action_dict.get("path", "")
                from memory.rag import rag_manager
                import os
                
                if os.path.exists(path) and os.path.isfile(path):
                    try:
                        content = ""
                        if path.endswith(".pdf"):
                            try:
                                import fitz # PyMuPDF
                                doc = fitz.open(path)
                                for page in doc:
                                    content += page.get_text() + "\n"
                            except ImportError:
                                return "PyMuPDF (fitz) is not installed. Please add it to requirements to read PDFs."
                        else:
                            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                                content = f.read()
                        
                        rag_manager.add_document(path, content, {"source": "document", "path": path})
                        return f"Successfully read and indexed document {path}."
                    except Exception as e:
                        return f"Failed to read document {path}: {e}"
                return f"Path {path} is not a valid file."

            else:
                logger.warning(f"Action '{action_name}' is not registered.")
                return f"Sorry, I don't know how to perform the action '{action_name}' yet."

        except Exception as e:
            logger.error(f"Error executing action {action_name}: {e}")
            return f"Failed to execute action '{action_name}'. Error: {str(e)}"

# Global registry instance
action_registry = ActionRegistry()
