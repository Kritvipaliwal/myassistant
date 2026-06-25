# pyrefly: ignore [missing-import]
import customtkinter as ctk
from notes.manager import notes_manager
from reminders.manager import reminders_manager
from utils.logger import logger
import datetime

class ProductivityFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Tabview
        self.tabview = ctk.CTkTabview(self)
        self.tabview._segmented_button.configure(font=("Outfit", 12, "bold"))
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        # Add tabs
        self.tabview.add("Notes")
        self.tabview.add("Tasks")
        self.tabview.add("Reminders")
        self.tabview.add("Study Plans")
        self.tabview.add("Projects")

        # Active note tracker
        self.active_note_id = None

        # Build tabs
        self._build_notes_tab()
        self._build_tasks_tab()
        self._build_reminders_tab()
        self._build_study_plans_tab()
        self._build_projects_tab()

    def refresh(self):
        """Forces refresh on all frames (called when frame is swapped to)."""
        self._load_notes()
        self._load_tasks()
        self._load_reminders()
        self._load_study_plans()
        self._load_projects()

    # ==================== NOTES SYSTEM ====================
    def _build_notes_tab(self):
        tab = self.tabview.tab("Notes")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=2)
        tab.grid_rowconfigure(0, weight=1)

        # Left Column: Notes List
        left_frame = ctk.CTkFrame(tab)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        left_frame.grid_columnconfigure(0, weight=1)
        left_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(left_frame, text="Notes Archive", font=("Outfit", 14, "bold")).grid(row=0, column=0, pady=5, padx=10, sticky="w")
        
        self.notes_scroll = ctk.CTkScrollableFrame(left_frame)
        self.notes_scroll.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.notes_scroll.grid_columnconfigure(0, weight=1)

        btn_box = ctk.CTkFrame(left_frame, fg_color="transparent")
        btn_box.grid(row=2, column=0, sticky="ew", padx=5, pady=5)
        btn_box.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(btn_box, text="+ New Note", command=self._new_note).grid(row=0, column=0, padx=2, pady=5, sticky="ew")
        ctk.CTkButton(btn_box, text="Delete", fg_color="#C62828", hover_color="#B71C1C", command=self._delete_note).grid(row=0, column=1, padx=2, pady=5, sticky="ew")

        # Right Column: Editor
        right_frame = ctk.CTkFrame(tab)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        right_frame.grid_columnconfigure(0, weight=1)
        right_frame.grid_rowconfigure(1, weight=1)

        self.note_title_entry = ctk.CTkEntry(right_frame, placeholder_text="Note Title", font=("Outfit", 14, "bold"))
        self.note_title_entry.grid(row=0, column=0, sticky="ew", padx=10, pady=10)

        self.note_content_text = ctk.CTkTextbox(right_frame, font=("Outfit", 12))
        self.note_content_text.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)

        self.note_save_btn = ctk.CTkButton(right_frame, text="Save Note Changes", command=self._save_note)
        self.note_save_btn.grid(row=2, column=0, sticky="e", padx=10, pady=10)

        self._load_notes()

    def _load_notes(self):
        for child in self.notes_scroll.winfo_children():
            child.destroy()

        notes = notes_manager.get_all_notes()
        for idx, note in enumerate(notes):
            btn = ctk.CTkButton(
                self.notes_scroll, text=f"{note['title']}\n{note['updated_at'][:16]}", 
                anchor="w", fg_color=("#E2E8F0", "#1E293B"), text_color=("#0F172A", "#F8FAFC"),
                hover_color=("#CBD5E1", "#334155"), font=("Outfit", 12),
                command=lambda n=note: self._load_note_into_editor(n)
            )
            btn.grid(row=idx, column=0, sticky="ew", pady=2, padx=2)

    def _load_note_into_editor(self, note: dict):
        self.active_note_id = note["id"]
        self.note_title_entry.delete(0, ctk.END)
        self.note_title_entry.insert(0, note["title"])
        self.note_content_text.delete("1.0", ctk.END)
        self.note_content_text.insert("1.0", note["content"] or "")

    def _new_note(self):
        self.active_note_id = None
        self.note_title_entry.delete(0, ctk.END)
        self.note_title_entry.insert(0, "Untitled Note")
        self.note_content_text.delete("1.0", ctk.END)
        self.note_content_text.insert("1.0", "")

    def _save_note(self):
        title = self.note_title_entry.get().strip()
        content = self.note_content_text.get("1.0", ctk.END).strip()
        if not title:
            return

        if self.active_note_id is None:
            # Create new
            success = notes_manager.add_note(title, content)
        else:
            # Update existing
            success = notes_manager.update_note(self.active_note_id, title, content)

        if success:
            self._load_notes()
            self.note_save_btn.configure(text="Saved! ✓", fg_color="#2E7D32")
            self.after(1500, lambda: self.note_save_btn.configure(text="Save Note Changes", fg_color=("#1F6AA5", "#2480C2")))
            # Refresh editors if new note was created (we need to select it)
            if self.active_note_id is None:
                all_notes = notes_manager.get_all_notes()
                if all_notes:
                    self._load_note_into_editor(all_notes[0])

    def _delete_note(self):
        if self.active_note_id is not None:
            if notes_manager.delete_note(self.active_note_id):
                self.active_note_id = None
                self._new_note()
                self._load_notes()

    # ==================== TASKS SYSTEM ====================
    def _build_tasks_tab(self):
        tab = self.tabview.tab("Tasks")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.tasks_scroll = ctk.CTkScrollableFrame(tab)
        self.tasks_scroll.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.tasks_scroll.grid_columnconfigure(0, weight=1)

        # Form
        form = ctk.CTkFrame(tab)
        form.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        form.grid_columnconfigure(0, weight=3)

        self.task_entry = ctk.CTkEntry(form, placeholder_text="New task title...")
        self.task_entry.grid(row=0, column=0, sticky="ew", padx=5, pady=5)

        self.task_desc_entry = ctk.CTkEntry(form, placeholder_text="Description...")
        self.task_desc_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)

        self.task_priority = ctk.CTkOptionMenu(form, values=["Low", "Medium", "High"], width=90)
        self.task_priority.set("Medium")
        self.task_priority.grid(row=0, column=2, padx=5, pady=5)

        self.task_date = ctk.CTkEntry(form, placeholder_text="YYYY-MM-DD", width=100)
        self.task_date.insert(0, (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d"))
        self.task_date.grid(row=0, column=3, padx=5, pady=5)

        ctk.CTkButton(form, text="Add Task", width=80, command=self._add_task).grid(row=0, column=4, padx=5, pady=5)

        self._load_tasks()

    def _load_tasks(self):
        for child in self.tasks_scroll.winfo_children():
            child.destroy()

        tasks = notes_manager.get_all_tasks()
        
        if not tasks:
            ctk.CTkLabel(self.tasks_scroll, text="No tasks active. Create one below!", text_color="gray").grid(pady=20)
            return

        for idx, task in enumerate(tasks):
            card = ctk.CTkFrame(self.tasks_scroll, fg_color=("#F1F5F9", "#1E293B"), corner_radius=6)
            card.grid(row=idx, column=0, sticky="ew", pady=3, padx=5)
            card.grid_columnconfigure(0, weight=1)

            # Title & Desc
            title_text = task["title"]
            desc_text = f" ({task['description']})" if task["description"] else ""
            status_tag = "[COMPLETED] " if task["status"] == "Completed" else ""
            
            task_label = ctk.CTkLabel(
                card, text=f"{status_tag}{title_text}{desc_text}", 
                font=("Outfit", 12, "bold" if task["status"] != "Completed" else "normal"),
                text_color="gray" if task["status"] == "Completed" else ("black", "white")
            )
            task_label.grid(row=0, column=0, sticky="w", padx=15, pady=10)

            # Details: priority, date
            p_color = {"High": "#C62828", "Medium": "#F9A825", "Low": "#2E7D32"}.get(task["priority"], "gray")
            details_label = ctk.CTkLabel(
                card, text=f"Priority: {task['priority']} | Due: {task['due_date']}", 
                font=("Outfit", 10), text_color=p_color
            )
            details_label.grid(row=1, column=0, sticky="w", padx=15, pady=(0, 10))

            # Complete toggle
            toggle_text = "Undo" if task["status"] == "Completed" else "Complete"
            toggle_color = "#374151" if task["status"] == "Completed" else "#1B5E20"
            comp_btn = ctk.CTkButton(
                card, text=toggle_text, width=80, height=26, fg_color=toggle_color,
                command=lambda t_id=task["id"], current_status=task["status"]: self._toggle_task(t_id, current_status)
            )
            comp_btn.grid(row=0, column=1, rowspan=2, padx=(5, 5), pady=10, sticky="e")

            # Delete button
            del_btn = ctk.CTkButton(
                card, text="Delete", width=70, height=26, fg_color="#C62828", hover_color="#B71C1C",
                command=lambda t_id=task["id"]: self._delete_task(t_id)
            )
            del_btn.grid(row=0, column=2, rowspan=2, padx=(5, 15), pady=10, sticky="e")

    def _add_task(self):
        title = self.task_entry.get().strip()
        desc = self.task_desc_entry.get().strip()
        prio = self.task_priority.get()
        due = self.task_date.get().strip()
        if not title:
            return

        if notes_manager.add_task(title, desc, due, prio):
            self.task_entry.delete(0, ctk.END)
            self.task_desc_entry.delete(0, ctk.END)
            self._load_tasks()

    def _toggle_task(self, task_id: int, current_status: str):
        new_status = "Pending" if current_status == "Completed" else "Completed"
        if notes_manager.update_task_status(task_id, new_status):
            self._load_tasks()

    def _delete_task(self, task_id: int):
        if notes_manager.delete_task(task_id):
            self._load_tasks()

    # ==================== REMINDERS SYSTEM ====================
    def _build_reminders_tab(self):
        tab = self.tabview.tab("Reminders")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.rem_scroll = ctk.CTkScrollableFrame(tab)
        self.rem_scroll.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.rem_scroll.grid_columnconfigure(0, weight=1)

        # Form
        form = ctk.CTkFrame(tab)
        form.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        form.grid_columnconfigure(0, weight=3)

        self.rem_msg_entry = ctk.CTkEntry(form, placeholder_text="Remind me to...")
        self.rem_msg_entry.grid(row=0, column=0, sticky="ew", padx=5, pady=5)

        self.rem_time_entry = ctk.CTkEntry(form, placeholder_text="YYYY-MM-DD HH:MM:SS or HH:MM", width=250)
        self.rem_time_entry.insert(0, (datetime.datetime.now() + datetime.timedelta(minutes=10)).strftime("%H:%M"))
        self.rem_time_entry.grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkButton(form, text="Set Reminder", width=120, command=self._add_reminder).grid(row=0, column=2, padx=5, pady=5)

        self._load_reminders()

    def _load_reminders(self):
        for child in self.rem_scroll.winfo_children():
            child.destroy()

        rems = reminders_manager.get_all_reminders()
        
        if not rems:
            ctk.CTkLabel(self.rem_scroll, text="No reminders set. Create one below!", text_color="gray").grid(pady=20)
            return

        for idx, rem in enumerate(rems):
            card = ctk.CTkFrame(self.rem_scroll, fg_color=("#F1F5F9", "#1E293B"), corner_radius=6)
            card.grid(row=idx, column=0, sticky="ew", pady=3, padx=5)
            card.grid_columnconfigure(0, weight=1)

            # Details
            status_text = "Triggered ✓" if rem["is_triggered"] == 1 else "Active"
            status_color = "gray" if rem["is_triggered"] == 1 else "#1F6AA5"
            
            rem_label = ctk.CTkLabel(
                card, text=f"{rem['message']}", 
                font=("Outfit", 12, "bold" if rem["is_triggered"] == 0 else "normal"),
                text_color="gray" if rem["is_triggered"] == 1 else ("black", "white")
            )
            rem_label.grid(row=0, column=0, sticky="w", padx=15, pady=10)

            time_label = ctk.CTkLabel(
                card, text=f"Alarm Time: {rem['trigger_time']} | Status: {status_text}", 
                font=("Outfit", 10), text_color=status_color
            )
            time_label.grid(row=1, column=0, sticky="w", padx=15, pady=(0, 10))

            # Delete
            del_btn = ctk.CTkButton(
                card, text="Delete", width=70, height=26, fg_color="#C62828", hover_color="#B71C1C",
                command=lambda r_id=rem["id"]: self._delete_reminder(r_id)
            )
            del_btn.grid(row=0, column=1, rowspan=2, padx=15, pady=10, sticky="e")

    def _add_reminder(self):
        msg = self.rem_msg_entry.get().strip()
        trig = self.rem_time_entry.get().strip()
        if not msg or not trig:
            return

        if reminders_manager.add_reminder(msg, trig):
            self.rem_msg_entry.delete(0, ctk.END)
            self._load_reminders()

    def _delete_reminder(self, reminder_id: int):
        if reminders_manager.delete_reminder(reminder_id):
            self._load_reminders()

    # ==================== STUDY PLANNER SYSTEM ====================
    def _build_study_plans_tab(self):
        tab = self.tabview.tab("Study Plans")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.study_scroll = ctk.CTkScrollableFrame(tab)
        self.study_scroll.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.study_scroll.grid_columnconfigure(0, weight=1)

        # Form
        form = ctk.CTkFrame(tab)
        form.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        form.grid_columnconfigure(0, weight=2)

        self.study_subj = ctk.CTkEntry(form, placeholder_text="Subject (e.g. Maths)...")
        self.study_subj.grid(row=0, column=0, sticky="ew", padx=5, pady=5)

        self.study_goal = ctk.CTkEntry(form, placeholder_text="Goal (e.g. Read Chapter 2)...")
        self.study_goal.grid(row=0, column=1, sticky="ew", padx=5, pady=5)

        self.study_hours = ctk.CTkEntry(form, placeholder_text="Hours (e.g. 1.5)", width=90)
        self.study_hours.insert(0, "1.5")
        self.study_hours.grid(row=0, column=2, padx=5, pady=5)

        self.study_date = ctk.CTkEntry(form, placeholder_text="YYYY-MM-DD", width=100)
        self.study_date.insert(0, datetime.date.today().strftime("%Y-%m-%d"))
        self.study_date.grid(row=0, column=3, padx=5, pady=5)

        ctk.CTkButton(form, text="Add Plan", width=80, command=self._add_study_plan).grid(row=0, column=4, padx=5, pady=5)

        self._load_study_plans()

    def _load_study_plans(self):
        for child in self.study_scroll.winfo_children():
            child.destroy()

        plans = notes_manager.get_all_study_plans()
        
        if not plans:
            ctk.CTkLabel(self.study_scroll, text="No study plans scheduled. Add one below!", text_color="gray").grid(pady=20)
            return

        for idx, plan in enumerate(plans):
            card = ctk.CTkFrame(self.study_scroll, fg_color=("#F1F5F9", "#1E293B"), corner_radius=6)
            card.grid(row=idx, column=0, sticky="ew", pady=3, padx=5)
            card.grid_columnconfigure(0, weight=1)

            # Details
            status_tag = "[DONE] " if plan["status"] == "Completed" else ""
            plan_label = ctk.CTkLabel(
                card, text=f"{status_tag}{plan['subject']} - {plan['goal']}", 
                font=("Outfit", 12, "bold" if plan["status"] != "Completed" else "normal"),
                text_color="gray" if plan["status"] == "Completed" else ("black", "white")
            )
            plan_label.grid(row=0, column=0, sticky="w", padx=15, pady=10)

            time_label = ctk.CTkLabel(
                card, text=f"Date: {plan['scheduled_date']} | Session: {plan['hours']} hours", 
                font=("Outfit", 10), text_color="#10B981" if plan["status"] == "Completed" else "gray"
            )
            time_label.grid(row=1, column=0, sticky="w", padx=15, pady=(0, 10))

            # Complete toggle
            toggle_text = "Undo" if plan["status"] == "Completed" else "Complete"
            toggle_color = "#374151" if plan["status"] == "Completed" else "#0F766E"
            comp_btn = ctk.CTkButton(
                card, text=toggle_text, width=80, height=26, fg_color=toggle_color,
                command=lambda p_id=plan["id"], current_status=plan["status"]: self._toggle_study_plan(p_id, current_status)
            )
            comp_btn.grid(row=0, column=1, rowspan=2, padx=(5, 5), pady=10, sticky="e")

            # Delete
            del_btn = ctk.CTkButton(
                card, text="Delete", width=70, height=26, fg_color="#C62828", hover_color="#B71C1C",
                command=lambda p_id=plan["id"]: self._delete_study_plan(p_id)
            )
            del_btn.grid(row=0, column=2, rowspan=2, padx=(5, 15), pady=10, sticky="e")

    def _add_study_plan(self):
        sub = self.study_subj.get().strip()
        goal = self.study_goal.get().strip()
        h_str = self.study_hours.get().strip()
        dt = self.study_date.get().strip()
        if not sub or not goal:
            return
            
        try:
            hours = float(h_str)
        except ValueError:
            hours = 1.0

        if notes_manager.add_study_plan(sub, goal, dt, hours):
            self.study_subj.delete(0, ctk.END)
            self.study_goal.delete(0, ctk.END)
            self._load_study_plans()

    def _toggle_study_plan(self, plan_id: int, current_status: str):
        new_status = "Pending" if current_status == "Completed" else "Completed"
        if notes_manager.update_study_plan_status(plan_id, new_status):
            self._load_study_plans()

    def _delete_study_plan(self, plan_id: int):
        if notes_manager.delete_study_plan(plan_id):
            self._load_study_plans()

    # ==================== PROJECTS SYSTEM ====================
    def _build_projects_tab(self):
        tab = self.tabview.tab("Projects")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.proj_scroll = ctk.CTkScrollableFrame(tab)
        self.proj_scroll.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.proj_scroll.grid_columnconfigure(0, weight=1)

        # Form
        form = ctk.CTkFrame(tab)
        form.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        form.grid_columnconfigure(0, weight=2)

        self.proj_name = ctk.CTkEntry(form, placeholder_text="Project name...")
        self.proj_name.grid(row=0, column=0, sticky="ew", padx=5, pady=5)

        self.proj_desc = ctk.CTkEntry(form, placeholder_text="Description...")
        self.proj_desc.grid(row=0, column=1, sticky="ew", padx=5, pady=5)

        self.proj_status = ctk.CTkOptionMenu(form, values=["Not Started", "In Progress", "On Hold", "Completed"], width=130)
        self.proj_status.set("Not Started")
        self.proj_status.grid(row=0, column=2, padx=5, pady=5)

        ctk.CTkButton(form, text="Create Project", width=120, command=self._add_project).grid(row=0, column=3, padx=5, pady=5)

        self._load_projects()

    def _load_projects(self):
        for child in self.proj_scroll.winfo_children():
            child.destroy()

        projs = notes_manager.get_all_projects()
        
        if not projs:
            ctk.CTkLabel(self.proj_scroll, text="No projects tracked. Create one below!", text_color="gray").grid(pady=20)
            return

        for idx, proj in enumerate(projs):
            card = ctk.CTkFrame(self.proj_scroll, fg_color=("#F1F5F9", "#1E293B"), corner_radius=6)
            card.grid(row=idx, column=0, sticky="ew", pady=3, padx=5)
            card.grid_columnconfigure(0, weight=1)

            # Details
            proj_label = ctk.CTkLabel(
                card, text=f"{proj['name']}", 
                font=("Outfit", 13, "bold"),
                text_color=("#0F172A", "#F8FAFC")
            )
            proj_label.grid(row=0, column=0, sticky="w", padx=15, pady=(10, 2))

            desc_label = ctk.CTkLabel(
                card, text=f"{proj['description'] or 'No description'}", 
                font=("Outfit", 11), text_color="gray"
            )
            desc_label.grid(row=1, column=0, sticky="w", padx=15, pady=(0, 10))

            # Status menu selector
            status_menu = ctk.CTkOptionMenu(
                card, values=["Not Started", "In Progress", "On Hold", "Completed"], width=120, height=26,
                command=lambda s, p_id=proj["id"]: self._update_project_status(p_id, s)
            )
            status_menu.set(proj["status"])
            status_menu.grid(row=0, column=1, rowspan=2, padx=(5, 5), pady=10, sticky="e")

            # Delete
            del_btn = ctk.CTkButton(
                card, text="Delete", width=70, height=26, fg_color="#C62828", hover_color="#B71C1C",
                command=lambda p_id=proj["id"]: self._delete_project(p_id)
            )
            del_btn.grid(row=0, column=2, rowspan=2, padx=(5, 15), pady=10, sticky="e")

    def _add_project(self):
        name = self.proj_name.get().strip()
        desc = self.proj_desc.get().strip()
        stat = self.proj_status.get()
        if not name:
            return

        if notes_manager.add_project(name, desc, stat):
            self.proj_name.delete(0, ctk.END)
            self.proj_desc.delete(0, ctk.END)
            self._load_projects()

    def _update_project_status(self, project_id: int, new_status: str):
        if notes_manager.update_project_status(project_id, new_status):
            self._load_projects()

    def _delete_project(self, project_id: int):
        if notes_manager.delete_project(project_id):
            self._load_projects()
