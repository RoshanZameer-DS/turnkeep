"""Nothing published names an airline, a carrier code, a flight or an aircraft."""
import re
from pathlib import Path

BAD = re.compile(r"southwest|delta air|united airlines|american airlines|alaska air|jetblue|spirit airlines|frontier airlines|"
                 r"hawaiian air|allegiant|skywest|\bN\d{3,5}[A-Z]{0,2}\b|\"(tail|flt|carrier)\"\s*:", re.I)


def test_screen_and_data_are_clean():
    for f in ["ui/data.js", "ui/index.html", "README.md", "video/build.py"]:
        hit = BAD.search(Path(f).read_text(encoding="utf-8"))
        assert not hit, f"{f}: {hit.group(0)}"
