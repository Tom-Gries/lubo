#!/usr/bin/env python3
"""Check LuBo's displayed chat and persistent receive cursor over PySerial."""

import argparse
from dataclasses import dataclass
import math
import re
import sys
import time


CACHE_QUIET_SECONDS = 6.0
PATTERNS = {
    "loaded": re.compile(r"Chat cache loaded: count=(\d+), cursor=(\d+)"),
    "commit": re.compile(r"Chat cache committed: count=(\d+), cursor=(\d+), bytes=(\d+)"),
    "miss": re.compile(r"Chat cache miss: (absent|size-or-type|read|format|scope|cursor|packet|duplicate)"),
    "skip": re.compile(r"Chat cache skipped: code=(\d+), failures=(\d+)"),
    "get": re.compile(r"Chat API first GET: after=(\d+), count=(\d+), HTTP=(-?\d+)"),
    "state": re.compile(r"Chat API state: (\d+), free heap: (\d+)"),
    "http": re.compile(r"Chat API request failed: HTTP (-?\d+)"),
    "frame": re.compile(r"Display frame: screen=(\d+), networks=(\d+), full=([01]), busy=([01])"),
    "complete": re.compile(r"Display frame completed: screen=(\d+)"),
    "busy": re.compile(r"Display (?:busy timeout: reset and full refresh\.|still busy: frame remains pending\.)"),
}
CRASH_MARKERS = (
    "Guru Meditation",
    "Stack canary",
    "Brownout",
    "assert failed:",
    "abort() was called",
    "CORRUPTED HEAP",
    "Task watchdog got triggered",
)


class DeviceFailure(Exception):
    pass


class EmptyChat(Exception):
    pass


@dataclass
class Boot:
    number: int
    started: float
    loaded_count: int = 0
    loaded_cursor: int | None = None
    durable_cursor: int = 0
    first_frame: int | None = None
    chat_frame_at: float | None = None
    ready_at: float | None = None
    first_get_after: int | None = None
    first_get_count: int | None = None
    first_get_http: int | None = None
    last_commit_at: float | None = None
    resets_seen: int = 0

    def observe(self, line: str) -> None:
        now = time.monotonic()
        if any(marker in line for marker in CRASH_MARKERS):
            raise DeviceFailure(f"Boot {self.number}: ESP meldet einen Absturz oder Watchdogfehler.")
        if re.match(r"^rst:0x[0-9a-fA-F]+", line):
            self.resets_seen += 1
            if self.resets_seen > 1:
                raise DeviceFailure(f"Boot {self.number}: ESP ist unerwartet erneut gestartet.")
            return
        for kind, pattern in PATTERNS.items():
            match = pattern.fullmatch(line)
            if match is None:
                continue
            # Only these fixed diagnostics with numeric values reach the console.
            print(f"  {line}", flush=True)
            if kind == "loaded":
                self.loaded_count, self.loaded_cursor = map(int, match.groups())
                if self.loaded_count < 1 or self.loaded_cursor < 1:
                    raise DeviceFailure("Cache meldet ungueltigen Nachrichtenzaehler/Cursor.")
                self.durable_cursor = self.loaded_cursor
            elif kind == "commit":
                count, cursor, _ = map(int, match.groups())
                if count < 1 or cursor < 1:
                    raise DeviceFailure("Cache-Commit meldet einen ungueltigen Cursor.")
                self.durable_cursor = max(self.durable_cursor, cursor)
                self.last_commit_at = now
            elif kind == "get":
                self.first_get_after, self.first_get_count, self.first_get_http = map(int, match.groups())
            elif kind == "state" and int(match.group(1)) == 3:
                if self.ready_at is None:
                    self.ready_at = now
            elif kind == "frame" and self.first_frame is None:
                self.first_frame = int(match.group(1))
            elif kind == "complete" and int(match.group(1)) == 4:
                if self.chat_frame_at is None:
                    self.chat_frame_at = now
            return


def reset_en(port, number: int) -> float:
    print(f"Boot {number}/2: EN-Neustart des ESP; GPIO0 bleibt freigegeben.", flush=True)
    port.dtr = False
    port.rts = True
    time.sleep(0.12)
    port.reset_input_buffer()
    started = time.monotonic()
    port.rts = False
    return started


def check_boot(port, number: int, timeout: float, max_frame: float, minimum_cursor: int = 0) -> Boot:
    boot = Boot(number, reset_en(port, number))
    buffered = bytearray()
    while time.monotonic() - boot.started < timeout:
        chunk = port.read(min(max(port.in_waiting, 1), 4096))
        buffered.extend(chunk)
        while b"\n" in buffered:
            raw, _, remainder = buffered.partition(b"\n")
            buffered = bytearray(remainder)
            boot.observe(raw.decode("ascii", errors="ignore").strip())
        if len(buffered) > 4096:
            buffered.clear()

        now = time.monotonic()
        if number == 2:
            if boot.first_frame is not None and boot.first_frame != 4:
                raise DeviceFailure("Boot 2: Das erste Displaybild ist nicht der gespeicherte Chat (screen=4).")
            if boot.loaded_cursor is not None and boot.loaded_cursor < minimum_cursor:
                raise DeviceFailure("Boot 2: Der geladene Cursor liegt hinter dem zuvor gespeicherten Stand.")
            if boot.first_get_after is not None:
                if boot.loaded_cursor is None or boot.first_get_after != boot.loaded_cursor:
                    raise DeviceFailure("Boot 2: Der erste GET setzt nicht am geladenen Cache-Cursor fort.")

        if number == 2 and boot.chat_frame_at is not None and max_frame > 0:
            if boot.chat_frame_at - boot.started > max_frame:
                raise DeviceFailure(f"Boot {number}: Chatbild braucht laenger als {max_frame:g} s.")
        elif number == 2 and max_frame > 0 and now - boot.started > max_frame:
            raise DeviceFailure(f"Boot 2: Innerhalb von {max_frame:g} s wurde kein Chatbild abgeschlossen.")

        if boot.ready_at is not None and boot.chat_frame_at is not None and boot.first_get_http == 200:
            if boot.durable_cursor == 0 and boot.first_get_after == 0 and boot.first_get_count == 0:
                raise EmptyChat("Der Chat ist leer. Erst eine Nachricht zwischen Papa und LuBo austauschen, dann erneut testen.")
            if number == 1 and boot.durable_cursor > 0:
                warm = boot.loaded_cursor is not None
                settled = boot.last_commit_at is not None and now - boot.last_commit_at >= CACHE_QUIET_SECONDS
                if warm or settled:
                    return boot
            elif number == 2 and boot.loaded_count > 0 and boot.first_get_after == boot.loaded_cursor:
                return boot

    raise DeviceFailure(
        f"Boot {number}: Zeitlimit {timeout:g} s erreicht; API Ready, abgeschlossenes Chatbild "
        "und dauerhaft gespeicherter Cursor wurden nicht gemeinsam bestaetigt."
    )


def positive(value: str) -> float:
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("muss groesser als 0 sein")
    return number


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="COM7", help="ESP-Port (Standard: COM7)")
    parser.add_argument("--timeout", type=positive, default=45.0, help="Zeitlimit je Start in Sekunden (Standard: 45)")
    parser.add_argument(
        "--max-frame-seconds", type=float, default=8.0,
        help="Maximale Zeit zum Chatbild; 0 deaktiviert das Limit (Standard: 8)",
    )
    args = parser.parse_args()
    if not math.isfinite(args.max_frame_seconds) or args.max_frame_seconds < 0:
        parser.error("--max-frame-seconds muss mindestens 0 sein")
    try:
        import serial
    except ImportError:
        print("FAIL: PySerial fehlt. Mit der PlatformIO-Python-Umgebung ausfuehren.", file=sys.stderr)
        return 1

    print(f"LuBo-Geraetetest an {args.port}, 115200 Baud: zwei automatische EN-Neustarts.", flush=True)
    try:
        # Set inactive modem lines before opening, then pulse only EN for reset.
        with serial.Serial(port=None, baudrate=115200, timeout=0.25) as port:
            port.dtr = False
            port.rts = False
            port.port = args.port
            port.open()
            first = check_boot(port, 1, args.timeout, args.max_frame_seconds)
            print(f"Boot 1 PASS: Chatbild nach {first.chat_frame_at - first.started:.2f} s; dauerhafter Cursor {first.durable_cursor}.", flush=True)
            second = check_boot(port, 2, args.timeout, args.max_frame_seconds, first.durable_cursor)
            print(f"Boot 2 PASS: Chatbild nach {second.chat_frame_at - second.started:.2f} s; GET ab Cache-Cursor {second.loaded_cursor}.", flush=True)
    except EmptyChat as error:
        print(f"KEIN TESTERGEBNIS: {error}", file=sys.stderr)
        return 2
    except DeviceFailure as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    except (serial.SerialException, OSError):
        print(f"FAIL: {args.port} konnte nicht gelesen werden. Anschluss pruefen und seriellen Monitor schliessen.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Test abgebrochen.", file=sys.stderr)
        return 1
    print("PASS: Chatbild, API-Verbindung und persistenter Cursor nach Neustart bestaetigt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
