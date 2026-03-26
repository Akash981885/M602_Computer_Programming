"""
Smart To-Do Application — Main GUI Interface
Built with tkinter. Dark, modern aesthetic with full task management features.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
from datetime import datetime
import sys
import os

# Ensure project root is on path when running gui/interface.py directly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.task import Task, PRIORITY_LEVELS, STATUS_OPTIONS, CATEGORY_OPTIONS
from utils.file_handler import FileHandler
from utils.parser import parse_task_input
from api.calendarific_api import CalendarificAPI

# ── Palette ────────────────────────────────────────────────────
BG        = "#0f1117"
SURFACE   = "#1a1d27"
SURFACE2  = "#222636"
BORDER    = "#2e3347"
ACCENT    = "#6c63ff"
ACCENT2   = "#a78bfa"
SUCCESS   = "#22c55e"
WARNING   = "#f59e0b"
DANGER    = "#ef4444"
TEXT      = "#e2e8f0"
SUBTEXT   = "#94a3b8"
DONE_CLR  = "#4ade80"

PRIORITY_COLORS = {"low": "#38bdf8", "medium": WARNING, "high": DANGER}
STATUS_COLORS   = {"pending": SUBTEXT, "in-progress": ACCENT2, "done": DONE_CLR}
CAT_COLORS = {
    "work": "#818cf8", "personal": "#f472b6", "study": "#34d399",
    "health": "#fb923c", "shopping": "#a78bfa", "other": SUBTEXT,
}

FONT_TITLE  = ("Georgia", 22, "bold")
FONT_HEAD   = ("Georgia", 13, "bold")
FONT_BODY   = ("Helvetica", 11)
FONT_SMALL  = ("Helvetica", 9)
FONT_MONO   = ("Courier", 10)
FONT_BTN    = ("Helvetica", 10, "bold")


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def _blend(c1, c2, t):
    r1,g1,b1 = _hex_to_rgb(c1)
    r2,g2,b2 = _hex_to_rgb(c2)
    return "#{:02x}{:02x}{:02x}".format(
        int(r1+(r2-r1)*t), int(g1+(g2-g1)*t), int(b1+(b2-b1)*t))


class RoundedButton(tk.Label):
    """A styled button widget using tk.Label for reliability."""

    def __init__(self, parent, text, command=None, bg=ACCENT, fg=TEXT,
                 width=120, height=36, radius=10, font=FONT_BTN, **kwargs):
        # Strip canvas-only kwargs
        kwargs.pop("highlightthickness", None)
        super().__init__(parent, text=text, fg=fg, bg=bg,
                         font=font, cursor="hand2",
                         padx=10, pady=6, relief="flat", **kwargs)
        self._bg = bg
        self._hover = _blend(bg, "#ffffff", 0.18)
        self._command = command
        self.bind("<Enter>", lambda e: self.config(bg=self._hover))
        self.bind("<Leave>", lambda e: self.config(bg=self._bg))
        self.bind("<Button-1>", self._on_click)

    def _on_click(self, _):
        if self._command:
            self._command()

    def configure_text(self, text):
        self.config(text=text)


class TaskCard(tk.Frame):
    """A single task row card in the task list."""

    def __init__(self, parent, task: Task, on_edit, on_delete, on_toggle, **kwargs):
        super().__init__(parent, bg=SURFACE, relief="flat",
                         highlightbackground=BORDER, highlightthickness=1, **kwargs)
        self.task = task
        self._build(on_edit, on_delete, on_toggle)

    def _build(self, on_edit, on_delete, on_toggle):
        t = self.task
        is_done = t.status == "done"
        is_overdue = t.is_overdue()

        left = tk.Frame(self, bg=SURFACE, width=5)
        left.pack(side="left", fill="y")
        # Priority stripe
        stripe_color = PRIORITY_COLORS.get(t.priority, SUBTEXT)
        stripe = tk.Frame(left, bg=stripe_color, width=4)
        stripe.pack(fill="y", expand=True)

        body = tk.Frame(self, bg=SURFACE, padx=12, pady=10)
        body.pack(side="left", fill="both", expand=True)

        # Row 1: title + badges
        row1 = tk.Frame(body, bg=SURFACE)
        row1.pack(fill="x")

        title_color = DONE_CLR if is_done else (DANGER if is_overdue else TEXT)
        title_str = t.title
        if is_done:
            title_str = "✓  " + title_str
        elif is_overdue:
            title_str = "⚠  " + title_str

        title_lbl = tk.Label(row1, text=title_str, fg=title_color,
                             bg=SURFACE, font=("Helvetica", 12, "bold" if not is_done else "normal"),
                             anchor="w")
        title_lbl.pack(side="left")

        # Category badge
        cat_clr = CAT_COLORS.get(t.category, SUBTEXT)
        cat_lbl = tk.Label(row1, text=f"  {t.category}  ",
                           fg=cat_clr, bg=SURFACE2,
                           font=FONT_SMALL, padx=4, pady=2)
        cat_lbl.pack(side="left", padx=(8, 0))

        # Status badge
        s_clr = STATUS_COLORS.get(t.status, SUBTEXT)
        status_lbl = tk.Label(row1, text=f"  {t.status}  ",
                              fg=s_clr, bg=SURFACE2,
                              font=FONT_SMALL, padx=4, pady=2)
        status_lbl.pack(side="left", padx=(4, 0))

        # Row 2: meta info
        row2 = tk.Frame(body, bg=SURFACE)
        row2.pack(fill="x", pady=(4, 0))

        meta_parts = []
        if t.due_date:
            due_str = t.due_date
            if t.due_time:
                due_str += f" {t.due_time}"
            meta_parts.append(f"📅 {due_str}")
        if t.tags:
            meta_parts.append("  ".join(f"#{tag}" for tag in t.tags))
        if t.description:
            desc = t.description[:60] + ("…" if len(t.description) > 60 else "")
            meta_parts.append(f"📝 {desc}")

        if meta_parts:
            meta_lbl = tk.Label(row2, text="   ·   ".join(meta_parts),
                                fg=SUBTEXT, bg=SURFACE, font=FONT_SMALL, anchor="w")
            meta_lbl.pack(side="left")

        # Buttons
        btn_frame = tk.Frame(self, bg=SURFACE, padx=8, pady=8)
        btn_frame.pack(side="right", anchor="center")

        toggle_text = "Reopen" if is_done else "Done ✓"
        toggle_bg = SURFACE2 if is_done else SUCCESS
        RoundedButton(btn_frame, text=toggle_text, command=lambda: on_toggle(self.task),
                      bg=toggle_bg, width=80, height=28, font=FONT_SMALL).pack(pady=(0, 4))
        RoundedButton(btn_frame, text="Edit", command=lambda: on_edit(self.task),
                      bg=ACCENT, width=80, height=28, font=FONT_SMALL).pack(pady=(0, 4))
        RoundedButton(btn_frame, text="Delete", command=lambda: on_delete(self.task),
                      bg=DANGER, width=80, height=28, font=FONT_SMALL).pack()


class TaskDialog(tk.Toplevel):
    """Modal dialog for creating or editing a task."""

    def __init__(self, parent, task: Task = None, on_save=None):
        super().__init__(parent)
        self.on_save = on_save
        self.result = None
        self._task = task

        self.title("Edit Task" if task else "New Task")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.grab_set()

        self._build(task)
        self.update_idletasks()
        # Center on parent
        pw = parent.winfo_x() + parent.winfo_width()//2
        ph = parent.winfo_y() + parent.winfo_height()//2
        self.geometry(f"+{pw-220}+{ph-280}")

    def _field(self, parent, label_text, row):
        tk.Label(parent, text=label_text, fg=SUBTEXT, bg=BG,
                 font=FONT_SMALL).grid(row=row, column=0, sticky="w", pady=(8, 2))

    def _entry(self, parent, row, col=1, width=34, textvariable=None):
        e = tk.Entry(parent, bg=SURFACE2, fg=TEXT, insertbackground=TEXT,
                     font=FONT_BODY, width=width, relief="flat",
                     highlightbackground=BORDER, highlightthickness=1,
                     textvariable=textvariable)
        e.grid(row=row, column=col, sticky="ew", padx=(8, 0))
        return e

    def _build(self, task):
        pad = {"padx": 24, "pady": 20}
        f = tk.Frame(self, bg=BG)
        f.pack(**pad)

        heading = "✏️  Edit Task" if task else "✨  New Task"
        tk.Label(f, text=heading, fg=TEXT, bg=BG, font=FONT_HEAD).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        # Natural language parse bar (new task only)
        if not task:
            tk.Label(f, text="Quick add (natural language):", fg=SUBTEXT, bg=BG,
                     font=FONT_SMALL).grid(row=1, column=0, columnspan=2, sticky="w")
            nl_frame = tk.Frame(f, bg=BG)
            nl_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(2, 12))
            self._nl_var = tk.StringVar()
            nl_entry = tk.Entry(nl_frame, bg=SURFACE2, fg=TEXT, insertbackground=TEXT,
                                font=FONT_BODY, width=38, relief="flat",
                                highlightbackground=ACCENT, highlightthickness=1,
                                textvariable=self._nl_var)
            nl_entry.pack(side="left", fill="x", expand=True)
            RoundedButton(nl_frame, text="Parse →", command=self._parse_nl,
                          bg=ACCENT, width=80, height=30).pack(side="left", padx=(6, 0))
            nl_entry.bind("<Return>", lambda e: self._parse_nl())
            tk.Label(f, text="— or fill manually —", fg=BORDER, bg=BG,
                     font=FONT_SMALL).grid(row=3, column=0, columnspan=2, pady=(0, 8))
            row_offset = 4
        else:
            row_offset = 1

        # Title
        self._field(f, "Title *", row_offset)
        self._title_var = tk.StringVar(value=task.title if task else "")
        self._entry(f, row_offset, textvariable=self._title_var)

        # Description
        self._field(f, "Description", row_offset+1)
        self._desc_entry = tk.Text(f, bg=SURFACE2, fg=TEXT, insertbackground=TEXT,
                                   font=FONT_BODY, width=34, height=3, relief="flat",
                                   highlightbackground=BORDER, highlightthickness=1)
        self._desc_entry.grid(row=row_offset+1, column=1, sticky="ew", padx=(8, 0))
        if task and task.description:
            self._desc_entry.insert("1.0", task.description)

        # Due date
        self._field(f, "Due Date (YYYY-MM-DD)", row_offset+2)
        self._date_var = tk.StringVar(value=task.due_date if task and task.due_date else "")
        self._entry(f, row_offset+2, textvariable=self._date_var)

        # Due time
        self._field(f, "Due Time (HH:MM)", row_offset+3)
        self._time_var = tk.StringVar(value=task.due_time if task and task.due_time else "")
        self._entry(f, row_offset+3, textvariable=self._time_var)

        # Priority
        self._field(f, "Priority", row_offset+4)
        self._priority_var = tk.StringVar(value=task.priority if task else "medium")
        pri_frame = tk.Frame(f, bg=BG)
        pri_frame.grid(row=row_offset+4, column=1, sticky="w", padx=(8, 0), pady=(8, 2))
        for p in PRIORITY_LEVELS:
            clr = PRIORITY_COLORS[p]
            rb = tk.Radiobutton(pri_frame, text=p.capitalize(), variable=self._priority_var,
                                value=p, fg=clr, bg=BG, selectcolor=BG,
                                activebackground=BG, activeforeground=clr,
                                font=FONT_SMALL, indicatoron=True)
            rb.pack(side="left", padx=4)

        # Category
        self._field(f, "Category", row_offset+5)
        self._cat_var = tk.StringVar(value=task.category if task else "personal")
        cat_cb = ttk.Combobox(f, textvariable=self._cat_var,
                              values=CATEGORY_OPTIONS, state="readonly",
                              font=FONT_BODY, width=14)
        cat_cb.grid(row=row_offset+5, column=1, sticky="w", padx=(8, 0), pady=(8, 2))

        # Status (edit only)
        if task:
            self._field(f, "Status", row_offset+6)
            self._status_var = tk.StringVar(value=task.status)
            status_cb = ttk.Combobox(f, textvariable=self._status_var,
                                     values=STATUS_OPTIONS, state="readonly",
                                     font=FONT_BODY, width=14)
            status_cb.grid(row=row_offset+6, column=1, sticky="w", padx=(8, 0), pady=(8, 2))
            row_offset += 1

        # Tags
        self._field(f, "Tags (space-separated)", row_offset+6)
        self._tags_var = tk.StringVar(
            value=" ".join(task.tags) if task and task.tags else "")
        self._entry(f, row_offset+6, textvariable=self._tags_var)

        # Buttons
        btn_row = tk.Frame(f, bg=BG)
        btn_row.grid(row=row_offset+7, column=0, columnspan=2, pady=(18, 0))
        RoundedButton(btn_row, text="Save", command=self._save,
                      bg=ACCENT, width=100).pack(side="left", padx=6)
        RoundedButton(btn_row, text="Cancel", command=self.destroy,
                      bg=SURFACE2, width=100).pack(side="left", padx=6)

    def _parse_nl(self):
        text = self._nl_var.get().strip()
        if not text:
            return
        parsed = parse_task_input(text)
        if parsed.get("title"):
            self._title_var.set(parsed["title"])
        if parsed.get("due_date"):
            self._date_var.set(parsed["due_date"])
        if parsed.get("due_time"):
            self._time_var.set(parsed["due_time"])
        if parsed.get("priority"):
            self._priority_var.set(parsed["priority"])
        if parsed.get("category"):
            self._cat_var.set(parsed["category"])
        if parsed.get("tags"):
            self._tags_var.set(" ".join(parsed["tags"]))

    def _save(self):
        title = self._title_var.get().strip()
        if not title:
            messagebox.showwarning("Validation", "Title cannot be empty.", parent=self)
            return

        due_date = self._date_var.get().strip() or None
        if due_date:
            try:
                datetime.strptime(due_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showwarning("Validation",
                    "Due date must be in YYYY-MM-DD format.", parent=self)
                return

        due_time = self._time_var.get().strip() or None
        if due_time:
            try:
                datetime.strptime(due_time, "%H:%M")
            except ValueError:
                messagebox.showwarning("Validation",
                    "Due time must be in HH:MM format.", parent=self)
                return

        tags_raw = self._tags_var.get().strip()
        tags = [t.lstrip("#").lower() for t in tags_raw.split() if t] if tags_raw else []

        desc = self._desc_entry.get("1.0", "end").strip()

        if self._task:
            self._task.title = title
            self._task.description = desc
            self._task.due_date = due_date
            self._task.due_time = due_time
            self._task.priority = self._priority_var.get()
            self._task.category = self._cat_var.get()
            self._task.status = self._status_var.get() if hasattr(self, "_status_var") else self._task.status
            self._task.tags = tags
            self._task.updated_at = datetime.now().isoformat()
            self.result = self._task
        else:
            self.result = Task(
                title=title,
                description=desc,
                due_date=due_date,
                due_time=due_time,
                priority=self._priority_var.get(),
                category=self._cat_var.get(),
                tags=tags,
            )

        if self.on_save:
            self.on_save(self.result)
        self.destroy()


class SmartTodoApp(tk.Tk):
    """Main application window for Smart To-Do."""

    API_KEY = "Ibn6gRSQBiqmT3JoEdvQngO3GyU17urB"
    TASKS_FILE = "data/tasks.json"

    def __init__(self):
        super().__init__()
        self.title("Smart To‑Do")
        self.configure(bg=BG)
        self.geometry("980x700")
        self.minsize(820, 560)

        self._file_handler = FileHandler(self.TASKS_FILE)
        self._api = CalendarificAPI(self.API_KEY)
        self._tasks: list[Task] = []
        self._filter_status = tk.StringVar(value="all")
        self._filter_priority = tk.StringVar(value="all")
        self._filter_category = tk.StringVar(value="all")
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._refresh_list())

        self._load_tasks()
        self._build_ui()
        self._refresh_list()
        self._fetch_holidays_async()

    # ── Data ──────────────────────────────────────────────────
    def _load_tasks(self):
        try:
            self._tasks = self._file_handler.load_tasks()
        except (IOError, ValueError) as e:
            messagebox.showerror("Load Error", str(e))
            self._tasks = []

    def _save_tasks(self):
        try:
            self._file_handler.save_tasks(self._tasks)
        except IOError as e:
            messagebox.showerror("Save Error", str(e))

    # ── UI Build ──────────────────────────────────────────────
    def _build_ui(self):
        self._build_sidebar()
        self._build_main()

    def _build_sidebar(self):
        self._sidebar = tk.Frame(self, bg=SURFACE, width=220)
        self._sidebar.pack(side="left", fill="y")
        self._sidebar.pack_propagate(False)

        # Logo
        logo_frame = tk.Frame(self._sidebar, bg=SURFACE, pady=28)
        logo_frame.pack(fill="x")
        tk.Label(logo_frame, text="✦", fg=ACCENT, bg=SURFACE,
                 font=("Georgia", 26)).pack()
        tk.Label(logo_frame, text="Smart To‑Do", fg=TEXT, bg=SURFACE,
                 font=("Georgia", 14, "bold")).pack()

        separator = tk.Frame(self._sidebar, bg=BORDER, height=1)
        separator.pack(fill="x", padx=16)

        # Stats panel
        self._stats_frame = tk.Frame(self._sidebar, bg=SURFACE, pady=16, padx=16)
        self._stats_frame.pack(fill="x")
        self._stat_labels = {}
        for key, label in [("total", "Total"), ("pending", "Pending"),
                            ("done", "Done"), ("overdue", "Overdue")]:
            row = tk.Frame(self._stats_frame, bg=SURFACE)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, fg=SUBTEXT, bg=SURFACE,
                     font=FONT_SMALL).pack(side="left")
            val = tk.Label(row, text="0", fg=TEXT, bg=SURFACE,
                           font=("Helvetica", 11, "bold"))
            val.pack(side="right")
            self._stat_labels[key] = val

        separator2 = tk.Frame(self._sidebar, bg=BORDER, height=1)
        separator2.pack(fill="x", padx=16)

        # Filters
        tk.Label(self._sidebar, text="FILTERS", fg=SUBTEXT, bg=SURFACE,
                 font=("Helvetica", 9, "bold")).pack(anchor="w", padx=16, pady=(14, 4))

        self._filter_section("Status", self._filter_status,
                             ["all"] + STATUS_OPTIONS, STATUS_COLORS)
        self._filter_section("Priority", self._filter_priority,
                             ["all"] + PRIORITY_LEVELS, PRIORITY_COLORS)
        self._filter_section("Category", self._filter_category,
                             ["all"] + CATEGORY_OPTIONS, CAT_COLORS)

        separator3 = tk.Frame(self._sidebar, bg=BORDER, height=1)
        separator3.pack(fill="x", padx=16, pady=8)

        # Holidays panel
        tk.Label(self._sidebar, text="UPCOMING HOLIDAYS", fg=SUBTEXT, bg=SURFACE,
                 font=("Helvetica", 9, "bold")).pack(anchor="w", padx=16, pady=(4, 6))
        self._holiday_frame = tk.Frame(self._sidebar, bg=SURFACE)
        self._holiday_frame.pack(fill="x", padx=16)
        self._holiday_loading = tk.Label(
            self._holiday_frame, text="Loading…", fg=SUBTEXT, bg=SURFACE, font=FONT_SMALL)
        self._holiday_loading.pack(anchor="w")

        # Export button at bottom
        tk.Frame(self._sidebar, bg=SURFACE).pack(fill="y", expand=True)
        export_frame = tk.Frame(self._sidebar, bg=SURFACE, pady=16)
        export_frame.pack(fill="x")
        RoundedButton(export_frame, text="Export .txt", command=self._export_txt,
                      bg=SURFACE2, fg=SUBTEXT, width=140, height=32).pack(anchor="center")

    def _filter_section(self, label, variable, options, color_map):
        f = tk.Frame(self._sidebar, bg=SURFACE, padx=12, pady=2)
        f.pack(fill="x")
        tk.Label(f, text=label + ":", fg=SUBTEXT, bg=SURFACE,
                 font=FONT_SMALL).pack(anchor="w")
        row = tk.Frame(f, bg=SURFACE)
        row.pack(fill="x")
        for opt in options:
            clr = color_map.get(opt, TEXT) if opt != "all" else ACCENT
            rb = tk.Radiobutton(row, text=opt.capitalize(), variable=variable,
                                value=opt, fg=clr, bg=SURFACE,
                                selectcolor=SURFACE, activebackground=SURFACE,
                                activeforeground=clr, font=FONT_SMALL,
                                command=self._refresh_list)
            rb.pack(side="left", padx=1)

    def _build_main(self):
        main = tk.Frame(self, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        # Top bar
        topbar = tk.Frame(main, bg=SURFACE, padx=20, pady=14,
                          highlightbackground=BORDER, highlightthickness=1)
        topbar.pack(fill="x")

        tk.Label(topbar, text="My Tasks", fg=TEXT, bg=SURFACE,
                 font=FONT_TITLE).pack(side="left")

        btn_group = tk.Frame(topbar, bg=SURFACE)
        btn_group.pack(side="right")
        RoundedButton(btn_group, text="+ New Task", command=self._open_new_task,
                      bg=ACCENT, width=120, height=36).pack(side="left", padx=4)

        # Search bar
        search_frame = tk.Frame(main, bg=BG, padx=20, pady=10)
        search_frame.pack(fill="x")
        tk.Label(search_frame, text="🔍", fg=SUBTEXT, bg=BG,
                 font=FONT_BODY).pack(side="left")
        search_entry = tk.Entry(search_frame, textvariable=self._search_var,
                                bg=SURFACE2, fg=TEXT, insertbackground=TEXT,
                                font=FONT_BODY, width=40, relief="flat",
                                highlightbackground=BORDER, highlightthickness=1)
        search_entry.pack(side="left", padx=8, ipady=5)
        tk.Label(search_frame, text="Search tasks…", fg=SUBTEXT, bg=BG,
                 font=FONT_SMALL).pack(side="left")

        # Sort controls
        sort_frame = tk.Frame(main, bg=BG, padx=20)
        sort_frame.pack(fill="x")
        tk.Label(sort_frame, text="Sort:", fg=SUBTEXT, bg=BG, font=FONT_SMALL).pack(side="left")
        self._sort_var = tk.StringVar(value="due_date")
        for s_val, s_label in [("due_date", "Due Date"), ("priority", "Priority"),
                                ("status", "Status"), ("created_at", "Created")]:
            rb = tk.Radiobutton(sort_frame, text=s_label, variable=self._sort_var,
                                value=s_val, fg=SUBTEXT, bg=BG, selectcolor=BG,
                                activebackground=BG, font=FONT_SMALL,
                                command=self._refresh_list)
            rb.pack(side="left", padx=6)

        # Task list with scrollbar
        list_outer = tk.Frame(main, bg=BG, padx=16, pady=8)
        list_outer.pack(fill="both", expand=True)

        canvas = tk.Canvas(list_outer, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_outer, orient="vertical", command=canvas.yview)
        self._task_list_frame = tk.Frame(canvas, bg=BG)

        self._task_list_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self._task_list_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(
            int(-1*(e.delta/120)), "units"))

        self._empty_label = tk.Label(
            self._task_list_frame, text="No tasks yet.\nClick '+ New Task' to get started!",
            fg=SUBTEXT, bg=BG, font=("Georgia", 14), justify="center")

    # ── Refresh ──────────────────────────────────────────────
    def _refresh_list(self):
        for widget in self._task_list_frame.winfo_children():
            widget.destroy()

        tasks = self._get_filtered_sorted_tasks()

        if not tasks:
            self._empty_label = tk.Label(
                self._task_list_frame,
                text="No tasks match your filters.\nTry adjusting the filters or add a new task.",
                fg=SUBTEXT, bg=BG, font=("Georgia", 13), justify="center", pady=60)
            self._empty_label.grid(row=0, column=0, columnspan=2, pady=60)
        else:
            self._task_list_frame.columnconfigure(0, weight=1, uniform="col")
            self._task_list_frame.columnconfigure(1, weight=1, uniform="col")
            for i, task in enumerate(tasks):
                card = TaskCard(
                    self._task_list_frame, task,
                    on_edit=self._open_edit_task,
                    on_delete=self._delete_task,
                    on_toggle=self._toggle_task_done,
                )
                row, col = divmod(i, 2)
                card.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)

        self._update_stats()

    def _get_filtered_sorted_tasks(self) -> list[Task]:
        tasks = list(self._tasks)

        # Search filter
        query = self._search_var.get().strip().lower()
        if query:
            tasks = [t for t in tasks if
                     query in t.title.lower() or
                     query in t.description.lower() or
                     any(query in tag for tag in t.tags)]

        # Status filter
        sf = self._filter_status.get()
        if sf != "all":
            tasks = [t for t in tasks if t.status == sf]

        # Priority filter
        pf = self._filter_priority.get()
        if pf != "all":
            tasks = [t for t in tasks if t.priority == pf]

        # Category filter
        cf = self._filter_category.get()
        if cf != "all":
            tasks = [t for t in tasks if t.category == cf]

        # Sort
        sort_key = self._sort_var.get()
        priority_order = {"high": 0, "medium": 1, "low": 2}
        status_order = {"pending": 0, "in-progress": 1, "done": 2}

        if sort_key == "priority":
            tasks.sort(key=lambda t: priority_order.get(t.priority, 9))
        elif sort_key == "status":
            tasks.sort(key=lambda t: status_order.get(t.status, 9))
        elif sort_key == "due_date":
            tasks.sort(key=lambda t: t.due_date or "9999-99-99")
        elif sort_key == "created_at":
            tasks.sort(key=lambda t: t.created_at, reverse=True)

        return tasks

    def _update_stats(self):
        total = len(self._tasks)
        pending = sum(1 for t in self._tasks if t.status == "pending")
        done = sum(1 for t in self._tasks if t.status == "done")
        overdue = sum(1 for t in self._tasks if t.is_overdue())

        self._stat_labels["total"].config(text=str(total))
        self._stat_labels["pending"].config(text=str(pending), fg=WARNING if pending else TEXT)
        self._stat_labels["done"].config(text=str(done), fg=DONE_CLR if done else TEXT)
        self._stat_labels["overdue"].config(text=str(overdue), fg=DANGER if overdue else TEXT)

    # ── Task Actions ──────────────────────────────────────────
    def _open_new_task(self):
        TaskDialog(self, on_save=self._add_task)

    def _add_task(self, task: Task):
        self._tasks.append(task)
        self._save_tasks()
        self._refresh_list()

    def _open_edit_task(self, task: Task):
        TaskDialog(self, task=task, on_save=lambda _: self._after_edit())

    def _after_edit(self):
        self._save_tasks()
        self._refresh_list()

    def _delete_task(self, task: Task):
        if messagebox.askyesno("Delete Task",
                               f"Delete '{task.title}'?", parent=self):
            self._tasks = [t for t in self._tasks if t.task_id != task.task_id]
            self._save_tasks()
            self._refresh_list()

    def _toggle_task_done(self, task: Task):
        if task.status == "done":
            task.status = "pending"
            task.updated_at = datetime.now().isoformat()
        else:
            task.mark_done()
        self._save_tasks()
        self._refresh_list()

    def _export_txt(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile="tasks_export.txt",
        )
        if path:
            try:
                exported = self._file_handler.export_to_txt(self._tasks, path)
                messagebox.showinfo("Exported", f"Tasks exported to:\n{exported}")
            except IOError as e:
                messagebox.showerror("Export Error", str(e))

    # ── Holidays ─────────────────────────────────────────────
    def _fetch_holidays_async(self):
        thread = threading.Thread(target=self._fetch_holidays, daemon=True)
        thread.start()

    def _fetch_holidays(self):
        try:
            holidays = self._api.get_upcoming_holidays(country="DE", limit=5)
            self.after(0, self._display_holidays, holidays)
        except Exception as e:
            self.after(0, self._holiday_loading.config,
                       {"text": "Could not load holidays.", "fg": DANGER})

    def _display_holidays(self, holidays):
        for w in self._holiday_frame.winfo_children():
            w.destroy()

        if not holidays:
            tk.Label(self._holiday_frame, text="No upcoming holidays.",
                     fg=SUBTEXT, bg=SURFACE, font=FONT_SMALL).pack(anchor="w")
            return

        for h in holidays:
            row = tk.Frame(self._holiday_frame, bg=SURFACE)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=h["date"][5:], fg=ACCENT2, bg=SURFACE,
                     font=FONT_MONO, width=6, anchor="w").pack(side="left")
            name = h["name"][:24] + ("…" if len(h["name"]) > 24 else "")
            tk.Label(row, text=name, fg=TEXT, bg=SURFACE,
                     font=FONT_SMALL, anchor="w").pack(side="left", padx=(4, 0))


def launch():
    """Entry point to launch the GUI."""
    app = SmartTodoApp()
    app.mainloop()


if __name__ == "__main__":
    launch()