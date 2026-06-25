import customtkinter as ctk
from memory.manager import memory_manager
from utils.logger import logger

class MemoryFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color="#09090B", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header Section
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=30, pady=(30, 10))
        self.header_frame.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(
            self.header_frame, text="NOVA Memory System", 
            font=("Inter", 28, "bold"), text_color="#F8FAFC", anchor="w"
        )
        self.title_label.grid(row=0, column=0, sticky="w")

        # Tabview for Memory Categories
        self.tabview = ctk.CTkTabview(self, fg_color="#18181B", segmented_button_fg_color="#27272A", segmented_button_selected_color="#3B82F6")
        self.tabview.grid(row=1, column=0, sticky="nsew", padx=25, pady=10)
        
        self.tabview.add("Stored Facts")
        self.tabview.add("Conversations")
        self.tabview.add("Preferences")

        # Build Tabs
        self._build_facts_tab()
        self._build_conversations_tab()
        self._build_preferences_tab()

    def _build_facts_tab(self):
        tab = self.tabview.tab("Stored Facts")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        # Add Fact Row
        add_frame = ctk.CTkFrame(tab, fg_color="transparent")
        add_frame.grid(row=0, column=0, sticky="ew", pady=(10, 20))
        add_frame.grid_columnconfigure(0, weight=1)

        self.fact_entry = ctk.CTkEntry(add_frame, placeholder_text="Tell NOVA to remember...", height=40, font=("Inter", 13), fg_color="#09090B")
        self.fact_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        ctk.CTkButton(add_frame, text="Memorize", width=100, height=40, font=("Inter", 13, "bold"), fg_color="#3B82F6", command=self._add_fact).grid(row=0, column=1)

        # Scrollable List
        self.facts_scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        self.facts_scroll.grid(row=1, column=0, sticky="nsew")
        self.facts_scroll.grid_columnconfigure(0, weight=1)

        self._load_facts()

    def _build_conversations_tab(self):
        tab = self.tabview.tab("Conversations")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        # Search Row
        search_frame = ctk.CTkFrame(tab, fg_color="transparent")
        search_frame.grid(row=0, column=0, sticky="ew", pady=(10, 20))
        search_frame.grid_columnconfigure(0, weight=1)

        self.convo_search_entry = ctk.CTkEntry(search_frame, placeholder_text="Search past conversations...", height=40, font=("Inter", 13), fg_color="#09090B")
        self.convo_search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.convo_search_entry.bind("<KeyRelease>", self._search_conversations)
        
        ctk.CTkButton(search_frame, text="Search", width=100, height=40, font=("Inter", 13, "bold"), fg_color="#27272A", command=self._load_conversations).grid(row=0, column=1)

        # Scrollable List
        self.convos_scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        self.convos_scroll.grid(row=1, column=0, sticky="nsew")
        self.convos_scroll.grid_columnconfigure(0, weight=1)

        self._load_conversations()

    def _build_preferences_tab(self):
        tab = self.tabview.tab("Preferences")
        tab.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(tab, text="User Profile & Preferences", font=("Inter", 16, "bold"), text_color="#E4E4E7")
        title.grid(row=0, column=0, sticky="w", pady=(20, 10), padx=10)

        # Load Preferences
        prefs = memory_manager.get_user_profile()
        
        if not prefs:
            prefs = {"name": "User", "ai_relationship": "Companion"}

        self.pref_entries = {}
        row = 1
        for k, v in prefs.items():
            frame = ctk.CTkFrame(tab, fg_color="#09090B", corner_radius=8)
            frame.grid(row=row, column=0, sticky="ew", pady=5, padx=10)
            frame.grid_columnconfigure(1, weight=1)
            
            ctk.CTkLabel(frame, text=k.replace('_', ' ').title(), font=("Inter", 13, "bold"), text_color="#A1A1AA", width=150, anchor="w").grid(row=0, column=0, padx=15, pady=10)
            entry = ctk.CTkEntry(frame, font=("Inter", 13), fg_color="transparent", border_width=0, text_color="#F8FAFC")
            entry.insert(0, str(v))
            entry.grid(row=0, column=1, sticky="ew", padx=15, pady=10)
            self.pref_entries[k] = entry
            row += 1

        save_btn = ctk.CTkButton(tab, text="Save Preferences", font=("Inter", 13, "bold"), fg_color="#3B82F6", command=self._save_preferences)
        save_btn.grid(row=row, column=0, sticky="e", pady=20, padx=10)

    def _add_fact(self):
        fact = self.fact_entry.get().strip()
        if fact and memory_manager.add_memory(fact):
            self.fact_entry.delete(0, ctk.END)
            self._load_facts()

    def _load_facts(self):
        for widget in self.facts_scroll.winfo_children():
            widget.destroy()

        memories = memory_manager.get_all_memories()
        for i, mem in enumerate(memories):
            card = ctk.CTkFrame(self.facts_scroll, fg_color="#09090B", corner_radius=8, border_width=1, border_color="#27272A")
            card.grid(row=i, column=0, sticky="ew", pady=5)
            card.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(card, text=mem['fact'], font=("Inter", 14), text_color="#F8FAFC", wraplength=500, justify="left", anchor="w").grid(row=0, column=0, sticky="w", padx=15, pady=(15, 5))
            ctk.CTkLabel(card, text=f"Category: {mem['category'].title()}", font=("Inter", 12), text_color="#71717A").grid(row=1, column=0, sticky="w", padx=15, pady=(0, 15))

            ctk.CTkButton(card, text="Forget", width=60, fg_color="#EF4444", hover_color="#DC2626", font=("Inter", 11), command=lambda m=mem['id']: self._forget_fact(m)).grid(row=0, column=1, rowspan=2, padx=15)

    def _forget_fact(self, m_id):
        if memory_manager.remove_memory(m_id):
            self._load_facts()

    def _search_conversations(self, event=None):
        self._load_conversations()

    def _load_conversations(self):
        for widget in self.convos_scroll.winfo_children():
            widget.destroy()

        query = self.convo_search_entry.get().strip()
        if query:
            convos = memory_manager.search_conversations(query)
        else:
            convos = memory_manager.get_conversations(limit=20)

        if not convos:
            ctk.CTkLabel(self.convos_scroll, text="No conversations found.", text_color="#71717A").pack(pady=20)
            return

        for i, c in enumerate(convos):
            card = ctk.CTkFrame(self.convos_scroll, fg_color="#09090B", corner_radius=8, border_width=1, border_color="#27272A")
            card.grid(row=i, column=0, sticky="ew", pady=5)
            card.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(card, text=c['title'], font=("Inter", 14, "bold"), text_color="#F8FAFC").grid(row=0, column=0, sticky="w", padx=15, pady=(15, 5))
            summary = c.get('summary') or "No summary available."
            ctk.CTkLabel(card, text=summary, font=("Inter", 12), text_color="#A1A1AA", wraplength=500, justify="left").grid(row=1, column=0, sticky="w", padx=15, pady=(0, 15))

    def _save_preferences(self):
        for k, entry in self.pref_entries.items():
            memory_manager.update_profile_value(k, entry.get())
        logger.info("Preferences saved.")

    def refresh(self):
        self._load_facts()
        self._load_conversations()
