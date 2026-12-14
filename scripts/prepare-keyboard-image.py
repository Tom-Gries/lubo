"""Validate the compiled keyboard image and a verified original backup.

Host files only. This module never opens USB/serial or invokes a programmer.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

BASE = 0x08000000
APP_SIZE = 0x7800
FLASH_SIZE = 32768
RAM_SIZE = 6144
PAGE_SIZE = 1024
ROOT = Path(__file__).resolve().parent.parent
# Reuse the already installed IntelHex package copied into the local tools.
sys.path.insert(0, str(ROOT / ".tools/python-libs"))
TARGET = {
    "mcu": "STM32F042G6U6", "dev_id": 0x445, "flash_size": FLASH_SIZE,
    "ram_size": RAM_SIZE, "app_start": BASE, "app_limit": BASE + APP_SIZE,
    "matrix_rows": 6, "matrix_cols": 12, "protocol": "typix-keebdeck-i2c",
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    require(type(value) in (str, int), "Addresses and sizes must be integers")
    return int(value, 0) if isinstance(value, str) else int(value)


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def local_file(directory, name):
    require(isinstance(name, str) and name, "Missing file name")
    base = Path(directory).resolve()
    result = (base / name).resolve()
    require(result.is_relative_to(base), "Manifest file escapes its directory")
    require(result.is_file(), f"File missing: {result}")
    return result


def checked_hash(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9a-fA-F]{64}", value),
            "Expected a SHA-256 digest")
    return value.lower()


def check_target(target, full):
    keys = TARGET if full else ("mcu", "dev_id", "flash_size")
    for key in keys:
        require(key in target, f"Manifest target.{key} missing")
        expected = TARGET[key]
        actual = number(target[key]) if isinstance(expected, int) else target[key]
        require(actual == expected, f"Incompatible target.{key}: {target[key]}")


def check_vectors(data):
    require(8 <= len(data) <= APP_SIZE, "Image exceeds the 30-KiB application area or has no vectors")
    sp = int.from_bytes(data[:4], "little")
    reset = int.from_bytes(data[4:8], "little")
    require(0x20000000 < sp <= 0x20000000 + RAM_SIZE and sp % 8 == 0,
            "Initial SP is not aligned within the STM32F042G6 6-KiB SRAM")
    require(reset & 1 and BASE <= (reset & ~1) < BASE + len(data),
            "Reset vector is not Thumb code inside this application image")
    return {"initial_sp": sp, "reset_vector": reset}


def load_image(path):
    path = Path(path)
    if path.suffix.lower() == ".bin":
        data = path.read_bytes()
    elif path.suffix.lower() == ".hex":
        from intelhex import IntelHex
        image = IntelHex(str(path))
        segments = image.segments()
        require(segments, "Empty Intel HEX image")
        require(all(BASE <= start < end <= BASE + APP_SIZE for start, end in segments),
                "HEX contains addresses outside the application area; EEPROM is reserved")
        require(all(address in image.addresses() for address in range(BASE, BASE + 8)),
                "HEX does not contain a complete vector table start")
        data = bytes(image.tobinarray(start=BASE, end=image.maxaddr()))
    else:
        raise ValueError("Only BIN and Intel HEX images are accepted")
    check_vectors(data)
    return data


def validate_firmware(image_path, manifest_path, root=ROOT):
    manifest_path = Path(manifest_path).resolve()
    require(manifest_path.is_relative_to((root / "keyboard/artifacts").resolve()),
            "Firmware manifest must come from keyboard/artifacts")
    manifest = load_json(manifest_path)
    require(manifest.get("schema_version") == 1, "Unsupported firmware manifest schema")
    check_target(manifest.get("target", {}), full=True)
    artifact = local_file(manifest_path.parent, manifest.get("artifact"))
    require(artifact.suffix.lower() == ".bin", "Manifest must identify the compiled raw BIN")
    compiled = artifact.read_bytes()
    require(sha256(compiled) == checked_hash(manifest.get("sha256")),
            "Compiled artifact does not match its manifest SHA-256")
    check_vectors(compiled)
    data = load_image(image_path)
    require(data == compiled, "Input BIN/HEX differs from the specifically compiled compatible artifact")
    return data, manifest


def validate_backup(manifest_path):
    manifest_path = Path(manifest_path).resolve()
    manifest = load_json(manifest_path)
    require(manifest.get("schema_version") == 1 and manifest.get("verified") is True,
            "A verified original backup manifest is required")
    check_target(manifest.get("target", {}), full=False)
    results = {}
    for key, size in (("flash", FLASH_SIZE), ("option_bytes", 16)):
        section = manifest.get(key, {})
        require(section.get("size") == size, f"Backup {key} has an unexpected size")
        names = section.get("files", [])
        require(isinstance(names, list) and len(names) == 2, f"Two independent {key} reads are required")
        files = [local_file(manifest_path.parent, name) for name in names]
        require(files[0] != files[1], f"Two distinct {key} files are required")
        first, second = [file.read_bytes() for file in files]
        require(len(first) == size and first == second, f"Original {key} backup is incomplete or differs")
        require(sha256(first) == checked_hash(section.get("sha256")), f"Original {key} backup SHA-256 differs")
        results[key] = first
    require(results["option_bytes"][:2] == b"\xaa\x55", "Original option bytes do not establish RDP level 0")
    return results


def prepare(args):
    data, manifest = validate_firmware(args.image, args.firmware_manifest)
    backup = validate_backup(args.backup_manifest)
    relative = Path(args.directory).as_posix().replace("\\", "/")
    require(re.fullmatch(r"program-runs/[A-Za-z0-9_-]+", relative), "Use a fresh relative program-runs/name directory")
    directory = (ROOT / relative).resolve()
    require(directory.is_relative_to(ROOT), "Run directory escapes project")
    directory.mkdir(parents=True, exist_ok=False)
    padded = data + b"\xff" * (-len(data) % PAGE_SIZE)
    require(len(padded) <= APP_SIZE, "Page erase would reach EEPROM")
    files = {
        "firmware.bin": padded,
        "expected-eeprom.bin": backup["flash"][APP_SIZE:],
        "expected-options.bin": backup["option_bytes"],
    }
    for name, contents in files.items():
        (directory / name).write_bytes(contents)
    plan = {
        "schema_version": 1, "target": manifest["target"],
        "input_size": len(data), "input_sha256": sha256(data),
        "program_size": len(padded), "program_sha256": sha256(padded),
        "eeprom_sha256": sha256(files["expected-eeprom.bin"]),
        "options_sha256": sha256(files["expected-options.bin"]),
        "firmware_manifest": str(Path(args.firmware_manifest).resolve()),
        "backup_manifest": str(Path(args.backup_manifest).resolve()),
        **check_vectors(data),
    }
    (directory / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    (directory / "write-plan.tcl").write_text(
        f"set KEEBDECK_PROGRAM_DIRECTORY {{{relative}}}\nset KEEBDECK_PROGRAM_SIZE {len(padded)}\n", encoding="ascii")
    print(json.dumps({"directory": relative, **plan}))


def verify(args):
    directory = Path(args.directory).resolve()
    require(directory.is_relative_to((ROOT / "program-runs").resolve()), "Unexpected verification directory")
    plan = load_json(directory / "plan.json")
    firmware = (directory / "firmware.bin").read_bytes()
    eeprom = (directory / "expected-eeprom.bin").read_bytes()
    options = (directory / "expected-options.bin").read_bytes()
    require(len(firmware) == plan["program_size"] and sha256(firmware) == plan["program_sha256"],
            "Prepared firmware changed")
    require(len(eeprom) == 2048 and sha256(eeprom) == plan["eeprom_sha256"], "Prepared EEPROM reference changed")
    require(len(options) == 16 and sha256(options) == plan["options_sha256"], "Prepared option-byte reference changed")
    for name, expected in (("readback.bin", firmware), ("eeprom-before.bin", eeprom),
                           ("eeprom-after.bin", eeprom), ("options-before.bin", options),
                           ("options-after.bin", options)):
        actual = (directory / name).read_bytes()
        require(actual == expected, f"Verification mismatch: {name}; keep target halted")
    report = {"verified": True, "program_size": len(firmware), "sha256": sha256(firmware),
              "input_sha256": plan["input_sha256"],
              "eeprom_preserved": True, "option_bytes_preserved": True, "automatic_restart": False}
    (directory / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


def backup_manifest(args):
    directory = Path(args.directory).resolve()
    require(directory.is_relative_to((ROOT / "backups").resolve()), "Unexpected backup directory")
    log = (directory / "read.log").read_text(encoding="utf-8", errors="replace")
    require("KEEBDECK_IDENTIFICATION_OK RDP_LEVEL=0" in log and
            "KEEBDECK_BACKUP_READ_OK PASS=1" in log and
            "KEEBDECK_BACKUP_READ_OK PASS=2" in log and
            "KEEBDECK_IDENTIFICATION_STOP" not in log, "Hardware backup did not complete")
    def field(name):
        found = re.findall(r"(?m)^KEEBDECK_" + name + r"=(0x[0-9a-fA-F]+)", log)
        require(bool(found), f"Missing hardware field {name}")
        return int(found[-1], 16)
    identity, size, obr, rdp = [field(n) for n in ("IDCODE", "FLASH_KIB", "FLASH_OBR", "RDP_PAIR")]
    require(identity & 0xFFF == 0x445 and size == 32 and obr & 7 == 0 and rdp == 0x55AA,
            "Identity or read protection is not established")
    manifest = {"schema_version": 1, "verified": True,
                "target": {"mcu": TARGET["mcu"], "dev_id": "0x445", "flash_size": FLASH_SIZE,
                           "idcode": hex(identity), "rdp_level": 0}}
    for section, prefix, length in (("flash", "flash", FLASH_SIZE), ("option_bytes", "options", 16)):
        files = [f"{prefix}-read1.bin", f"{prefix}-read2.bin"]
        first, second = [(directory / name).read_bytes() for name in files]
        require(len(first) == length and first == second, f"{section} reads differ or are incomplete")
        if section == "option_bytes": require(first[:2] == b"\xaa\x55", "Protected option-byte backup")
        manifest[section] = {"files": files, "size": length, "sha256": sha256(first)}
    result = directory / "backup-verified.json"
    with result.open("x", encoding="utf-8") as file:
        json.dump(manifest, file, indent=2)
    print(f"Verified original backup: {result}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("--image", required=True)
    prep.add_argument("--firmware-manifest", required=True)
    prep.add_argument("--backup-manifest", required=True)
    prep.add_argument("--directory", required=True)
    check = commands.add_parser("verify")
    check.add_argument("--directory", required=True)
    backup = commands.add_parser("backup")
    backup.add_argument("--directory", required=True)
    args = parser.parse_args()
    try:
        {"prepare": prepare, "verify": verify, "backup": backup_manifest}[args.command](args)
    except Exception as error:
        parser.exit(1, f"STOP: {error}\n")


if __name__ == "__main__":
    main()
