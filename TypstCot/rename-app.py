#!/usr/bin/env python3
"""Turns a built CotEditor.app into TypstCot.app.

Done on the finished bundle, not in the sources, so that merging a new
CotEditor release doesn't conflict with it. Text that credits or refers to
CotEditor itself, such as the About window and the donation item, is kept.
"""
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

NAME = "TypstCot"
IDENTIFIER = "io.github.jo95017.TypstCot"
# Object IDs in Main.storyboard: the app menu, About, Hide, and Quit.
MENU_KEYS = {"56.title": "CotEditor", "57.title": "CotEditor", "58.title": "About CotEditor",
             "134.title": "Hide CotEditor", "136.title": "Quit CotEditor"}


def update(path, change):
    # plutil, as Xcode writes some of these in UTF-16, which plistlib can't read
    values = plistlib.loads(subprocess.check_output(
        ["plutil", "-convert", "xml1", "-o", "-", path])) if path.exists() else {}
    change(values)
    path.write_bytes(plistlib.dumps(values))


def rename_info(info):
    info["CFBundleIdentifier"] = IDENTIFIER
    info["CFBundleName"] = info["CFBundleDisplayName"] = NAME
    info["CFBundleSpokenName"] = "Typst cot"
    info["NSHumanReadableCopyright"] += (
        "\n\nUnofficial fork of CotEditor.\nTypst support © 2026 jo95017")
    info["NSAppleEventsUsageDescription"] = info["NSAppleEventsUsageDescription"].replace("CotEditor", NAME)
    # The matching name in the code is changed in CloudSettingsManager.swift.
    container = info["NSUbiquitousContainers"].pop("iCloud.com.coteditor.CotEditor")
    container["NSUbiquitousContainerName"] = NAME
    info["NSUbiquitousContainers"][f"iCloud.{IDENTIFIER}"] = container
    # CotEditor's icon would pass this off as the original.
    for key in ("CFBundleIconFile", "CFBundleIconName"):
        info.pop(key, None)
    if icon.exists():
        shutil.copy(icon, resources / "TypstCot.icns")
        info["CFBundleIconFile"] = "TypstCot"


def rename_localized_info(strings):
    for key in ("CFBundleName", "CFBundleDisplayName"):
        if key in strings:
            strings[key] = NAME
    strings.pop("CFBundleSpokenName", None)
    if "NSAppleEventsUsageDescription" in strings:
        strings["NSAppleEventsUsageDescription"] = strings["NSAppleEventsUsageDescription"].replace("CotEditor", NAME)


def rename_menu(strings):
    for key, english in MENU_KEYS.items():
        strings[key] = strings.get(key, english).replace("CotEditor", NAME)


app = Path(sys.argv[1])
resources = app / "Contents/Resources"
icon = Path(__file__).parent / "AppIcon.icns"

update(app / "Contents/Info.plist", rename_info)
for path in resources.glob("*.lproj/InfoPlist.strings"):
    update(path, rename_localized_info)

# The command-line tool finds the app by name.
tool = app / "Contents/SharedSupport/bin/cot"
script = tool.read_text()
assert script.count("APPLICATION_NAME = 'CotEditor'") == 1
tool.write_text(script.replace("APPLICATION_NAME = 'CotEditor'", f"APPLICATION_NAME = '{NAME}'"))

menus = set(resources.glob("*.lproj/Main.strings")) | {resources / "en.lproj/Main.strings"}
for path in menus:
    update(path, rename_menu)
