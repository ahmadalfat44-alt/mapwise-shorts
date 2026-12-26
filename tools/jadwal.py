"""Kalender tayang: tiap hari (WIB) minimal satu video tayang (keputusan pemilik 2026-12-23).

    python tools/jadwal.py                          # kalender 7 hari dari catatan repo; exit 1 bila besok/lusa kosong
    python tools/jadwal.py --live                   # cocokkan dulu dengan YouTube (hanya baca; butuh token)
    python tools/jadwal.py --geser <id>=<waktu UTC> # pindahkan video yang sudah terjadwal, mis. 0035_x=2026-12-25T13:00:00Z
    python tools/jadwal.py --terbit <id>            # publikkan sekarang (hanya atas permintaan pemilik)

Hanya menyentuh video privat yang memang sudah punya jadwal, jadi tidak bisa menayangkan video yang belum diizinkan.
"""
import argparse
import json
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(os.environ.get("SHORTS_ROOT") or Path(__file__).resolve().parents[1])
QUEUE = ROOT / "publish" / "queue"
META = ROOT / "publish" / "metadata"
WIB = timezone(timedelta(hours=7))
SPREAD_DAYS = 7     # hari kosong diisi dulu sampai sejauh ini; bila semuanya terisi, baru dua video sehari
KEEP = ("embeddable", "license", "publicStatsViewable", "selfDeclaredMadeForKids")


def parse(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def fmt(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def records(queue: Path | None = None) -> list[dict]:
    rs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((queue or QUEUE).glob("*.uploaded.json"))]
    return [r for r in rs if not r.get("removed_on_youtube")]


def times(rs: list[dict]) -> dict[str, datetime]:
    return {r["id"]: parse(r["publish_at"]) for r in rs if r.get("publish_at")}


def parent(vid: str, meta: Path | None = None) -> str | None:
    p = (meta or META) / f"{vid}.json"
    return json.loads(p.read_text(encoding="utf-8")).get("derived_from") if p.exists() else None


def pick_slot(vid: str, taken: dict[str, datetime], slots: list[str], now: datetime, parent_id: str | None = None) -> datetime:
    """Slot tayang berikutnya: hari WIB pertama yang belum punya video apa pun (slot paling pagi).
    Bila SPREAD_DAYS ke depan sudah terisi semua: slot kosong pertama. Short tidak tayang sebelum video panjang induknya."""
    after = now + timedelta(hours=1)
    if parent_id in taken:
        after = max(after, taken[parent_id])
    used, days = set(taken.values()), {t.astimezone(WIB).date() for t in taken.values()}
    start = after.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    free = []
    for d in range(62):
        for hm in slots:
            h, m = map(int, hm.split(":"))
            t = start + timedelta(days=d, hours=h, minutes=m)
            if t > after and t not in used:
                free.append(t)
    free.sort()
    empty = [t for t in free if t.astimezone(WIB).date() not in days and t <= now + timedelta(days=SPREAD_DAYS)]
    if empty:
        return empty[0]
    if not free:
        raise RuntimeError("tidak ada slot kosong 60 hari ke depan")
    return free[0]


def calendar(taken: dict[str, datetime], today: date, days: int = 7) -> tuple[str, list[date]]:
    lines, gaps = ["| Hari (WIB) | Tayang |", "|---|---|"], []
    for i in range(days):
        d = today + timedelta(days=i)
        v = sorted((t, k) for k, t in taken.items() if t.astimezone(WIB).date() == d)
        if not v:
            gaps.append(d)
        lines.append(f"| {d} | " + (", ".join(f"{t.astimezone(WIB):%H:%M} {k}" for t, k in v) or "KOSONG") + " |")
    return "\n".join(lines), gaps


def youtube():
    sys.path.insert(0, str(ROOT))
    from googleapiclient.discovery import build
    from mapwise.google_auth import credentials
    return build("youtube", "v3", credentials=credentials(interactive=False), cache_discovery=False)


def live_status(yt, ids: list[str]) -> dict:
    out = {}
    for i in range(0, len(ids), 50):
        for it in yt.videos().list(part="status", id=",".join(ids[i:i + 50])).execute().get("items", []):
            out[it["id"]] = it["status"]
    return out


def status_body(vid: str, yid: str, st: dict, **change) -> dict:
    """Isi videos.update(part=status). Bagian yang tidak dikirim akan dikosongkan YouTube, dan containsSyntheticMedia
    tidak pernah dikembalikan videos.list, jadi label konten AI selalu diambil dari metadata/catatan upload."""
    p, q = META / f"{vid}.json", QUEUE / f"{vid}.uploaded.json"
    ai = p.exists() and (json.loads(p.read_text(encoding="utf-8")).get("ai_disclosure") or {}).get("altered_or_synthetic_realistic")
    rec = json.loads(q.read_text(encoding="utf-8")).get("response_status") or {} if q.exists() else {}
    status = {k: v for k, v in st.items() if k in KEEP}
    return {"id": yid, "status": status | {"containsSyntheticMedia": bool(ai or rec.get("containsSyntheticMedia"))} | change}


def send(yt, body: dict) -> str:
    got = (yt.videos().update(part="status", body=body).execute().get("status") or {}).get("containsSyntheticMedia")
    want = body["status"]["containsSyntheticMedia"]
    if bool(got) != want:
        raise SystemExit(f"{body['id']}: label konten AI di balasan YouTube {got}, seharusnya {want}")
    return f"label konten AI: {want}, dikonfirmasi balasan YouTube"


def move(yt, vid: str, t: datetime, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    p = QUEUE / f"{vid}.uploaded.json"
    r = json.loads(p.read_text(encoding="utf-8"))
    taken = times(records())
    if t < now + timedelta(hours=1):
        raise SystemExit("waktu baru harus minimal 1 jam dari sekarang")
    clash = [k for k, v in taken.items() if v == t and k != vid]
    if clash:
        raise SystemExit(f"slot {fmt(t)} sudah dipakai {clash[0]}")
    mum = parent(vid)
    if mum in taken and t < taken[mum]:
        raise SystemExit(f"Short tidak boleh tayang sebelum {mum}")
    st = live_status(yt, [r["youtube_video_id"]]).get(r["youtube_video_id"])
    if not st or st.get("privacyStatus") != "private" or not st.get("publishAt"):
        raise SystemExit(f"{vid}: di YouTube bukan video privat terjadwal, tidak diubah ({st})")
    label = send(yt, status_body(vid, r["youtube_video_id"], st, privacyStatus="private", publishAt=fmt(t)))
    for wait in (0, 5, 15, 30, 60):       # baca ulang, bukan percaya balasan; bacaan YouTube bisa telat beberapa saat
        time.sleep(wait)
        got = live_status(yt, [r["youtube_video_id"]])[r["youtube_video_id"]].get("publishAt")
        if got and parse(got) == t:
            break
    if not got or parse(got) != t:
        raise SystemExit(f"{vid}: YouTube mencatat {got}, bukan {fmt(t)}")
    if r.get("publish_at") != fmt(t):
        r.setdefault("publish_at_history", []).append(r.get("publish_at"))
    r.update(publish_at=fmt(t), rescheduled_at=now.isoformat(timespec="seconds"))
    p.write_text(json.dumps(r, indent=2), encoding="utf-8")
    return f"{vid}: {fmt(parse(st['publishAt']))} -> {fmt(t)} (dibaca ulang dari YouTube); {label}"


def unschedule(yt, vid: str, yid: str) -> str:
    """Cabut jadwal tayang video lama yang diganti versi baru: tetap privat, tidak dihapus. Dibaca ulang dari YouTube."""
    st = live_status(yt, [yid]).get(yid) or {}
    if st.get("privacyStatus") != "private":
        raise SystemExit(f"{vid}: video lama {yid} bukan privat, tidak diubah ({st})")
    label = send(yt, status_body(vid, yid, st, privacyStatus="private"))
    for wait in (0, 5, 15, 30, 60):
        time.sleep(wait)
        got = live_status(yt, [yid]).get(yid) or {}
        if got.get("privacyStatus") == "private" and not got.get("publishAt"):
            return f"{vid}: jadwal video lama {yid} dicabut (privat, tidak dihapus); {label}"
    raise SystemExit(f"{vid}: video lama {yid} MASIH terjadwal ({got})")


def publish_now(yt, vid: str, now: datetime | None = None) -> str:
    """Video yang sudah terjadwal dibuat publik sekarang. Status dibaca ulang dari YouTube sebelum dicatat."""
    now = now or datetime.now(timezone.utc)
    p = QUEUE / f"{vid}.uploaded.json"
    r = json.loads(p.read_text(encoding="utf-8"))
    yid = r["youtube_video_id"]
    st = live_status(yt, [yid]).get(yid) or {}
    if st.get("privacyStatus") != "public" and (st.get("privacyStatus") != "private" or not st.get("publishAt")):
        raise SystemExit(f"{vid}: di YouTube bukan video privat terjadwal, tidak diubah ({st})")
    label = send(yt, status_body(vid, yid, st, privacyStatus="public"))
    for wait in (0, 5, 15, 30, 60):
        time.sleep(wait)
        got = live_status(yt, [yid]).get(yid) or {}
        if got.get("privacyStatus") == "public":
            break
    else:
        raise SystemExit(f"{vid}: YouTube belum mencatat publik ({got})")
    if r.get("privacy") != "public":
        r.setdefault("publish_at_history", []).append(r.get("publish_at"))
        r.update(privacy="public", publish_at=fmt(now), published_now_at=now.isoformat(timespec="seconds"))
        p.write_text(json.dumps(r, indent=2), encoding="utf-8")
    return f"{vid}: PUBLIK, dibaca ulang dari YouTube; {label}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--geser", default="", metavar="ID=WAKTU")
    ap.add_argument("--terbit", default="", metavar="ID")
    a = ap.parse_args()
    out, bad = [], False
    yt = youtube() if a.live or a.geser or a.terbit else None
    if a.geser:
        vid, _, iso = a.geser.partition("=")
        out.append(move(yt, vid.strip(), parse(iso.strip())))
    if a.terbit:
        out.append(publish_now(yt, a.terbit.strip()))
    now = datetime.now(timezone.utc)
    rs = records()
    taken = times(rs)
    if yt:
        live = live_status(yt, [r["youtube_video_id"] for r in rs])
        out += ["| id | di YouTube | jadwal YouTube | catatan repo |", "|---|---|---|---|"]
        for r in rs:
            st = live.get(r["youtube_video_id"])
            pa = (st or {}).get("publishAt")
            out.append(f"| {r['id']} | {st['privacyStatus'] if st else 'TIDAK ADA'} | {pa or '-'} | {r.get('publish_at') or '-'} |")
            future = r["id"] in taken and taken[r["id"]] > now
            if future and (not pa or parse(pa) != taken[r["id"]]):
                bad = True
                out.append(f"TIDAK COCOK: {r['id']} seharusnya terjadwal {r['publish_at']}")
                taken.pop(r["id"])      # jangan hitung hari yang di YouTube tidak benar-benar terisi
    table, gaps = calendar(taken, now.astimezone(WIB).date())
    out += ["", table]
    soon = [d for d in gaps if d <= now.astimezone(WIB).date() + timedelta(days=2)]
    out.append(f"KOSONG dalam 2 hari: {', '.join(map(str, soon))}" if soon else "Dua hari ke depan terisi.")
    text = "\n".join(out)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text + "\n")
    # di Actions kalender kosong bukan kegagalan run; di terminal exit 1 memudahkan pengecekan
    return 1 if bad or (soon and not yt) else 0


if __name__ == "__main__":
    raise SystemExit(main())
