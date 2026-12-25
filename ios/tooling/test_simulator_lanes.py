"""Offline control-flow fixtures. No Apple tools, app binaries, network or real simulator."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("full-simulator.sh").resolve()
BASH = shutil.which("bash")
STUBS = r"""
record() { printf '%s\n' "$1" >> "$TRACE"; }
uname() { if [ "$1" = -s ]; then echo Darwin; else echo arm64; fi; }
xcodebuild() { echo 'Build version 27A9275'; }
df() { echo 'fixture 0 0 50000000'; }
git() {
    case "$*" in
        'rev-parse --show-toplevel') echo "$FIXTURE" ;;
        *' rev-parse HEAD') echo fixture-revision ;;
        *' sparse-checkout disable'|*' submodule update '*|*' submodule status --recursive') : ;;
        *) return 91 ;;
    esac
}
python3() {
    case "${1##*/}:$2" in
        upstream.py:fetch-slice) record fetch; mkdir -p "$3" ;;
        upstream.py:apply) record overlay ;;
        tinylid_upgrade.py:upgrade-full) record licensed-pin ;;
        -u:build-system/Make/Make.py) record "build:${3#--bazelUserRoot=}" ;;
        settings_contract.py:*) record settings ;;
        camera-font-proof.py:product) record fonts; test "$FAIL_AT" != fonts ;;
        *) return 92 ;;
    esac
}
ditto() { :; }
function /usr/libexec/PlistBuddy() {
    case "$2" in
        'Print CFBundleIdentifier') echo org.example.etg.simulator ;;
        'Print CFBundleExecutable') echo fixture-executable ;;
        *) return 93 ;;
    esac
}
xcrun() {
    case "$1/$2" in
        simctl/create) record create; test "$FAIL_AT" != runtime || return 21; echo fixture-udid ;;
        vtool/-show-build) echo 'platform IOSSIMULATOR' ;;
        simctl/boot|simctl/bootstatus|simctl/delete|simctl/get_app_container)
            test "$3" = fixture-udid || return 94; record "$2" ;;
        simctl/install)
            test "$3" = fixture-udid || return 95
            local product=${4##*/product-}; record "install:${product%%/*}" ;;
        *) return 96 ;;
    esac
}
"""


class SimulatorLanes(unittest.TestCase):
    def exercise(self, *args, fail="", revision="fixture-revision"):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            trace, init, binaries = (root / f for f in ("events", "stubs", "bin"))
            trace.touch()
            init.write_text(STUBS)
            binaries.mkdir()
            # No real git, Python build scripts, Xcode or network client on PATH.
            for cmd in ("awk", "cat", "grep", "mkdir", "mktemp", "wc"):
                (binaries / cmd).symlink_to(shutil.which(cmd))
            result = subprocess.run([BASH, str(SCRIPT), *args], cwd=d, capture_output=True,
                                    text=True, timeout=10, env={"PATH": str(binaries), "LC_ALL": "C",
                                    "TRACE": str(trace), "BASH_ENV": str(init), "FIXTURE": d,
                                    "RUNNER_TEMP": d, "FAIL_AT": fail, "ETG_CI_EXPECTED_SHA": revision})
            return result, trace.read_text().splitlines()

    def check_run(self, args, expected):
        p, events = self.exercise(*args)
        self.assertEqual(p.returncode, 0, p.stderr)
        roots = [s for s in events if s.startswith("build:")]
        self.assertEqual(len(set(roots)), 1, "Local consecutive modes must keep one Bazel root")
        self.assertEqual(["build" if e in roots else e for e in events], expected)

    def test_upstream_only(self):
        self.check_run(["upstream"], ["create", "fetch", "build", "boot", "bootstatus",
                                     "install:upstream", "get_app_container", "delete"])

    def test_etg_only_boots_its_own_simulator_and_checks_product(self):
        self.check_run(["etg"], ["create", "fetch", "overlay", "licensed-pin", "build", "settings",
                                "fonts", "boot", "bootstatus", "install:etg", "get_app_container", "delete"])

    def test_local_default_reuses_workspace_and_booted_simulator_in_order(self):
        self.check_run([], ["create", "fetch", "build", "boot", "bootstatus", "install:upstream",
                            "get_app_container", "overlay", "licensed-pin", "build", "settings",
                            "fonts", "install:etg", "get_app_container", "delete"])

    def test_bad_arguments(self):
        for args in (["device"], [""], ["upstream", "etg"]):
            with self.subTest(args=args):
                p, events = self.exercise(*args)
                self.assertEqual((p.returncode, events), (64, []))

    def test_wrong_revision_aborts_before_acquiring_inputs(self):
        p, events = self.exercise("etg", revision="different")
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(events, [])

    def test_missing_runtime_aborts_before_fetch_or_build(self):
        p, events = self.exercise("upstream", fail="runtime")
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(events, ["create"])

    def test_failed_font_guard_prevents_etg_install(self):
        p, events = self.exercise("etg", fail="fonts")
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(events[-2:], ["fonts", "delete"])
        self.assertNotIn("install:etg", events)


if __name__ == "__main__":
    unittest.main()
