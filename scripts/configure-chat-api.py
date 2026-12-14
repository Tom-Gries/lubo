#!/usr/bin/env python3
"""Create private LuBo client settings without printing credentials."""

import argparse
import json
from pathlib import Path
import re
import secrets
import sys


API_URL = "https://lubo-lake.vercel.app"
KEY_ID = "shared-key-v1"
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{32,256}\Z")
KEY_PATTERN = re.compile(r"[0-9a-fA-F]{64}\Z")


class ConfigurationError(Exception):
    pass


def read_device_token(path):
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        raise ConfigurationError("server/.env konnte nicht gelesen werden.") from None

    values = []
    for line in lines:
        match = re.fullmatch(
            r"\s*(?:export\s+)?DEVICE_API_TOKEN\s*=\s*(.*?)\s*", line
        )
        if match is None:
            continue
        value = match.group(1)
        quoted = re.fullmatch(r"(['\"])([A-Za-z0-9_-]+)\1\s*(?:#.*)?", value)
        plain = re.fullmatch(r"([A-Za-z0-9_-]+)(?:\s+#.*)?", value)
        if quoted is not None:
            values.append(quoted.group(2))
        elif plain is not None:
            values.append(plain.group(1))
        else:
            raise ConfigurationError("DEVICE_API_TOKEN hat ein ungueltiges Format.")

    if len(values) != 1 or TOKEN_PATTERN.fullmatch(values[0]) is None:
        raise ConfigurationError(
            "server/.env muss genau einen gueltigen DEVICE_API_TOKEN enthalten."
        )
    return values[0]


def load_settings(path):
    try:
        settings = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise ConfigurationError(
            "Bestehende lokale Einstellungen sind nicht lesbar; nichts wurde ersetzt."
        ) from None
    if not isinstance(settings, dict):
        raise ConfigurationError("Bestehende lokale Einstellungen sind ungueltig.")
    if (
        settings.get("apiUrl") != API_URL
        or settings.get("keyId") != KEY_ID
        or not isinstance(settings.get("deviceToken"), str)
        or TOKEN_PATTERN.fullmatch(settings["deviceToken"]) is None
        or not isinstance(settings.get("messageKeyHex"), str)
        or KEY_PATTERN.fullmatch(settings["messageKeyHex"]) is None
    ):
        raise ConfigurationError(
            "Bestehende lokale Einstellungen sind ungueltig; nichts wurde ersetzt."
        )
    return settings


def render_header(settings):
    def quoted(name):
        return json.dumps(settings[name], ensure_ascii=True)

    return (
        "#pragma once\n\n"
        "// Private lokale API-Zugaenge. Diese Datei nicht weitergeben.\n"
        f"#define LUBO_API_URL {quoted('apiUrl')}\n"
        f"#define LUBO_DEVICE_API_TOKEN {quoted('deviceToken')}\n"
        f"#define LUBO_MESSAGE_KEY_HEX {quoted('messageKeyHex')}\n"
    )


def configure(root, requested_key):
    settings_path = root / "data" / "chat-api.json"
    header_path = root / "include" / "chat_api_local.h"
    if requested_key is not None and KEY_PATTERN.fullmatch(requested_key) is None:
        raise ConfigurationError("--key muss genau 64 Hexzeichen enthalten.")

    existing = settings_path.exists()
    if existing:
        settings = load_settings(settings_path)
        if (
            requested_key is not None
            and requested_key.lower() != settings["messageKeyHex"].lower()
        ):
            raise ConfigurationError(
                "Der vorhandene Nachrichtenschluessel bleibt erhalten. "
                "--key stimmt nicht mit ihm ueberein."
            )
    else:
        settings = {
            "apiUrl": API_URL,
            "deviceToken": read_device_token(root / "server" / ".env"),
            "messageKeyHex": (
                requested_key.lower() if requested_key is not None else secrets.token_hex(32)
            ),
            "keyId": KEY_ID,
        }

    header = render_header(settings)
    if header_path.exists():
        if header_path.read_text(encoding="ascii") != header:
            raise ConfigurationError(
                "Der vorhandene lokale Header weicht ab; nichts wurde ersetzt."
            )
    else:
        # Exclusive creation also protects files created by another process.
        # A partial run keeps its settings so a retry reuses the same key.
        header_path.parent.mkdir(parents=True, exist_ok=True)

    if not existing:
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        with settings_path.open("x", encoding="utf-8", newline="\n") as output:
            json.dump(settings, output, ensure_ascii=True, indent=2)
            output.write("\n")
    if not header_path.exists():
        with header_path.open("x", encoding="ascii", newline="\n") as output:
            output.write(header)

    print("Lokale API-Konfiguration erfolgreich eingerichtet.")
    print(settings_path)
    print(header_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--key", help="Vorhandenen gemeinsamen Nachrichtenschluessel (64 Hexzeichen) verwenden."
    )
    args = parser.parse_args()
    try:
        configure(Path(__file__).resolve().parents[1], args.key)
    except ConfigurationError as error:
        print(f"Fehler: {error}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError):
        print(
            "Fehler: Lokale Konfiguration konnte nicht gelesen oder geschrieben werden.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
