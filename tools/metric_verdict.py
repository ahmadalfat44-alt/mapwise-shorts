"""Vonis hook per Short dari data retensi (mapwise.analytics.retention) memakai strategy/metric_rules.yaml.

    python tools/metric_verdict.py <retensi.json>

Hanya mencetak usulan. Tidak mengubah editorial.md, ideas.yaml, atau video apa pun.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import yaml

RULES = Path(__file__).resolve().parents[1] / "strategy" / "metric_rules.yaml"


def seconds(iso: str) -> int:
    h, m, s = (int(x or 0) for x in re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso).groups())
    return h * 3600 + m * 60 + s


def verdict(v: dict, now: datetime, r: dict) -> tuple[str, float | None, float | None]:
    t, curve, dur = v.get("totals") or {}, v.get("curve") or [], seconds(v["duration"])
    views = t.get("views") or 0
    age = (now - datetime.fromisoformat(v["publishedAt"].replace("Z", "+00:00"))).total_seconds() / 3600
    if views < r["min_views"] or age < r["min_age_hours"] or not curve:
        return "BELUM CUKUP DATA", None, None
    eng = 100 * t["engagedViews"] / views
    d9 = min(curve, key=lambda p: abs(p["elapsedVideoTimeRatio"] * dur - 9))["audienceWatchRatio"]
    if eng < r["kill"]["engaged_pct_below"] and d9 < r["kill"]["second9_below"]:
        return "KILL", eng, d9
    if eng >= r["win"]["engaged_pct_from"] and d9 >= r["win"]["second9_from"]:
        return "MENANG", eng, d9
    return "PERBAIKI", eng, d9


def main() -> int:
    d, r = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), yaml.safe_load(RULES.read_text(encoding="utf-8"))
    now = datetime.fromisoformat(d["generated_at"])
    for v in d["videos"]:
        if v["id"].startswith("L"):
            continue
        k, eng, d9 = verdict(v, now, r)
        print(f"{k:17} {v['id']:26} views {v['statistics'].get('viewCount', '?'):>5}" +
              (f"  tidak swipe {eng:.1f}%  detik 9 {d9:.2f}" if eng is not None else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
