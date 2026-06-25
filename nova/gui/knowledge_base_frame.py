import customtkinter as ctk

class KnowledgeBaseFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color="#161B22", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        title = ctk.CTkLabel(self, text="Knowledge Base (RAG)", font=("Inter", 24, "bold"), text_color="#F8FAFC")
        title.grid(row=0, column=0, padx=20, pady=20, sticky="w")
        
        lbl = ctk.CTkLabel(self, text="Indexed Documents view coming soon...\nUse chat to query memory or read documents '[ACTION: read_document]'.", text_color="#94A3B8")
        lbl.grid(row=1, column=0)
