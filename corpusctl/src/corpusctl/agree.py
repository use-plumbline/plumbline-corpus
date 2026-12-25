"""How far second reviewers agree with the first."""

from collections import Counter
from dataclasses import dataclass

from corpusctl.data import VERDICTS, Finding, Review

# Below this, one changed mind moves the figure by more than 3 points.
MIN_FOR_A_RATE = 30


@dataclass(frozen=True)
class Agreement:
    pairs: int
    agree: int
    kappa: float | None
    reason: str  # why kappa is None


def agreement(first: dict[str, str], reviews: list[Review]) -> Agreement:
    """Compare each review with the first verdict on the same finding.

    Kappa discounts the agreement two people would reach by chance. It matters
    here because most findings are true positives: a reviewer who answered "tp"
    every time would agree often and have checked nothing.
    """
    pairs = [(first[r.finding], r.verdict) for r in reviews]
    n = len(pairs)
    agree = sum(a == b for a, b in pairs)
    if n < MIN_FOR_A_RATE:
        return Agreement(n, agree, None, f"fewer than {MIN_FOR_A_RATE} reviews")
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(left[v] * right[v] for v in VERDICTS)
    if chance == n * n:
        return Agreement(n, agree, None, "both reviewers gave one verdict throughout")
    return Agreement(n, agree, (n * agree - chance) / (n * n - chance), "")


def report(findings: dict[str, Finding], first: dict[str, str], reviews: list[Review]) -> str:
    blind = [r for r in reviews if r.blind]
    covered = {r.finding for r in blind}
    lines = [
        "# Second reviews",
        "",
        "Written by `make report`. Only blind reviews count: the reviewer had not seen the",
        "first verdict.",
        "",
        "| Rule | Findings | Reviewed blind | Reviews | Agree with the first |",
        "| --- | --- | --- | --- | --- |",
    ]
    for rule in sorted({f.rule for f in findings.values()}):
        ids = {f.id for f in findings.values() if f.rule == rule}
        mine = [r for r in blind if r.finding in ids]
        a = agreement(first, mine)
        agreed = f"{a.agree} of {a.pairs}" if mine else "-"
        lines.append(f"| `{rule}` | {len(ids)} | {len(ids & covered)} | {len(mine)} | {agreed} |")
    total = agreement(first, blind)
    lines += [
        f"| **All** | **{len(findings)}** | **{len(covered)}** | **{total.pairs}** "
        f"| **{total.agree} of {total.pairs}** |",
        "",
    ]
    if total.kappa is None:
        lines.append(f"Cohen's kappa: not given ({total.reason}).")
    else:
        lines.append(f"Cohen's kappa: {total.kappa:.2f} (n={total.pairs}).")
    if seen := len(reviews) - len(blind):
        lines += ["", f"Reviews that were not blind, and are not counted: {seen}."]
    split = [r for r in reviews if first[r.finding] != r.verdict]
    if split:
        lines += ["", "## Disagreements", "", "Each one is a question for Plumbline to settle.", ""]
        for r in split:
            f = findings[r.finding]
            lines.append(
                f"- `{r.finding}` {f.repository} `{f.file}:{f.line}` {f.rule}: first "
                f"{first[r.finding]}, {r.reviewer} {r.verdict}"
            )
    return "\n".join(lines) + "\n"
