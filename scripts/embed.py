"""Refresh the single-file explorer without changing the surrounding HTML."""

import json
import re
from pathlib import Path

docs = Path(__file__).resolve().parents[1] / "docs"
page = docs / "index.html"
board = json.loads((docs / "leaderboard.json").read_bytes())
payload = json.dumps(board, ensure_ascii=False, separators=(",", ":")).replace(
    "<", r"\u003c"
)
text, count = re.subn(
    r'(<script id="data" type="application/json">).*?(</script>)',
    lambda m: m[1] + payload + m[2],
    page.read_text(),
    flags=re.DOTALL,
)
if count != 1:
    raise ValueError("Expected one inline leaderboard")
page.write_text(text)
