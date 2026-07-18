#!/usr/bin/env python3
"""Build a self-contained platform-market HTML dashboard from normalized JSON."""

from __future__ import annotations

import argparse
import base64
import binascii
import copy
import hashlib
import html
import ipaddress
import json
import math
import os
import socket
import struct
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any


URL_FIELDS = {"url", "source_url", "platform_url", "developer_url", "icon_url"}
TOP_LEVEL_ARRAYS = (
    "kpis",
    "viability",
    "demand_mix",
    "categories",
    "economics",
    "opportunities",
    "risks",
    "scenarios",
    "unknowns",
    "sources",
    "limitations",
)
MAX_IMAGE_PIXELS = 16_777_216
MAX_INPUT_BYTES = 10_000_000
MAX_CATEGORIES = 100
MAX_LEADERS = 500
ALLOWED_OPPORTUNITY_STATUS = {"channel strategy", "product hypothesis", "anti-niche"}


RU = {
    "contents": "Содержание",
    "overview": "Решение",
    "dashboard": "Панель рынка",
    "viability": "Жизнеспособность",
    "sensitivity": "Чувствительность оценки",
    "demand": "Структура спроса",
    "leader_chart": "Спрос и качество лидеров",
    "leader_chart_depth": "Рейтинг × глубина оценок",
    "leader_chart_activity": "Рейтинг × месячные загрузки",
    "chart_data": "Показать данные графика",
    "opportunities": "Куда бить",
    "economics": "Экономика и выход на рынок",
    "categories": "Категории и лидеры",
    "risks": "Риски и сценарии",
    "unknowns": "Неизвестные и ограничения",
    "sources": "Источники",
    "best_move": "Лучший следующий ход",
    "main_risk": "Главный риск",
    "confidence": "Уверенность",
    "weight": "Вес",
    "source": "Источник",
    "claim": "Тип данных",
    "value": "Значение",
    "implication": "Вывод для входа",
    "surface": "Поверхность",
    "period": "Период",
    "accessed": "Проверено",
    "caveat": "Оговорка",
    "search": "Поиск категории, продукта или издателя",
    "all_surfaces": "Все поверхности",
    "shown": "Показано категорий",
    "category": "Категория",
    "product": "Продукт",
    "publisher": "Издатель",
    "rating": "Рейтинг",
    "rating_count": "Оценки",
    "downloads": "Загрузки",
    "monthly_downloads": "За месяц",
    "weekly_downloads": "За неделю",
    "price": "Цена",
    "monetization": "Монетизация",
    "updated": "Обновлено",
    "link_unavailable": "Ссылка недоступна",
    "why": "Почему",
    "invalidator": "Что опровергнет",
    "next_test": "Следующая проверка",
    "probability": "Вероятность",
    "impact": "Влияние",
    "trigger": "Сигнал",
    "mitigation": "Снижение риска",
    "scenario": "Сценарий",
    "effect": "Эффект",
    "action": "Действие",
    "why_matters": "Почему важно",
    "validation": "Как проверить",
    "method": "Метод и ограничения",
    "generated": "Сформировано",
    "icon_coverage": "Иконки встроены",
    "direct_links": "Прямые ссылки",
    "no_data": "Недостаточно сопоставимых открытых данных для графика.",
}

EN = {
    "contents": "Contents",
    "overview": "Decision",
    "dashboard": "Market dashboard",
    "viability": "Viability",
    "sensitivity": "Score sensitivity",
    "demand": "Demand mix",
    "leader_chart": "Leader demand and quality",
    "leader_chart_depth": "Rating × rating depth",
    "leader_chart_activity": "Rating × monthly downloads",
    "chart_data": "Show chart data",
    "opportunities": "Where to enter",
    "economics": "Economics and route to market",
    "categories": "Categories and leaders",
    "risks": "Risks and scenarios",
    "unknowns": "Unknowns and limitations",
    "sources": "Sources",
    "best_move": "Best next move",
    "main_risk": "Main risk",
    "confidence": "Confidence",
    "weight": "Weight",
    "source": "Source",
    "claim": "Claim type",
    "value": "Value",
    "implication": "Entrant implication",
    "surface": "Surface",
    "period": "Period",
    "accessed": "Accessed",
    "caveat": "Caveat",
    "search": "Search category, product, or publisher",
    "all_surfaces": "All surfaces",
    "shown": "Categories shown",
    "category": "Category",
    "product": "Product",
    "publisher": "Publisher",
    "rating": "Rating",
    "rating_count": "Ratings",
    "downloads": "Downloads",
    "monthly_downloads": "Monthly",
    "weekly_downloads": "Weekly",
    "price": "Price",
    "monetization": "Monetization",
    "updated": "Updated",
    "link_unavailable": "Link unavailable",
    "why": "Why",
    "invalidator": "Invalidator",
    "next_test": "Next test",
    "probability": "Probability",
    "impact": "Impact",
    "trigger": "Trigger",
    "mitigation": "Mitigation",
    "scenario": "Scenario",
    "effect": "Effect",
    "action": "Action",
    "why_matters": "Why it matters",
    "validation": "Validation",
    "method": "Method and limitations",
    "generated": "Generated",
    "icon_coverage": "Icons embedded",
    "direct_links": "Direct links",
    "no_data": "Not enough comparable public data for this chart.",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a self-contained HTML market-research dashboard."
    )
    parser.add_argument("input", type=Path, help="Normalized report JSON")
    parser.add_argument("output", type=Path, help="Output HTML file")
    parser.add_argument(
        "--template",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "assets" / "html-report-template.html",
        help="HTML template path",
    )
    parser.add_argument(
        "--embed-icons",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Fetch and embed safe raster icons from public URLs (default: disabled)",
    )
    parser.add_argument("--icon-timeout", type=float, default=8.0)
    parser.add_argument("--icon-max-bytes", type=int, default=750_000)
    parser.add_argument("--icon-max-count", type=int, default=64)
    parser.add_argument("--icon-max-total-bytes", type=int, default=12_000_000)
    parser.add_argument("--icon-workers", type=int, default=8)
    parser.add_argument(
        "--allow-local-icons",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Allow icon_path files contained by the input JSON directory (default: disabled)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing output file (default: refuse to overwrite)",
    )
    return parser.parse_args()


def number(value: Any, name: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric")
    result = float(value)
    if not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}")
    return result


def validate(data: dict[str, Any]) -> list[str]:
    warnings: list[str] = []
    if data.get("schema_version") != "1.0":
        raise ValueError('schema_version must be exactly "1.0"')
    meta = data.get("meta")
    verdict = data.get("verdict")
    if not isinstance(meta, dict):
        raise ValueError("meta must be an object")
    if not isinstance(verdict, dict):
        raise ValueError("verdict must be an object")
    for key in (
        "platform",
        "title",
        "as_of",
        "geography",
        "decision",
        "locale",
        "ranking_rule",
        "methodology",
    ):
        if not isinstance(meta.get(key), str) or not meta[key].strip():
            raise ValueError(f"meta.{key} must be a non-empty string")
    for key in ("label", "summary", "best_move", "main_risk"):
        if not isinstance(verdict.get(key), str) or not verdict[key].strip():
            raise ValueError(f"verdict.{key} must be a non-empty string")
    number(verdict.get("score"), "verdict.score", 0, 100)
    number(verdict.get("confidence"), "verdict.confidence", 0, 1)
    sensitivity = verdict.setdefault("sensitivity", [])
    if not isinstance(sensitivity, list):
        raise ValueError("verdict.sensitivity must be an array")
    for index, scenario in enumerate(sensitivity):
        if not isinstance(scenario, dict) or not isinstance(scenario.get("name"), str):
            raise ValueError(f"verdict.sensitivity[{index}] requires name")
        number(scenario.get("score"), f"verdict.sensitivity[{index}].score", 0, 100)
    for key in TOP_LEVEL_ARRAYS:
        data.setdefault(key, [])
        if not isinstance(data[key], list):
            raise ValueError(f"{key} must be an array")
    for index, row in enumerate(data["viability"]):
        if not isinstance(row, dict) or not row.get("label"):
            raise ValueError(f"viability[{index}] requires label")
        number(row.get("score"), f"viability[{index}].score", 0, 5)
        if "weight" in row and row["weight"] is not None:
            number(row["weight"], f"viability[{index}].weight", 0, 1)
        if "confidence" in row and row["confidence"] is not None:
            number(row["confidence"], f"viability[{index}].confidence", 0, 1)
    if data["viability"]:
        if len(data["viability"]) != 6:
            raise ValueError("viability must contain exactly six dimensions when present")
        weight_total = sum(float(row.get("weight") or 0) for row in data["viability"])
        if not math.isclose(weight_total, 1.0, abs_tol=1e-6):
            raise ValueError(f"viability weights must sum to 1, found {weight_total:g}")
    seen_category_keys: set[tuple[str, str]] = set()
    if len(data["categories"]) > MAX_CATEGORIES:
        raise ValueError(f"categories exceeds safety limit of {MAX_CATEGORIES}")
    leader_total = 0
    for category_index, category in enumerate(data["categories"]):
        if not isinstance(category, dict):
            raise ValueError(f"categories[{category_index}] must be an object")
        name = category.get("name")
        surface = category.get("surface", "other")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"categories[{category_index}] requires name")
        key = (str(surface), name)
        if key in seen_category_keys:
            warnings.append(f"duplicate category: {surface}/{name}")
        seen_category_keys.add(key)
        leaders = category.setdefault("leaders", [])
        if not isinstance(leaders, list):
            raise ValueError(f"categories[{category_index}].leaders must be an array")
        leader_total += len(leaders)
        if leader_total > MAX_LEADERS:
            raise ValueError(f"leaders exceeds safety limit of {MAX_LEADERS}")
        ranks: set[int] = set()
        for leader_index, leader in enumerate(leaders):
            if not isinstance(leader, dict) or not leader.get("name"):
                raise ValueError(
                    f"categories[{category_index}].leaders[{leader_index}] requires name"
                )
            rank = leader.get("rank", leader_index + 1)
            if isinstance(rank, bool) or not isinstance(rank, int) or rank < 1:
                raise ValueError(
                    f"categories[{category_index}].leaders[{leader_index}].rank must be a positive integer"
                )
            if rank in ranks:
                warnings.append(f"duplicate rank {rank} in category {name}")
            ranks.add(rank)
            leader["rank"] = rank
            if leader.get("rating") is not None:
                number(
                    leader["rating"],
                    f"categories[{category_index}].leaders[{leader_index}].rating",
                    0,
                    5,
                )
            for field in ("rating_count", "weekly_downloads", "monthly_downloads"):
                if leader.get(field) is not None:
                    number(
                        leader[field],
                        f"categories[{category_index}].leaders[{leader_index}].{field}",
                        0,
                        10**15,
                    )
    for index, opportunity in enumerate(data["opportunities"]):
        if not isinstance(opportunity, dict) or not opportunity.get("name"):
            raise ValueError(f"opportunities[{index}] requires name")
        for field in ("raw_score", "adjusted_score"):
            if opportunity.get(field) is not None:
                number(opportunity[field], f"opportunities[{index}].{field}", 0, 100)
        if opportunity.get("confidence") is not None:
            number(opportunity["confidence"], f"opportunities[{index}].confidence", 0, 1)
        status = opportunity.get("status")
        if status not in ALLOWED_OPPORTUNITY_STATUS:
            raise ValueError(
                f"opportunities[{index}].status must be one of "
                + ", ".join(sorted(ALLOWED_OPPORTUNITY_STATUS))
            )
    source_ids: set[str] = set()
    required_source_fields = {
        "id",
        "title",
        "url",
        "tier",
        "period",
        "accessed",
        "claim_type",
        "caveat",
    }
    for index, source in enumerate(data["sources"]):
        if not isinstance(source, dict):
            raise ValueError(f"sources[{index}] must be an object")
        missing = [
            field
            for field in sorted(required_source_fields)
            if not isinstance(source.get(field), str) or not source[field].strip()
        ]
        if missing:
            raise ValueError(f"sources[{index}] missing non-empty fields: {', '.join(missing)}")
        if source["id"] in source_ids:
            raise ValueError(f"duplicate source id: {source['id']}")
        source_ids.add(source["id"])
    return warnings


def safe_web_url(value: Any) -> str:
    if not isinstance(value, str) or not value or any(ord(char) < 32 for char in value):
        return ""
    try:
        parsed = urllib.parse.urlsplit(value)
        if parsed.scheme.lower() not in {"http", "https"}:
            return ""
        if not parsed.hostname or parsed.username or parsed.password:
            return ""
        parsed.hostname.encode("idna")
        return urllib.parse.urlunsplit(parsed)
    except (UnicodeError, ValueError):
        return ""


def sanitize_urls(value: Any, warnings: list[str], path: str = "root") -> None:
    if isinstance(value, dict):
        for key, item in list(value.items()):
            child_path = f"{path}.{key}"
            if key in URL_FIELDS and item not in (None, ""):
                safe = safe_web_url(item)
                if not safe:
                    warnings.append(f"removed unsafe URL at {child_path}")
                    value[key] = ""
                else:
                    value[key] = safe
            else:
                sanitize_urls(item, warnings, child_path)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            sanitize_urls(item, warnings, f"{path}[{index}]")


def ensure_public_url(url: str) -> None:
    safe = safe_web_url(url)
    if not safe:
        raise ValueError("unsafe URL")
    host = urllib.parse.urlsplit(safe).hostname or ""
    if host.lower() == "localhost" or host.lower().endswith(".localhost"):
        raise ValueError("local host is not allowed")
    try:
        addresses = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"DNS resolution failed: {exc}") from exc
    if not addresses:
        raise ValueError("host resolved to no addresses")
    for address in addresses:
        ip = ipaddress.ip_address(address[4][0].split("%", 1)[0])
        if not ip.is_global:
            raise ValueError(f"non-public address is not allowed: {ip}")


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, max_redirects: int = 3) -> None:
        super().__init__()
        self.max_redirects = max_redirects
        self.redirects = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        self.redirects += 1
        if self.redirects > self.max_redirects:
            raise urllib.error.HTTPError(newurl, code, "too many redirects", headers, fp)
        ensure_public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def image_dimensions(content: bytes, mime: str) -> tuple[int, int] | None:
    if (
        mime == "image/png"
        and len(content) >= 24
        and content[12:16] == b"IHDR"
    ):
        return struct.unpack(">II", content[16:24])
    if mime == "image/gif" and len(content) >= 13:
        return struct.unpack("<HH", content[6:10])
    if mime == "image/jpeg":
        offset = 2
        while offset + 9 < len(content):
            if content[offset] != 0xFF:
                offset += 1
                continue
            marker = content[offset + 1]
            offset += 2
            if marker in {0xD8, 0xD9}:
                continue
            if offset + 2 > len(content):
                return None
            length = int.from_bytes(content[offset : offset + 2], "big")
            if length < 2 or offset + length > len(content):
                return None
            if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB}:
                if length >= 7:
                    height = int.from_bytes(content[offset + 3 : offset + 5], "big")
                    width = int.from_bytes(content[offset + 5 : offset + 7], "big")
                    return width, height
                return None
            offset += length
    if mime == "image/webp":
        if len(content) >= 30 and content[12:16] == b"VP8X":
            width = 1 + int.from_bytes(content[24:27], "little")
            height = 1 + int.from_bytes(content[27:30], "little")
            return width, height
        if (
            len(content) >= 30
            and content[12:16] == b"VP8 "
            and content[23:26] == b"\x9d\x01\x2a"
        ):
            width = int.from_bytes(content[26:28], "little") & 0x3FFF
            height = int.from_bytes(content[28:30], "little") & 0x3FFF
            return width, height
        if len(content) >= 25 and content[12:16] == b"VP8L" and content[20] == 0x2F:
            bits = int.from_bytes(content[21:25], "little")
            width = (bits & 0x3FFF) + 1
            height = ((bits >> 14) & 0x3FFF) + 1
            return width, height
    return None


def detect_raster(content: bytes) -> str:
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if len(content) >= 16 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("unsupported or invalid raster image")


def raster_container_is_complete(content: bytes, mime: str) -> bool:
    if mime == "image/png":
        offset = 8
        first_chunk = True
        while offset + 12 <= len(content):
            length = int.from_bytes(content[offset : offset + 4], "big")
            chunk_type = content[offset + 4 : offset + 8]
            data_start = offset + 8
            data_end = data_start + length
            crc_end = data_end + 4
            if crc_end > len(content):
                return False
            expected_crc = int.from_bytes(content[data_end:crc_end], "big")
            actual_crc = zlib.crc32(chunk_type)
            actual_crc = zlib.crc32(content[data_start:data_end], actual_crc) & 0xFFFFFFFF
            if actual_crc != expected_crc:
                return False
            if first_chunk and (chunk_type != b"IHDR" or length != 13):
                return False
            first_chunk = False
            if chunk_type == b"IEND":
                return length == 0 and crc_end == len(content)
            offset = crc_end
        return False
    if mime == "image/jpeg":
        return content.startswith(b"\xff\xd8") and content.endswith(b"\xff\xd9")
    if mime == "image/gif":
        return len(content) >= 14 and content.endswith(b"\x3b") and b"\x2c" in content[13:-1]
    if mime == "image/webp":
        return len(content) >= 20 and int.from_bytes(content[4:8], "little") + 8 == len(content)
    return False


def encode_raster(content: bytes, max_bytes: int) -> str:
    if not content or len(content) > max_bytes:
        raise ValueError("icon is empty or oversized")
    mime = detect_raster(content)
    if not raster_container_is_complete(content, mime):
        raise ValueError("invalid or truncated raster image")
    dimensions = image_dimensions(content, mime)
    if dimensions is None:
        raise ValueError("invalid or truncated raster image")
    if dimensions[0] < 1 or dimensions[1] < 1:
        raise ValueError("invalid icon dimensions")
    if dimensions[0] * dimensions[1] > MAX_IMAGE_PIXELS:
        raise ValueError("icon dimensions exceed safety limit")
    payload = base64.b64encode(content).decode("ascii")
    return f"data:{mime};base64,{payload}"


def canonical_data_icon(value: str, max_bytes: int) -> str:
    if not value.startswith("data:image/") or ";base64," not in value:
        raise ValueError("invalid image data URI")
    _, encoded = value.split(",", 1)
    max_encoded = 4 * ((max_bytes + 2) // 3)
    if len(encoded) > max_encoded:
        raise ValueError("icon data URI is oversized")
    try:
        content = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError("invalid base64 image") from exc
    return encode_raster(content, max_bytes)


def fetch_icon(url: str, timeout: float, max_bytes: int) -> str:
    ensure_public_url(url)
    handler = SafeRedirectHandler()
    opener = urllib.request.build_opener(handler)
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "PlatformMarketResearchDashboard/1.0",
            "Accept": "image/webp,image/png,image/jpeg,image/gif;q=0.8,*/*;q=0.1",
        },
    )
    with opener.open(request, timeout=timeout) as response:
        ensure_public_url(response.geturl())
        content = response.read(max_bytes + 1)
    return encode_raster(content, max_bytes)


def embed_icons(
    data: dict[str, Any], args: argparse.Namespace, warnings: list[str]
) -> dict[str, int]:
    leaders = [
        leader
        for category in data["categories"]
        for leader in category.get("leaders", [])
        if isinstance(leader, dict)
    ]
    stats = {
        "leaders": len(leaders),
        "direct_links": sum(bool(leader.get("url")) for leader in leaders),
        "icon_sources": 0,
        "icons_embedded": 0,
        "icon_fallbacks": 0,
    }
    remote_urls: set[str] = set()
    input_directory = args.input.resolve().parent
    for leader in leaders:
        leader.pop("_icon_data", None)
        data_icon = leader.get("icon_data")
        icon_path = leader.get("icon_path")
        icon_url = leader.get("icon_url")
        if data_icon or icon_path or icon_url:
            stats["icon_sources"] += 1
        if not args.embed_icons:
            continue
        if data_icon:
            try:
                leader["_icon_data"] = canonical_data_icon(data_icon, args.icon_max_bytes)
            except ValueError as exc:
                warnings.append(f"{leader.get('name')}: {exc}")
        elif icon_path:
            if not args.allow_local_icons:
                warnings.append(
                    f"{leader.get('name')}: local icon_path ignored; use --allow-local-icons only with trusted JSON"
                )
            else:
                try:
                    candidate = Path(icon_path).expanduser()
                    if not candidate.is_absolute():
                        candidate = input_directory / candidate
                    candidate = candidate.resolve(strict=True)
                    if not candidate.is_relative_to(input_directory):
                        raise ValueError("local icon_path must stay inside the input JSON directory")
                    leader["_icon_data"] = encode_raster(
                        candidate.read_bytes(), args.icon_max_bytes
                    )
                except (OSError, ValueError) as exc:
                    warnings.append(f"{leader.get('name')}: local icon failed: {exc}")
        elif icon_url:
            remote_urls.add(icon_url)

    if len(remote_urls) > args.icon_max_count:
        kept = set(sorted(remote_urls)[: args.icon_max_count])
        warnings.append(
            f"remote icon limit reached: fetching {len(kept)} of {len(remote_urls)} unique URLs"
        )
        remote_urls = kept

    fetched: dict[str, str] = {}
    if remote_urls:
        workers = max(1, min(args.icon_workers, 16))
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(fetch_icon, url, args.icon_timeout, args.icon_max_bytes): url
                for url in sorted(remote_urls)
            }
            for future in as_completed(futures):
                url = futures[future]
                try:
                    fetched[url] = future.result()
                except (OSError, ValueError, urllib.error.URLError) as exc:
                    warnings.append(f"icon fetch failed for {url}: {exc}")
    for leader in leaders:
        if not leader.get("_icon_data") and leader.get("icon_url") in fetched:
            leader["_icon_data"] = fetched[leader["icon_url"]]
        if leader.get("_icon_data"):
            stats["icons_embedded"] += 1
        else:
            stats["icon_fallbacks"] += 1
    total_icon_bytes = sum(
        len(leader.get("_icon_data", "").partition(",")[2]) * 3 // 4
        for leader in leaders
        if leader.get("_icon_data")
    )
    if total_icon_bytes > args.icon_max_total_bytes:
        raise ValueError(
            f"embedded icons exceed aggregate safety limit of {args.icon_max_total_bytes} bytes"
        )
    return stats


def esc(value: Any) -> str:
    if value is None or value == "":
        return "—"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return html.escape(str(value), quote=True)


def attr(value: Any) -> str:
    return html.escape(str(value), quote=True)


def external_link(url: str, label: Any, class_name: str = "") -> str:
    safe = safe_web_url(url)
    if not safe:
        return f'<span class="{attr(class_name)}">{esc(label)}</span>'
    return (
        f'<a class="{attr(class_name)}" href="{attr(safe)}" target="_blank" '
        f'rel="noopener noreferrer external">{esc(label)}</a>'
    )


def format_integer(value: Any) -> str:
    if value is None or value == "":
        return "—"
    try:
        return f"{int(float(value)):,}".replace(",", " ")
    except (TypeError, ValueError):
        return esc(value)


def initials(name: str) -> str:
    words = [word for word in name.replace("-", " ").split() if word]
    return "".join(word[0].upper() for word in words[:2]) or "?"


def monogram(name: str) -> str:
    hue = int(hashlib.sha256(name.encode("utf-8")).hexdigest()[:6], 16) % 360
    return (
        f'<span class="leader-monogram" style="--mono-hue:{hue}" aria-hidden="true">'
        f"{esc(initials(name))}</span>"
    )


def icon_markup(leader: dict[str, Any]) -> str:
    name = str(leader.get("name", "?"))
    data_uri = leader.get("_icon_data")
    if not data_uri:
        return monogram(name)
    return (
        f'<img class="leader-icon" src="{attr(data_uri)}" alt="" '
        f'loading="lazy" width="52" height="52">'
    )


def source_badge(claim_type: Any) -> str:
    value = str(claim_type or "evidence")
    slug = "".join(char if char.isalnum() else "-" for char in value.lower()).strip("-")
    return f'<span class="claim-badge claim-{attr(slug)}">{esc(value)}</span>'


def section_heading(section_id: str, title: str, subtitle: str = "") -> str:
    detail = f'<p class="section-subtitle">{esc(subtitle)}</p>' if subtitle else ""
    return (
        f'<header class="section-header"><div><span class="eyebrow">{esc(section_id)}</span>'
        f'<h2 id="{attr(section_id)}">{esc(title)}</h2>{detail}</div></header>'
    )


def render_kpis(data: dict[str, Any], labels: dict[str, str]) -> str:
    cards = []
    for row in data["kpis"]:
        if not isinstance(row, dict):
            continue
        content = (
            f'<div class="kpi-top"><span class="kpi-label">{esc(row.get("label"))}</span>'
            f'{source_badge(row.get("claim_type"))}</div>'
            f'<strong class="kpi-value">{esc(row.get("value"))}</strong>'
            f'<span class="kpi-period">{esc(row.get("period"))}</span>'
            f'<p>{esc(row.get("context"))}</p>'
        )
        url = safe_web_url(row.get("source_url"))
        if url:
            cards.append(
                f'<a class="kpi-card" href="{attr(url)}" target="_blank" '
                f'rel="noopener noreferrer external">{content}<span class="card-link">↗</span></a>'
            )
        else:
            cards.append(f'<article class="kpi-card">{content}</article>')
    if not cards:
        return ""
    return f'<div class="kpi-grid">{"".join(cards)}</div>'


def render_viability(data: dict[str, Any], labels: dict[str, str]) -> str:
    rows = []
    for item in data["viability"]:
        if not isinstance(item, dict):
            continue
        score = number(item.get("score"), "viability score", 0, 5)
        weight = item.get("weight")
        confidence = item.get("confidence")
        meta = []
        if weight is not None:
            meta.append(f'{labels["weight"]}: {float(weight) * 100:.0f}%')
        if confidence is not None:
            meta.append(f'{labels["confidence"]}: {float(confidence):.2f}')
        source = external_link(item.get("source_url", ""), labels["source"], "micro-link")
        if not item.get("source_url"):
            source = ""
        rows.append(
            '<article class="metric-row">'
            f'<div class="metric-copy"><strong>{esc(item.get("label"))}</strong>'
            f'<span>{esc(" · ".join(meta))}</span><p>{esc(item.get("evidence"))} {source}</p></div>'
            f'<div class="metric-score"><span>{score:.1f}/5</span>'
            f'<div class="meter" role="img" aria-label="{attr(item.get("label"))}: {score:.1f} of 5">'
            f'<i style="width:{score / 5 * 100:.1f}%"></i></div></div></article>'
        )
    return "".join(rows) or f'<p class="empty-note">{esc(labels["no_data"])}</p>'


def render_sensitivity(data: dict[str, Any], labels: dict[str, str]) -> str:
    scenarios = data.get("verdict", {}).get("sensitivity") or []
    valid = [row for row in scenarios if isinstance(row, dict) and isinstance(row.get("score"), (int, float))]
    if len(valid) < 2:
        return ""
    bars = []
    for row in valid:
        score = number(row["score"], "sensitivity score", 0, 100)
        bars.append(
            f'<div class="compact-bar"><span>{esc(row.get("name"))}</span>'
            f'<div class="bar-track"><i style="width:{score:.1f}%"></i></div>'
            f'<strong>{score:.0f}</strong></div>'
        )
    return (
        f'<article class="panel"><h3>{esc(labels["sensitivity"])}</h3>'
        f'{"".join(bars)}</article>'
    )


def render_demand_mix(data: dict[str, Any], labels: dict[str, str]) -> str:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in data["demand_mix"]:
        if not isinstance(row, dict) or not isinstance(row.get("value"), (int, float)):
            continue
        key = (str(row.get("scope") or ""), str(row.get("unit") or ""))
        groups.setdefault(key, []).append(row)
    panels = []
    for (scope, unit), rows in groups.items():
        if len(rows) < 2:
            continue
        maximum = max(float(row["value"]) for row in rows) or 1
        bars = []
        for row in rows:
            value = float(row["value"])
            source = safe_web_url(row.get("source_url"))
            label = external_link(source, row.get("label"), "bar-label") if source else f'<span class="bar-label">{esc(row.get("label"))}</span>'
            bars.append(
                f'<div class="demand-row">{label}<div class="bar-track">'
                f'<i style="width:{value / maximum * 100:.1f}%"></i></div>'
                f'<strong>{value:g}{esc(unit)}</strong></div>'
            )
        panels.append(
            f'<article class="panel"><h3>{esc(scope or labels["demand"])}</h3>'
            f'<p class="panel-note">{esc(unit)}</p>{"".join(bars)}</article>'
        )
    return "".join(panels)


def render_opportunities(data: dict[str, Any], labels: dict[str, str]) -> str:
    items = [row for row in data["opportunities"] if isinstance(row, dict)]
    items.sort(
        key=lambda row: (
            row.get("rank") if isinstance(row.get("rank"), int) else 10**6,
            -float(row.get("adjusted_score") or 0),
        )
    )
    cards = []
    for position, row in enumerate(items, start=1):
        score = float(row.get("adjusted_score") or row.get("raw_score") or 0)
        confidence = row.get("confidence")
        rank = row.get("rank") if row.get("rank") is not None else "—"
        status = row.get("status") or "hypothesis"
        name = external_link(row.get("source_url", ""), row.get("name"), "opportunity-title")
        details = []
        if row.get("why"):
            details.append(f'<p><b>{esc(labels["why"])}:</b> {esc(row.get("why"))}</p>')
        if row.get("invalidator"):
            details.append(f'<p><b>{esc(labels["invalidator"])}:</b> {esc(row.get("invalidator"))}</p>')
        if row.get("next_test"):
            details.append(f'<p><b>{esc(labels["next_test"])}:</b> {esc(row.get("next_test"))}</p>')
        confidence_text = "—" if confidence is None else f"{float(confidence):.2f}"
        cards.append(
            f'<article class="opportunity-card status-{attr(str(status).lower().replace(" ", "-"))}">'
            f'<div class="opportunity-rank">{esc(rank)}</div><div class="opportunity-main">'
            f'<div class="opportunity-head">{name}{source_badge(status)}</div>'
            f'<div class="score-line"><div class="bar-track"><i style="width:{max(0, min(score, 100)):.1f}%"></i></div>'
            f'<strong>{score:.1f}</strong><span>{esc(labels["confidence"])} {confidence_text}</span></div>'
            f'{"".join(details)}</div></article>'
        )
    return "".join(cards) or f'<p class="empty-note">{esc(labels["no_data"])}</p>'


def render_economics(data: dict[str, Any], labels: dict[str, str]) -> str:
    rows = []
    for row in data["economics"]:
        if not isinstance(row, dict):
            continue
        label = external_link(row.get("source_url", ""), row.get("label"), "table-link")
        rows.append(
            f'<tr><th>{label}</th><td>{esc(row.get("value"))}</td>'
            f'<td>{esc(row.get("implication"))}</td></tr>'
        )
    if not rows:
        return ""
    return (
        '<div class="table-wrap"><table><thead><tr>'
        f'<th>{esc(labels["economics"])}</th><th>{esc(labels["value"])}</th><th>{esc(labels["implication"])}</th>'
        f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    )


def leader_metric(leader: dict[str, Any], labels: dict[str, str]) -> str:
    metrics = []
    if leader.get("rating") is not None:
        rating = float(leader["rating"])
        count = leader.get("rating_count")
        text = f"★ {rating:.2f}"
        if count is not None:
            text += f" · {format_integer(count)}"
        metrics.append(text)
    if leader.get("monthly_downloads") is not None:
        metrics.append(f'{labels["monthly_downloads"]}: {format_integer(leader.get("monthly_downloads"))}')
    if leader.get("weekly_downloads") is not None:
        metrics.append(f'{labels["weekly_downloads"]}: {format_integer(leader.get("weekly_downloads"))}')
    if leader.get("downloads"):
        metrics.append(f'{labels["downloads"]}: {esc(leader.get("downloads"))}')
    return " · ".join(metrics)


def render_leader(leader: dict[str, Any], labels: dict[str, str]) -> str:
    name = str(leader.get("name") or "?")
    url = safe_web_url(leader.get("url"))
    title = external_link(url, name, "leader-title") if url else f'<span class="leader-title">{esc(name)}</span>'
    link_status = "" if url else f'<span class="missing-link">{esc(labels["link_unavailable"])}</span>'
    facts = []
    if leader.get("publisher"):
        publisher = external_link(leader.get("developer_url", ""), leader.get("publisher"), "micro-link")
        facts.append(f'<span><b>{esc(labels["publisher"])}:</b> {publisher}</span>')
    if leader.get("price"):
        facts.append(f'<span><b>{esc(labels["price"])}:</b> {esc(leader.get("price"))}</span>')
    monetization = leader.get("monetization")
    if isinstance(monetization, list) and monetization:
        facts.append(f'<span><b>{esc(labels["monetization"])}:</b> {esc(", ".join(map(str, monetization)))}</span>')
    elif monetization:
        facts.append(f'<span><b>{esc(labels["monetization"])}:</b> {esc(monetization)}</span>')
    if leader.get("updated_at"):
        facts.append(f'<span><b>{esc(labels["updated"])}:</b> {esc(leader.get("updated_at"))}</span>')
    if leader.get("note"):
        facts.append(f'<span class="leader-note">{esc(leader.get("note"))}</span>')
    icon = icon_markup(leader)
    if url:
        icon = (
            f'<a class="icon-link" href="{attr(url)}" target="_blank" '
            f'rel="noopener noreferrer external" aria-label="{attr(name)}">{icon}</a>'
        )
    return (
        '<article class="leader-card">'
        f'<div class="rank-badge">#{int(leader.get("rank", 0))}</div>{icon}'
        f'<div class="leader-copy"><div class="leader-name-row">{title}{link_status}</div>'
        f'<div class="leader-metrics">{leader_metric(leader, labels)}</div>'
        f'<div class="leader-facts">{"".join(facts)}</div></div></article>'
    )


def render_categories(data: dict[str, Any], labels: dict[str, str]) -> str:
    categories = [row for row in data["categories"] if isinstance(row, dict)]
    surfaces = sorted({str(row.get("surface") or "other") for row in categories})
    options = [f'<option value="">{esc(labels["all_surfaces"])}</option>']
    options.extend(f'<option value="{attr(surface.lower())}">{esc(surface)}</option>' for surface in surfaces)
    cards = []
    for category in categories:
        surface = str(category.get("surface") or "other")
        leaders = [leader for leader in category.get("leaders", []) if isinstance(leader, dict)]
        search_text = " ".join(
            [str(category.get("name") or ""), surface]
            + [str(leader.get("name") or "") for leader in leaders]
            + [str(leader.get("publisher") or "") for leader in leaders]
        ).lower()
        category_name = external_link(category.get("url", ""), category.get("name"), "category-title")
        note_parts = [surface]
        if category.get("ranking_rule"):
            note_parts.append(str(category["ranking_rule"]))
        if category.get("captured_at"):
            note_parts.append(str(category["captured_at"]))
        cards.append(
            f'<article class="category-card" data-surface="{attr(surface.lower())}" '
            f'data-search="{attr(search_text)}"><header>{category_name}'
            f'<span class="surface-badge">{esc(surface)}</span><p>{esc(" · ".join(note_parts[1:]))}</p></header>'
            f'<div class="leader-list">{"".join(render_leader(leader, labels) for leader in leaders)}</div>'
            '</article>'
        )
    controls = (
        '<div class="catalog-controls">'
        f'<label><span>{esc(labels["search"])}</span><input id="category-search" type="search" '
        f'placeholder="{attr(labels["search"])}" autocomplete="off"></label>'
        f'<label><span>{esc(labels["all_surfaces"])}</span><select id="surface-filter">{"".join(options)}</select></label>'
        f'<output id="visible-count" aria-live="polite">{esc(labels["shown"])}: {len(categories)}/{len(categories)}</output></div>'
    )
    return controls + f'<div class="category-grid">{"".join(cards)}</div>'


def render_leader_scatter(data: dict[str, Any], labels: dict[str, str]) -> str:
    unique: dict[str, tuple[dict[str, Any], str]] = {}
    for category in data["categories"]:
        surface = str(category.get("surface") or "other")
        for leader in category.get("leaders", []):
            if not isinstance(leader, dict) or leader.get("rating") is None:
                continue
            key = str(leader.get("url") or f'{surface}:{leader.get("name")}')
            unique.setdefault(key, (leader, surface))
    monthly = [
        (leader, surface, float(leader["monthly_downloads"]))
        for leader, surface in unique.values()
        if isinstance(leader.get("monthly_downloads"), (int, float))
        and float(leader["monthly_downloads"]) > 0
    ]
    if len(monthly) >= 3:
        points = monthly
        metric_key = "monthly_downloads"
        title = labels["leader_chart_activity"]
    else:
        points = [
            (leader, surface, float(leader["rating_count"]))
            for leader, surface in unique.values()
            if isinstance(leader.get("rating_count"), (int, float))
            and float(leader["rating_count"]) > 0
        ]
        metric_key = "rating_count"
        title = labels["leader_chart_depth"]
    if len(points) < 3:
        return f'<article class="panel"><h3>{esc(labels["leader_chart"])}</h3><p class="empty-note">{esc(labels["no_data"])}</p></article>'
    width, height = 760, 360
    left, right, top, bottom = 58, 20, 28, 48
    values = [math.log10(metric + 1) for _, _, metric in points]
    xmax = max(values)
    xmin = min(0.0, min(values))
    span = xmax - xmin or 1

    def sx(value: float) -> float:
        return left + (math.log10(value + 1) - xmin) / span * (width - left - right)

    def sy(rating: float) -> float:
        return top + (5 - rating) / 5 * (height - top - bottom)

    svg_parts = [
        f'<svg class="scatter" viewBox="0 0 {width} {height}" role="img" '
        f'aria-labelledby="scatter-title scatter-desc"><title id="scatter-title">{esc(title)}</title>'
        f'<desc id="scatter-desc">{esc(labels["rating"])} versus logarithmic {esc(metric_key)}</desc>'
    ]
    for tick in range(0, 6):
        y = sy(float(tick))
        svg_parts.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" class="grid-line"/>'
            f'<text x="{left-10}" y="{y+4:.1f}" text-anchor="end">{tick}</text>'
        )
    max_power = max(1, math.ceil(xmax))
    for power in range(0, max_power + 1):
        value = 10**power
        x = sx(float(value))
        if x > width - right + 1:
            continue
        svg_parts.append(
            f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{height-bottom}" class="grid-line vertical"/>'
            f'<text x="{x:.1f}" y="{height-bottom+24}" text-anchor="middle">{format_integer(value)}</text>'
        )
    color_map = {"apps": "#2563eb", "games": "#7c3aed"}
    table_rows = []
    for leader, surface, metric in points:
        rating = float(leader["rating"])
        x, y = sx(metric), sy(rating)
        color = color_map.get(surface.lower(), "#0f766e")
        tooltip = f'{leader.get("name")}: {rating:.2f}; {metric_key} {format_integer(metric)}'
        circle = (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}" '
            f'stroke="#fff" stroke-width="2"><title>{esc(tooltip)}</title></circle>'
        )
        url = safe_web_url(leader.get("url"))
        if url:
            circle = f'<a href="{attr(url)}" target="_blank" rel="noopener noreferrer external">{circle}</a>'
        svg_parts.append(circle)
        table_rows.append(
            f'<tr><td>{external_link(url, leader.get("name"), "table-link")}</td>'
            f'<td>{esc(surface)}</td><td>{rating:.2f}</td><td>{format_integer(metric)}</td></tr>'
        )
    svg_parts.append("</svg>")
    table = (
        f'<details class="chart-data"><summary>{esc(labels["chart_data"])}</summary>'
        '<div class="table-wrap"><table><thead><tr>'
        f'<th>{esc(labels["product"])}</th><th>{esc(labels["surface"])}</th><th>{esc(labels["rating"])}</th>'
        f'<th>{esc(labels[metric_key])}</th></tr></thead><tbody>{"".join(table_rows)}</tbody></table></div></details>'
    )
    return f'<article class="panel wide"><h3>{esc(title)}</h3>{"".join(svg_parts)}{table}</article>'


def render_risks(data: dict[str, Any], labels: dict[str, str]) -> str:
    cards = []
    for row in data["risks"]:
        if not isinstance(row, dict):
            continue
        name = external_link(row.get("source_url", ""), row.get("name"), "risk-title")
        cards.append(
            f'<article class="risk-card"><div class="risk-head">{name}'
            f'<span>{esc(row.get("probability"))} / {esc(row.get("impact"))}</span></div>'
            f'<p><b>{esc(labels["trigger"])}:</b> {esc(row.get("trigger"))}</p>'
            f'<p><b>{esc(labels["mitigation"])}:</b> {esc(row.get("mitigation"))}</p></article>'
        )
    return "".join(cards)


def render_scenarios(data: dict[str, Any], labels: dict[str, str]) -> str:
    rows = []
    for row in data["scenarios"]:
        if not isinstance(row, dict):
            continue
        rows.append(
            f'<tr><th>{esc(row.get("name"))}</th><td>{esc(row.get("trigger"))}</td>'
            f'<td>{esc(row.get("effect"))}</td><td>{esc(row.get("action"))}</td></tr>'
        )
    if not rows:
        return ""
    return (
        '<div class="table-wrap"><table><thead><tr>'
        f'<th>{esc(labels["scenario"])}</th><th>{esc(labels["trigger"])}</th>'
        f'<th>{esc(labels["effect"])}</th><th>{esc(labels["action"])}</th>'
        f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    )


def render_unknowns(data: dict[str, Any], labels: dict[str, str]) -> str:
    cards = []
    for row in data["unknowns"]:
        if isinstance(row, str):
            cards.append(f'<li><strong>{esc(row)}</strong></li>')
        elif isinstance(row, dict):
            cards.append(
                f'<li><strong>{esc(row.get("name") or row.get("question"))}</strong>'
                f'<span><b>{esc(labels["why_matters"])}:</b> {esc(row.get("why") or row.get("impact"))}</span>'
                f'<span><b>{esc(labels["validation"])}:</b> {esc(row.get("validation"))}</span></li>'
            )
    for limitation in data["limitations"]:
        cards.append(f'<li><strong>{esc(limitation)}</strong></li>')
    return f'<ul class="unknown-list">{"".join(cards)}</ul>'


def render_sources(data: dict[str, Any], labels: dict[str, str]) -> str:
    rows = []
    for row in data["sources"]:
        if not isinstance(row, dict):
            continue
        title = external_link(row.get("url", ""), row.get("title"), "table-link")
        rows.append(
            f'<tr><td>{esc(row.get("id"))}</td><th>{title}</th><td>{esc(row.get("tier"))}</td>'
            f'<td>{esc(row.get("period"))}</td><td>{esc(row.get("accessed"))}</td>'
            f'<td>{source_badge(row.get("claim_type"))}</td><td>{esc(row.get("caveat"))}</td></tr>'
        )
    return (
        '<div class="table-wrap source-table"><table><thead><tr><th>ID</th>'
        f'<th>{esc(labels["source"])}</th><th>Tier</th><th>{esc(labels["period"])}</th><th>{esc(labels["accessed"])}</th>'
        f'<th>{esc(labels["claim"])}</th><th>{esc(labels["caveat"])}</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def render_report(data: dict[str, Any], stats: dict[str, int]) -> str:
    meta = data["meta"]
    verdict = data["verdict"]
    labels = RU if str(meta.get("locale", "ru")).lower().startswith("ru") else EN
    score = number(verdict.get("score"), "verdict.score", 0, 100)
    confidence = number(verdict.get("confidence"), "verdict.confidence", 0, 1)
    nav_items = [
        ("top", labels["overview"]),
        ("dashboard", labels["dashboard"]),
        ("opportunities", labels["opportunities"]),
        ("categories", labels["categories"]),
        ("risks", labels["risks"]),
        ("sources", labels["sources"]),
    ]
    nav = "".join(f'<a href="#{attr(key)}">{esc(label)}</a>' for key, label in nav_items)
    platform_link = external_link(meta.get("platform_url", ""), meta.get("platform"), "platform-name")
    hero = (
        f'<nav class="top-nav" aria-label="{esc(labels["contents"])}"><div class="nav-inner">'
        f'<a class="nav-brand" href="#top">{esc(meta.get("platform"))}</a><div class="nav-links">{nav}</div></div></nav>'
        '<header class="hero" id="top"><div class="hero-grid"><div class="hero-copy">'
        f'<span class="eyebrow">{platform_link} · {esc(meta.get("as_of"))}</span>'
        f'<h1>{esc(meta.get("title"))}</h1><p class="hero-decision">{esc(meta.get("decision"))}</p>'
        f'<div class="scope-row"><span>{esc(meta.get("geography"))}</span>'
        f'<span>{esc(meta.get("ranking_rule"))}</span></div></div>'
        f'<div class="score-card"><div class="score-ring" style="--score:{score:.1f}" '
        f'role="img" aria-label="Score {score:.0f} of 100"><div><strong>{score:.0f}</strong><span>/100</span></div></div>'
        f'<div><span class="verdict-label">{esc(verdict.get("label"))}</span>'
        f'<p>{esc(labels["confidence"])} <strong>{confidence:.2f}</strong></p></div></div></div>'
        f'<p class="hero-summary">{esc(verdict.get("summary"))}</p>'
        '<div class="decision-strip">'
        f'<article><span>{esc(labels["best_move"])}</span><strong>{esc(verdict.get("best_move"))}</strong></article>'
        f'<article class="risk"><span>{esc(labels["main_risk"])}</span><strong>{esc(verdict.get("main_risk"))}</strong></article>'
        '</div></header>'
    )
    kpis = render_kpis(data, labels)
    sensitivity = render_sensitivity(data, labels)
    demand = render_demand_mix(data, labels)
    scatter = render_leader_scatter(data, labels)
    dashboard = (
        f'<section class="report-section" aria-labelledby="dashboard">{section_heading("dashboard", labels["dashboard"], meta.get("methodology", ""))}'
        f'{kpis}<div class="dashboard-grid"><article class="panel"><h3>{esc(labels["viability"])}</h3>'
        f'{render_viability(data, labels)}</article>{sensitivity}{demand}{scatter}</div></section>'
    )
    opportunity_section = (
        f'<section class="report-section" aria-labelledby="opportunities">{section_heading("opportunities", labels["opportunities"])}'
        f'<div class="opportunity-list">{render_opportunities(data, labels)}</div></section>'
    )
    economics = render_economics(data, labels)
    economics_section = (
        f'<section class="report-section compact" aria-labelledby="economics">{section_heading("economics", labels["economics"])}{economics}</section>'
        if economics
        else ""
    )
    categories_section = (
        f'<section class="report-section" aria-labelledby="categories">{section_heading("categories", labels["categories"], meta.get("ranking_rule", ""))}'
        f'{render_categories(data, labels)}</section>'
    )
    risks = render_risks(data, labels)
    scenarios = render_scenarios(data, labels)
    risk_section = (
        f'<section class="report-section" aria-labelledby="risks">{section_heading("risks", labels["risks"])}'
        f'<div class="risk-grid">{risks}</div>{scenarios}</section>'
    )
    unknown_section = (
        f'<section class="report-section compact" aria-labelledby="unknowns">{section_heading("unknowns", labels["unknowns"])}'
        f'{render_unknowns(data, labels)}<details class="method"><summary>{esc(labels["method"])}</summary>'
        f'<p>{esc(meta.get("methodology"))}</p></details></section>'
    )
    sources_section = (
        f'<section class="report-section" aria-labelledby="sources">{section_heading("sources", labels["sources"])}'
        f'{render_sources(data, labels)}</section>'
    )
    footer = (
        '<footer class="page-footer">'
        f'<span>{esc(labels["generated"])}: {esc(meta.get("generated_at") or meta.get("as_of"))}</span>'
        f'<span>{esc(labels["icon_coverage"])}: {stats["icons_embedded"]}/{stats["leaders"]}</span>'
        f'<span>{esc(labels["direct_links"])}: {stats["direct_links"]}/{stats["leaders"]}</span>'
        '</footer>'
    )
    return hero + '<main>' + dashboard + opportunity_section + economics_section + categories_section + risk_section + unknown_section + sources_section + '</main>' + footer


def main() -> int:
    args = parse_args()
    try:
        for name in (
            "icon_timeout",
            "icon_max_bytes",
            "icon_max_count",
            "icon_max_total_bytes",
            "icon_workers",
        ):
            if getattr(args, name) <= 0:
                raise ValueError(f"--{name.replace('_', '-')} must be greater than zero")
        if args.input.stat().st_size > MAX_INPUT_BYTES:
            raise ValueError(f"input JSON exceeds safety limit of {MAX_INPUT_BYTES} bytes")
        if args.output.exists() and not args.force:
            raise ValueError(f"output already exists: {args.output} (use --force to replace it)")

        def reject_constant(value: str) -> None:
            raise ValueError(f"non-finite JSON number is not allowed: {value}")

        def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            result: dict[str, Any] = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError(f"duplicate JSON key is not allowed: {key}")
                result[key] = value
            return result

        data = json.loads(
            args.input.read_text(encoding="utf-8-sig"),
            parse_constant=reject_constant,
            object_pairs_hook=reject_duplicates,
        )
        if not isinstance(data, dict):
            raise ValueError("input JSON root must be an object")
        data = copy.deepcopy(data)
        warnings = validate(data)
        sanitize_urls(data, warnings)
        stats = embed_icons(data, args, warnings)
        template = args.template.read_text(encoding="utf-8")
        placeholders = {"__DOCUMENT_LANG__", "__PAGE_TITLE__", "__REPORT_HTML__"}
        missing = [placeholder for placeholder in placeholders if template.count(placeholder) != 1]
        if missing:
            raise ValueError("template placeholders missing or duplicated: " + ", ".join(missing))
        locale = str(data["meta"].get("locale") or "en").split("-", 1)[0]
        document = template.replace("__DOCUMENT_LANG__", attr(locale))
        document = document.replace("__PAGE_TITLE__", esc(data["meta"]["title"]))
        document = document.replace("__REPORT_HTML__", render_report(data, stats))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=args.output.parent,
                prefix=f".{args.output.name}.",
                suffix=".tmp",
                delete=False,
            ) as handle:
                handle.write(document)
                handle.flush()
                os.fsync(handle.fileno())
                temporary_path = Path(handle.name)
            os.replace(temporary_path, args.output)
            temporary_path = None
        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(
        f"Wrote {args.output} | leaders={stats['leaders']} | "
        f"direct_links={stats['direct_links']} | icons={stats['icons_embedded']} | "
        f"fallbacks={stats['icon_fallbacks']} | warnings={len(warnings)}"
    )
    for warning in warnings[:20]:
        print(f"warning: {warning}", file=sys.stderr)
    if len(warnings) > 20:
        print(f"warning: {len(warnings) - 20} additional warnings omitted", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
