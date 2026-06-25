import customtkinter as ctk
import psutil
from ai.coordinator import ai_coordinator
from database.connection import db

class HomeFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header Section
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=30, pady=(30, 20))
        
        self.title_lbl = ctk.CTkLabel(
            self.header_frame, text="Good Morning", 
            font=("Inter", 28, "bold"), text_color="#F8FAFC"
        )
        self.title_lbl.grid(row=0, column=0, sticky="w")
        
        self.subtitle_lbl = ctk.CTkLabel(
            self.header_frame, text="Here's a quick overview of your workspace.", 
            font=("Inter", 14), text_color="#A1A1AA"
        )
        self.subtitle_lbl.grid(row=1, column=0, sticky="w", pady=(5, 0))

        # Top Stats Row
        self.stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.stats_frame.grid(row=1, column=0, sticky="ew", padx=25)
        self.stats_frame.grid_columnconfigure((0,1,2,3,4,5), weight=1)

        # Stat cards
        self.status_card = self._create_stat_card(self.stats_frame, "⚡ AI Status", "Ready", 0, text_color="#10B981")
        self.model_card = self._create_stat_card(self.stats_frame, "🤖 Active Model", "Loading...", 1)
        self.workspace_card = self._create_stat_card(self.stats_frame, "📁 Workspace", "None", 2)
        self.cpu_card = self._create_stat_card(self.stats_frame, "💻 CPU Usage", "0%", 3)
        self.ram_card = self._create_stat_card(self.stats_frame, "🧠 RAM Usage", "0%", 4)
        self.mic_card = self._create_stat_card(self.stats_frame, "🎤 Microphone", "auto", 5)

        # Lower Content Area
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.grid(row=2, column=0, sticky="nsew", padx=25, pady=25)
        self.content_frame.grid_columnconfigure((0,1,2), weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

        # Recent Notes (Left)
        self.notes_card = ctk.CTkFrame(self.content_frame, fg_color="#18181B", corner_radius=12, border_width=1, border_color="#27272A")
        self.notes_card.grid(row=0, column=0, sticky="nsew", padx=(0, 5), pady=5)
        self.notes_card.grid_columnconfigure(0, weight=1)
        
        notes_title = ctk.CTkLabel(self.notes_card, text="Recent Notes", font=("Inter", 16, "bold"), text_color="#E4E4E7")
        notes_title.grid(row=0, column=0, padx=20, pady=20, sticky="w")
        
        self.notes_content = ctk.CTkLabel(self.notes_card, text="Loading notes...", font=("Inter", 13), text_color="#71717A", justify="left", anchor="nw")
        self.notes_content.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nw")

        # Recent Conversations (Middle)
        self.convos_card = ctk.CTkFrame(self.content_frame, fg_color="#18181B", corner_radius=12, border_width=1, border_color="#27272A")
        self.convos_card.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        self.convos_card.grid_columnconfigure(0, weight=1)
        
        convos_title = ctk.CTkLabel(self.convos_card, text="Recent Conversations", font=("Inter", 16, "bold"), text_color="#E4E4E7")
        convos_title.grid(row=0, column=0, padx=20, pady=20, sticky="w")
        
        self.convos_content = ctk.CTkLabel(self.convos_card, text="Loading conversations...", font=("Inter", 13), text_color="#71717A", justify="left", anchor="nw")
        self.convos_content.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nw")

        # Tasks & Reminders (Right)
        self.tasks_card = ctk.CTkFrame(self.content_frame, fg_color="#18181B", corner_radius=12, border_width=1, border_color="#27272A")
        self.tasks_card.grid(row=0, column=2, sticky="nsew", padx=(5, 0), pady=5)
        self.tasks_card.grid_columnconfigure(0, weight=1)

        tasks_title = ctk.CTkLabel(self.tasks_card, text="Tasks & Reminders", font=("Inter", 16, "bold"), text_color="#E4E4E7")
        tasks_title.grid(row=0, column=0, padx=20, pady=20, sticky="w")
        
        self.tasks_content = ctk.CTkLabel(self.tasks_card, text="Loading tasks...", font=("Inter", 13), text_color="#71717A", justify="left", anchor="nw")
        self.tasks_content.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nw")

        self.update_loop()

    def _create_stat_card(self, parent, title, value, col, text_color="#F8FAFC"):
        card = ctk.CTkFrame(parent, fg_color="#18181B", corner_radius=12, border_width=1, border_color="#27272A")
        card.grid(row=0, column=col, sticky="ew", padx=5)
        
        t_lbl = ctk.CTkLabel(card, text=title, font=("Inter", 12, "bold"), text_color="#71717A")
        t_lbl.grid(row=0, column=0, padx=20, pady=(20, 5), sticky="w")
        
        v_lbl = ctk.CTkLabel(card, text=value, font=("Inter", 24, "bold"), text_color=text_color)
        v_lbl.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="w")
        
        return v_lbl

    def update_loop(self):
        try:
            # CPU & RAM
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            
            self.cpu_card.configure(text=f"{cpu}%")
            self.ram_card.configure(text=f"{ram}%")

            # AI Status & Model
            model = ai_coordinator.current_model_name or "Unknown"
            status = "Ready" if ai_coordinator.provider and ai_coordinator.provider.is_available() else "Unavailable"

            # Truncate model name if it's too long
            if len(model) > 12:
                model = model[:10] + "..."
                
            self.model_card.configure(text=model)
            self.status_card.configure(text=status)
            if status == "Ready":
                self.status_card.configure(text_color="#10B981")
            else:
                self.status_card.configure(text_color="#EF4444")
                
            # Microphone
            from config.settings import settings
            mic_text = settings.default_microphone
            if len(mic_text) > 12:
                mic_text = mic_text[:10] + "..."
            self.mic_card.configure(text=mic_text)
                
            # Fetch Productivity Data
            with db.get_connection() as conn:
                cursor = conn.cursor()
                # Recent Notes
                cursor.execute("SELECT title FROM notes ORDER BY created_at DESC LIMIT 4")
                notes = cursor.fetchall()
                notes_text = "\n\n".join([f"📝 {n['title']}" for n in notes]) if notes else "No notes found."
                self.notes_content.configure(text=notes_text)

                # Recent Conversations
                cursor.execute("SELECT title FROM conversations ORDER BY updated_at DESC LIMIT 4")
                convos = cursor.fetchall()
                convos_text = "\n\n".join([f"💬 {c['title']}" for c in convos]) if convos else "No conversations."
                self.convos_content.configure(text=convos_text)

                # Tasks
                cursor.execute("SELECT title, status FROM tasks WHERE status != 'Completed' ORDER BY id DESC LIMIT 4")
                tasks = cursor.fetchall()
                tasks_text = "\n\n".join([f"☐ {t['title']} ({t['status']})" for t in tasks]) if tasks else "No pending tasks."
                self.tasks_content.configure(text=tasks_text)
                
        except Exception:
            pass

        self.after(2000, self.update_loop)
