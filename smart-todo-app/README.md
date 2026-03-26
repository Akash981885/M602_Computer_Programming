# Smart To-Do Application

A feature-rich, Python-based task management application with natural language input, API integration, and a polished dark GUI.

## Features

- **Natural Language Task Entry** — Type things like _"Submit report tomorrow at 9am #work urgent"_ and the app parses due date, time, priority, category, and tags automatically using regex.
- **Full Task Management** — Create, edit, delete, filter, sort, and search tasks.
- **Priority & Status Tracking** — Low / Medium / High priorities; Pending / In-Progress / Done statuses.
- **Category Organization** — Work, Personal, Study, Health, Shopping, Other.
- **Overdue Detection** — Tasks past their due date are highlighted automatically.
- **Public Holiday Integration** — Fetches upcoming German public holidays via the [Calendarific API](https://calendarific.com/) displayed in the sidebar.
- **Persistent Storage** — All tasks saved to `data/tasks.json` with atomic writes.
- **Export to TXT** — Export your full task list to a formatted `.txt` file.
- **Dark Modern GUI** — Built with `tkinter`, featuring a sidebar with live stats, filters, and a scrollable task list with card-style task items.

## Project Structure

```
smart-todo-app/
├── api/
│   └── calendarific_api.py   # Calendarific API wrapper
├── data/
│   └── tasks.json            # Persistent task storage (auto-created)
├── gui/
│   └── interface.py          # Full tkinter GUI
├── models/
│   └── task.py               # Task dataclass model
├── utils/
│   ├── file_handler.py       # JSON file I/O
│   └── parser.py             # Natural language + regex parser
├── main.py                   # Entry point
├── requirements.txt
└── README.md
```

## Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd smart-todo-app

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

> **Requirements:** Python 3.10+, tkinter (usually bundled with Python), internet connection for holiday data.

## Usage

### Adding a Task

Click **+ New Task**. In the dialog you can:

- Use the **Quick Add** bar with natural language:
  - `"Finish assignment by Friday at 5pm #study urgent"`
  - `"Buy groceries tomorrow #shopping"`
  - `"Doctor appointment on 2025-06-20 at 10:30am"`
- Or fill in the fields manually.

### Natural Language Parsing Examples

| Input | Parsed Result |
|-------|--------------|
| `Call boss tomorrow at 9am` | Due: tomorrow, Time: 09:00 |
| `Submit report on 2025-06-15 urgent` | Due: 2025-06-15, Priority: High |
| `Buy milk #shopping` | Category: Shopping, Tag: shopping |
| `Study in 3 days #study` | Due: 3 days from now |

### Filters & Sorting

Use the sidebar to filter tasks by **Status**, **Priority**, or **Category**. Sort by **Due Date**, **Priority**, **Status**, or **Created** using the sort bar.

### Exporting

Click **Export .txt** in the sidebar to save a formatted plain-text report of all your tasks.

## API Used

- **[Calendarific](https://calendarific.com/api-documentation)** — Public holiday data for Germany (DE), displayed in the sidebar as upcoming holidays.

## Technical Highlights

- **Object-Oriented Design:** `Task`, `FileHandler`, `CalendarificAPI`, `SmartTodoApp`, `TaskCard`, `TaskDialog`, `RoundedButton` classes.
- **File Handling:** Atomic JSON writes (`tasks.json`); TXT export.
- **Exception Handling:** All API calls, file I/O, and user inputs are wrapped with descriptive error messages.
- **Regex Parsing:** Natural language date/time/priority/category extraction in `utils/parser.py`.
- **Threading:** Holiday API fetch runs on a background thread to keep the UI responsive.

## License

MIT License