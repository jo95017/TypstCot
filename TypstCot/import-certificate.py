#!/usr/bin/env python3
"""Puts the signing certificate in a temporary keychain on a GitHub machine.

Usage: import-certificate.py <new folder>

Reads the secrets from the environment and writes them only to private files
in the folder, so that the shell never handles them. The folder ends up with
signing.keychain-db and notary.p8. Not meant for use on your own Mac: it
changes the keychain search list.
"""
import base64
import os
import secrets
import subprocess
import sys
from pathlib import Path

if os.environ.get("GITHUB_ACTIONS") != "true":
    sys.exit("This is only for GitHub Actions.")

os.umask(0o077)
folder = Path(sys.argv[1])
folder.mkdir()
keychain = str(folder / "signing.keychain-db")
certificate = folder / "id.p12"


def security(*arguments):
    result = subprocess.run(["security", *arguments], capture_output=True)
    if result.returncode:
        # Name the step only: the arguments can include a password.
        sys.exit(f"security {arguments[0]} failed: {result.stderr.decode()}")


(folder / "notary.p8").write_text(os.environ["NOTARY_KEY"].strip() + "\n")
certificate.write_bytes(base64.b64decode(os.environ["DEVELOPER_ID_P12"]))
password = secrets.token_hex(24)

security("create-keychain", "-p", password, keychain)
security("set-keychain-settings", "-lut", "14400", keychain)
security("unlock-keychain", "-p", password, keychain)
security("import", str(certificate), "-k", keychain, "-P", os.environ["DEVELOPER_ID_PASSWORD"],
         "-T", "/usr/bin/codesign")
certificate.unlink()
# Lets codesign use the key without a prompt that nobody could answer.
security("set-key-partition-list", "-S", "apple-tool:,apple:", "-s", "-k", password, keychain)
security("list-keychains", "-d", "user", "-s", keychain, "login.keychain-db")
