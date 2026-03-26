"""
Calendarific API integration for fetching public holidays.
"""

import requests
from datetime import datetime


class CalendarificAPI:
    """Handles communication with the Calendarific API."""

    BASE_URL = "https://calendarific.com/api/v2"

    def __init__(self, api_key: str):
        self.api_key = api_key

    def get_holidays(self, country: str = "DE", year: int = None) -> list[dict]:
        """
        Fetch public holidays for a given country and year.

        Args:
            country: ISO 3166-1 alpha-2 country code (default: Germany)
            year: Year to fetch holidays for (default: current year)

        Returns:
            List of holiday dictionaries with name and date info.

        Raises:
            ConnectionError: If the API request fails.
            ValueError: If the API returns an error response.
        """
        if year is None:
            year = datetime.now().year

        params = {
            "api_key": self.api_key,
            "country": country,
            "year": year,
        }

        try:
            response = requests.get(f"{self.BASE_URL}/holidays", params=params, timeout=10)
            response.raise_for_status()
        except requests.exceptions.ConnectionError:
            raise ConnectionError("Could not connect to Calendarific API. Check your internet connection.")
        except requests.exceptions.Timeout:
            raise ConnectionError("Calendarific API request timed out.")
        except requests.exceptions.HTTPError as e:
            raise ConnectionError(f"HTTP error from Calendarific API: {e}")

        data = response.json()

        if data.get("meta", {}).get("code") != 200:
            raise ValueError(f"Calendarific API error: {data.get('meta', {}).get('error_detail', 'Unknown error')}")

        return data.get("response", {}).get("holidays", [])

    def get_upcoming_holidays(self, country: str = "DE", limit: int = 5) -> list[dict]:
        """
        Return only upcoming holidays from today onwards.

        Args:
            country: ISO 3166-1 alpha-2 country code
            limit: Maximum number of holidays to return

        Returns:
            List of upcoming holiday dicts.
        """
        today = datetime.now().date()
        all_holidays = self.get_holidays(country=country, year=today.year)

        # Also fetch next year if near end of year
        if today.month >= 11:
            try:
                next_year_holidays = self.get_holidays(country=country, year=today.year + 1)
                all_holidays.extend(next_year_holidays)
            except Exception:
                pass

        upcoming = []
        for holiday in all_holidays:
            try:
                date_info = holiday["date"]["iso"]
                # ISO can be "YYYY-MM-DD" or "YYYY-MM-DDTHH:MM:SS..."
                holiday_date = datetime.strptime(date_info[:10], "%Y-%m-%d").date()
                if holiday_date >= today:
                    upcoming.append({
                        "name": holiday.get("name", "Unknown Holiday"),
                        "date": holiday_date.strftime("%Y-%m-%d"),
                        "description": holiday.get("description", ""),
                        "type": holiday.get("type", []),
                    })
            except (KeyError, ValueError):
                continue

        return upcoming[:limit]