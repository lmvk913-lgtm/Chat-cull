# Chat-cull
Smart group lifecycle manager for Android — detects inactive groups across WhatsApp, Telegram, Discord, and Slack after 5 days and prompts once daily to leave and free cached media.
# ChatCull

> **Smart Group Lifecycle Manager for Android — treat temporary messaging groups like dynamic memory: when you stop using them, `free()` them.**

---

## The Problem

Whenever you join a college fest, volunteering drive, hackathon, or short-term project, 2–3 temporary groups get created across WhatsApp, Telegram, or Discord. Once the event ends, those groups sit idle in your chat list forever—quietly hoarding cached media and cluttering your inbox like unfreed memory leaks.

**ChatCull** models an **Android OS-level lifecycle feature** (with a working Python GUI + CLI and optional ADB companion bridge) that detects passive inactivity across **WhatsApp, Telegram, Discord, and Slack** and helps you cleanly exit dead groups without spamming you.

---

## Core Design Principles

1. **Active vs. Passive Inactivity Detection (5-Day Timer)**
   - Incoming messages from other members do **not** reset your timer.
   - The 5-day countdown resets **only when you actively open, react, or send a message** in that group.
   - After **5 consecutive days** of zero user interaction, the group transitions from `ACTIVE` to `IDLE`.

2. **Anti-Spam Prompt Guard (Max 1 Prompt / Day)**
   - Once a group turns `IDLE`, ChatCull shows **at most one lightweight prompt per day**.
   - If you ignore or dismiss it, ChatCull stays completely silent for the rest of the day and queues a single gentle reminder for the next day.

3. **3-Tap Action Sheet**
   - **`Leave & Free Media (free())`**: Exits the inactive group and clears cached photos, videos, and files to reclaim storage.
   - **`Snooze (5 Days)`**: Resets the 5-day timer if an event or project got extended.
   - **`Whitelist (Always Keep)`**: Permanently protects family, core class, and important work groups from ever triggering prompts.

---

## Lifecycle State Machine

| State | Trigger Condition | System Behavior |
| :--- | :--- | :--- |
| **`ACTIVE`** | User interacted within the last 5 days | Tracks days since last user interaction |
| **`IDLE`** | 5+ days of zero user interaction | Eligible for **1 prompt per calendar day** |
| **`SNOOZED`** | User taps *Snooze (5 Days)* | Resets inactivity counter to `0` and returns to `ACTIVE` |
| **`WHITELISTED`** | User taps *Always Keep* | Permanently excluded from inactivity checks |
| **`FREED`** | User taps *Leave & Free Media* | Group exited and local cached media purged |

---

## Project Architecture

```text
chat-cull/
├── core/
│   ├── models.py        # Data structures for groups, states, and prompt rules
│   ├── storage.py       # Local SQLite persistence for timers and whitelist rules
│   ├── lifecycle.py     # 5-day inactivity engine & 1-prompt/day anti-spam gate
│   └── adb_bridge.py    # Android ADB bridge for package checks & media footprint
├── ui/
│   └── dashboard.py     # CustomTkinter OS-feature simulator & action-sheet UI
├── main.py              # CLI & GUI entry point
├── requirements.txt
└── LICENSE
```

---

## Quick Start

### 1. Clone & Install
```bash
git clone https://github.com/lmvk913-lgtm/chat-cull.git
cd chat-cull
pip install -r requirements.txt
```

### 2. Run Interactive OS-Feature Dashboard (GUI)
```bash
python main.py
```
- Click **`+1 Day (Advance Clock)`** to simulate time passing and verify both the **5-day idle threshold** and the **1-prompt-per-day anti-spam lock**.
- Click **`Simulate Reply`** on any group to test active interaction timer resets.
- Click **`Check Daily Prompt`** to open the 3-tap action sheet.

### 3. Run Headless CLI Mode
```bash
python main.py --cli
```
Optional flags:
- `--advance-days 5` — Fast-forward the simulation clock by N days before evaluating groups.
- `--reset-db` — Reset the local SQLite database back to default sample groups.

---

## Live Android ADB Integration (Optional)

Connect an Android phone with **USB Debugging** enabled to inspect installed messaging packages (`com.whatsapp`, `org.telegram.messenger`, `com.discord`, `com.Slack`) and read real `/sdcard/Android/media` cache footprints:

```bash
adb devices
python main.py
```
If no physical device is connected, ChatCull automatically runs in **OS Feature Prototype Mode**.

---

## License

Licensed under the [MIT License](LICENSE).
