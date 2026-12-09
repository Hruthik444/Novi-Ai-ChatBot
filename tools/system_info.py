"""Safe system information inspection tool."""

import os
import platform
import sys
from datetime import datetime


def get_system_info() -> str:
    """Return non-sensitive system and environment information."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    os_name = platform.system()
    os_release = platform.release()
    os_version = platform.version()
    architecture = platform.machine()
    python_ver = sys.version.split()[0]
    cpu_count = os.cpu_count() or "Unknown"

    info_lines = [
        f"Timestamp: {now}",
        f"Operating System: {os_name} {os_release} ({architecture})",
        f"OS Version: {os_version}",
        f"Python Version: {python_ver}",
        f"Logical CPU Cores: {cpu_count}",
        f"Workspace Directory: {os.getcwd()}",
    ]
    return "\n".join(info_lines)


def get_current_time(timezone_name: str = "local") -> str:
    """Return the current local time and date."""
    now = datetime.now()
    return f"Current date and time: {now.strftime('%A, %B %d, %Y - %I:%M:%S %p')} ({timezone_name})"
