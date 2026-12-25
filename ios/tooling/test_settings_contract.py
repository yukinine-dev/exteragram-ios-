import unittest

from settings_contract import KEY, verify_seconds

class SettingsContractTests(unittest.TestCase):
    def setUp(self):
        self.seconds = {"Type":"PSToggleSwitchSpecifier", "Key":KEY, "DefaultValue":False}
        self.other = {"Type":"PSToggleSwitchSpecifier", "Key":"etg.example.other", "DefaultValue":True}

    def test_multiple_independent_toggles(self):
        verify_seconds([self.other, self.seconds])

    def test_malformed_contracts(self):
        for rows in ([self.other], [self.seconds]*2, [dict(self.seconds, Type="PSTextFieldSpecifier")],
                     [dict(self.seconds, DefaultValue=0)], [dict(self.seconds, DefaultValue=True)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                verify_seconds(rows)

if __name__ == "__main__":
    unittest.main()
