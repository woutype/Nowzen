"""Stamps CFBundleShortVersionString on the unsigned IPA's app and extension Info.plist files."""
import plistlib
import stat
import zipfile
from pathlib import Path

from ipa_archive import COMPRESSION_LEVEL, copy_entry


def _is_app_or_extension_plist(name: str) -> bool:
    if not name.startswith("Payload/") or not name.endswith("/Info.plist"):
        return False
    if "/Frameworks/" in name:
        return False
    parent = name[: -len("/Info.plist")]
    return parent.endswith(".app") or parent.endswith(".appex")


def stamp(ipa: Path, version: str) -> list[str]:
    """Update CFBundleShortVersionString in app and appex Info.plist entries inside ipa."""
    ipa = Path(ipa)
    updated: dict[str, bytes] = {}
    with zipfile.ZipFile(ipa) as archive:
        for item in archive.infolist():
            if not _is_app_or_extension_plist(item.filename):
                continue
            info = plistlib.loads(archive.read(item.filename))
            info["CFBundleShortVersionString"] = version
            updated[item.filename] = plistlib.dumps(info, fmt=plistlib.FMT_BINARY)
    if not updated:
        raise ValueError("No app or extension Info.plist entries found in IPA")

    destination = ipa.with_suffix(".version.ipa")
    with zipfile.ZipFile(ipa) as old, zipfile.ZipFile(
        destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=COMPRESSION_LEVEL
    ) as output:
        output.comment = old.comment
        for item in old.infolist():
            if item.filename in updated:
                continue
            copy_entry(old, output, item)
        for name, contents in sorted(updated.items()):
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            output.writestr(entry, contents, compresslevel=COMPRESSION_LEVEL)
    with zipfile.ZipFile(destination) as result:
        if result.testzip() is not None:
            raise ValueError("Repacked IPA with stamped version failed ZIP integrity validation")
    destination.replace(ipa)
    return sorted(updated)
