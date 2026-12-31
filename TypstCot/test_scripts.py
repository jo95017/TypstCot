#!/usr/bin/env python3
"""Tests for the scripts in this folder. Run: python3 TypstCot/test_scripts.py

Add --breakages to check the tests themselves: it breaks a copy of each safeguard below
and expects a test to fail. Do that after changing a safeguard or its test.
"""
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
STORYBOARDS = "CotEditor/Storyboards/Base.lproj"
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
        self.commit("1.0", {"README.md": "CotEditor\n\nRequires 1\n", "app.swift": "one\n", "shared.swift": "one\n",
                            PINS: pins(yams="1"), ".github/workflows/test.yml": "upstream 1\n"})
        self.git("tag", "1.0")
        self.git("branch", "upstream")
        self.commit("fork", {"README.md": "TypstCot\n", "shared.swift": "ours\n",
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

    def merge(self, *arguments):
        environment = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.org",
                       "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.org"}
        return subprocess.run([HERE / "merge-upstream.sh", *arguments], cwd=self.repo, env=environment,
                              capture_output=True, text=True)

    def read(self, name):
        return (self.repo / name).read_text()

    def test_clean_merge(self):
        self.release("1.1", {"app.swift": "two\n", "README.md": "CotEditor\n\nRequires 2\n", PINS: pins(yams="2", zeta="1"),
                             ".github/workflows/test.yml": "upstream 2\n",
                             ".github/workflows/extra.yml": "upstream only\n"})
        result = self.merge("1.1")
        self.assertEqual(result.returncode, 0, result.stderr)

        self.assertEqual(self.read("app.swift"), "two\n")
        self.assertEqual(self.read("README.md"), "TypstCot\n")
        self.git("merge-base", "--is-ancestor", "1.1", "HEAD")
        self.assertEqual(self.git("status", "--porcelain"), "")
        # upstream's versions, with the Typst grammar kept
        versions = {pin["identity"]: pin["state"]["version"] for pin in json.loads(self.read(PINS))["pins"]}
        self.assertEqual(versions, {"yams": "2", "zeta": "1", "tree-sitter-typst": "9"})
        # the fork's own GitHub setup, without upstream's additions
        self.assertEqual(self.read(".github/workflows/test.yml"), "fork\n")
        self.assertFalse((self.repo / ".github/workflows/extra.yml").exists())

    def test_conflict_stops_without_committing(self):
        self.release("1.1", {"shared.swift": "theirs\n"})
        before = self.git("rev-parse", "HEAD")
        result = self.merge("1.1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("shared.swift", result.stderr)
        self.assertNotIn("Package.resolved", result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)

    def test_refuses_anything_but_a_stable_tag(self):
        self.release("1.1-beta", {"app.swift": "beta\n"})
        before = self.git("rev-parse", "HEAD")
        for tag in ("1.1-beta", "main", "--help", "1.1;id", ""):
            self.assertEqual(self.merge(tag).returncode, 2, tag)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)

    def test_rehearsal_accepts_a_beta_only_when_asked(self):
        self.release("1.1-beta.2", {"app.swift": "beta\n"})
        self.assertEqual(self.merge("1.1-beta.2").returncode, 2)
        self.assertEqual(self.merge("main", "--rehearsal").returncode, 2)
        self.assertEqual(self.merge("1.1-beta.2", "--rehearsal").returncode, 0)
        self.assertEqual(self.read("app.swift"), "beta\n")

    def prepare_push(self, tag, files):
        """Leaves main checked out, with a tested merge of the tag in merge.bundle."""
        self.origin = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.origin)
        self.git("init", "-q", "--bare", "-b", "main", str(self.origin))
        self.git("remote", "add", "origin", str(self.origin))
        self.git("push", "-q", "-u", "origin", "main")
        self.release(tag, files)
        self.git("switch", "-q", "-c", "sync")
        self.assertEqual(self.merge(tag, "--rehearsal").returncode, 0)
        self.merged = self.git("rev-parse", "HEAD")
        self.before = self.git("rev-parse", "main")

    def push(self, tag, commit=None):
        self.git("bundle", "create", str(self.origin / "merge.bundle"), "origin/main..sync")
        self.git("switch", "-q", "main")
        return subprocess.run([HERE / "push-merge.sh", self.origin / "merge.bundle", commit or self.merged, tag],
                              cwd=self.repo, capture_output=True, text=True)

    def pushed(self):
        lines = self.git("ls-remote", "--heads", "origin").splitlines()
        return {name.removeprefix("refs/heads/"): commit for commit, name in (line.split() for line in lines)}

    def test_stable_release_goes_to_main(self):
        self.prepare_push("1.1", {"app.swift": "two\n"})
        result = self.push("1.1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.pushed(), {"main": self.merged})

    def test_beta_never_goes_to_main(self):
        self.prepare_push("1.1-beta.2", {"app.swift": "beta\n"})
        result = self.push("1.1-beta.2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.pushed(), {"main": self.before, "rehearsal": self.merged})

    def test_push_refuses_a_swapped_commit_or_odd_tag(self):
        self.prepare_push("1.1", {"app.swift": "two\n"})
        self.commit("swapped after testing", {"app.swift": "evil\n"})
        self.assertEqual(self.push("1.1").returncode, 1)
        for tag in ("main", "", "1.1-", "1.1 beta"):
            self.git("switch", "-q", "main")
            self.assertEqual(self.push(tag).returncode, 2, tag)
        self.assertEqual(self.pushed(), {"main": self.before})

    def test_push_refuses_changes_to_the_automation(self):
        self.prepare_push("1.1", {"app.swift": "two\n"})
        self.commit("sneaky", {".github/workflows/test.yml": "changed\n"})
        self.assertEqual(self.push("1.1", self.git("rev-parse", "HEAD")).returncode, 1)
        self.assertEqual(self.pushed(), {"main": self.before})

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
            "NSAppleEventsUsageDescription": "CotEditor needs your approval.",
            "NSUbiquitousContainers": {"iCloud.com.coteditor.CotEditor": {"NSUbiquitousContainerName": "CotEditor"}}})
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
        self.assertEqual(info["NSUbiquitousContainers"],
                         {"iCloud.io.github.jo95017.TypstCot": {"NSUbiquitousContainerName": "TypstCot"}})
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
        storyboard = (HERE.parent / f"{STORYBOARDS}/Main.storyboard").read_text()
        for key, title in menu.items():
            original = title.replace("TypstCot", "CotEditor")
            self.assertRegex(storyboard, f'title="{original}"[^>]* id="{key.removesuffix(".title")}"')


class ICloud(unittest.TestCase):

    CONTAINER = "iCloud.io.github.jo95017.TypstCot"

    def entitlements(self, certificate, container=CONTAINER):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        allowed = {f"com.apple.developer.{key}": [container] for key in
                   ("icloud-container-identifiers", "ubiquity-container-identifiers")}
        allowed |= {"com.apple.application-identifier": "TEAM.app", "com.apple.developer.team-identifier": "TEAM",
                    "com.apple.developer.icloud-container-environment": "Production", "keychain-access-groups": ["TEAM.*"]}
        (folder / "profile").write_bytes(plistlib.dumps({"DeveloperCertificates": [b"ours"], "Entitlements": allowed}))
        (folder / "adhoc").write_bytes(plistlib.dumps({
            "com.apple.security.app-sandbox": True, "com.apple.security.cs.disable-library-validation": True}))
        result = subprocess.run([sys.executable, "-I", HERE / "release-entitlements.py", folder / "profile",
                                 folder / "adhoc", hashlib.sha1(certificate).hexdigest(), folder / "output"],
                                capture_output=True, text=True)
        return plistlib.loads((folder / "output").read_bytes()) if result.returncode == 0 else result.stderr

    def test_release_may_use_icloud(self):
        self.assertEqual(self.entitlements(b"ours"), {
            "com.apple.security.app-sandbox": True,
            "com.apple.application-identifier": "TEAM.app",
            "com.apple.developer.team-identifier": "TEAM",
            "com.apple.developer.icloud-container-environment": "Production",
            "com.apple.developer.icloud-container-identifiers": [self.CONTAINER],
            "com.apple.developer.ubiquity-container-identifiers": [self.CONTAINER],
            "com.apple.developer.icloud-services": ["CloudDocuments"]})

    def test_refuses_a_profile_that_would_stop_the_app_opening(self):
        self.assertIn("another certificate", self.entitlements(b"renewed"))
        self.assertIn("doesn't allow", self.entitlements(b"ours", "iCloud.other"))


class FileNames(unittest.TestCase):

    def test_release_scripts_refuse_unexpected_names(self):
        environment = {**os.environ, "SIGN_IDENTITY": "x", "NOTARY_PROFILE": "x", "GH_REPO": "x/x"}
        for name in ("TypstCot.zip", "TypstCot-7.2.1-.zip", "TypstCot-7.2.1-beta/x.zip", "Other-7.2.1.zip", "TypstCot-$(id).zip"):
            for script in ("sign-release.sh", "create-draft.sh"):
                result = subprocess.run([HERE / script, name, "x"], env=environment, capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, (script, name, result.stderr))

    def draft(self, version, *expected):
        """Runs create-draft.sh with a stand-in for gh that prints its arguments."""
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        (folder / "gh").write_text('#!/bin/sh\n[ "$2" = list ] && echo 0 || echo "$@"\n')
        (folder / "gh").chmod(0o755)
        archive = folder / f"TypstCot-{version}.zip"
        archive.touch()
        environment = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "GH_REPO": "x/x"}
        return subprocess.run([HERE / "create-draft.sh", archive, "abc", *expected],
                              env=environment, capture_output=True, text=True)

    def test_only_a_beta_draft_is_marked_as_a_rehearsal(self):
        beta = self.draft("1.1-beta.2", "1.1-beta.2").stdout
        self.assertIn("create rehearsal-1.1-beta.2.1 ", beta)
        self.assertIn("--draft", beta)
        self.assertIn("--title REHEARSAL, do not publish: TypstCot 1.1-beta.2 --prerelease", beta)
        for expected in (["1.1"], [""], []):
            stable = self.draft("1.1", *expected).stdout
            self.assertIn("create v1.1-typst.1 ", stable)
            self.assertIn("--draft", stable)
            self.assertNotIn("REHEARSAL", stable)

    def test_draft_refuses_an_app_of_another_version(self):
        result = self.draft("1.1", "1.1-beta.2")
        self.assertEqual((result.returncode, result.stdout), (1, ""))

    CASK = 'cask "typstcot" do\n  version "1.0,1"\n  sha256 "old"\n\n  name "TypstCot"\nend\n'

    def update_cask(self, tag, digest, cask=CASK):
        """Runs update-cask.sh with a stand-in for gh that describes one release."""
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        assets = [{"name": "other.zip", "digest": "sha256:" + "b" * 64}, {"name": "TypstCot-1.1.zip", "digest": digest}]
        (folder / "release.json").write_text(json.dumps({"tagName": tag, "assets": assets}))
        (folder / "gh").write_text(f'#!/bin/sh\ncat "{folder}/release.json"\n')
        (folder / "gh").chmod(0o755)
        (folder / "typstcot.rb").write_text(cask)
        environment = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "GH_REPO": "x/x"}
        result = subprocess.run([HERE / "update-cask.sh", folder / "typstcot.rb"], env=environment, capture_output=True, text=True)
        return result.returncode, (folder / "typstcot.rb").read_text()

    def test_cask_gets_the_new_version_and_checksum(self):
        expected = self.CASK.replace("1.0,1", "1.1,2").replace("old", "a" * 64)
        self.assertEqual(self.update_cask("v1.1-typst.2", "sha256:" + "a" * 64), (0, expected))

    def test_cask_is_left_alone_when_anything_is_odd(self):
        good = "sha256:" + "a" * 64
        for tag, digest in (("rehearsal-1.1-beta.2.1", good), ("v1.2-typst.1", good), ("v1.1-typst.1", None), ("v1.1-typst.1", "sha256:x")):
            self.assertEqual(self.update_cask(tag, digest), (1, self.CASK), (tag, digest))
        self.assertEqual(self.update_cask("v1.1-typst.1", good, "cask\n"), (1, "cask\n"))


# Each entry disables one safeguard: script, text to replace, replacement.
BREAKAGES = [
    ("push-merge.sh", "refs/heads/rehearsal", "refs/heads/main"),
    ("push-merge.sh", '!= "$commit"', '== "nothing"'),
    ("push-merge.sh", "-- .github TypstCot", "-- TypstCot"),
    ("merge-upstream.sh", "|| beta=''", "|| true"),
    ("merge-upstream.sh", "-- .github README.md", "-- .github"),
    ("create-draft.sh", '"$version" == "$expected"', "1 == 1"),
    ("create-draft.sh", '"$version" == *-*', "1 == 2"),
    ("release-entitlements.py", "if certificate.upper() not in", "if None in"),
    ("release-entitlements.py", "!= [CONTAINER]", "== 0"),
    ("update-cask.sh", "select(.name == $name) | ", ""),
]


def failures(script=None, old="", new=""):
    """Runs the tests on a copy of this folder, with one change, and lists what failed."""
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "TypstCot"
        shutil.copytree(HERE, copy)
        shutil.copytree(HERE.parent / STORYBOARDS, Path(folder) / STORYBOARDS)
        if script:
            text = (copy / script).read_text()
            if old not in text:
                sys.exit(f"{script} no longer contains {old!r}. Update BREAKAGES.")
            (copy / script).write_text(text.replace(old, new))
        result = subprocess.run([sys.executable, copy / "test_scripts.py"], capture_output=True, text=True)
        names = [line.split()[1] for line in result.stderr.splitlines() if line.startswith(("FAIL: ", "ERROR: "))]
        return names or (["the tests did not run"] if result.returncode else [])


def check_breakages():
    # If an unbroken copy fails, a failure in a broken one proves nothing.
    if broken := failures():
        sys.exit(f"The unbroken copy fails, so nothing was checked: {', '.join(broken)}")
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda breakage: failures(*breakage), BREAKAGES))
    for (script, old, _), names in zip(BREAKAGES, results):
        print(f"{'caught' if names else 'MISSED'}  {script}: {old}  ({', '.join(names)})")
    sys.exit(0 if all(results) else "Some breakages were not caught.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--breakages"]:
        check_breakages()
    unittest.main()
