import sqlite3
from pathlib import Path
from typing import List, Optional
from core.models import GroupState, GroupThread


DEFAULT_GROUPS = [
    GroupThread(
        group_id="grp_vol_1",
        name="TechFest Volunteering Core",
        app_name="WhatsApp",
        package_name="com.whatsapp",
        category="Event / Volunteering",
        last_active_day=0,
        passive_unread_count=142,
        cached_media_mb=184.5,
        state=GroupState.IDLE,
    ),
    GroupThread(
        group_id="grp_vol_2",
        name="Stage Logistics & Passes",
        app_name="WhatsApp",
        package_name="com.whatsapp",
        category="Event / Volunteering",
        last_active_day=0,
        passive_unread_count=89,
        cached_media_mb=96.2,
        state=GroupState.IDLE,
    ),
    GroupThread(
        group_id="grp_hack_1",
        name="Hackathon Pitch Desk",
        app_name="Discord",
        package_name="com.discord",
        category="Hackathon",
        last_active_day=1,
        passive_unread_count=64,
        cached_media_mb=52.0,
        state=GroupState.ACTIVE,
    ),
    GroupThread(
        group_id="grp_drive_1",
        name="Blood Donation Camp Volunteers",
        app_name="Telegram",
        package_name="org.telegram.messenger",
        category="Volunteering",
        last_active_day=0,
        passive_unread_count=210,
        cached_media_mb=312.8,
        state=GroupState.IDLE,
    ),
    GroupThread(
        group_id="grp_class_1",
        name="BTech Official Batch",
        app_name="WhatsApp",
        package_name="com.whatsapp",
        category="Academic",
        last_active_day=4,
        passive_unread_count=18,
        cached_media_mb=410.0,
        state=GroupState.ACTIVE,
    ),
    GroupThread(
        group_id="grp_fam_1",
        name="Home & Family",
        app_name="WhatsApp",
        package_name="com.whatsapp",
        category="Personal",
        last_active_day=2,
        passive_unread_count=7,
        cached_media_mb=620.4,
        state=GroupState.WHITELISTED,
    ),
]


class StateStorage:
    def __init__(self, db_path: str = "chat_cull_state.db") -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS groups (
                    group_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    app_name TEXT NOT NULL,
                    package_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    last_active_day INTEGER NOT NULL,
                    passive_unread_count INTEGER NOT NULL,
                    cached_media_mb REAL NOT NULL,
                    state TEXT NOT NULL,
                    last_prompted_day INTEGER
                )
                """
            )
            cur = conn.execute("SELECT value FROM meta WHERE key = 'current_day'")
            if cur.fetchone() is None:
                conn.execute("INSERT INTO meta (key, value) VALUES ('current_day', '5')")
                conn.execute("INSERT INTO meta (key, value) VALUES ('reclaimed_mb', '0.0')")
                self._seed_defaults(conn)

    def _seed_defaults(self, conn: sqlite3.Connection) -> None:
        for grp in DEFAULT_GROUPS:
            conn.execute(
                """
                INSERT OR REPLACE INTO groups (
                    group_id, name, app_name, package_name, category,
                    last_active_day, passive_unread_count, cached_media_mb,
                    state, last_prompted_day
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    grp.group_id,
                    grp.name,
                    grp.app_name,
                    grp.package_name,
                    grp.category,
                    grp.last_active_day,
                    grp.passive_unread_count,
                    grp.cached_media_mb,
                    grp.state.value,
                    grp.last_prompted_day,
                ),
            )

    def reset_all(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM groups")
            conn.execute("UPDATE meta SET value = '5' WHERE key = 'current_day'")
            conn.execute("UPDATE meta SET value = '0.0' WHERE key = 'reclaimed_mb'")
            self._seed_defaults(conn)

    def get_current_day(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT value FROM meta WHERE key = 'current_day'").fetchone()
            return int(row["value"]) if row else 5

    def set_current_day(self, day: int) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE meta SET value = ? WHERE key = 'current_day'", (str(day),))

    def get_reclaimed_mb(self) -> float:
        with self._connect() as conn:
            row = conn.execute("SELECT value FROM meta WHERE key = 'reclaimed_mb'").fetchone()
            return float(row["value"]) if row else 0.0

    def add_reclaimed_mb(self, mb: float) -> None:
        total = round(self.get_reclaimed_mb() + mb, 2)
        with self._connect() as conn:
            conn.execute("UPDATE meta SET value = ? WHERE key = 'reclaimed_mb'", (str(total),))

    def list_groups(self) -> List[GroupThread]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM groups ORDER BY app_name, name").fetchall()
            return [
                GroupThread(
                    group_id=row["group_id"],
                    name=row["name"],
                    app_name=row["app_name"],
                    package_name=row["package_name"],
                    category=row["category"],
                    last_active_day=row["last_active_day"],
                    passive_unread_count=row["passive_unread_count"],
                    cached_media_mb=row["cached_media_mb"],
                    state=GroupState(row["state"]),
                    last_prompted_day=row["last_prompted_day"],
                )
                for row in rows
            ]

    def get_group(self, group_id: str) -> Optional[GroupThread]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM groups WHERE group_id = ?", (group_id,)).fetchone()
            if not row:
                return None
            return GroupThread(
                group_id=row["group_id"],
                name=row["name"],
                app_name=row["app_name"],
                package_name=row["package_name"],
                category=row["category"],
                last_active_day=row["last_active_day"],
                passive_unread_count=row["passive_unread_count"],
                cached_media_mb=row["cached_media_mb"],
                state=GroupState(row["state"]),
                last_prompted_day=row["last_prompted_day"],
            )

    def save_group(self, grp: GroupThread) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE groups SET
                    last_active_day = ?,
                    passive_unread_count = ?,
                    cached_media_mb = ?,
                    state = ?,
                    last_prompted_day = ?
                WHERE group_id = ?
                """,
                (
                    grp.last_active_day,
                    grp.passive_unread_count,
                    grp.cached_media_mb,
                    grp.state.value,
                    grp.last_prompted_day,
                    grp.group_id,
                ),
            )
