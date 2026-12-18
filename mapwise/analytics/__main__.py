import json

from . import REPORTS, run

s = run()
for v in s["videos"]:
    print(json.dumps({k: v.get(k) for k in ("id", "youtube_video_id", "data_api", "metrics", "countries",
                                            "analytics_error")}, ensure_ascii=False))
print("laporan:", REPORTS)
