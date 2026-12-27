import json
from pathlib import Path

from mcp_upgrade_gate.contract import validator
from mcp_upgrade_gate.engine import analyze
from mcp_upgrade_gate.repo import scan


def test_board():
    board = json.loads(
        (Path(__file__).parents[1] / "docs/leaderboard.json").read_text()
    )
    assert (
        board["license"] == "CC-BY-4.0" and board["attribution"] and board["disclaimer"]
    )
    board = board["cases"]
    assert len([x for x in board if x["control"]]) == 3
    assert len([x for x in board if not x["control"]]) == 15
    for row in board:
        fixture = row["fixture"]
        assert len(fixture["code"].splitlines()) >= fixture["line"]
        if row["metrics"] is None:
            assert row["coverage"] == "Static evidence"
        for test in row["tests"]:
            a, b = map(validator, test["schema"])
            for v in [test["input"], test["minimal"]]:
                assert a.is_valid(v) and not b.is_valid(v)


def test_historical_no_configuration():
    r = analyze(scan([("AGENTS.md", "Use nextjs_call when available.")]))
    assert any(x["code"] == "HISTORICAL_MATCH" for x in r["findings"])
