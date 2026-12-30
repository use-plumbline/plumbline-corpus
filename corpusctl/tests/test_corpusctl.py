import json
import shutil

import pytest
from hypothesis import given
from hypothesis import strategies as st

from corpusctl.__main__ import ROOT, main
from corpusctl.agree import MIN_FOR_A_RATE, agreement
from corpusctl.data import (
    VERDICTS,
    DataError,
    Review,
    load_findings,
    load_first_review,
    load_reviews,
    parse_review,
)

FINDINGS = load_findings(ROOT)
FIRST = load_first_review(ROOT, FINDINGS)
ID = min(FINDINGS)
GOOD = {
    "schemaVersion": 1,
    "finding": ID,
    "verdict": "tp",
    "code": "pub struct Vault",
    "reasoning": "The contract declares no metadata anywhere in this file, so the claim holds.",
    "reviewer": "example-user",
    "reviewed_on": "2026-12-25",
    "blind": True,
}


@pytest.fixture
def copy(tmp_path):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    (tmp_path / "reviews").mkdir()

    def add(review, where=None):
        path = tmp_path / (where or f"reviews/{review['finding']}/{review['reviewer']}.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(review))
        return tmp_path

    add.root = tmp_path
    return add


def test_the_counts_match_what_plumbline_publishes():
    assert len(FINDINGS) == 324
    counts = {v: list(FIRST.values()).count(v) for v in VERDICTS}
    assert counts == {"tp": 312, "fp": 10, "undecidable": 2}


def test_what_is_in_the_repository_is_valid(capsys):
    assert main(["check"]) == 0


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"verdict": "maybe"}, "verdict must be"),
        ({"finding": "00000000"}, "no finding"),
        ({"code": " "}, "code is empty"),
        ({"reasoning": "Looks right to me."}, "too short"),
        ({"reviewer": "../../etc"}, "GitHub username"),
        ({"reviewed_on": "25/12/2026"}, "not a date"),
        ({"reviewed_on": "20261225"}, "must look like"),
        ({"blind": "yes"}, "true or false"),
        ({"schemaVersion": 2}, "schemaVersion"),
        ({"extra": 1}, "exactly these fields"),
    ],
)
def test_refuses(change, message):
    with pytest.raises(DataError, match=message):
        parse_review(json.dumps(GOOD | change), FINDINGS)


json_values = st.recursive(
    st.none() | st.booleans() | st.integers() | st.text(),
    lambda x: st.lists(x) | st.dictionaries(st.text(), x),
)


@given(st.sampled_from(sorted(GOOD)), json_values)
def test_a_wrong_type_raises_only_data_errors(field, value):
    try:
        parse_review(json.dumps(GOOD | {field: value}), FINDINGS)
    except DataError:
        return


def test_a_review_must_sit_where_its_contents_say(copy):
    root = copy(GOOD, f"reviews/{ID}/someone-else.json")
    with pytest.raises(DataError, match="belongs at"):
        load_reviews(root, FINDINGS)


def test_a_stray_file_is_not_ignored(copy):
    (copy.root / "reviews" / "notes.txt").write_text("hello")
    with pytest.raises(DataError, match="notes.txt"):
        load_reviews(copy.root, FINDINGS)


def test_showing_a_finding_does_not_give_away_the_verdict(capsys):
    false_positive = next(i for i, v in FIRST.items() if v == "fp")
    assert main(["show", false_positive]) == 0
    out = capsys.readouterr().out
    assert "/blob/" in out and "#L" in out
    notes = (ROOT / "data" / "first-review.tsv").read_text()
    note = next(x.split("\t")[2] for x in notes.splitlines() if x.startswith(false_positive))
    assert note and note not in out
    assert "first" not in out


def test_next_skips_what_was_reviewed_blind(copy, capsys):
    main(["--root", str(copy.root), "next"])
    assert capsys.readouterr().out.startswith(ID)
    root = str(copy(GOOD | {"blind": False}))
    main(["--root", root, "next"])
    assert capsys.readouterr().out.startswith(ID)
    copy(GOOD)
    main(["--root", root, "next"])
    assert not capsys.readouterr().out.startswith(ID)


def reviews(verdicts):
    return [Review(str(i), v, "c", "r", "u", True) for i, v in enumerate(verdicts)]


def firsts(verdicts):
    return {str(i): v for i, v in enumerate(verdicts)}


def test_kappa_against_a_hand_worked_table():
    # 50 pairs: 20 both tp, 5 tp/fp, 10 fp/tp, 15 both fp. Observed .7, chance .5, kappa .4.
    a = ["tp"] * 25 + ["fp"] * 25
    b = ["tp"] * 20 + ["fp"] * 5 + ["tp"] * 10 + ["fp"] * 15
    got = agreement(firsts(a), reviews(b))
    assert (got.pairs, got.agree) == (50, 35)
    assert got.kappa == pytest.approx(0.4)


def test_answering_tp_every_time_earns_nothing():
    got = agreement(firsts(["tp"] * 90 + ["fp"] * 10), reviews(["tp"] * 100))
    assert got.agree == 90
    assert got.kappa == 0


def test_no_kappa_without_enough_reviews_or_any_variety():
    few = ["tp", "fp"] * (MIN_FOR_A_RATE // 2 - 1)
    assert agreement(firsts(few), reviews(few)).kappa is None
    same = ["tp"] * MIN_FOR_A_RATE
    assert "one verdict" in agreement(firsts(same), reviews(same)).reason


@given(st.lists(st.tuples(st.sampled_from(VERDICTS), st.sampled_from(VERDICTS)), min_size=30))
def test_kappa_stays_in_range(pairs):
    got = agreement(firsts([a for a, _ in pairs]), reviews([b for _, b in pairs]))
    assert got.kappa is None or -1 <= got.kappa <= 1


def test_the_report_counts_only_blind_reviews_and_lists_disagreements(copy, capsys):
    other = {"tp": "fp", "fp": "tp", "undecidable": "tp"}[FIRST[ID]]
    copy(GOOD | {"verdict": other})
    root = str(copy(GOOD | {"reviewer": "peeked", "blind": False, "verdict": FIRST[ID]}))
    assert main(["--root", root, "report"]) == 0
    out = capsys.readouterr().out
    assert "| **All** | **324** | **1** | **1** | **0 of 1** |" in out
    assert f"first {FIRST[ID]}, example-user {other}" in out
    assert "not counted: 1" in out


def test_a_stale_report_fails(tmp_path, capsys):
    (tmp_path / "old.md").write_text("old")
    assert main(["report", "--check", str(tmp_path / "old.md")]) == 1
