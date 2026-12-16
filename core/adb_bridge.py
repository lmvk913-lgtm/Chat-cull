import shutil
import subprocess
from dataclasses import dataclass
from typing import Dict, List
from core.models import SUPPORTED_APPS


@dataclass
class AdbDeviceStatus:
    connected: bool
    device_serial: str
    installed_packages: List[str]
    media_usage_mb: Dict[str, float]


class AndroidAdbBridge:
    """
    Lightweight Android ADB bridge to detect connected devices, verify installed
    messaging packages, and query real /sdcard/Android/media footprints.
    """

    def __init__(self) -> None:
        self.adb_bin = shutil.which("adb")

    def _run(self, args: List[str], timeout: int = 5) -> str:
        if not self.adb_bin:
            return ""
        try:
            proc = subprocess.run(
                [self.adb_bin] + args,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return proc.stdout.strip()
        except (subprocess.SubprocessError, OSError):
            return ""

    def inspect_device(self) -> AdbDeviceStatus:
        if not self.adb_bin:
            return AdbDeviceStatus(False, "SIMULATION_MODE", [], {})

        raw_devices = self._run(["devices"])
        lines = [
            line.split("\t")[0]
            for line in raw_devices.splitlines()[1:]
            if "\tdevice" in line
        ]
        if not lines:
            return AdbDeviceStatus(False, "SIMULATION_MODE", [], {})

        serial = lines[0]
        pkg_dump = self._run(["-s", serial, "shell", "pm", "list", "packages"])
        installed = []
        media_mb: Dict[str, float] = {}

        for app_label, pkg in SUPPORTED_APPS.items():
            if f"package:{pkg}" in pkg_dump:
                installed.append(app_label)
                du_out = self._run(
                    ["-s", serial, "shell", "du", "-sm", f"/sdcard/Android/media/{pkg}"]
                )
                try:
                    size_val = float(du_out.split()[0])
                except (ValueError, IndexError):
                    size_val = 0.0
                media_mb[app_label] = size_val

        return AdbDeviceStatus(
            connected=True,
            device_serial=serial,
            installed_packages=installed,
            media_usage_mb=media_mb,
        )

    def clear_app_cache_via_adb(self, serial: str, package_name: str) -> bool:
        """Invokes non-root cache trim hook when an Android device is connected."""
        if not self.adb_bin or serial == "SIMULATION_MODE":
            return False
        out = self._run(["-s", serial, "shell", "pm", "trim-caches", "512M"])
        return "Error" not in out
