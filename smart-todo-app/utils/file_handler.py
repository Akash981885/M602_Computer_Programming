"""
File handler for reading and writing tasks to a JSON file.
"""

import json
import os
from datetime import datetime
from models.task import Task


class FileHandler:
    """
    Manages persistent storage of tasks in a JSON file.
    Handles all file I/O with robust error handling.
    """

    def __init__(self, filepath: str = "data/tasks.json"):
        self.filepath = filepath
        self._ensure_directory()

    def _ensure_directory(self):
        """Create parent directory if it doesn't exist."""
        directory = os.path.dirname(self.filepath)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)

    def load_tasks(self) -> list[Task]:
        """
        Load all tasks from the JSON file.

        Returns:
            List of Task objects. Returns empty list if file doesn't exist.

        Raises:
            IOError: If the file exists but cannot be read.
            ValueError: If the file contains invalid JSON.
        """
        if not os.path.exists(self.filepath):
            return []

        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    return []
                data = json.loads(content)
        except PermissionError:
            raise IOError(f"Permission denied when reading '{self.filepath}'.")
        except json.JSONDecodeError as e:
            raise ValueError(f"Tasks file contains invalid JSON: {e}")
        except OSError as e:
            raise IOError(f"Could not read tasks file: {e}")

        if not isinstance(data, list):
            raise ValueError("Tasks file must contain a JSON array.")

        tasks = []
        for item in data:
            try:
                tasks.append(Task.from_dict(item))
            except Exception:
                # Skip malformed task entries
                continue

        return tasks

    def save_tasks(self, tasks: list[Task]) -> None:
        """
        Save all tasks to the JSON file.

        Args:
            tasks: List of Task objects to persist.

        Raises:
            IOError: If the file cannot be written.
        """
        try:
            data = [task.to_dict() for task in tasks]
            temp_path = self.filepath + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            # Atomic replace
            os.replace(temp_path, self.filepath)
        except PermissionError:
            raise IOError(f"Permission denied when writing to '{self.filepath}'.")
        except OSError as e:
            raise IOError(f"Could not save tasks file: {e}")

    def export_to_txt(self, tasks: list[Task], export_path: str = "data/tasks_export.txt") -> str:
        """
        Export tasks to a human-readable TXT file.

        Args:
            tasks: List of tasks to export.
            export_path: Path for the exported file.

        Returns:
            Absolute path of the created file.
        """
        self._ensure_directory()
        try:
            with open(export_path, "w", encoding="utf-8") as f:
                f.write("=" * 60 + "\n")
                f.write("  SMART TO-DO LIST — EXPORTED TASKS\n")
                f.write(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 60 + "\n\n")

                if not tasks:
                    f.write("No tasks found.\n")
                else:
                    for i, task in enumerate(tasks, 1):
                        f.write(f"[{i}] {task.title}\n")
                        f.write(f"    Status   : {task.status.upper()}\n")
                        f.write(f"    Priority : {task.priority}\n")
                        f.write(f"    Category : {task.category}\n")
                        if task.due_date:
                            due = task.due_date
                            if task.due_time:
                                due += f" {task.due_time}"
                            f.write(f"    Due      : {due}\n")
                        if task.description:
                            f.write(f"    Note     : {task.description}\n")
                        if task.tags:
                            f.write(f"    Tags     : {', '.join(task.tags)}\n")
                        overdue = " ⚠ OVERDUE" if task.is_overdue() else ""
                        f.write(f"    Created  : {task.created_at[:10]}{overdue}\n")
                        f.write("\n")

            return os.path.abspath(export_path)
        except OSError as e:
            raise IOError(f"Could not export tasks: {e}")