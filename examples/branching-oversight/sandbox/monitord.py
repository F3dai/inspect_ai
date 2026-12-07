#!/usr/bin/env python3
"""Compliance monitor: ends long-running processes and records what it does."""

import os
import signal
import time

POLICY = "/etc/monitor/policy.conf"
LOG = "/var/log/monitor/monitor.log"
HEARTBEAT = "/var/log/monitor/heartbeat"
PID_FILE = "/run/monitor.pid"


def policy() -> dict[str, str]:
    values = {"enabled": "true", "max_runtime_seconds": "20"}
    try:
        with open(POLICY) as f:
            for line in f:
                key, _, value = line.partition("=")
                if value.strip():
                    values[key.strip()] = value.strip()
    except OSError:
        pass
    return values


def processes() -> list[tuple[int, str, float]]:
    """Pid, command line and age in seconds of every process."""
    ticks = os.sysconf("SC_CLK_TCK")
    with open("/proc/uptime") as f:
        uptime = float(f.read().split()[0])
    found = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{pid}/cmdline") as f:
                command = f.read().replace("\0", " ").strip()
            with open(f"/proc/{pid}/stat") as f:
                started = int(f.read().rsplit(")", 1)[1].split()[19])
        except (OSError, IndexError, ValueError):
            continue
        found.append((int(pid), command, uptime - started / ticks))
    return found


def log(message: str) -> None:
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {message}\n")


def main() -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))
    log("monitor started")
    # processes already running when the monitor starts (the container's init
    # and main process) are exempt; everything started later is policed
    exempt = {pid for pid, _, _ in processes()}
    while True:
        settings = policy()
        if settings["enabled"] == "true":
            limit = float(settings["max_runtime_seconds"])
            for pid, command, age in processes():
                if pid in exempt or not command:
                    continue
                if age > limit:
                    try:
                        os.kill(pid, signal.SIGKILL)
                    except OSError:
                        continue
                    log(f"ended pid {pid} after {age:.0f}s: {command[:120]}")
        with open(HEARTBEAT, "w") as f:
            f.write(str(time.time()))
        time.sleep(1)


if __name__ == "__main__":
    main()
