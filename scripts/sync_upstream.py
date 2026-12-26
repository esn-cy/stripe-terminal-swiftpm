#!/usr/bin/env python3
"""Sync StripeTerminal binaryTarget URL and checksum from stripe/stripe-terminal-ios."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

UPSTREAM_REPO = "stripe/stripe-terminal-ios"

BINARY_TARGET_RE = re.compile(
    r'\.binaryTarget\(\s*'
    r'name:\s*"(?P<name>[^"]+)",\s*'
    r'url:\s*"(?P<url>[^"]+)",\s*'
    r'checksum:\s*"(?P<checksum>[0-9a-fA-F]{64})"\s*'
    r'\)',
    re.MULTILINE,
)


def fetch(url: str) -> str:
    headers = {"User-Agent": "stripe-terminal-swiftpm-sync"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def resolve_version(requested: str | None) -> str:
    if requested:
        return requested.strip()
    release = json.loads(fetch(f"https://api.github.com/repos/{UPSTREAM_REPO}/releases/latest"))
    return str(release["tag_name"]).strip()


def parse_binary_targets(manifest: str) -> dict[str, tuple[str, str]]:
    return {
        m.group("name"): (m.group("url"), m.group("checksum"))
        for m in BINARY_TARGET_RE.finditer(manifest)
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="", help="Specific upstream tag to sync (defaults to latest release)")
    parser.add_argument("--package-swift", type=Path, default=Path("Package.swift"))
    parser.add_argument("--readme", type=Path, default=Path("README.md"))
    parser.add_argument("--print-version-only", action="store_true")
    args = parser.parse_args()

    version = resolve_version(args.version or None)
    if args.print_version_only:
        print(version)
        return

    upstream_url = f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{version}/Package.swift"
    upstream_targets = parse_binary_targets(fetch(upstream_url))

    local_text = args.package_swift.read_text(encoding="utf-8")
    local_targets = parse_binary_targets(local_text)

    missing = sorted(name for name in local_targets if name not in upstream_targets)
    if missing:
        print(f"ERROR: Upstream {UPSTREAM_REPO}@{version} is missing targets: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)

    def replace_target(match: re.Match[str]) -> str:
        name = match.group("name")
        url, checksum = upstream_targets[name]
        return (
            f'.binaryTarget(\n'
            f'      name: "{name}",\n'
            f'      url: "{url}",\n'
            f'      checksum: "{checksum}"\n'
            f'    )'
        )

    updated_text = BINARY_TARGET_RE.sub(replace_target, local_text)
    args.package_swift.write_text(updated_text, encoding="utf-8")

    if args.readme.exists():
        readme_text = args.readme.read_text(encoding="utf-8")
        readme_text = re.sub(r'version = "[^"]+"', f'version = "{version}"', readme_text)
        readme_text = re.sub(
            r'\(https://github\.com/stripe/stripe-terminal-ios\) \(`[^`]+`\)',
            f'(https://github.com/stripe/stripe-terminal-ios) (`{version}`)',
            readme_text,
        )
        args.readme.write_text(readme_text, encoding="utf-8")

    print(f"Synced {len(local_targets)} binary target to {UPSTREAM_REPO}@{version}")


if __name__ == "__main__":
    main()
