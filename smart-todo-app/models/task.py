"""
Task model representing a single to-do item.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import uuid


PRIORITY_LEVELS = ["low", "medium", "high"]
STATUS_OPTIONS = ["pending", "in-progress", "done"]
CATEGORY_OPTIONS = ["work", "personal", "study", "health", "shopping", "other"]


@dataclass
class Task:
    """Represents a single task in the Smart To-Do application."""

    title: str
    description: str = ""
    due_date: Optional[str] = None          # ISO format: "YYYY-MM-DD"
    due_time: Optional[str] = None          # "HH:MM"
    priority: str = "medium"
    category: str = "personal"
    status: str = "pending"
    tags: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> dict:
        """Serialize task to a dictionary for JSON storage."""
        return {
            "task_id": self.task_id,
            "title": self.title,
            "description": self.description,
            "due_date": self.due_date,
            "due_time": self.due_time,
            "priority": self.priority,
            "category": self.category,
            "status": self.status,
            "tags": self.tags,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Deserialize a task from a dictionary."""
        return cls(
            task_id=data.get("task_id", str(uuid.uuid4())),
            title=data.get("title", "Untitled"),
            description=data.get("description", ""),
            due_date=data.get("due_date"),
            due_time=data.get("due_time"),
            priority=data.get("priority", "medium"),
            category=data.get("category", "personal"),
            status=data.get("status", "pending"),
            tags=data.get("tags", []),
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
        )

    def mark_done(self):
        """Mark this task as completed."""
        self.status = "done"
        self.updated_at = datetime.now().isoformat()

    def is_overdue(self) -> bool:
        """Check if the task is past its due date and not done."""
        if not self.due_date or self.status == "done":
            return False
        try:
            due = datetime.strptime(self.due_date, "%Y-%m-%d").date()
            return due < datetime.now().date()
        except ValueError:
            return False

    def __repr__(self):
        return f"Task(id={self.task_id[:8]}, title='{self.title}', status='{self.status}')"