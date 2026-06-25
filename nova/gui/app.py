import customtkinter as ctk
import tkinter.messagebox as messagebox
from pathlib import Path
from utils.logger import logger
from config.settings import settings

# Import frames
from gui.chat_frame import ChatFrame
from gui.memory_frame import MemoryFrame
from gui.productivity_frame import ProductivityFrame
from gui.settings_frame import SettingsFrame
from gui.models_frame import ModelsFrame
from gui.home_frame import HomeFrame
from gui.projects_frame import ProjectsFrame
from gui.knowledge_base_frame import KnowledgeBaseFrame

# Import engines
from voice.speaker import speaker_engine
from voice.listener import WakeWordListener
from reminders.manager import reminder_scheduler, reminders_manager
from gui.actions.registry import action_registry

# Set appearance and theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

class NovaApp(ctk.CTk):
    def __init__(self):
        logger.info("Initializing NovaApp...")
        super().__init__()

        # Window properties
        self.title("NOVA AI - Personal AI Companion")
        self.geometry("950x680")
        self.minsize(850, 580)

        # Main window layout grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Setup sidebar & frame containers
        logger.info("Building sidebar...")
        try:
            self._build_sidebar()
            logger.info("Sidebar built successfully")
        except Exception as e:
            logger.exception("Sidebar initialization failed")
            raise

        logger.info("Building container...")
        try:
            self._build_container()
            logger.info("Container built successfully")
        except Exception as e:
            logger.exception("Container initialization failed")
            raise

        # Swap to Home initially
        logger.info("Selecting initial frame (home)...")
        try:
            self.select_frame("home")
            logger.info("Initial frame selected successfully")
        except Exception as e:
            logger.exception("Initial frame selection failed")
            raise

        # Initialize core systems
        logger.info("Calling _initialize_background_services()...")
        try:
            self._initialize_background_services()
            logger.info("Background services initialized successfully")
        except Exception as e:
            logger.exception("Background services initialization failed")
            raise

        # Command Palette
        self.bind("<Control-k>", self._open_command_palette)

    def _open_command_palette(self, event=None):
        logger.info("Command Palette triggered")
        # Can be expanded later, just logging for v1
        pass

    def _build_sidebar(self):
        self.sidebar_expanded = True
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color="#09090B")
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(9, weight=1)

        # Brand Logo Area & Toggle
        self.top_sidebar_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.top_sidebar_frame.grid(row=0, column=0, sticky="ew", pady=(25, 30))
        self.top_sidebar_frame.grid_columnconfigure(0, weight=1)

        self.logo_label = ctk.CTkLabel(
            self.top_sidebar_frame, text="NOVA AI", 
            font=("Inter", 24, "bold"), text_color="#3B82F6"
        )
        self.logo_label.grid(row=0, column=0, padx=20, sticky="w")
        
        self.toggle_btn = ctk.CTkButton(
            self.top_sidebar_frame, text="☰", width=30, height=30,
            fg_color="transparent", text_color="#A1A1AA", hover_color="#27272A",
            command=self.toggle_sidebar
        )
        self.toggle_btn.grid(row=0, column=1, padx=10, sticky="e")

        # Navigation styling configuration
        nav_kwargs = {
            "height": 40,
            "font": ("Inter", 14, "bold"),
            "fg_color": "transparent",
            "text_color": "#A1A1AA",
            "anchor": "w",
            "corner_radius": 8
        }

        # Menu Navigation Buttons
        self.nav_home_btn = ctk.CTkButton(
            self.sidebar_frame, text=" 🏠 Dashboard", 
            command=lambda: self.select_frame("home"), **nav_kwargs
        )
        self.nav_home_btn.grid(row=1, column=0, padx=15, pady=5, sticky="ew")

        self.nav_chat_btn = ctk.CTkButton(
            self.sidebar_frame, text=" 💬 Chat", 
            command=lambda: self.select_frame("chat"), **nav_kwargs
        )
        self.nav_chat_btn.grid(row=2, column=0, padx=15, pady=5, sticky="ew")

        self.nav_proj_btn = ctk.CTkButton(
            self.sidebar_frame, text=" 📁 Projects", 
            command=lambda: self.select_frame("projects"), **nav_kwargs
        )
        self.nav_proj_btn.grid(row=3, column=0, padx=15, pady=5, sticky="ew")

        self.nav_kb_btn = ctk.CTkButton(
            self.sidebar_frame, text=" 🧠 Knowledge Base", 
            command=lambda: self.select_frame("knowledge_base"), **nav_kwargs
        )
        self.nav_kb_btn.grid(row=4, column=0, padx=15, pady=5, sticky="ew")

        self.nav_prod_btn = ctk.CTkButton(
            self.sidebar_frame, text=" ⚡ Automation", 
            command=lambda: self.select_frame("productivity"), **nav_kwargs
        )
        self.nav_prod_btn.grid(row=5, column=0, padx=15, pady=5, sticky="ew")

        self.nav_models_btn = ctk.CTkButton(
            self.sidebar_frame, text=" 🤖 Models", 
            command=lambda: self.select_frame("models"), **nav_kwargs
        )
        self.nav_models_btn.grid(row=6, column=0, padx=15, pady=5, sticky="ew")

        self.nav_mem_btn = ctk.CTkButton(
            self.sidebar_frame, text=" 💾 Memory", 
            command=lambda: self.select_frame("memory"), **nav_kwargs
        )
        self.nav_mem_btn.grid(row=7, column=0, padx=15, pady=5, sticky="ew")

        self.nav_settings_btn = ctk.CTkButton(
            self.sidebar_frame, text=" ⚙️ Settings", 
            command=lambda: self.select_frame("settings"), **nav_kwargs
        )
        self.nav_settings_btn.grid(row=8, column=0, padx=15, pady=5, sticky="ew")

        # Version Badge
        self.ver_label = ctk.CTkLabel(
            self.sidebar_frame, text="v1.0.0 (Local SQLite)", 
            font=("Inter", 11), text_color="#52525B"
        )
        self.ver_label.grid(row=10, column=0, pady=20)

    def toggle_sidebar(self):
        if self.sidebar_expanded:
            # Collapse
            self.logo_label.grid_remove()
            self.ver_label.grid_remove()
            self.nav_home_btn.configure(text="🏠", width=40)
            self.nav_chat_btn.configure(text="💬", width=40)
            self.nav_proj_btn.configure(text="📁", width=40)
            self.nav_kb_btn.configure(text="🧠", width=40)
            self.nav_prod_btn.configure(text="⚡", width=40)
            self.nav_models_btn.configure(text="🤖", width=40)
            self.nav_mem_btn.configure(text="💾", width=40)
            self.nav_settings_btn.configure(text="⚙️", width=40)
            self.sidebar_frame.configure(width=60)
            self.sidebar_expanded = False
        else:
            # Expand
            self.logo_label.grid()
            self.ver_label.grid()
            self.nav_home_btn.configure(text=" 🏠 Dashboard", width=140)
            self.nav_chat_btn.configure(text=" 💬 Chat", width=140)
            self.nav_proj_btn.configure(text=" 📁 Projects", width=140)
            self.nav_kb_btn.configure(text=" 🧠 Knowledge Base", width=140)
            self.nav_prod_btn.configure(text=" ⚡ Automation", width=140)
            self.nav_models_btn.configure(text=" 🤖 Models", width=140)
            self.nav_mem_btn.configure(text=" 💾 Memory", width=140)
            self.nav_settings_btn.configure(text=" ⚙️ Settings", width=140)
            self.sidebar_frame.configure(width=220)
            self.sidebar_expanded = True

    def _build_container(self):
        # Create frames container
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.container.grid_columnconfigure(0, weight=1)
        self.container.grid_rowconfigure(0, weight=1)

        # Instantiate frame screens
        try:
            self.home_frame = HomeFrame(self.container)
            logger.info("HomeFrame initialized successfully")
        except Exception as e:
            logger.exception("HomeFrame failed")
            raise

        try:
            self.chat_frame = ChatFrame(self.container)
            logger.info("ChatFrame initialized successfully")
        except Exception as e:
            logger.exception("ChatFrame failed")
            raise

        try:
            self.projects_frame = ProjectsFrame(self.container)
            logger.info("ProjectsFrame initialized successfully")
        except Exception as e:
            logger.exception("ProjectsFrame failed")
            raise

        try:
            self.knowledge_base_frame = KnowledgeBaseFrame(self.container)
            logger.info("KnowledgeBaseFrame initialized successfully")
        except Exception as e:
            logger.exception("KnowledgeBaseFrame failed")
            raise

        try:
            self.memory_frame = MemoryFrame(self.container)
            logger.info("MemoryFrame initialized successfully")
        except Exception as e:
            logger.exception("MemoryFrame failed")
            raise

        try:
            self.productivity_frame = ProductivityFrame(self.container)
            logger.info("ProductivityFrame initialized successfully")
        except Exception as e:
            logger.exception("ProductivityFrame failed")
            raise

        try:
            self.models_frame = ModelsFrame(self.container)
            logger.info("ModelsFrame initialized successfully")
        except Exception as e:
            logger.exception("ModelsFrame failed")
            raise

        try:
            self.settings_frame = SettingsFrame(self.container)
            logger.info("SettingsFrame initialized successfully")
        except Exception as e:
            logger.exception("SettingsFrame failed")
            raise

    def select_frame(self, frame_name: str):
        """Swaps active visible frame inside container and changes sidebar highlighting."""
        # Ungrid all frames
        self.home_frame.grid_forget()
        self.chat_frame.grid_forget()
        self.projects_frame.grid_forget()
        self.knowledge_base_frame.grid_forget()
        self.memory_frame.grid_forget()
        self.productivity_frame.grid_forget()
        self.models_frame.grid_forget()
        self.settings_frame.grid_forget()

        # Reset button styles
        inactive_color = "transparent"
        inactive_text = "#A1A1AA"
        
        self.nav_home_btn.configure(fg_color=inactive_color, text_color=inactive_text)
        self.nav_chat_btn.configure(fg_color=inactive_color, text_color=inactive_text)
        self.nav_proj_btn.configure(fg_color=inactive_color, text_color=inactive_text)
        self.nav_kb_btn.configure(fg_color=inactive_color, text_color=inactive_text)
        self.nav_mem_btn.configure(fg_color=inactive_color, text_color=inactive_text)
        self.nav_prod_btn.configure(fg_color=inactive_color, text_color=inactive_text)
        self.nav_models_btn.configure(fg_color=inactive_color, text_color=inactive_text)
        self.nav_settings_btn.configure(fg_color=inactive_color, text_color=inactive_text)

        # Enable target frame and highlight button
        active_color = "#27272A"
        active_text = "#F8FAFC"
        
        if frame_name == "home":
            self.home_frame.grid(row=0, column=0, sticky="nsew")
            self.nav_home_btn.configure(fg_color=active_color, text_color=active_text)
        elif frame_name == "chat":
            self.chat_frame.grid(row=0, column=0, sticky="nsew")
            self.nav_chat_btn.configure(fg_color=active_color, text_color=active_text)
        elif frame_name == "projects":
            self.projects_frame.grid(row=0, column=0, sticky="nsew")
            self.nav_proj_btn.configure(fg_color=active_color, text_color=active_text)
        elif frame_name == "knowledge_base":
            self.knowledge_base_frame.grid(row=0, column=0, sticky="nsew")
            self.nav_kb_btn.configure(fg_color=active_color, text_color=active_text)
        elif frame_name == "memory":
            self.memory_frame.grid(row=0, column=0, sticky="nsew")
            self.memory_frame.refresh()
            self.nav_mem_btn.configure(fg_color=active_color, text_color=active_text)
        elif frame_name == "productivity":
            self.productivity_frame.grid(row=0, column=0, sticky="nsew")
            self.productivity_frame.refresh()
            self.nav_prod_btn.configure(fg_color=active_color, text_color=active_text)
        elif frame_name == "models":
            self.models_frame.grid(row=0, column=0, sticky="nsew")
            self.models_frame.load_models()
            self.nav_models_btn.configure(fg_color=active_color, text_color=active_text)
        elif frame_name == "settings":
            self.settings_frame.grid(row=0, column=0, sticky="nsew")
            self.nav_settings_btn.configure(fg_color=active_color, text_color=active_text)

    def _initialize_background_services(self):
        """Launches speaking engine, alarms check threads, and triggers confirmation binding."""
        logger.info("Initializing background services...")

        # 1. Action Confirmation Dialog Binding
        action_registry.register_confirmation_callback(self._ask_user_confirmation)

        # 2. Start Speaker Thread
        speaker_engine.start_speaker()

        # 3. Start Reminder Scheduler & Popup Binding
        reminder_scheduler.register_callback(self._on_reminder_triggered)
        reminder_scheduler.start_scheduler()

        # 4. Start Background Wake Word Listener
        self.wake_word_listener = WakeWordListener(callback=self.chat_frame.trigger_external_wake_up)
        # Attempt to run wake word listener (ignores errors if mic driver is missing)
        try:
            self.wake_word_listener.start_listening()
        except Exception as e:
            logger.error(f"Could not load WakeWordListener thread: {e}")

        # Update the visible runtime status (provider + mic availability)
        try:
            self.chat_frame.update_runtime_status()
        except Exception as e:
            logger.error(f"Failed to refresh chat runtime status: {e}")

        # Set close window handler
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def _ask_user_confirmation(self, message: str) -> bool:
        """Modal prompt popup requiring explicit user approval for dangerous desktop operations."""
        logger.warning(f"User confirmation requested: {message}")
        # Standard TK Dialog runs in the main thread
        return messagebox.askyesno("NOVA AI - Security Confirmation", f"NOVA AI wants to perform a sensitive action:\n\n{message}\n\nDo you allow this?")

    def _on_reminder_triggered(self, reminder: dict):
        """Thread-safe UI callback when a reminder alarm is triggered."""
        logger.info(f"UI displaying reminder alarm: {reminder['message']}")
        
        # Trigger desktop pop-up alerts on main loop thread safely
        self.after(0, lambda: self._show_reminder_popup(reminder["message"]))

    def _show_reminder_popup(self, text: str):
        messagebox.showinfo("⏰ NOVA AI Reminder Alert", f"Here is your scheduled reminder:\n\n{text}")
        # Speak the reminder message aloud as well
        speaker_engine.speak(f"Excuse me, I have a reminder alert: {text}")

    def on_closing(self):
        """Clean destructor ensuring no background thread leaks."""
        logger.info("Closing NOVA AI main window, stopping active background threads...")

        # Shut down reminder scheduler thread
        try:
            reminder_scheduler.stop_scheduler()
        except Exception:
            pass

        # Shut down speech engine queue loop
        try:
            speaker_engine.stop_speaker()
        except Exception:
            pass

        # Shut down background mic listening
        try:
            if hasattr(self, "wake_word_listener"):
                self.wake_word_listener.stop_listening()
        except Exception:
            pass

        self.destroy()

if __name__ == "__main__":
    logger.info("Starting app.mainloop() directly from app.py...")
    app = NovaApp()
    app.mainloop()
    logger.info("app.mainloop() exited gracefully.")
