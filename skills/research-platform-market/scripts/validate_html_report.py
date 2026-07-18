#!/usr/bin/env python3
"""Validate structural, offline, and link-safety properties of a generated dashboard."""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


class DashboardParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.errors: list[str] = []
        self.counts = {
            "h1": 0,
            "sections": 0,
            "categories": 0,
            "leaders": 0,
            "images": 0,
            "links": 0,
            "svgs": 0,
        }
        self.csp = ""
        self.ids: set[str] = set()
        self.fragments: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        classes = set(values.get("class", "").split())
        element_id = values.get("id", "")
        if element_id:
            if element_id in self.ids:
                self.errors.append(f"duplicate id: {element_id}")
            self.ids.add(element_id)
        for key in values:
            if key.lower().startswith("on"):
                self.errors.append(f"inline event handler is forbidden: {key}")
        if tag in {"base", "embed", "form", "iframe", "object"}:
            self.errors.append(f"forbidden element: {tag}")
        if tag == "h1":
            self.counts["h1"] += 1
        if tag == "section":
            self.counts["sections"] += 1
        if "category-card" in classes:
            self.counts["categories"] += 1
        if "leader-card" in classes:
            self.counts["leaders"] += 1
        if tag == "svg":
            self.counts["svgs"] += 1
        if tag == "meta" and values.get("http-equiv", "").lower() == "content-security-policy":
            self.csp = values.get("content", "")
        if tag == "meta" and values.get("http-equiv", "").lower() == "refresh":
            self.errors.append("meta refresh is forbidden")
        if tag == "script" and values.get("src"):
            self.errors.append("external script src is forbidden")
        if tag == "link" and "stylesheet" in values.get("rel", "").lower().split():
            self.errors.append("external stylesheet is forbidden")
        if tag == "img":
            self.counts["images"] += 1
            source = values.get("src", "")
            if not source.startswith(("data:image/png;base64,", "data:image/jpeg;base64,", "data:image/gif;base64,", "data:image/webp;base64,")):
                self.errors.append("every rendered image must be an embedded safe raster")
            if "alt" not in values:
                self.errors.append("image missing alt attribute")
        if tag == "a":
            self.counts["links"] += 1
            href = values.get("href", "")
            if href.startswith("#"):
                self.fragments.append(href[1:])
                return
            parsed = urlsplit(href)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname:
                self.errors.append(f"unsafe external link: {href[:100]}")
            if values.get("target") != "_blank":
                self.errors.append(f"external link does not open in a new tab: {href[:100]}")
            rel = set(values.get("rel", "").split())
            if not {"noopener", "noreferrer"}.issubset(rel):
                self.errors.append(f"external link missing noopener/noreferrer: {href[:100]}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate generated platform-market HTML.")
    parser.add_argument("html", type=Path)
    parser.add_argument("--expect-categories", type=int)
    parser.add_argument("--expect-leaders", type=int)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        document = args.html.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    parser = DashboardParser()
    parser.feed(document)
    parser.close()
    for fragment in parser.fragments:
        if fragment and fragment not in parser.ids:
            parser.errors.append(f"broken fragment link: #{fragment}")
    if parser.counts["h1"] != 1:
        parser.errors.append(f"expected one h1, found {parser.counts['h1']}")
    if parser.counts["sections"] < 5:
        parser.errors.append("expected at least five report sections")
    if args.expect_categories is not None and parser.counts["categories"] != args.expect_categories:
        parser.errors.append(
            f"expected {args.expect_categories} categories, found {parser.counts['categories']}"
        )
    if args.expect_leaders is not None and parser.counts["leaders"] != args.expect_leaders:
        parser.errors.append(
            f"expected {args.expect_leaders} leaders, found {parser.counts['leaders']}"
        )
    required_csp = {
        "default-src 'none'",
        "img-src data:",
        "connect-src 'none'",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'none'",
    }
    for directive in required_csp:
        if directive not in parser.csp:
            parser.errors.append(f"CSP missing: {directive}")
    if re.search(r"__[A-Z][A-Z_]+__", document):
        parser.errors.append("unresolved template placeholder found")
    if parser.errors:
        for error in sorted(set(parser.errors)):
            print(f"error: {error}", file=sys.stderr)
        return 1
    print(
        "HTML is valid | "
        + " | ".join(f"{key}={value}" for key, value in parser.counts.items())
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
