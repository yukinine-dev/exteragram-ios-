import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil,plistlib

from settings_contract import KEY, verify_seconds, verify_bundle

class SettingsContractTests(unittest.TestCase):
    def setUp(self):
        self.seconds = {"Type":"PSToggleSwitchSpecifier", "Key":KEY, "DefaultValue":False}
        self.other = {"Type":"PSToggleSwitchSpecifier", "Key":"etg.example.other", "DefaultValue":True}

    def test_multiple_independent_toggles(self):
        verify_seconds([self.other, self.seconds])

    def test_full_bundle_and_fail_closed_fixture(self):
        source=Path(__file__).resolve().parents[1]/"ETGKit/Settings.bundle"
        verify_bundle(source/"Root.plist")
        with TemporaryDirectory() as temp:
            bundle=Path(temp)/"Settings.bundle"
            shutil.copytree(source,bundle)
            root=bundle/"Root.plist"
            q=plistlib.loads(root.read_bytes())
            q["PreferenceSpecifiers"].append(q["PreferenceSpecifiers"][1])
            root.write_bytes(plistlib.dumps(q))
            with self.assertRaises(ValueError): verify_bundle(root)
            shutil.copyfile(source/"Root.plist",root)
            (bundle/"ru.lproj/Media.strings").write_text('"wrong" = "value";')
            with self.assertRaises(ValueError): verify_bundle(root)

    def test_malformed_contracts(self):
        for rows in ([self.other], [self.seconds]*2, [dict(self.seconds, Type="PSTextFieldSpecifier")],
                     [dict(self.seconds, DefaultValue=0)], [dict(self.seconds, DefaultValue=True)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                verify_seconds(rows)

if __name__ == "__main__":
    unittest.main()
