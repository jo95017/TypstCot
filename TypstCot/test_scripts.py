#!/usr/bin/env python3
"""Tests for the scripts in this folder. Run: python3 TypstCot/test_scripts.py"""
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = "CotEditor.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"


def pins(**versions):
    return json.dumps({"originHash": "-".join(versions.values()), "pins": [
        {"identity": name.replace("_", "-"), "state": {"version": version}}
        for name, version in versions.items()], "version": 3}, indent=2) + "\n"


class MergeUpstream(unittest.TestCase):
    """A small fork and upstream, sharing a 1.0 release."""

    def setUp(self):
        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo)
        self.git("init", "-q", "-b", "main")
        self.commit("1.0", {"README.md": "CotEditor\n\nRequires 1\n", "app.swift": "one\n",
                            PINS: pins(yams="1"), ".github/workflows/test.yml": "upstream 1\n"})
        self.git("tag", "1.0")
        self.git("branch", "upstream")
        self.commit("fork", {"README.md": "TypstCot\n\nRequires 1\n",
                             PINS: pins(yams="1", tree_sitter_typst="9"),
                             ".github/workflows/test.yml": "fork\n"})

    def git(self, *arguments):
        identity = ["-c", "user.name=Test", "-c", "user.email=test@example.org"]
        return subprocess.run(["git", *identity, *arguments], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, message, files):
        for name, text in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def release(self, tag, files):
        self.git("switch", "-q", "upstream")
        self.commit(tag, files)
        self.git("tag", tag)
        self.git("switch", "-q", "main")

    def merge(self, tag):
        environment = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.org",
                       "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.org"}
        return subprocess.run([HERE / "merge-upstream.sh", tag], cwd=self.repo, env=environment,
                              capture_output=True, text=True)

    def read(self, name):
        return (self.repo / name).read_text()

    def test_clean_merge(self):
        self.release("1.1", {"app.swift": "two\n", PINS: pins(yams="2", zeta="1"),
                             ".github/workflows/test.yml": "upstream 2\n",
                             ".github/workflows/extra.yml": "upstream only\n"})
        result = self.merge("1.1")
        self.assertEqual(result.returncode, 0, result.stderr)

        self.assertEqual(self.read("app.swift"), "two\n")
        self.assertTrue(self.read("README.md").startswith("TypstCot"))
        self.git("merge-base", "--is-ancestor", "1.1", "HEAD")
        self.assertEqual(self.git("status", "--porcelain"), "")
        # upstream's versions, with the Typst grammar kept
        versions = {pin["identity"]: pin["state"]["version"] for pin in json.loads(self.read(PINS))["pins"]}
        self.assertEqual(versions, {"yams": "2", "zeta": "1", "tree-sitter-typst": "9"})
        # the fork's own GitHub setup, without upstream's additions
        self.assertEqual(self.read(".github/workflows/test.yml"), "fork\n")
        self.assertFalse((self.repo / ".github/workflows/extra.yml").exists())

    def test_conflict_stops_without_committing(self):
        self.release("1.1", {"README.md": "CotEditor Pro\n\nRequires 1\n"})
        before = self.git("rev-parse", "HEAD")
        result = self.merge("1.1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("README.md", result.stderr)
        self.assertNotIn("Package.resolved", result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)

    def test_refuses_anything_but_a_stable_tag(self):
        self.release("1.1-beta", {"app.swift": "beta\n"})
        before = self.git("rev-parse", "HEAD")
        for tag in ("1.1-beta", "main", "--help", "1.1;id", ""):
            self.assertEqual(self.merge(tag).returncode, 2, tag)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)

    def test_unknown_tag_fails(self):
        self.assertNotEqual(self.merge("9.9").returncode, 0)


@unittest.skipUnless(sys.platform == "darwin", "needs plutil")
class RenameApp(unittest.TestCase):

    def setUp(self):
        self.app = Path(tempfile.mkdtemp()) / "TypstCot.app"
        self.addCleanup(shutil.rmtree, self.app.parent)
        self.contents = self.app / "Contents"
        self.write("Info.plist", {
            "CFBundleIdentifier": "com.coteditor.CotEditor", "CFBundleName": "CotEditor",
            "CFBundleIconName": "AppIcon", "NSHumanReadableCopyright": "© 1024jp",
            "NSAppleEventsUsageDescription": "CotEditor needs your approval."})
        self.write("Resources/fr.lproj/InfoPlist.strings", {
            "CFBundleName": "CotEditor", "CotEditor Theme": "Thème CotEditor"})
        # Xcode writes some of these in UTF-16 while still declaring UTF-8, which plistlib refuses
        menu = {"58.title": "À propos de CotEditor", "qPX-5r-cB2.title": "Faire un don à CotEditor…"}
        french = self.contents / "Resources/fr.lproj/Main.strings"
        french.write_bytes(plistlib.dumps(menu).decode().encode("utf-16"))
        with self.assertRaises(Exception):
            plistlib.loads(french.read_bytes())
        (self.contents / "Resources/en.lproj").mkdir()
        self.tool = self.contents / "SharedSupport/bin/cot"
        self.tool.parent.mkdir(parents=True)
        self.tool.write_text("APPLICATION_NAME = 'CotEditor'\n")

    def write(self, name, values):
        path = self.contents / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(plistlib.dumps(values))

    def read(self, name):
        return plistlib.loads((self.contents / name).read_bytes())

    def rename(self):
        return subprocess.run([sys.executable, "-I", HERE / "rename-app.py", self.app],
                              capture_output=True, text=True)

    def test_rename(self):
        result = self.rename()
        self.assertEqual(result.returncode, 0, result.stderr)

        info = self.read("Info.plist")
        self.assertEqual(info["CFBundleName"], "TypstCot")
        self.assertEqual(info["CFBundleDisplayName"], "TypstCot")
        self.assertEqual(info["CFBundleIdentifier"], "io.github.jo95017.TypstCot")
        self.assertNotIn("CotEditor", info["NSAppleEventsUsageDescription"])
        self.assertIn("1024jp", info["NSHumanReadableCopyright"])
        self.assertNotIn("CFBundleIconName", info)
        self.assertTrue((self.contents / "Resources" / (info["CFBundleIconFile"] + ".icns")).exists())

        self.assertEqual(self.read("Resources/fr.lproj/InfoPlist.strings"),
                         {"CFBundleName": "TypstCot", "CotEditor Theme": "Thème CotEditor"})
        french = self.read("Resources/fr.lproj/Main.strings")
        self.assertEqual(french["58.title"], "À propos de TypstCot")
        self.assertEqual(french["qPX-5r-cB2.title"], "Faire un don à CotEditor…")
        self.assertEqual(self.read("Resources/en.lproj/Main.strings")["136.title"], "Quit TypstCot")
        self.assertIn("'TypstCot'", self.tool.read_text())

    def test_fails_if_the_tool_no_longer_names_the_app(self):
        self.tool.write_text("changed upstream\n")
        self.assertNotEqual(self.rename().returncode, 0)

    def test_menu_ids_still_match_the_storyboard(self):
        self.assertEqual(self.rename().returncode, 0)
        menu = self.read("Resources/en.lproj/Main.strings")
        self.assertEqual(sorted(menu.values()),
                         ["About TypstCot", "Hide TypstCot", "Quit TypstCot", "TypstCot", "TypstCot"])
        storyboard = (HERE.parent / "CotEditor/Storyboards/Base.lproj/Main.storyboard").read_text()
        for key, title in menu.items():
            original = title.replace("TypstCot", "CotEditor")
            self.assertRegex(storyboard, f'title="{original}"[^>]* id="{key.removesuffix(".title")}"')


class FileNames(unittest.TestCase):

    def test_release_scripts_refuse_unexpected_names(self):
        environment = {**os.environ, "SIGN_IDENTITY": "x", "NOTARY_PROFILE": "x", "GH_REPO": "x/x"}
        for name in ("TypstCot.zip", "TypstCot-7.2.1-beta.zip", "Other-7.2.1.zip", "TypstCot-$(id).zip"):
            for script in ("sign-release.sh", "create-draft.sh"):
                result = subprocess.run([HERE / script, name, "x"], env=environment, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, (script, name, result.stderr))


if __name__ == "__main__":
    unittest.main()
