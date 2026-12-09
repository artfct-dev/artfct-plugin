"""Read, check or bump the plugin version across every manifest.

    python3 scripts/version.py --check          fail unless all manifests agree
    python3 scripts/version.py --print          print the current version
    python3 scripts/version.py patch|minor|major|X.Y.Z
                                                bump every manifest, then rebuild claude-directory/
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = [
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".antigravity-plugin/plugin.json",
    ".cursor-plugin/plugin.json",
]
VERSION_LINE = re.compile(r'^(\s*"version":\s*")(\d+\.\d+\.\d+)(")', re.MULTILINE)


def read_versions() -> dict[str, str]:
    versions = {}
    for name in MANIFESTS:
        match = VERSION_LINE.search((ROOT / name).read_text())
        if not match:
            sys.exit(f"{name}: no version field found")
        versions[name] = match.group(2)
    return versions


def current_version() -> str:
    versions = read_versions()
    if len(set(versions.values())) != 1:
        sys.exit(f"Manifest versions disagree: {versions}")
    return next(iter(versions.values()))


def next_version(current: str, bump: str) -> str:
    if re.fullmatch(r"\d+\.\d+\.\d+", bump):
        return bump
    major, minor, patch = (int(part) for part in current.split("."))
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    if bump == "patch":
        return f"{major}.{minor}.{patch + 1}"
    sys.exit(f"Unknown bump '{bump}': use patch, minor, major or X.Y.Z")


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    arg = sys.argv[1]
    if arg == "--print":
        print(current_version())
    elif arg == "--check":
        print(f"All manifests are at {current_version()}")
    else:
        new = next_version(current_version(), arg)
        for name in MANIFESTS:
            path = ROOT / name
            path.write_text(VERSION_LINE.sub(rf"\g<1>{new}\g<3>", path.read_text(), count=1))
        subprocess.run([sys.executable, str(ROOT / "scripts/build-claude-directory.py")], check=True)
        print(new)


main()
