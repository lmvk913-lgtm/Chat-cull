import customtkinter as ctk
from tkinter import messagebox
from core.adb_bridge import AndroidAdbBridge
from core.lifecycle import LifecycleEngine
from core.models import GroupState, GroupThread


STATE_COLORS = {
    GroupState.ACTIVE: ("#1E3A2F", "#34D399"),
    GroupState.IDLE: ("#3F1D18", "#FF4D2D"),
    GroupState.WHITELISTED: ("#1E293B", "#60A5FA"),
    GroupState.FREED: ("#27272A", "#A1A1AA"),
}


class ChatCullDashboard(ctk.CTk):
    def __init__(self, engine: LifecycleEngine, adb_bridge: AndroidAdbBridge) -> None:
        super().__init__()
        self.engine = engine
        self.adb_bridge = adb_bridge
        self.device_status = self.adb_bridge.inspect_device()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("ChatCull — Smart Group Lifecycle Manager")
        self.geometry("980x680")
        self.minsize(880, 600)

        self._build_layout()
        self.refresh_ui(auto_popup=True)

    def _build_layout(self) -> None:
        # Top Header Bar
        header = ctk.CTkFrame(self, corner_radius=12)
        header.pack(fill="x", padx=16, pady=(16, 8))

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left", padx=16, pady=12)

        ctk.CTkLabel(
            title_box,
            text="chatcull  •  Smart Group Lifecycle Manager",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(anchor="w")

        mode_text = (
            f"ADB Connected: {self.device_status.device_serial}"
            if self.device_status.connected
            else "OS Feature Prototype Mode (5-Day Idle Rule • Max 1 Prompt/Day)"
        )
        ctk.CTkLabel(
            title_box,
            text=mode_text,
            text_color="#94A3B8",
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w")

        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right", padx=16, pady=12)

        ctk.CTkButton(
            controls,
            text="+1 Day (Advance Clock)",
            width=165,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=self._on_advance_day,
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            controls,
            text="Check Daily Prompt",
            width=145,
            fg_color="#FF4D2D",
            hover_color="#E03B1E",
            command=lambda: self._trigger_daily_prompt(manual=True),
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            controls,
            text="Reset Demo",
            width=100,
            fg_color="#334155",
            hover_color="#475569",
            command=self._on_reset_demo,
        ).pack(side="left", padx=6)

        # Metrics Strip
        self.metrics_frame = ctk.CTkFrame(self, corner_radius=12)
        self.metrics_frame.pack(fill="x", padx=16, pady=6)

        self.metric_labels = {}
        metric_specs = [
            ("day", "Simulation Clock"),
            ("idle", "Idle Groups (5d+)"),
            ("bloat", "Reclaimable Media"),
            ("queue", "Prompts Left Today"),
            ("freed", "Total Memory Freed"),
        ]
        for idx, (key, caption) in enumerate(metric_specs):
            card = ctk.CTkFrame(self.metrics_frame, fg_color="#1E293B", corner_radius=10)
            card.grid(row=0, column=idx, sticky="nsew", padx=8, pady=10)
            self.metrics_frame.grid_columnconfigure(idx, weight=1)

            val_lbl = ctk.CTkLabel(
                card, text="--", font=ctk.CTkFont(size=18, weight="bold")
            )
            val_lbl.pack(pady=(10, 2))
            ctk.CTkLabel(
                card, text=caption, text_color="#94A3B8", font=ctk.CTkFont(size=11)
            ).pack(pady=(0, 10))
            self.metric_labels[key] = val_lbl

        # Scrollable Group List
        self.scroll_list = ctk.CTkScrollableFrame(
            self, label_text="Tracked Messaging Groups (WhatsApp • Telegram • Discord • Slack)"
        )
        self.scroll_list.pack(fill="both", expand=True, padx=16, pady=(6, 16))

    def refresh_ui(self, auto_popup: bool = False) -> None:
        metrics = self.engine.get_summary_metrics()
        self.metric_labels["day"].configure(text=f"Day {metrics['current_day']}")
        self.metric_labels["idle"].configure(text=str(metrics["idle_count"]))
        self.metric_labels["bloat"].configure(text=f"{metrics['idle_media_mb']} MB")
        self.metric_labels["queue"].configure(text=f"{metrics['eligible_today']} / 1 max")
        self.metric_labels["freed"].configure(text=f"{metrics['reclaimed_mb']} MB")

        for child in self.scroll_list.winfo_children():
            child.destroy()

        current_day = self.engine.storage.get_current_day()
        for grp in self.engine.storage.list_groups():
            self._render_group_row(grp, current_day)

        if auto_popup:
            self.after(250, lambda: self._trigger_daily_prompt(manual=False))

    def _render_group_row(self, grp: GroupThread, current_day: int) -> None:
        row = ctk.CTkFrame(self.scroll_list, corner_radius=10, fg_color="#18181B")
        row.pack(fill="x", padx=6, pady=5)

        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", padx=14, pady=10)

        title_line = f"[{grp.app_name}]  {grp.name}"
        ctk.CTkLabel(
            left, text=title_line, font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w")

        inactive_days = grp.days_inactive(current_day)
        prompt_note = (
            " • Prompted today (locked until tomorrow)"
            if grp.last_prompted_day == current_day and grp.state == GroupState.IDLE
            else ""
        )
        sub_text = (
            f"Category: {grp.category}  |  Your Inactivity: {inactive_days}d  |  "
            f"Unread Noise: {grp.passive_unread_count}  |  Media: {grp.cached_media_mb} MB{prompt_note}"
        )
        ctk.CTkLabel(
            left, text=sub_text, text_color="#A1A1AA", font=ctk.CTkFont(size=11)
        ).pack(anchor="w", pady=(2, 0))

        right = ctk.CTkFrame(row, fg_color="transparent")
        right.pack(side="right", padx=14, pady=10)

        bg_col, fg_col = STATE_COLORS[grp.state]
        badge = ctk.CTkLabel(
            right,
            text=grp.state.value,
            fg_color=bg_col,
            text_color=fg_col,
            corner_radius=6,
            width=95,
            font=ctk.CTkFont(size=11, weight="bold"),
        )
        badge.pack(side="left", padx=6)

        if grp.state != GroupState.FREED:
            ctk.CTkButton(
                right,
                text="Simulate Reply",
                width=110,
                height=28,
                fg_color="#27272A",
                hover_color="#3F3F46",
                command=lambda gid=grp.group_id: self._on_simulate_reply(gid),
            ).pack(side="left", padx=4)

            ctk.CTkButton(
                right,
                text="free()",
                width=70,
                height=28,
                fg_color="#FF4D2D",
                hover_color="#E03B1E",
                command=lambda gid=grp.group_id: self._on_free_now(gid),
            ).pack(side="left", padx=4)

    def _on_advance_day(self) -> None:
        self.engine.advance_days(1)
        self.refresh_ui(auto_popup=True)

    def _on_simulate_reply(self, group_id: str) -> None:
        self.engine.record_user_activity(group_id)
        self.refresh_ui(auto_popup=False)

    def _on_free_now(self, group_id: str) -> None:
        freed = self.engine.free_group(group_id)
        if self.device_status.connected:
            grp = self.engine.storage.get_group(group_id)
            if grp:
                self.adb_bridge.clear_app_cache_via_adb(
                    self.device_status.device_serial, grp.package_name
                )
        self.refresh_ui(auto_popup=False)
        messagebox.showinfo("Memory Freed", f"Left group and reclaimed {freed} MB cached media.")

    def _on_reset_demo(self) -> None:
        self.engine.storage.reset_all()
        self.engine.sync_states()
        self.refresh_ui(auto_popup=True)

    def _trigger_daily_prompt(self, manual: bool = False) -> None:
        candidate = self.engine.get_next_eligible_prompt()
        if not candidate:
            if manual:
                messagebox.showinfo(
                    "Anti-Spam Guard Active",
                    "No unprompted IDLE groups left for today.\n"
                    "Dismissed prompts stay silent until tomorrow (Max 1 prompt/day).",
                )
            return
        self._open_action_sheet(candidate)

    def _open_action_sheet(self, grp: GroupThread) -> None:
        current_day = self.engine.storage.get_current_day()
        popup = ctk.CTkToplevel(self)
        popup.title("ChatCull — Unused Group Detected")
        popup.geometry("460x295")
        popup.resizable(False, False)
        popup.grab_set()

        # Closing via window 'X' counts as dismissing for today (no repeat spam today)
        def on_dismiss() -> None:
            self.engine.dismiss_for_today(grp.group_id)
            popup.destroy()
            self.refresh_ui(auto_popup=False)

        popup.protocol("WM_DELETE_WINDOW", on_dismiss)

        ctk.CTkLabel(
            popup,
            text=f"Still using \"{grp.name}\"?",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).pack(padx=20, pady=(18, 6), anchor="w")

        desc = (
            f"App: {grp.app_name}  •  Inactive for {grp.days_inactive(current_day)} days\n"
            f"Holding {grp.cached_media_mb} MB of cached media ({grp.passive_unread_count} unread messages).\n"
            "If you ignore this, ChatCull won't bother you again until tomorrow."
        )
        ctk.CTkLabel(
            popup,
            text=desc,
            justify="left",
            text_color="#CBD5E1",
            font=ctk.CTkFont(size=12),
        ).pack(padx=20, pady=(0, 16), anchor="w")

        def choose_leave() -> None:
            freed = self.engine.free_group(grp.group_id)
            popup.destroy()
            self.refresh_ui(auto_popup=False)
            messagebox.showinfo(
                "Group Freed", f"Exited '{grp.name}' and freed {freed} MB."
            )

        def choose_snooze() -> None:
            self.engine.snooze_group(grp.group_id)
            popup.destroy()
            self.refresh_ui(auto_popup=False)

        def choose_whitelist() -> None:
            self.engine.whitelist_group(grp.group_id)
            popup.destroy()
            self.refresh_ui(auto_popup=False)

        ctk.CTkButton(
            popup,
            text=f"Leave & Free Media ({grp.cached_media_mb} MB)",
            fg_color="#FF4D2D",
            hover_color="#E03B1E",
            height=36,
            command=choose_leave,
        ).pack(fill="x", padx=20, pady=4)

        ctk.CTkButton(
            popup,
            text="Snooze for 5 Days",
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            height=34,
            command=choose_snooze,
        ).pack(fill="x", padx=20, pady=4)

        row_bottom = ctk.CTkFrame(popup, fg_color="transparent")
        row_bottom.pack(fill="x", padx=20, pady=(4, 14))

        ctk.CTkButton(
            row_bottom,
            text="Whitelist (Always Keep)",
            fg_color="#1E293B",
            hover_color="#334155",
            command=choose_whitelist,
        ).pack(side="left", expand=True, fill="x", padx=(0, 4))

        ctk.CTkButton(
            row_bottom,
            text="Ignore Today",
            fg_color="#27272A",
            hover_color="#3F3F46",
            command=on_dismiss,
        ).pack(side="right", expand=True, fill="x", padx=(4, 0))
