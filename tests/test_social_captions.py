"""python -m pytest tests/test_social_captions.py  (semua metadata Short di publish/metadata)."""
import json
import re
from pathlib import Path

import pytest

from mapwise.publish.social_captions import MAX_CAPTION, caption

META = sorted(p for p in (Path(__file__).resolve().parents[1] / "publish" / "metadata").glob("*.json")
              if not p.stem.startswith("L"))


@pytest.mark.parametrize("platform", ["tiktok", "instagram"])
@pytest.mark.parametrize("path", META, ids=lambda p: p.stem)
def test_caption(path, platform):
    meta = json.loads(path.read_text(encoding="utf-8"))
    c = caption(meta, platform)
    assert len(c) <= MAX_CAPTION
    tags = re.findall(r"(?:^|\s)(#\w+)", c)
    assert 1 <= len(tags) <= 5
    assert "#shorts" not in c.lower()
    assert c.splitlines()[0].startswith(re.sub(r"\s*#\w+", "", meta["title"]).strip())
    if "Narration:" in meta["description"]:
        assert "AI-generated voice" in c
    if "Wikipedia" in meta["description"]:
        assert "CC BY-SA" in c
