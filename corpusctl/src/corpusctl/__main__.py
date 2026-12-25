"""python -m corpusctl next|show|check|report"""

import argparse
import json
import sys
from pathlib import Path

from corpusctl.agree import report
from corpusctl.data import DataError, Finding, load_findings, load_first_review, load_reviews

ROOT = Path(__file__).resolve().parents[3]


def main(argv: list[str] | None = None) -> int:
    """Exits 0, 1 when a check fails, 2 on bad usage."""
    parser = argparse.ArgumentParser(prog="corpusctl")
    parser.add_argument("--root", type=Path, default=ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    pick = commands.add_parser("next", help="a finding nobody has reviewed blind")
    pick.add_argument("--rule")
    show = commands.add_parser("show", help="one finding, without its first verdict")
    show.add_argument("id")
    commands.add_parser("check", help="validate every file")
    make = commands.add_parser("report", help="print the agreement report")
    make.add_argument("--check", type=Path, help="fail if this file differs from the report")
    args = parser.parse_args(argv)
    try:
        findings = load_findings(args.root)
        first = load_first_review(args.root, findings)
        reviews = load_reviews(args.root, findings)
        if args.command == "check":
            print(f"{len(findings)} findings, {len(reviews)} second reviews, all valid")
        elif args.command == "report":
            text = report(findings, first, reviews)
            if args.check is None:
                print(text, end="")
            elif args.check.read_text(encoding="utf-8") != text:
                raise DataError(f"{args.check} is out of date: run make report")
        else:
            if args.command == "show":
                if args.id not in findings:
                    raise DataError(f"no finding {args.id!r}")
                chosen = findings[args.id]
            else:
                done = {r.finding for r in reviews if r.blind}
                left = [
                    f for f in findings.values() if f.id not in done and args.rule in (None, f.rule)
                ]
                if not left:
                    raise DataError("nothing left to review")
                # By id, which is a hash, so successive picks move between repositories.
                chosen = min(left, key=lambda f: f.id)
            print(describe(chosen, args.root))
    except (DataError, OSError) as e:
        print(f"corpusctl: {e}", file=sys.stderr)
        return 1
    return 0


def describe(finding: Finding, root: Path) -> str:
    pin = json.loads((root / "data" / "pins.json").read_text())["repositories"][finding.repository]
    template = {
        "schemaVersion": 1,
        "finding": finding.id,
        "verdict": "tp, fp or undecidable",
        "code": "the part of the line the finding is about",
        "reasoning": "why, in your own words",
        "reviewer": "your GitHub username",
        "reviewed_on": "YYYY-MM-DD",
        "blind": True,
    }
    return (
        f"{finding.id}  {finding.rule}\n{finding.message}\n\n"
        f"{pin['url']}/blob/{pin['commit']}/{finding.file}#L{finding.line}\n\n"
        f"Save as reviews/{finding.id}/<your username>.json:\n{json.dumps(template, indent=2)}"
    )


if __name__ == "__main__":
    sys.exit(main())
