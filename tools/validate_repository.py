#!/usr/bin/env python3
"""Run zero-dependency release checks for the public skill repository."""

from __future__ import annotations

import base64
import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "research-platform-market"
EXAMPLE = ROOT / "examples" / "synthetic-market"


def fail(message: str) -> None:
    raise RuntimeError(message)


def run(*args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if result.returncode:
        fail(f"command failed ({result.returncode}): {' '.join(args)}\n{result.stdout}")
    return result


def run_failure(*args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if result.returncode == 0:
        fail(f"command unexpectedly succeeded: {' '.join(args)}\n{result.stdout}")
    return result


def validate_frontmatter() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        fail("SKILL.md must start with YAML frontmatter")
    try:
        frontmatter = text.split("---\n", 2)[1]
    except IndexError as exc:
        raise RuntimeError("SKILL.md frontmatter is not closed") from exc
    fields: dict[str, str] = {}
    for line in frontmatter.splitlines():
        match = re.fullmatch(r"([a-z_]+):\s*(.+)", line)
        if not match:
            fail(f"unsupported frontmatter line: {line!r}")
        fields[match.group(1)] = match.group(2).strip()
    if set(fields) != {"name", "description"}:
        fail(f"frontmatter keys must be name and description, found {sorted(fields)}")
    if fields["name"] != SKILL.name:
        fail("skill folder name must match frontmatter name")
    if len(fields["name"]) > 64 or not re.fullmatch(r"[a-z0-9-]+", fields["name"]):
        fail("skill name violates naming constraints")
    if len(fields["description"]) < 80:
        fail("skill description is too short to trigger reliably")


def validate_metadata() -> None:
    metadata = (SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8")
    if "$research-platform-market" not in metadata:
        fail("agents/openai.yaml default_prompt must mention the skill explicitly")
    short_match = re.search(r'^\s*short_description:\s*"([^"]+)"', metadata, re.MULTILINE)
    if not short_match or not 25 <= len(short_match.group(1)) <= 64:
        fail("short_description must contain 25–64 characters")


def validate_tree() -> None:
    forbidden_names = {".DS_Store", ".env"}
    forbidden_fragments = (
        "/" + "Users" + "/",
        "C:\\" + "Users" + "\\",
        "github" + "_pat_",
        "gh" + "o_",
        "BEGIN " + "OPENSSH PRIVATE KEY",
        "BEGIN " + "RSA PRIVATE KEY",
    )
    text_suffixes = {".md", ".py", ".json", ".csv", ".yaml", ".yml", ".html", ".svg"}
    for path in ROOT.rglob("*"):
        if ".git" in path.parts:
            continue
        if path.name in forbidden_names or path.name == "__pycache__" or path.suffix == ".pyc":
            fail(f"generated or private file found: {path.relative_to(ROOT)}")
        if path.is_file() and path.suffix.lower() in text_suffixes:
            text = path.read_text(encoding="utf-8")
            for fragment in forbidden_fragments:
                if fragment in text:
                    fail(f"forbidden fragment {fragment!r} in {path.relative_to(ROOT)}")


def validate_python() -> None:
    for script in sorted((SKILL / "scripts").glob("*.py")):
        source = script.read_text(encoding="utf-8")
        compile(source, str(script), "exec")


def normalized_csv(path: Path) -> list[list[str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.reader(handle))


def validate_demo() -> None:
    score_script = SKILL / "scripts" / "score_opportunities.py"
    build_script = SKILL / "scripts" / "build_html_report.py"
    html_validator = SKILL / "scripts" / "validate_html_report.py"
    with tempfile.TemporaryDirectory(prefix="platform-market-check-") as temp:
        temp_dir = Path(temp)
        ranked = temp_dir / "opportunities-ranked.csv"
        dashboard = temp_dir / "dashboard.html"
        run(
            sys.executable,
            str(score_script),
            str(EXAMPLE / "opportunities.csv"),
            "--output",
            str(ranked),
        )
        if normalized_csv(ranked) != normalized_csv(EXAMPLE / "opportunities-ranked.csv"):
            fail("committed opportunity ranking is not reproducible")
        run(
            sys.executable,
            str(build_script),
            str(EXAMPLE / "report-data.json"),
            str(dashboard),
            "--no-embed-icons",
        )
        result = run(
            sys.executable,
            str(html_validator),
            str(dashboard),
            "--expect-categories",
            "3",
            "--expect-leaders",
            "9",
        )
        if "HTML is valid" not in result.stdout:
            fail("HTML validator did not report success")


def validate_security_boundaries() -> None:
    build_script = SKILL / "scripts" / "build_html_report.py"
    with tempfile.TemporaryDirectory(prefix="platform-market-security-") as temp:
        temp_dir = Path(temp)
        payload = json.loads((EXAMPLE / "report-data.json").read_text(encoding="utf-8"))
        leaders = [
            leader
            for category in payload["categories"]
            for leader in category["leaders"]
        ]
        truncated_png = b"\x89PNG\r\n\x1a\n" + b"0" * 9
        leaders[0]["icon_data"] = (
            "data:image/png;base64," + base64.b64encode(truncated_png).decode("ascii")
        )
        leaders[1]["icon_path"] = str(ROOT / "LICENSE")
        leaders[2]["icon_url"] = "http://127.0.0.1/private.png"
        leaders[3]["icon_data"] = (
            "data:image/png;base64,"
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
        )
        input_path = temp_dir / "hostile-icons.json"
        input_path.write_text(json.dumps(payload), encoding="utf-8")

        offline_output = temp_dir / "offline.html"
        result = run(sys.executable, str(build_script), str(input_path), str(offline_output))
        if "icons=0" not in result.stdout or "warnings=0" not in result.stdout:
            fail("default icon mode must perform no icon reads or network fetches")

        embedded_output = temp_dir / "embedded.html"
        result = run(
            sys.executable,
            str(build_script),
            str(input_path),
            str(embedded_output),
            "--embed-icons",
            "--allow-local-icons",
        )
        expected = (
            "invalid or truncated raster image",
            "must stay inside the input JSON directory",
            "non-public address is not allowed",
        )
        for fragment in expected:
            if fragment not in result.stdout:
                fail(f"security regression: missing diagnostic {fragment!r}")
        if "icons=1" not in result.stdout:
            fail("valid bounded inline raster icon was not embedded")

        result = run_failure(
            sys.executable,
            str(build_script),
            str(input_path),
            str(offline_output),
        )
        if "output already exists" not in result.stdout:
            fail("generator must refuse to overwrite output without --force")


def main() -> int:
    checks = (
        ("skill frontmatter", validate_frontmatter),
        ("agent metadata", validate_metadata),
        ("public tree", validate_tree),
        ("Python syntax", validate_python),
        ("synthetic demo", validate_demo),
        ("security boundaries", validate_security_boundaries),
    )
    try:
        for label, check in checks:
            check()
            print(f"✓ {label}")
    except (OSError, RuntimeError, UnicodeError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1
    print("Repository validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
