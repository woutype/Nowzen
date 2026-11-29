import plistlib
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ipa_version


class TestIpaVersion(unittest.TestCase):
    def test_stamp_updates_app_and_extensions_but_not_frameworks(self):
        with tempfile.TemporaryDirectory() as tmp:
            ipa = Path(tmp) / "Nowzen.ipa"
            with zipfile.ZipFile(ipa, "w") as z:
                z.writestr(
                    "Payload/Telegram.app/Info.plist",
                    plistlib.dumps({"CFBundleShortVersionString": "13.1.1", "CFBundleVersion": "26"}),
                )
                z.writestr(
                    "Payload/Telegram.app/PlugIns/NotificationService.appex/Info.plist",
                    plistlib.dumps({"CFBundleShortVersionString": "13.1.1", "CFBundleVersion": "26"}),
                )
                z.writestr(
                    "Payload/Telegram.app/Frameworks/Python.framework/Info.plist",
                    plistlib.dumps({"CFBundleShortVersionString": "1.0"}),
                )

            updated = ipa_version.stamp(ipa, "13.2.0")
            self.assertEqual(
                updated,
                [
                    "Payload/Telegram.app/Info.plist",
                    "Payload/Telegram.app/PlugIns/NotificationService.appex/Info.plist",
                ],
            )
            with zipfile.ZipFile(ipa) as z:
                app_info = plistlib.loads(z.read("Payload/Telegram.app/Info.plist"))
                ext_info = plistlib.loads(z.read("Payload/Telegram.app/PlugIns/NotificationService.appex/Info.plist"))
                fw_info = plistlib.loads(z.read("Payload/Telegram.app/Frameworks/Python.framework/Info.plist"))
                self.assertEqual(app_info["CFBundleShortVersionString"], "13.2.0")
                self.assertEqual(app_info["CFBundleVersion"], "26")
                self.assertEqual(ext_info["CFBundleShortVersionString"], "13.2.0")
                self.assertEqual(fw_info["CFBundleShortVersionString"], "1.0")


if __name__ == "__main__":
    unittest.main()
