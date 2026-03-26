"""
Natural language parser for interpreting task input.
Extracts due dates, priorities, categories, and tags using regex.
"""

import re
from datetime import datetime, timedelta
from typing import Optional


# ── Regex patterns ──────────────────────────────────────────────
_DATE_PATTERNS = [
    # "on 2025-06-15" or "2025-06-15"
    (r"\bon\s+(\d{4}-\d{2}-\d{2})\b", "%Y-%m-%d"),
    # "on 15/06/2025" or "15/06/2025"
    (r"\bon\s+(\d{1,2}/\d{1,2}/\d{4})\b", "%d/%m/%Y"),
    # "on June 15" / "on Jun 15"
    (r"\bon\s+([A-Za-z]+ \d{1,2}(?:st|nd|rd|th)?)\b", None),
    # "on the 15th"
    (r"\bon\s+the\s+(\d{1,2})(?:st|nd|rd|th)?\b", None),
]

_RELATIVE_DATE_PATTERNS = [
    (r"\btoday\b", 0),
    (r"\btomorrow\b", 1),
    (r"\bday after tomorrow\b", 2),
    (r"\bin (\d+) days?\b", None),       # "in 3 days"
    (r"\bnext week\b", 7),
    (r"\bnext month\b", 30),
]

_TIME_PATTERN = re.compile(
    r"\bat\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", re.IGNORECASE
)

_PRIORITY_MAP = {
    r"\b(urgent|asap|high priority|critical|important)\b": "high",
    r"\b(low priority|not urgent|whenever|someday)\b": "low",
    r"\b(medium priority|normal)\b": "medium",
}

_CATEGORY_MAP = {
    r"\b(work|office|job|meeting|project|client|deadline)\b": "work",
    r"\b(study|learn|course|homework|assignment|exam|lecture|read)\b": "study",
    r"\b(gym|exercise|workout|run|health|doctor|medicine|sleep)\b": "health",
    r"\b(buy|shop|shopping|grocery|groceries|store|order)\b": "shopping",
    r"\b(personal|home|family|friend|social|birthday|anniversary)\b": "personal",
}

_TAG_PATTERN = re.compile(r"#(\w+)")


def parse_task_input(text: str) -> dict:
    """
    Parse natural language task description into structured fields.

    Extracts: title, due_date, due_time, priority, category, tags, description.

    Args:
        text: Raw user input string.

    Returns:
        Dictionary with extracted task fields.
    """
    if not text or not text.strip():
        return {}

    result = {
        "title": text.strip(),
        "due_date": None,
        "due_time": None,
        "priority": "medium",
        "category": "personal",
        "tags": [],
        "description": "",
    }

    working = text

    # ── Tags ────────────────────────────────────────────────────
    tags = _TAG_PATTERN.findall(working)
    result["tags"] = [t.lower() for t in tags]
    working = _TAG_PATTERN.sub("", working)

    # ── Priority ────────────────────────────────────────────────
    for pattern, level in _PRIORITY_MAP.items():
        if re.search(pattern, working, re.IGNORECASE):
            result["priority"] = level
            working = re.sub(pattern, "", working, flags=re.IGNORECASE)
            break

    # ── Category ────────────────────────────────────────────────
    for pattern, cat in _CATEGORY_MAP.items():
        if re.search(pattern, working, re.IGNORECASE):
            result["category"] = cat
            break

    # ── Time ────────────────────────────────────────────────────
    time_match = _TIME_PATTERN.search(working)
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2) or 0)
        meridiem = (time_match.group(3) or "").lower()
        if meridiem == "pm" and hour != 12:
            hour += 12
        elif meridiem == "am" and hour == 12:
            hour = 0
        result["due_time"] = f"{hour:02d}:{minute:02d}"
        working = working[:time_match.start()] + working[time_match.end():]

    # ── Relative dates ──────────────────────────────────────────
    found_date = False
    for pattern, delta in _RELATIVE_DATE_PATTERNS:
        m = re.search(pattern, working, re.IGNORECASE)
        if m:
            if delta is None:
                # "in N days"
                days = int(m.group(1))
                target = datetime.now() + timedelta(days=days)
            else:
                target = datetime.now() + timedelta(days=delta)
            result["due_date"] = target.strftime("%Y-%m-%d")
            working = working[:m.start()] + working[m.end():]
            found_date = True
            break

    # ── Absolute dates ──────────────────────────────────────────
    if not found_date:
        for pattern, fmt in _DATE_PATTERNS:
            m = re.search(pattern, working, re.IGNORECASE)
            if m:
                raw_date = m.group(1)
                parsed = _try_parse_date(raw_date, fmt)
                if parsed:
                    result["due_date"] = parsed
                    working = working[:m.start()] + working[m.end():]
                    found_date = True
                    break

    # ── Clean title ─────────────────────────────────────────────
    # Remove leftover connectors like "by", "before", "on"
    title = re.sub(r"\s+(by|before|on|at)\s*$", "", working.strip(), flags=re.IGNORECASE)
    title = re.sub(r"\s{2,}", " ", title).strip()
    result["title"] = title if title else text.strip()

    return result


def _try_parse_date(raw: str, fmt: Optional[str]) -> Optional[str]:
    """
    Attempt to parse a date string into ISO format YYYY-MM-DD.

    Args:
        raw: The raw date string extracted by regex.
        fmt: strptime format string, or None to try several formats.

    Returns:
        ISO date string or None if parsing fails.
    """
    now = datetime.now()

    if fmt:
        try:
            dt = datetime.strptime(raw, fmt)
            # If no year in format, assume current year
            if dt.year == 1900:
                dt = dt.replace(year=now.year)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            return None

    # Month name formats
    for trial_fmt in ["%B %d", "%b %d", "%B %dst", "%B %dnd", "%B %drd", "%B %dth"]:
        try:
            # Strip ordinal suffixes
            cleaned = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", raw)
            dt = datetime.strptime(cleaned, trial_fmt.replace("st", "").replace("nd", "").replace("rd", "").replace("th", ""))
            return dt.replace(year=now.year).strftime("%Y-%m-%d")
        except ValueError:
            continue

    # Day-only "the 15th"
    m = re.match(r"^(\d{1,2})$", raw)
    if m:
        day = int(m.group(1))
        try:
            dt = now.replace(day=day)
            if dt.date() < now.date():
                # Move to next month
                if now.month == 12:
                    dt = dt.replace(year=now.year + 1, month=1)
                else:
                    dt = dt.replace(month=now.month + 1)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            return None

    return None