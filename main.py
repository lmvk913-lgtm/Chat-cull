import argparse
from core.adb_bridge import AndroidAdbBridge
from core.lifecycle import LifecycleEngine
from core.storage import StateStorage


def run_cli(engine: LifecycleEngine, adb_bridge: AndroidAdbBridge) -> None:
    status = adb_bridge.inspect_device()
    metrics = engine.get_summary_metrics()
    current_day = metrics["current_day"]

    print("\n=== ChatCull — Smart Group Lifecycle Manager (CLI) ===")
    print(f"Mode           : {'ADB (' + status.device_serial + ')' if status.connected else 'OS Simulation Mode'}")
    print(f"Current Day    : Day {current_day}")
    print(f"Idle Groups    : {metrics['idle_count']} ({metrics['idle_media_mb']} MB reclaimable)")
    print(f"Total Freed    : {metrics['reclaimed_mb']} MB\n")

    print(f"{'APP':<10} | {'GROUP NAME':<30} | {'INACTIVE':<8} | {'MEDIA':<9} | {'STATE'}")
    print("-" * 78)
    for grp in engine.storage.list_groups():
        print(
            f"{grp.app_name:<10} | {grp.name:<30} | "
            f"{grp.days_inactive(current_day):>5}d   | {grp.cached_media_mb:>6.1f} MB | {grp.state.value}"
        )

    candidate = engine.get_next_eligible_prompt()
    if not candidate:
        print("\n[Anti-Spam Guard] No eligible unprompted IDLE group for today.")
        return

    print(f"\n[Daily Single Prompt] Still using '{candidate.name}' ({candidate.app_name})?")
    print("  [1] Leave & Free Media (free())")
    print("  [2] Snooze for 5 Days")
    print("  [3] Whitelist (Always Keep)")
    print("  [4] Ignore for Today (Silence until tomorrow)")

    choice = input("\nSelect option (1-4): ").strip()
    if choice == "1":
        freed = engine.free_group(candidate.group_id)
        print(f"Freed '{candidate.name}' — {freed} MB reclaimed.")
    elif choice == "2":
        engine.snooze_group(candidate.group_id)
        print(f"Snoozed '{candidate.name}' for 5 days.")
    elif choice == "3":
        engine.whitelist_group(candidate.group_id)
        print(f"Whitelisted '{candidate.name}' permanently.")
    else:
        engine.dismiss_for_today(candidate.group_id)
        print("Dismissed for today. Will remind once tomorrow if still inactive.")


def main() -> None:
    parser = argparse.ArgumentParser(description="ChatCull — Smart Group Lifecycle Manager")
    parser.add_argument("--cli", action="store_true", help="Run in headless terminal CLI mode")
    parser.add_argument("--advance-days", type=int, default=0, help="Advance simulation clock by N days")
    parser.add_argument("--reset-db", action="store_true", help="Reset SQLite state to defaults")
    args = parser.parse_args()

    storage = StateStorage()
    if args.reset_db:
        storage.reset_all()

    engine = LifecycleEngine(storage=storage, threshold_days=5)
    if args.advance_days > 0:
        engine.advance_days(args.advance_days)

    adb_bridge = AndroidAdbBridge()

    if args.cli:
        run_cli(engine, adb_bridge)
    else:
        from ui.dashboard import ChatCullDashboard

        app = ChatCullDashboard(engine=engine, adb_bridge=adb_bridge)
        app.mainloop()


if __name__ == "__main__":
    main()
