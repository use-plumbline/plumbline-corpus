"""Load the findings, the first review, and the second reviews."""

import csv
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

VERDICTS = ("tp", "fp", "undecidable")
FIELDS = {
    "schemaVersion", "finding", "verdict", "code", "reasoning", "reviewer", "reviewed_on", "blind",
}  # fmt: skip
MIN_WORDS = 8
_HANDLE = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}")


class DataError(Exception):
    """Something in data/ or reviews/ cannot be used."""


@dataclass(frozen=True)
class Finding:
    id: str
    repository: str
    rule: str
    file: str
    line: int
    column: int
    message: str


@dataclass(frozen=True)
class Review:
    finding: str
    verdict: str
    code: str
    reasoning: str
    reviewer: str
    blind: bool


def load_findings(root: Path) -> dict[str, Finding]:
    out = {}
    for row in _rows(root / "data" / "findings.tsv"):
        finding = Finding(**{**row, "line": int(row["line"]), "column": int(row["column"])})
        if finding.id in out:
            raise DataError(f"findings.tsv: {finding.id} is listed twice")
        out[finding.id] = finding
    return out


def load_first_review(root: Path, findings: dict[str, Finding]) -> dict[str, str]:
    out = {row["id"]: row["verdict"] for row in _rows(root / "data" / "first-review.tsv")}
    if out.keys() != findings.keys():
        raise DataError("first-review.tsv does not cover exactly the findings")
    if bad := set(out.values()) - set(VERDICTS):
        raise DataError(f"first-review.tsv has unknown verdicts {sorted(bad)}")
    return out


def load_reviews(root: Path, findings: dict[str, Finding]) -> list[Review]:
    """Every review under reviews/<finding>/<reviewer>.json."""
    out = []
    for path in sorted((root / "reviews").rglob("*")):
        if path.is_dir() or path.name == ".gitkeep":
            continue
        name = path.relative_to(root)
        try:
            review = parse_review(path.read_text(encoding="utf-8"), findings)
            if name.parts != ("reviews", review.finding, f"{review.reviewer}.json"):
                raise DataError(f"belongs at reviews/{review.finding}/{review.reviewer}.json")
        except (DataError, UnicodeDecodeError) as e:
            raise DataError(f"{name}: {e}") from None
        out.append(review)
    return out


def parse_review(text: str, findings: dict[str, Finding]) -> Review:
    try:
        data = json.loads(text)
    except ValueError as e:
        raise DataError(f"not JSON: {e}") from None
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise DataError(f"needs exactly these fields: {', '.join(sorted(FIELDS))}")
    if data["schemaVersion"] != 1:
        raise DataError(f"unknown schemaVersion {data['schemaVersion']!r}")
    for key in FIELDS - {"schemaVersion", "blind"}:
        if not isinstance(data[key], str) or not data[key].strip():
            raise DataError(f"{key} is empty")
    if not isinstance(data["blind"], bool):
        raise DataError("blind must be true or false")
    if data["finding"] not in findings:
        raise DataError(f"no finding {data['finding']!r}")
    if data["verdict"] not in VERDICTS:
        raise DataError(f"verdict must be one of {', '.join(VERDICTS)}")
    if not _HANDLE.fullmatch(data["reviewer"]):
        raise DataError(f"reviewer {data['reviewer']!r} is not a GitHub username")
    if len(data["reasoning"].split()) < MIN_WORDS:
        raise DataError("reasoning is too short to argue with")
    try:
        reviewed_on = date.fromisoformat(data["reviewed_on"])
    except ValueError:
        raise DataError("reviewed_on is not a date") from None
    if reviewed_on.isoformat() != data["reviewed_on"]:
        raise DataError("reviewed_on must look like 2026-12-31")
    return Review(
        data["finding"], data["verdict"], data["code"], data["reasoning"], data["reviewer"],
        data["blind"],
    )  # fmt: skip


def _rows(path: Path) -> list[dict[str, str]]:
    try:
        with path.open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f, delimiter="\t", strict=True))
    except (OSError, csv.Error) as e:
        raise DataError(f"{path.name}: {e}") from None
