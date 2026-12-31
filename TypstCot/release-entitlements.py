#!/usr/bin/env python3
"""Writes the entitlements for a signed release: the ad-hoc ones, plus iCloud.

iCloud must be allowed by the provisioning profile, and macOS refuses to open the app if
the two disagree or the profile is for another certificate. So the values come from the
profile, and a certificate that isn't in it is refused.

Usage: release-entitlements.py <decoded profile> <ad-hoc entitlements> <certificate SHA-1> <output>
"""
import hashlib
import plistlib
import sys
from pathlib import Path

CONTAINER = "iCloud.io.github.jo95017.TypstCot"

profile, entitlements = (plistlib.loads(Path(path).read_bytes()) for path in sys.argv[1:3])
certificate, output = sys.argv[3:]

if certificate.upper() not in [hashlib.sha1(data).hexdigest().upper() for data in profile["DeveloperCertificates"]]:
    sys.exit("The provisioning profile is for another certificate. Make a new one on Apple's website.")

allowed = profile["Entitlements"]
if allowed.get("com.apple.developer.icloud-container-identifiers") != [CONTAINER]:
    sys.exit(f"The provisioning profile doesn't allow {CONTAINER}.")

# Only ad-hoc signed code needs library validation off.
del entitlements["com.apple.security.cs.disable-library-validation"]
for key in ("com.apple.application-identifier",
            "com.apple.developer.team-identifier",
            "com.apple.developer.icloud-container-environment",
            "com.apple.developer.icloud-container-identifiers",
            "com.apple.developer.ubiquity-container-identifiers"):
    entitlements[key] = allowed[key]
entitlements["com.apple.developer.icloud-services"] = ["CloudDocuments"]

Path(output).write_bytes(plistlib.dumps(entitlements))
