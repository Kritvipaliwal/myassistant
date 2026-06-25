import customtkinter as ctk
from tkinter import filedialog
import tkinter.messagebox as messagebox
from projects.manager import workspace_manager
import os

class ProjectsFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header Section
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=30, pady=(30, 20))
        self.header_frame.grid_columnconfigure(0, weight=1)
        
        self.title_lbl = ctk.CTkLabel(
            self.header_frame, text="Projects & Workspaces", 
            font=("Inter", 28, "bold"), text_color="#F8FAFC"
        )
        self.title_lbl.grid(row=0, column=0, sticky="w")
        
        self.subtitle_lbl = ctk.CTkLabel(
            self.header_frame, text="Manage local workspaces and project context.", 
            font=("Inter", 14), text_color="#A1A1AA"
        )
        self.subtitle_lbl.grid(row=1, column=0, sticky="w", pady=(5, 0))

        # Add Workspace Button
        self.add_btn = ctk.CTkButton(
            self.header_frame, text=" + Add Workspace", font=("Inter", 13, "bold"),
            fg_color="#3B82F6", hover_color="#2563EB", command=self.add_workspace
        )
        self.add_btn.grid(row=0, column=1, rowspan=2, sticky="e", padx=10)

        # Main Content Layout
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=25, pady=(0, 25))
        self.content_frame.grid_columnconfigure(0, weight=1)  # Left panel (List)
        self.content_frame.grid_columnconfigure(1, weight=2)  # Right panel (Details)
        self.content_frame.grid_rowconfigure(0, weight=1)

        # Left Panel - Workspaces List
        self.list_card = ctk.CTkFrame(self.content_frame, fg_color="#18181B", corner_radius=12, border_width=1, border_color="#27272A")
        self.list_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.list_card.grid_rowconfigure(1, weight=1)
        self.list_card.grid_columnconfigure(0, weight=1)
        
        list_title = ctk.CTkLabel(self.list_card, text="Your Workspaces", font=("Inter", 16, "bold"), text_color="#E4E4E7")
        list_title.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        self.workspaces_scroll = ctk.CTkScrollableFrame(self.list_card, fg_color="transparent")
        self.workspaces_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)

        # Right Panel - Workspace Details & Files
        self.details_card = ctk.CTkFrame(self.content_frame, fg_color="#18181B", corner_radius=12, border_width=1, border_color="#27272A")
        self.details_card.grid(row=0, column=1, sticky="nsew")
        self.details_card.grid_rowconfigure(2, weight=1)
        self.details_card.grid_columnconfigure(0, weight=1)
        
        self.details_title = ctk.CTkLabel(self.details_card, text="Select a workspace", font=("Inter", 18, "bold"), text_color="#F8FAFC")
        self.details_title.grid(row=0, column=0, padx=20, pady=(20, 5), sticky="w")
        
        self.details_path = ctk.CTkLabel(self.details_card, text="", font=("Inter", 12), text_color="#A1A1AA")
        self.details_path.grid(row=1, column=0, padx=20, sticky="w")
        
        self.controls_frame = ctk.CTkFrame(self.details_card, fg_color="transparent")
        self.controls_frame.grid(row=0, column=1, rowspan=2, sticky="e", padx=20, pady=20)
        
        self.scan_btn = ctk.CTkButton(
            self.controls_frame, text="Scan Directory", font=("Inter", 12),
            fg_color="#27272A", hover_color="#3F3F46", state="disabled",
            command=self.scan_current_workspace
        )
        self.scan_btn.grid(row=0, column=0, padx=5)

        self.remove_btn = ctk.CTkButton(
            self.controls_frame, text="Remove", font=("Inter", 12),
            fg_color="#EF4444", hover_color="#DC2626", state="disabled",
            command=self.remove_current_workspace
        )
        self.remove_btn.grid(row=0, column=1, padx=5)

        # File List Scrollable
        self.files_scroll = ctk.CTkScrollableFrame(self.details_card, fg_color="#09090B", corner_radius=8)
        self.files_scroll.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=20, pady=20)
        
        self.active_workspace_id = None
        self.load_workspaces()

    def add_workspace(self):
        folder_selected = filedialog.askdirectory(title="Select Workspace Folder")
        if folder_selected:
            name = os.path.basename(folder_selected)
            if not name:
                name = folder_selected
            success = workspace_manager.add_workspace(folder_selected, name)
            if success:
                self.load_workspaces()
            else:
                messagebox.showerror("Error", "Failed to add workspace. It might already exist or the path is invalid.")

    def load_workspaces(self):
        # Clear current list
        for widget in self.workspaces_scroll.winfo_children():
            widget.destroy()
            
        workspaces = workspace_manager.get_workspaces()
        for ws in workspaces:
            btn = ctk.CTkButton(
                self.workspaces_scroll, text=f"📁 {ws['name']}", anchor="w",
                fg_color="transparent", hover_color="#27272A", text_color="#D4D4D8",
                command=lambda w=ws: self.select_workspace(w)
            )
            btn.pack(fill="x", pady=2, padx=5)

    def select_workspace(self, ws):
        self.active_workspace_id = ws['id']
        self.details_title.configure(text=ws['name'])
        self.details_path.configure(text=ws['path'])
        self.scan_btn.configure(state="normal")
        self.remove_btn.configure(state="normal")
        self.load_workspace_files()

    def load_workspace_files(self):
        if not self.active_workspace_id:
            return
            
        # Clear files list
        for widget in self.files_scroll.winfo_children():
            widget.destroy()
            
        files = workspace_manager.get_workspace_files(self.active_workspace_id)
        if not files:
            lbl = ctk.CTkLabel(self.files_scroll, text="No files indexed. Click 'Scan Directory'.", text_color="#71717A")
            lbl.pack(pady=20)
            return

        for f in files:
            lbl = ctk.CTkLabel(self.files_scroll, text=f"📄 {f['file_name']}", text_color="#A1A1AA", anchor="w")
            lbl.pack(fill="x", padx=10, pady=2)

    def scan_current_workspace(self):
        if self.active_workspace_id:
            count = workspace_manager.scan_workspace(self.active_workspace_id)
            messagebox.showinfo("Scan Complete", f"Scanned {count} files in the workspace.")
            self.load_workspace_files()

    def remove_current_workspace(self):
        if self.active_workspace_id:
            workspace_manager.remove_workspace(self.active_workspace_id)
            self.active_workspace_id = None
            self.details_title.configure(text="Select a workspace")
            self.details_path.configure(text="")
            self.scan_btn.configure(state="disabled")
            self.remove_btn.configure(state="disabled")
            
            for widget in self.files_scroll.winfo_children():
                widget.destroy()
                
            self.load_workspaces()
