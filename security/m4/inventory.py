"""Static inspection only. Never use member names as filesystem paths or print file data."""
from collections import Counter
import hashlib
from pathlib import Path
import plistlib
import re
import stat
import struct
import sys
import zipfile

APP = "Payload/PiDoorsSim.app/"
NAME = "PiDoors-Mobile-unsigned.ipa"
NATIVE = {"PiDoorsSim", "React", "ReactNativeDependencies", "hermesvm", "hermes"}
SECRET = re.compile(rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|(?:AKIA|ASIA)[0-9A-Z]{16}"
                    rb"|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[a-zA-Z0-9_]{30,}"
                    rb"|(?i:password|client.secret|api.key|access.token)[\"' ]{0,4}[:=][\"' ]{0,4}[A-Za-z0-9_./+=-]{16,}")
URL = re.compile(rb"https?://([A-Za-z0-9.-]{1,253})")
MAX = 128 * 1024 * 1024


def emit(text):
    print("REPORT " + text)


def check(value):
    if not value:
        raise ValueError()


def members(z):
    seen = set()
    total = 0
    check(0 < len(z.infolist()) <= 5000)
    for m in z.infolist():
        name = m.filename
        parts = name.rstrip("/").split("/")
        kind = stat.S_IFMT(m.external_attr >> 16)
        check(name == m.orig_filename and len(name) <= 512 and "\\" not in name
              and not {"", ".", ".."}.intersection(parts) and ":" not in name
              and not m.flag_bits & 1 and kind in (0, stat.S_IFREG, stat.S_IFDIR)
              and m.compress_type in (zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED))
        key = name.rstrip("/").casefold()
        check(key not in seen)
        seen.add(key)
        total += m.file_size
        check(m.file_size <= MAX and total <= 384 * 1024 * 1024)
        if m.is_dir():
            check(m.file_size == 0)
            continue
        with z.open(m) as source:
            data = source.read(MAX + 1)
        check(len(data) == m.file_size)
        yield m, data


def macho(data):
    magic, cpu, _, kind, count, span, _, _ = struct.unpack_from("<8I", data)
    check(magic == 0xfeedfacf and cpu == 0x0100000c and count <= 4096 and span <= len(data)-32)
    cursor = 32
    libs = set()
    signed = False
    for _ in range(count):
        cmd, size = struct.unpack_from("<II", data, cursor)
        cmd &= 0x7fffffff
        check(size >= 8 and cursor + size <= 32 + span)
        if cmd in (12, 24, 31, 32, 35):
            offset = struct.unpack_from("<I", data, cursor + 8)[0]
            check(24 <= offset < size)
            lib, sep, _ = data[cursor+offset:cursor+size].partition(b"\0")
            check(sep)
            libs.add(lib)
        signed |= cmd == 29
        cursor += size
    check(cursor == 32 + span)
    return kind, libs, signed


def inspect(outer, out, expected):
    with zipfile.ZipFile(outer) as z:
        check(z.namelist() == [NAME])
        (_, ipa), = members(z)
    digest = hashlib.sha256(ipa).hexdigest()
    emit(f"IPA bytes {len(ipa)} SHA256 {digest}")
    check(digest == expected)
    inner = out / "original.ipa"
    inner.write_bytes(ipa)
    del ipa
    inner.chmod(0o644)
    seen = set()
    counts = Counter()
    links = set()
    hosts = set()
    flags = Counter()
    with zipfile.ZipFile(inner) as z:
        for index, (m, data) in enumerate(members(z), 1):
            # Flat numeric copies never carry archive permissions or execute bits.
            copy = out / str(index)
            copy.write_bytes(data)
            copy.chmod(0o644)
            filename = m.filename
            path = filename.removeprefix(APP)
            seen.add(path)
            suffix = Path(path).suffix.lower()
            category = suffix[1:] if suffix in {".png", ".car", ".jsbundle", ".plist", ".json",
                                                ".xcprivacy", ".strings", ".ttf", ".nib"} else "other"
            counts[category] += 1
            if not filename.startswith(APP) or suffix in {
                    ".mobileprovision", ".p12", ".key", ".p8", ".pem", ".sh", ".py", ".exe",
                    ".dll", ".dylib", ".zip", ".ipa", ".env"} or "/_CodeSignature/" in filename:
                flags["unexpected files"] += 1
            if SECRET.search(data) or Path(path).name == ".env":
                flags["possible secrets"] += 1
            hosts.update(match.group(1).lower() for match in URL.finditer(data))
            if path == "Info.plist":
                info = plistlib.loads(data)
                check(info["CFBundleExecutable"] == "PiDoorsSim"
                      and info["CFBundleIdentifier"] == "com.arobfifty2.pidoors.simulation"
                      and info["CFBundleSupportedPlatforms"] == ["iPhoneOS"])
                for key in sorted(info):
                    if key.endswith("UsageDescription"):
                        if key in ("NSBluetoothAlwaysUsageDescription", "NSBluetoothPeripheralUsageDescription"):
                            emit("Permission " + key)
                        else:
                            flags["other usage descriptions"] += 1
                check(info.get("NSBluetoothAlwaysUsageDescription"))
                if info.get("UIBackgroundModes") or info.get("NSAppTransportSecurity", {}).get("NSAllowsArbitraryLoads"):
                    flags["background modes or arbitrary loads"] += 1
                emit("URL type count " + str(len(info.get("CFBundleURLTypes", []))))
            if path == "main.jsbundle":
                check(data)
                emit("JS bundle SHA256 " + hashlib.sha256(data).hexdigest())
            if data.startswith(b"\xcf\xfa\xed\xfe"):
                kind, libs, signed = macho(data)
                links.update(libs)
                name = Path(path).name
                allowed = path == "PiDoorsSim" or (name in NATIVE and path == f"Frameworks/{name}.framework/{name}")
                emit(f"File {index} ARM64 {name if allowed else 'unknown'} kind {kind} links {len(libs)}")
                emit("SHA256 " + hashlib.sha256(data).hexdigest())
                if not allowed or kind != (2 if path == "PiDoorsSim" else 6):
                    flags["unexpected Mach-O"] += 1
                if signed:
                    flags["signature command - review entitlements"] += 1
            elif (path == "PiDoorsSim" or m.external_attr >> 16 & 0o111 or
                  data.startswith((b"MZ", b"\x7fELF", b"#!", b"\xca\xfe\xba\xbe", b"\xce\xfa\xed\xfe",
                                   b"\xfe\xed\xfa", b"\xca\xfe\xba\xbf", b"PK\x03\x04"))):
                flags["unexpected executable or nested archive"] += 1
    check({"PiDoorsSim", "Info.plist", "main.jsbundle"} <= seen)
    for lib in sorted(links):
        if re.fullmatch(rb"(?:/System/Library/Frameworks/|/usr/lib/)[a-zA-Z0-9_./+-]{1,140}", lib):
            emit("System library " + lib.decode())
        elif lib.startswith(b"@rpath/") and lib.split(b"/")[-1].decode("ascii", "replace") in NATIVE:
            emit("Framework " + lib.split(b"/")[-1].decode())
        else:
            emit("Unrecognized library SHA256 " + hashlib.sha256(lib).hexdigest())
            flags["other library references"] += 1
    emit(f"Files {len(seen)} distinct literal URL hosts {len(hosts)}")
    for key, value in sorted(counts.items()):
        emit(f"Resources {key} {value}")
    for key, value in sorted(flags.items()):
        emit(f"Review {key} {value}")
    emit("Inventory complete")
    return bool(flags)


if __name__ == "__main__":
    try:
        sys.exit(int(inspect(Path("/in/original.zip"), Path("/out"), sys.argv[1])))
    except Exception:
        emit("Inspection incomplete - archive or metadata rejected")
        sys.exit(2)
