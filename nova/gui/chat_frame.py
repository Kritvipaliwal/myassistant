import customtkinter as ctk
import threading
import math
from typing import List, Dict, Any, Optional
from ai.coordinator import ai_coordinator
from voice.speaker import speaker_engine
from voice.listener import VoiceListener
from gui.actions.registry import action_registry
from config.settings import settings
from utils.logger import logger

class ChatFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color="#09090B", **kwargs)
        self.grid_columnconfigure(0, weight=1)  # History Panel
        self.grid_columnconfigure(1, weight=4)  # Chat Area
        self.grid_rowconfigure(0, weight=1)

        # Conversational History cache
        self.chat_history: List[Dict[str, str]] = []
        
        # Audio STT Listener instance
        self.voice_listener = VoiceListener()
        self.listening_active = False
        
        self.orb_angle = 0.0
        self.orb_state = "idle"

        self._build_ui()
        self.update_runtime_status()
        self.animate_orb()
        self._add_message_bubble("assistant", "Hello! I am NOVA AI, your personal AI companion. How can I help you today?")

    def _build_ui(self):
        # --- LEFT PANEL: Conversation History ---
        self.history_panel = ctk.CTkFrame(self, fg_color="#18181B", corner_radius=0, border_width=1, border_color="#27272A")
        self.history_panel.grid(row=0, column=0, sticky="nsew")
        self.history_panel.grid_rowconfigure(1, weight=1)

        hist_title = ctk.CTkLabel(self.history_panel, text="Recent Chats", font=("Inter", 14, "bold"), text_color="#E4E4E7")
        hist_title.grid(row=0, column=0, padx=15, pady=(20, 10), sticky="w")

        self.hist_scroll = ctk.CTkScrollableFrame(self.history_panel, fg_color="transparent")
        self.hist_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        
        # Placeholder for history
        ctk.CTkLabel(self.hist_scroll, text="No history yet.", font=("Inter", 12), text_color="#71717A").pack(pady=10)

        # --- RIGHT PANEL: Main Chat Area ---
        self.main_chat = ctk.CTkFrame(self, fg_color="transparent")
        self.main_chat.grid(row=0, column=1, sticky="nsew")
        self.main_chat.grid_columnconfigure(0, weight=1)
        self.main_chat.grid_rowconfigure(1, weight=1)

        # 1. Header
        header_frame = ctk.CTkFrame(self.main_chat, fg_color="transparent", height=50)
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 0))
        header_frame.grid_columnconfigure(1, weight=1)
        
        title = ctk.CTkLabel(header_frame, text="NOVA AI Chat", font=("Inter", 18, "bold"), text_color="#F8FAFC")
        title.grid(row=0, column=0, sticky="w")

        # Model Selector
        self.model_var = ctk.StringVar(value=settings.default_model)
        self.model_selector = ctk.CTkOptionMenu(
            header_frame, values=[settings.default_model], variable=self.model_var,
            width=150, fg_color="#27272A", button_color="#3F3F46"
        )
        self.model_selector.grid(row=0, column=1, sticky="e", padx=(0, 10))
        
        self.runtime_status_label = ctk.CTkLabel(header_frame, text="Initializing...", font=("Inter", 12), text_color="#71717A")
        self.runtime_status_label.grid(row=0, column=2, sticky="e")

        # 2. Chat display area
        self.chat_scroll = ctk.CTkScrollableFrame(self.main_chat, fg_color="transparent")
        self.chat_scroll.grid(row=1, column=0, sticky="nsew", padx=30, pady=(10, 0))
        self.chat_scroll.grid_columnconfigure(0, weight=1)

        # 3. Input Controls Container
        input_container = ctk.CTkFrame(self.main_chat, fg_color="#18181B", corner_radius=16, border_width=1, border_color="#27272A")
        input_container.grid(row=2, column=0, sticky="ew", padx=40, pady=25)
        input_container.grid_columnconfigure(0, weight=1)

        # Input Row
        input_row = ctk.CTkFrame(input_container, fg_color="transparent")
        input_row.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        input_row.grid_columnconfigure(1, weight=1)

        self.mic_btn = ctk.CTkButton(
            input_row, text="🎙️", width=40, height=40, corner_radius=20,
            fg_color="#27272A", hover_color="#3F3F46", font=("Inter", 16),
            command=self.trigger_voice_input
        )
        self.mic_btn.grid(row=0, column=0, padx=(5, 10))

        self.input_entry = ctk.CTkEntry(
            input_row, placeholder_text="Ask NOVA AI anything...", 
            height=45, font=("Inter", 14), fg_color="transparent", 
            border_width=0, text_color="#F8FAFC"
        )
        self.input_entry.grid(row=0, column=1, sticky="ew")
        self.input_entry.bind("<Return>", lambda event: self.send_text_prompt())

        self.send_btn = ctk.CTkButton(
            input_row, text="⬆", width=40, height=40, corner_radius=20, font=("Inter", 18, "bold"),
            fg_color="#F8FAFC", text_color="#09090B", hover_color="#E4E4E7",
            command=self.send_text_prompt
        )
        self.send_btn.grid(row=0, column=2, padx=(10, 5))

        # Bottom Tools Row
        tools_row = ctk.CTkFrame(input_container, fg_color="transparent")
        tools_row.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))
        tools_row.grid_columnconfigure(1, weight=1)

        self.orb_canvas = ctk.CTkCanvas(tools_row, width=20, height=20, bg="#18181B", highlightthickness=0)
        self.orb_canvas.grid(row=0, column=0, padx=(0, 5))

        self.status_label = ctk.CTkLabel(tools_row, text="Ready", font=("Inter", 11), text_color="#71717A")
        self.status_label.grid(row=0, column=1, sticky="w")

        self.continuous_mode_var = ctk.BooleanVar(value=False)
        self.continuous_cb = ctk.CTkCheckBox(
            tools_row, text="Continuous", variable=self.continuous_mode_var,
            font=("Inter", 11), text_color="#71717A", fg_color="#3B82F6", checkbox_width=16, checkbox_height=16
        )
        self.continuous_cb.grid(row=0, column=2, padx=10, sticky="e")

        self.voice_output_var = ctk.BooleanVar(value=True)
        self.voice_cb = ctk.CTkCheckBox(
            tools_row, text="Voice", variable=self.voice_output_var,
            font=("Inter", 11), text_color="#71717A", fg_color="#3B82F6", checkbox_width=16, checkbox_height=16
        )
        self.voice_cb.grid(row=0, column=3, padx=5, sticky="e")

    def update_runtime_status(self, provider_status: str = None, mic_available: bool = None):
        try:
            if provider_status is None:
                provider_name = ai_coordinator.current_provider_name or "unknown"
                ready = ai_coordinator.provider.is_available() if ai_coordinator.provider else False
                provider_status = f"{provider_name.title()} ({'Ready' if ready else 'Offline'})"
        except Exception:
            provider_status = "Offline"

        if mic_available is None:
            try:
                mic_available = self.voice_listener.is_mic_available()
            except Exception:
                mic_available = False

        mic_status = "🎙️ Available" if mic_available else "🔇 Unavailable"
        self.runtime_status_label.configure(text=f"{provider_status}  •  {mic_status}")

    # ==================== ORB STATUS ANIMATION ====================
    def set_orb_state(self, state: str, text_status: str):
        self.orb_state = state
        self.status_label.configure(text=text_status)

    def animate_orb(self):
        self.orb_canvas.delete("all")
        self.orb_angle += 0.1
        if self.orb_angle > 2 * math.pi:
            self.orb_angle = 0.0

        colors = {
            "idle": ("#1F6AA5", "#144D75"),
            "listening": ("#D84315", "#BF360C"),
            "thinking": ("#00E5FF", "#00B8D4"),
            "speaking": ("#AA00FF", "#8E24AA")
        }
        c_light, c_dark = colors.get(self.orb_state, colors["idle"])
        
        if self.orb_state == "idle":
            breath = math.sin(self.orb_angle * 0.5) * 1.5
        elif self.orb_state == "listening":
            breath = math.sin(self.orb_angle * 2.0) * 3.5
        elif self.orb_state == "thinking":
            breath = math.sin(self.orb_angle * 1.5) * 2.5
        else:
            breath = math.sin(self.orb_angle * 2.5) * 3.0
            
        r_outer = 8 + breath
        r_inner = 5 + (breath * 0.5)

        self.orb_canvas.create_oval(10 - r_outer, 10 - r_outer, 10 + r_outer, 10 + r_outer, fill=c_light, outline="")
        self.orb_canvas.create_oval(10 - r_inner, 10 - r_inner, 10 + r_inner, 10 + r_inner, fill=c_dark, outline="")
        self.after(60, self.animate_orb)

    # ==================== CHAT DISPLAY BUBBLES ====================
    def _copy_to_clipboard(self, text: str):
        self.clipboard_clear()
        self.clipboard_append(text)

    def _render_markdown(self, parent: ctk.CTkFrame, text: str, text_color: str):
        """Basic parser to render code blocks differently from regular text."""
        blocks = text.split("```")
        for i, block in enumerate(blocks):
            if not block.strip():
                continue
                
            if i % 2 == 1:
                # Code Block
                lines = block.strip().split("\n")
                lang = lines[0] if len(lines) > 1 and " " not in lines[0] else ""
                code_content = "\n".join(lines[1:]) if lang else block.strip()
                
                code_frame = ctk.CTkFrame(parent, fg_color="#09090B", corner_radius=8, border_width=1, border_color="#3F3F46")
                code_frame.pack(fill="x", pady=10, padx=5)
                code_frame.grid_columnconfigure(0, weight=1)
                
                header = ctk.CTkFrame(code_frame, fg_color="#27272A", corner_radius=8, height=30)
                header.grid(row=0, column=0, sticky="ew")
                header.grid_columnconfigure(0, weight=1)
                
                ctk.CTkLabel(header, text=lang if lang else "Code", font=("Inter", 11), text_color="#A1A1AA").grid(row=0, column=0, sticky="w", padx=10)
                copy_btn = ctk.CTkButton(header, text="Copy", width=50, height=20, font=("Inter", 11), fg_color="transparent", text_color="#A1A1AA", hover_color="#3F3F46", command=lambda c=code_content: self._copy_to_clipboard(c))
                copy_btn.grid(row=0, column=1, sticky="e", padx=5)
                
                txt = ctk.CTkTextbox(code_frame, font=("Courier", 13), fg_color="transparent", text_color="#10B981", height=max(40, len(code_content.splitlines()) * 20))
                txt.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
                txt.insert("0.0", code_content)
                txt.configure(state="disabled")
            else:
                # Normal Text
                lbl = ctk.CTkLabel(
                    parent, text=block.strip(), font=("Inter", 14), text_color=text_color,
                    wraplength=500, justify="left", anchor="w"
                )
                lbl.pack(fill="x", pady=5)

    def _add_message_bubble(self, sender: str, text: str):
        bubble_frame = ctk.CTkFrame(self.chat_scroll, fg_color="transparent")
        bubble_frame.grid(column=0, sticky="ew", pady=5, padx=5)
        bubble_frame.grid_columnconfigure(0, weight=1)

        is_user = sender == "user"
        bg_color = "#27272A" if is_user else "transparent"
        text_color = "#F8FAFC"
        align_sticky = "e" if is_user else "w"
        pad_side = (100, 5) if is_user else (5, 100)

        card = ctk.CTkFrame(bubble_frame, fg_color=bg_color, corner_radius=16)
        card.grid(sticky=align_sticky, padx=pad_side)
        card.grid_columnconfigure(0, weight=1)

        if not is_user:
            name_lbl = ctk.CTkLabel(card, text="✦ NOVA AI", font=("Inter", 12, "bold"), text_color="#A1A1AA")
            name_lbl.pack(anchor="w", padx=14, pady=(10, 0))

        content_frame = ctk.CTkFrame(card, fg_color="transparent")
        content_frame.pack(fill="x", padx=14, pady=10 if is_user else (5, 15))
        
        self._render_markdown(content_frame, text, text_color)
        self.chat_scroll._parent_canvas.yview_moveto(1.0)

    # ==================== CONTROLLER PIPELINE ====================
    def send_text_prompt(self):
        query = self.input_entry.get().strip()
        if not query:
            return
        self.input_entry.delete(0, ctk.END)
        self.submit_prompt(query)

    def trigger_voice_input(self):
        if self.listening_active:
            return
        self.listening_active = True
        self.set_orb_state("listening", "Listening...")
        self.mic_btn.configure(fg_color="#EF4444", text_color="#F8FAFC")
        
        def mic_worker():
            try:
                text = self.voice_listener.listen()
                self.after(0, lambda: self._handle_mic_result(text))
            except Exception as e:
                logger.error(f"Error inside mic worker: {e}")
                self.after(0, lambda: self._handle_mic_result(None))
        threading.Thread(target=mic_worker, daemon=True).start()

    def _handle_mic_result(self, text: Optional[str]):
        self.listening_active = False
        self.mic_btn.configure(fg_color="#27272A", text_color="#F8FAFC")
        if text:
            self.submit_prompt(text)
        else:
            self.set_orb_state("idle", "Ready")

    def submit_prompt(self, query: str):
        self._add_message_bubble("user", query)
        self.set_orb_state("thinking", "Thinking...")
        self.input_entry.configure(state="disabled")
        self.send_btn.configure(state="disabled")
        self.mic_btn.configure(state="disabled")

        def response_worker():
            try:
                # Pass selected model override to coordinator if implemented, else update settings
                if self.model_var.get() != settings.default_model:
                    settings.update_setting("DEFAULT_MODEL", self.model_var.get())
                    ai_coordinator.refresh()
                    
                clean_text, actions = ai_coordinator.generate_response(query, self.chat_history)
                self.chat_history.append({"role": "user", "content": query})
                self.chat_history.append({"role": "assistant", "content": clean_text})
                
                if len(self.chat_history) > 20:
                    self.chat_history = self.chat_history[-20:]
                
                self.after(0, lambda: self._handle_ai_response(clean_text, actions))
            except Exception as e:
                logger.error(f"Error in response worker thread: {e}", exc_info=True)
                self.after(0, lambda: self._handle_ai_response("I'm sorry, an error occurred.", []))

        threading.Thread(target=response_worker, daemon=True).start()

    def _handle_ai_response(self, text: str, actions: List[Dict[str, Any]]):
        self._add_message_bubble("assistant", text)
        self.set_orb_state("speaking", "Speaking...")

        if self.voice_output_var.get():
            speaker_engine.speak(text)

        action_results = []
        for act in actions:
            status = action_registry.execute_action(act)
            action_results.append(status)

        for res in action_results:
            self._add_message_bubble("assistant", f"⚙️ Action Update: {res}")

        self.input_entry.configure(state="normal")
        self.send_btn.configure(state="normal")
        self.mic_btn.configure(state="normal")
        self.set_orb_state("idle", "Ready")

        if self.continuous_mode_var.get():
            self._wait_and_trigger_mic()

    def _wait_and_trigger_mic(self):
        if speaker_engine.is_speaking():
            self.after(500, self._wait_and_trigger_mic)
        else:
            self.trigger_voice_input()
            
    def trigger_external_wake_up(self):
        self.after(0, self.trigger_voice_input)
