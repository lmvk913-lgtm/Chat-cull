from dataclasses import dataclass
from enum import Enum
from typing import Optional


class GroupState(str, Enum):
    ACTIVE = "ACTIVE"
    IDLE = "IDLE"
    WHITELISTED = "WHITELISTED"
    FREED = "FREED"


SUPPORTED_APPS = {
    "WhatsApp": "com.whatsapp",
    "Telegram": "org.telegram.messenger",
    "Discord": "com.discord",
    "Slack": "com.Slack",
}


@dataclass
class GroupThread:
    group_id: str
    name: str
    app_name: str
    package_name: str
    category: str
    last_active_day: int
    passive_unread_count: int
    cached_media_mb: float
    state: GroupState = GroupState.ACTIVE
    last_prompted_day: Optional[int] = None

    def days_inactive(self, current_day: int) -> int:
        return max(0, current_day - self.last_active_day)

    def can_prompt_today(self, current_day: int, threshold_days: int = 5) -> bool:
        """Enforces 5-day user inactivity AND max 1 prompt per calendar day."""
        if self.state in (GroupState.WHITELISTED, GroupState.FREED):
            return False
        if self.days_inactive(current_day) < threshold_days:
            return False
        if self.last_prompted_day is not None and self.last_prompted_day >= current_day:
            return False
        return True
