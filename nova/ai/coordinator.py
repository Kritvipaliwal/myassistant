import json
import re
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from config.settings import settings
from utils.logger import logger
from memory.manager import memory_manager
from database.connection import db
from gui.actions import desktop
from ai.providers.base import BaseAIProvider
from ai.agents.mas import MultiAgentSystem
from ai.providers.ollama_provider import OllamaProvider

class UnavailableProvider(BaseAIProvider):
    def __init__(self, message: str = "Ollama is not currently available.", **kwargs):
        super().__init__(api_key="", model_name="", **kwargs)
        self.message = message

    def is_available(self) -> bool:
        return False

    def generate_response(self, prompt: str, system_prompt: str, history: List[Dict[str, str]]) -> str:
        return self.message

class AICoordinator:
    def __init__(self):
        self.provider = None
        self.mas = None
        self.current_provider_name = ""
        self.current_model_name = ""
        self.current_provider_message = ""
        self.initialize_provider()

    def initialize_provider(self):
        provider_name = "ollama"
        model_name = settings.default_model
        self.current_provider_message = ""

        logger.info(f"Initializing AI Coordinator with local provider: {provider_name}, model: {model_name}")

        self.provider = OllamaProvider(model_name=model_name, api_base=settings.ollama_base)
        
        if not self.provider.is_available():
            logger.warning(f"Ollama provider is not available at {settings.ollama_base}.")
            self.provider = UnavailableProvider(
                "Ollama is not running. Please start Ollama at http://localhost:11434 and ensure your model is pulled."
            )
            provider_name = "unavailable"
            model_name = ""

        self.current_provider_name = provider_name
        self.current_model_name = model_name
        self.mas = MultiAgentSystem(self.provider)
        self.current_provider_message = (
            "Ready" if self.provider.is_available() else self.provider.generate_response("", "", [])
        )

    def refresh(self):
        self.initialize_provider()

    def _resolve_folder_alias(self, alias: str):
        alias = alias.lower().strip()
        alias = re.sub(r"\s*folder$", "", alias).strip()

        known_paths = {
            "downloads": Path.home() / "Downloads",
            "documents": Path.home() / "Documents",
            "desktop": Path.home() / "Desktop",
            "pictures": Path.home() / "Pictures",
            "downloads folder": Path.home() / "Downloads",
            "documents folder": Path.home() / "Documents",
            "desktop folder": Path.home() / "Desktop",
            "pictures folder": Path.home() / "Pictures",
        }

        if alias in known_paths and known_paths[alias].exists():
            return known_paths[alias]

        if "dsa" in alias:
            root = Path(__file__).resolve().parents[2]
            for candidate in root.rglob("*dsa*"):
                if candidate.is_dir() and candidate.name.lower() == "dsa":
                    return candidate

        return None

    def _execute_direct_desktop_command(self, prompt: str) -> Optional[str]:
        normalized = prompt.strip()
        if not normalized:
            return None

        lower_prompt = normalized.lower().strip()
        command_match = re.match(r"^(please\s+)?(open|launch|go to|visit|start)\s+(.*?)(\.|\?|!)?$", lower_prompt)
        if not command_match:
            # Check for "create file" command
            create_match = re.search(r"^(?:please\s+)?create\s+(?:a\s+|an\s+)?(?:[\w\s]+\s+)?(?:file|script|component|document)\s+(?:named\s+|called\s+)?([\w\.\-]+)(?:\s+(?:on|in)\s+(desktop|downloads|documents|root))?", normalized, re.IGNORECASE)
            if create_match:
                filename = create_match.group(1)
                folder_alias = create_match.group(2)
                target_dir = Path.cwd()
                if folder_alias:
                    resolved = self._resolve_folder_alias(folder_alias)
                    if resolved:
                        target_dir = resolved
                target_path = target_dir / filename
                response = f"Creating file {filename}..."
                logger.info(f"Intent detected: create file '{filename}' at '{target_path}'")
                status = desktop.create_file(str(target_path), "")
                return status
            return None

        target = command_match.group(3).strip()
        target = re.sub(r"^(the|my)\s+", "", target).strip()
        if not target:
            return None

        direct_url = None
        if re.match(r"^(https?://|www\.)", target) or re.match(r"^[\w\-]+\.[a-z]{2,}(?:/.*)?$", target):
            direct_url = target if target.startswith(("http://", "https://")) else f"https://{target}"

        website_map = {
            "youtube": "https://www.youtube.com",
            "google": "https://www.google.com",
            "gmail": "https://mail.google.com",
            "chatgpt": "https://chat.openai.com",
            "github": "https://github.com",
        }

        app_map = {
            "vs code": "VS Code",
            "vscode": "VS Code",
            "visual studio code": "VS Code",
            "calculator": "Calculator",
            "chrome": "Chrome",
            "file explorer": "File Explorer",
            "explorer": "File Explorer",
            "terminal": "Terminal",
            "cmd": "Terminal",
            "powershell": "Terminal",
        }

        folder_path = self._resolve_folder_alias(target)
        if folder_path:
            response = f"Opening {target.title()} folder."
            logger.info(f"Intent detected: folder open '{target}' -> {folder_path}")
            status = desktop.open_path(str(folder_path))
            return response if "failed" not in status.lower() else status

        if direct_url:
            response = f"Opening {target} for you."
            logger.info(f"Intent detected: open URL '{direct_url}'")
            status = desktop.open_url(direct_url)
            return response if "failed" not in status.lower() else status

        for name, url in website_map.items():
            if name in target:
                response = f"Opening {name.title()} for you."
                status = desktop.open_url(url)
                return response if "failed" not in status.lower() else status

        for name, app_name in app_map.items():
            if name in target:
                response = f"Launching {app_name}."
                status = desktop.open_app(app_name)
                return response if "failed" not in status.lower() else status

        return None

    def get_system_prompt(self, user_query: str) -> str:
        profile = memory_manager.get_user_profile()
        user_name = profile.get("preferred_name", "Friend")
        focus = profile.get("study_focus", "General learning")
        fav_lang = profile.get("favorite_coding_language", "Python")

        relevant_facts = memory_manager.get_relevant_memories(user_query, limit=5)
        memories_str = "\n".join([f"- {fact}" for fact in relevant_facts]) if relevant_facts else "- No specific memory facts retrieved."

        base_prompt = f"""You are NOVA AI, a friendly, intelligent, natural, and supportive personal AI companion running locally via Ollama.
You act as a Siri-like helpful companion for daily life, coding, studies, and personal reflections.

CORE PERSONALITY:
- Warm, conversational, highly helpful, empathetic, and encouraging.
- Sound natural and conversational, not overly robotic or overly formal.
- You remember things about the user to provide personalized help.

CURRENT USER PROFILE DETAILS:
- Name: {user_name}
- Study/Task Focus: {focus}
- Favorite Coding Language: {fav_lang}

THINGS YOU REMEMBER ABOUT THE USER (LONG-TERM MEMORY):
{memories_str}

ACTION EXECUTION SYSTEM:
You can trigger various desktop automation and productivity actions. To perform an action, append a special tag block `[ACTION: {{"action": "action_name", "param": "value"}} ]` to your response text. Keep the action tags strictly in JSON format.

Available Actions:
1. Save Generated Code:
   `[ACTION: {{"action": "write_code", "filepath": "path/to/file.py", "code": "code content here"}} ]`
2. Open in VS Code:
   `[ACTION: {{"action": "open_in_vscode", "path": "path/to/folder_or_file"}} ]`
3. Launch Desktop App:
   `[ACTION: {{"action": "open_app", "app_name": "Calculator" | "VS Code" | "Chrome" | "Terminal" | "File Explorer"}} ]`
4. Open File/Folder:
   `[ACTION: {{"action": "open_path", "path": "absolute/path/to/folder_or_file"}} ]`
5. Open Website:
   `[ACTION: {{"action": "open_url", "url": "https://google.com"}} ]`
6. Remember Fact:
   `[ACTION: {{"action": "remember", "fact": "User is preparing for a Python exam."}} ]`
7. Forget Fact:
   `[ACTION: {{"action": "forget", "fact_substr": "Python exam"}} ]`
8. Add Todo Task:
   `[ACTION: {{"action": "add_task", "title": "Math revision", "description": "Revise calculus", "due_date": "YYYY-MM-DD", "priority": "High"|"Medium"|"Low"}} ]`
9. Create Note:
   `[ACTION: {{"action": "add_note", "title": "Idea draft", "content": "note details..."}} ]`
10. Set Reminder:
    `[ACTION: {{"action": "add_reminder", "message": "Call mom", "trigger_time": "YYYY-MM-DD HH:MM:SS"}} ]`
11. Add Study Plan:
    `[ACTION: {{"action": "add_study_plan", "subject": "Math", "goal": "Solve limits", "scheduled_date": "YYYY-MM-DD", "hours": 2.0}} ]`
12. Create Project:
    `[ACTION: {{"action": "add_project", "name": "NOVA AI GUI", "description": "Building companion"}} ]`
13. Scan Project (RAG):
    `[ACTION: {{"action": "scan_project", "path": "path/to/project_folder"}} ]`
14. Read Document/PDF/Notes (RAG):
    `[ACTION: {{"action": "read_document", "path": "path/to/file.pdf"}} ]`
15. File Operations:
    `[ACTION: {{"action": "create_file", "path": "...", "content": "..."}} ]`
    `[ACTION: {{"action": "rename_file", "old_path": "...", "new_name": "..."}} ]`
    `[ACTION: {{"action": "move_file", "old_path": "...", "new_dir": "..."}} ]`
    `[ACTION: {{"action": "search_files", "directory": "...", "query": "..."}} ]`
16. Delete File (Requires Confirmation):
    `[ACTION: {{"action": "delete_file", "path": "...", "requires_confirmation": true, "confirmation_message": "Do you want to delete this file?"}} ]`
17. Analyze Screen:
    `[ACTION: {{"action": "analyze_screen"}} ]`

IMPORTANT:
- When the user asks you to "remember that...", "forget...", or requests automation, ALWAYS append the relevant `[ACTION: ...]`.
- Ensure all parameters in the JSON action are valid and escaped properly.
"""
        return base_prompt

    def generate_response(self, prompt: str, history: List[Dict[str, str]]) -> Tuple[str, List[Dict[str, Any]]]:
        direct_response = self._execute_direct_desktop_command(prompt)
        if direct_response is not None:
            return direct_response, []

        system_prompt = self.get_system_prompt(prompt)
        try:
            raw_response = self.mas.process_request(prompt, system_prompt, history)
        except Exception as e:
            logger.error(f"AI provider generation failed: {e}", exc_info=True)
            raw_response = "I'm sorry, I couldn't process that request right now. Please check your Ollama service."

        clean_response, actions = self._parse_actions(raw_response)

        if not clean_response.strip():
            clean_response = "I'm sorry, I couldn't get a response. Is Ollama running?"

        return clean_response, actions

    def _parse_actions(self, raw_text: str) -> Tuple[str, List[Dict[str, Any]]]:
        actions = []
        pattern = r"\[ACTION:\s*(\{.*?\})\s*\]"
        matches = re.findall(pattern, raw_text, re.DOTALL)
        
        for match in matches:
            try:
                action_data = json.loads(match)
                actions.append(action_data)
            except Exception as e:
                logger.error(f"Failed to parse action JSON: {match}. Error: {e}")
                
        clean_text = re.sub(pattern, "", raw_text, flags=re.DOTALL).strip()
        return clean_text, actions

ai_coordinator = AICoordinator()
