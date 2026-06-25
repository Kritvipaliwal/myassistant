import customtkinter as ctk
import requests
from config.settings import settings
from ai.coordinator import ai_coordinator

class ModelsFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color="#09090B", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header Frame
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=30, pady=(30, 10))
        header.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(header, text="AI Models", font=("Inter", 28, "bold"), text_color="#F8FAFC")
        title.grid(row=0, column=0, sticky="w")

        self.refresh_btn = ctk.CTkButton(
            header, text="↻ Refresh List", font=("Inter", 13, "bold"), 
            fg_color="#27272A", hover_color="#3F3F46", text_color="#F8FAFC",
            command=self.load_models
        )
        self.refresh_btn.grid(row=0, column=1, sticky="e")

        # Pull New Model Section
        pull_frame = ctk.CTkFrame(self, fg_color="#18181B", corner_radius=12, border_width=1, border_color="#27272A")
        pull_frame.grid(row=1, column=0, sticky="ew", padx=30, pady=(0, 20))
        pull_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(pull_frame, text="Download New Model", font=("Inter", 14, "bold"), text_color="#E4E4E7").grid(row=0, column=0, padx=20, pady=(15, 5), sticky="w")
        
        self.pull_entry = ctk.CTkEntry(pull_frame, placeholder_text="e.g. llama3, mistral, llava", fg_color="#09090B", border_color="#3F3F46", height=35)
        self.pull_entry.grid(row=1, column=0, padx=20, pady=(0, 15), sticky="ew")
        
        self.pull_btn = ctk.CTkButton(
            pull_frame, text="Pull Model", font=("Inter", 13, "bold"),
            fg_color="#3B82F6", hover_color="#2563EB", text_color="#F8FAFC",
            command=self.pull_model
        )
        self.pull_btn.grid(row=1, column=1, padx=(0, 20), pady=(0, 15), sticky="e")

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.scroll.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.load_models()

    def load_models(self):
        for widget in self.scroll.winfo_children():
            widget.destroy()

        try:
            resp = requests.get(f"{settings.ollama_base}/api/tags", timeout=3)
            resp.raise_for_status()
            models = resp.json().get("models", [])
            
            if not models:
                lbl = ctk.CTkLabel(self.scroll, text="No local models found in Ollama.", font=("Inter", 14), text_color="#71717A")
                lbl.grid(row=0, column=0, pady=40)
                return

            for i, model in enumerate(models):
                name = model.get("name", "Unknown")
                size = model.get("size", 0) / (1024**3) # GB
                
                card = ctk.CTkFrame(self.scroll, fg_color="#18181B", corner_radius=12, border_width=1, border_color="#27272A")
                card.grid(row=i, column=0, sticky="ew", pady=5, padx=10)
                card.grid_columnconfigure(0, weight=1)

                name_lbl = ctk.CTkLabel(card, text=name, font=("Inter", 16, "bold"), text_color="#E4E4E7")
                name_lbl.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 0))

                size_lbl = ctk.CTkLabel(card, text=f"Size: {size:.2f} GB", font=("Inter", 13), text_color="#A1A1AA")
                size_lbl.grid(row=1, column=0, sticky="w", padx=20, pady=(0, 15))

                btn_frame = ctk.CTkFrame(card, fg_color="transparent")
                btn_frame.grid(row=0, column=1, rowspan=2, padx=20)

                # Select
                select_btn = ctk.CTkButton(
                    btn_frame, text="Select", width=80, height=32, font=("Inter", 12, "bold"),
                    fg_color="#3B82F6", hover_color="#2563EB", text_color="#F8FAFC",
                    command=lambda m=name: self.select_model(m)
                )
                select_btn.pack(side="left", padx=5)

                # Active indicator
                if ai_coordinator.current_model_name == name:
                    select_btn.configure(text="✓ Active", fg_color="#10B981", hover_color="#10B981", state="disabled", text_color="#064E3B")

                # Delete
                del_btn = ctk.CTkButton(
                    btn_frame, text="Delete", width=60, height=32, font=("Inter", 12),
                    fg_color="#EF4444", hover_color="#DC2626", text_color="#F8FAFC",
                    command=lambda m=name: self.delete_model(m)
                )
                del_btn.pack(side="left", padx=5)
                
        except Exception as e:
            lbl = ctk.CTkLabel(self.scroll, text=f"Could not connect to Ollama: {e}", font=("Inter", 14), text_color="#EF4444")
            lbl.grid(row=0, column=0, pady=40)

    def select_model(self, model_name: str):
        settings.update_setting("DEFAULT_MODEL", model_name)
        settings.update_setting("DEFAULT_PROVIDER", "ollama")
        ai_coordinator.refresh()
        self.load_models()

    def delete_model(self, model_name: str):
        try:
            resp = requests.delete(f"{settings.ollama_base}/api/delete", json={"name": model_name})
            if resp.status_code == 200:
                self.load_models()
        except Exception:
            pass

    def pull_model(self):
        model_name = self.pull_entry.get().strip()
        if not model_name:
            return
            
        self.pull_btn.configure(text="Pulling...", state="disabled")
        self.update()
        
        try:
            # We don't stream for simplicity here, but a real app might
            resp = requests.post(f"{settings.ollama_base}/api/pull", json={"name": model_name, "stream": False})
            if resp.status_code == 200:
                self.pull_entry.delete(0, 'end')
                self.load_models()
        except Exception as e:
            print(f"Failed to pull model: {e}")
        finally:
            self.pull_btn.configure(text="Pull Model", state="normal")
