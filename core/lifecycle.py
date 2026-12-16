from typing import Dict, List, Optional
from core.models import GroupState, GroupThread
from core.storage import StateStorage


class LifecycleEngine:
    """
    Core ChatCull state machine for messaging groups.
    - Separates active user interaction from passive incoming messages.
    - Transitions groups to IDLE after `threshold_days` (default: 5).
    - Enforces at most 1 prompt per calendar day per group.
    """

    def __init__(self, storage: StateStorage, threshold_days: int = 5) -> None:
        self.storage = storage
        self.threshold_days = threshold_days
        self.sync_states()

    def sync_states(self) -> None:
        current_day = self.storage.get_current_day()
        for grp in self.storage.list_groups():
            if grp.state in (GroupState.WHITELISTED, GroupState.FREED):
                continue
            if grp.days_inactive(current_day) >= self.threshold_days:
                grp.state = GroupState.IDLE
            else:
                grp.state = GroupState.ACTIVE
            self.storage.save_group(grp)

    def advance_days(self, days: int = 1) -> int:
        new_day = self.storage.get_current_day() + max(1, days)
        self.storage.set_current_day(new_day)
        # Simulate passive incoming noise on active/idle groups without resetting user timer
        for grp in self.storage.list_groups():
            if grp.state != GroupState.FREED:
                grp.passive_unread_count += 12 * days
                grp.cached_media_mb = round(grp.cached_media_mb + (4.5 * days), 1)
                self.storage.save_group(grp)
        self.sync_states()
        return new_day

    def get_next_eligible_prompt(self) -> Optional[GroupThread]:
        """Returns the highest-footprint IDLE group that has NOT been prompted today."""
        current_day = self.storage.get_current_day()
        eligible = [
            grp
            for grp in self.storage.list_groups()
            if grp.can_prompt_today(current_day, self.threshold_days)
        ]
        if not eligible:
            return None
        eligible.sort(key=lambda g: (g.days_inactive(current_day), g.cached_media_mb), reverse=True)
        return eligible[0]

    def get_all_eligible_prompts(self) -> List[GroupThread]:
        current_day = self.storage.get_current_day()
        return [
            grp
            for grp in self.storage.list_groups()
            if grp.can_prompt_today(current_day, self.threshold_days)
        ]

    def dismiss_for_today(self, group_id: str) -> None:
        """Marks group prompted today so zero duplicate prompts occur until tomorrow."""
        grp = self.storage.get_group(group_id)
        if not grp:
            return
        grp.last_prompted_day = self.storage.get_current_day()
        self.storage.save_group(grp)

    def record_user_activity(self, group_id: str) -> None:
        """Resets 5-day inactivity countdown when user actively opens or replies."""
        grp = self.storage.get_group(group_id)
        if not grp or grp.state == GroupState.FREED:
            return
        grp.last_active_day = self.storage.get_current_day()
        grp.passive_unread_count = 0
        if grp.state != GroupState.WHITELISTED:
            grp.state = GroupState.ACTIVE
        self.storage.save_group(grp)

    def snooze_group(self, group_id: str) -> None:
        """Snoozes prompt for another 5 days."""
        grp = self.storage.get_group(group_id)
        if not grp:
            return
        current_day = self.storage.get_current_day()
        grp.last_active_day = current_day
        grp.last_prompted_day = current_day
        grp.state = GroupState.ACTIVE
        self.storage.save_group(grp)

    def whitelist_group(self, group_id: str) -> None:
        """Permanently exempts important family/class/core groups."""
        grp = self.storage.get_group(group_id)
        if not grp:
            return
        grp.state = GroupState.WHITELISTED
        self.storage.save_group(grp)

    def free_group(self, group_id: str) -> float:
        """Exits the group and reclaims cached media storage (C free() equivalent)."""
        grp = self.storage.get_group(group_id)
        if not grp or grp.state == GroupState.FREED:
            return 0.0
        freed_mb = grp.cached_media_mb
        grp.cached_media_mb = 0.0
        grp.passive_unread_count = 0
        grp.state = GroupState.FREED
        self.storage.save_group(grp)
        self.storage.add_reclaimed_mb(freed_mb)
        return freed_mb

    def get_summary_metrics(self) -> Dict[str, object]:
        current_day = self.storage.get_current_day()
        groups = self.storage.list_groups()
        idle_groups = [g for g in groups if g.state == GroupState.IDLE]
        idle_media = round(sum(g.cached_media_mb for g in idle_groups), 1)
        eligible_today = len(self.get_all_eligible_prompts())
        return {
            "current_day": current_day,
            "total_groups": len([g for g in groups if g.state != GroupState.FREED]),
            "idle_count": len(idle_groups),
            "idle_media_mb": idle_media,
            "eligible_today": eligible_today,
            "reclaimed_mb": self.storage.get_reclaimed_mb(),
        }
