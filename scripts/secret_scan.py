"""Scan documentation for common secret markers without printing secret values."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    markers = ("sk-", "AKIA", "-----BEGIN PRIVATE KEY-----")
    findings = 0
    for path in ROOT.joinpath("docs").rglob("*"):
        if not path.is_file():
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(lines, start=1):
            for marker in markers:
                if marker not in line:
                    continue
                findings += 1
                prefix = line.split(marker, 1)[0]
                print(f"{path.relative_to(ROOT)}:{number}: {prefix}{marker}<redacted>")
                break
    print(f"findings={findings}")


if __name__ == "__main__":
    main()
