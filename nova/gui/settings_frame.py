import customtkinter as ctk
from config.settings import settings
from ai.coordinator import ai_coordinator
from voice.speaker import speaker_engine
from utils.logger import logger

class SettingsFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color="#09090B", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Create scrollable settings container
        self.scroll_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_container.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        self.scroll_container.grid_columnconfigure(0, weight=1)

        # Header Title
        title = ctk.CTkLabel(
            self.scroll_container, text="Settings", 
            font=("Inter", 28, "bold"), text_color="#F8FAFC"
        )
        title.grid(row=0, column=0, sticky="w", padx=20, pady=(10, 20))

        self._draw_widgets()

    def _create_section(self, title_text: str, row: int):
        lbl = ctk.CTkLabel(
            self.scroll_container, text=title_text, 
            font=("Inter", 14, "bold"), anchor="w", text_color="#3B82F6"
        )
        lbl.grid(row=row, column=0, sticky="ew", padx=20, pady=(25, 10))
        return row + 1

    def _create_card(self, row: int):
        card = ctk.CTkFrame(self.scroll_container, fg_color="#18181B", corner_radius=12, border_width=1, border_color="#27272A")
        card.grid(row=row, column=0, sticky="ew", padx=20, pady=5)
        card.grid_columnconfigure(1, weight=1)
        return card

    def _draw_widgets(self):
        row = 1

        # --- Section: AI Configuration ---
        row = self._create_section("AI BRAIN CONFIGURATION (Ollama)", row)
        card_ai = self._create_card(row)
        row += 1

        # Model Name Selection
        ctk.CTkLabel(card_ai, text="Default Text Model", font=("Inter", 13), text_color="#E4E4E7").grid(row=0, column=0, sticky="w", padx=20, pady=15)
        self.model_entry = ctk.CTkEntry(
            card_ai, placeholder_text="e.g. qwen2.5:1.5b", width=250,
            fg_color="#09090B", border_color="#3F3F46"
        )
        self.model_entry.insert(0, settings.default_model)
        self.model_entry.grid(row=0, column=1, sticky="e", padx=20, pady=15)

        # Ollama API URL
        ctk.CTkLabel(card_ai, text="Ollama API URL", font=("Inter", 13), text_color="#E4E4E7").grid(row=1, column=0, sticky="w", padx=20, pady=15)
        self.ollama_entry = ctk.CTkEntry(
            card_ai, placeholder_text="http://localhost:11434", width=250,
            fg_color="#09090B", border_color="#3F3F46"
        )
        self.ollama_entry.insert(0, settings.ollama_base)
        self.ollama_entry.grid(row=1, column=1, sticky="e", padx=20, pady=15)

        # --- Section: Voice Options ---
        row = self._create_section("VOICE & ACCESSIBILITY", row)
        card_voice = self._create_card(row)
        row += 1

        # TTS Volume
        ctk.CTkLabel(card_voice, text="Speaking Volume", font=("Inter", 13), text_color="#E4E4E7").grid(row=0, column=0, sticky="w", padx=20, pady=15)
        self.volume_slider = ctk.CTkSlider(card_voice, from_=0.0, to=1.0, number_of_steps=10, button_color="#3B82F6", progress_color="#3B82F6")
        self.volume_slider.set(settings.tts_volume)
        self.volume_slider.grid(row=0, column=1, sticky="e", padx=20, pady=15)

        # TTS Speed
        ctk.CTkLabel(card_voice, text="Speaking Speed", font=("Inter", 13), text_color="#E4E4E7").grid(row=1, column=0, sticky="w", padx=20, pady=15)
        self.speed_slider = ctk.CTkSlider(card_voice, from_=100, to=300, number_of_steps=20, button_color="#3B82F6", progress_color="#3B82F6")
        self.speed_slider.set(settings.tts_rate)
        self.speed_slider.grid(row=1, column=1, sticky="e", padx=20, pady=15)

        # TTS Voice Gender
        ctk.CTkLabel(card_voice, text="Voice Gender", font=("Inter", 13), text_color="#E4E4E7").grid(row=2, column=0, sticky="w", padx=20, pady=15)
        self.voice_gender_var = ctk.StringVar(value=settings.tts_voice_gender)
        self.voice_gender_dropdown = ctk.CTkOptionMenu(
            card_voice, values=["female", "male"],
            variable=self.voice_gender_var,
            fg_color="#27272A", button_color="#3F3F46", button_hover_color="#52525B"
        )
        self.voice_gender_dropdown.grid(row=2, column=1, sticky="e", padx=20, pady=15)

        # Wake Word Toggle
        ctk.CTkLabel(card_voice, text="Background Wake Word", font=("Inter", 13), text_color="#E4E4E7").grid(row=3, column=0, sticky="w", padx=20, pady=15)
        self.wake_word_entry = ctk.CTkEntry(
            card_voice, placeholder_text="hey nova", 
            width=200, fg_color="#09090B", border_color="#3F3F46"
        )
        self.wake_word_entry.insert(0, settings.wake_word)
        self.wake_word_entry.grid(row=3, column=1, sticky="e", padx=20, pady=15)

        # Microphone Selector
        ctk.CTkLabel(card_voice, text="Active Microphone", font=("Inter", 13), text_color="#E4E4E7").grid(row=4, column=0, sticky="w", padx=20, pady=15)
        self.mic_var = ctk.StringVar(value=settings.default_microphone)
        
        # Fetch actual mics to populate dropdown
        from voice.listener import VoiceListener
        mics = VoiceListener().get_available_microphones(force_refresh=True)
        mic_names = ["auto"] + [m["name"] for m in mics]
        
        self.mic_dropdown = ctk.CTkOptionMenu(
            card_voice, values=mic_names,
            variable=self.mic_var, width=250,
            fg_color="#27272A", button_color="#3F3F46", button_hover_color="#52525B"
        )
        self.mic_dropdown.grid(row=4, column=1, sticky="e", padx=20, pady=15)

        # Save Button Container
        save_container = ctk.CTkFrame(self.scroll_container, fg_color="transparent")
        save_container.grid(row=row, column=0, sticky="ew", padx=20, pady=30)
        save_container.grid_columnconfigure(0, weight=1)
        
        # Appearance Mode
        self.theme_var = ctk.StringVar(value=ctk.get_appearance_mode())
        self.theme_dropdown = ctk.CTkOptionMenu(
            save_container, values=["Dark", "Light", "System"],
            variable=self.theme_var, command=self._change_theme,
            fg_color="#27272A", button_color="#3F3F46", button_hover_color="#52525B"
        )
        self.theme_dropdown.grid(row=0, column=0, sticky="w")
        row += 1

        self.save_btn = ctk.CTkButton(
            save_container, text="Save Configuration", 
            command=self._save_settings, font=("Inter", 14, "bold"),
            height=45, fg_color="#3B82F6", hover_color="#2563EB", text_color="#F8FAFC"
        )
        self.save_btn.grid(row=0, column=1, sticky="e")

    def _change_theme(self, new_theme: str):
        ctk.set_appearance_mode(new_theme)

    def _save_settings(self):
        settings.update_setting("DEFAULT_PROVIDER", "ollama")
        settings.update_setting("DEFAULT_MODEL", self.model_entry.get())
        settings.update_setting("OLLAMA_API_BASE", self.ollama_entry.get())
        
        # Ensure cloud keys are empty in active config
        for k in ["OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY"]:
            settings.update_setting(k, "")
        
        settings.update_setting("TTS_VOLUME", str(self.volume_slider.get()))
        settings.update_setting("TTS_RATE", str(int(self.speed_slider.get())))
        settings.update_setting("TTS_VOICE_GENDER", self.voice_gender_var.get())
        settings.update_setting("WAKE_WORD", self.wake_word_entry.get())
        settings.update_setting("DEFAULT_MICROPHONE", self.mic_var.get())
        
        ai_coordinator.refresh()
        
        if speaker_engine.running and speaker_engine.engine:
            try:
                speaker_engine._configure_engine()
            except Exception as e:
                logger.error(f"Failed to reconfigure speaker runtime: {e}")

        old_text = self.save_btn.cget("text")
        old_color = self.save_btn.cget("fg_color")
        self.save_btn.configure(text="✓ Settings Saved", fg_color="#10B981")
        self.after(2000, lambda: self.save_btn.configure(text=old_text, fg_color=old_color))
