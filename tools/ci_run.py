"""Satu putaran produksi di GitHub Actions: build -> QC -> (opsional) upload PRIVAT -> catat hasil.

    python tools/ci_run.py --max 1 [--upload] [--id 0015_xxx]

Urutan antrean: spec di scripts/approved/ (urut nama) yang belum punya publish/queue/<id>.uploaded.json
dan tidak ditahan (qc/hold/<id>.hold). Video panjang (L...) dilewati di jalur otomatis.

Aturan upload (di atas semua gerbang uploader.py yang tetap berlaku):
- --upload hanya dipakai workflow bila secret YOUTUBE_TOKEN_JSON ada DAN upload_enabled: true di automation.yaml;
- persetujuan: qc/approvals/<id>.approved dari pemilik, ATAU persetujuan tetap pemilik lewat
  auto_approve_private: true di automation.yaml, yang hanya berlaku bila QC 0 gagal DAN 0 peringatan;
- video dengan peringatan QC tidak diupload: dibuatkan qc/hold/<id>.hold untuk dicek pemilik;
- status private; bila auto_public_schedule: true (keputusan pemilik 2026-12-20) dan QC 0 gagal/0 peringatan tanpa
  .sensitive_ok, ditulis qc/approvals/<id>.schedule = slot public_slots_utc berikutnya yang masih kosong, lalu
  uploader mengirim publishAt sehingga YouTube menayangkannya publik pada slot itu. Jalur ini tidak membuat .public_ok.
"""
import argparse
import re
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("SHORTS_ROOT", Path(__file__).resolve().parents[1]))
SPECS = ROOT / "scripts" / "approved"
QUEUE = ROOT / "publish" / "queue"
APPROVALS = ROOT / "qc" / "approvals"
HOLD = ROOT / "qc" / "hold"
QC_REPORTS = ROOT / "qc" / "reports"
PY = sys.executable
sys.path.insert(0, str(Path(__file__).resolve().parent))
import blender_clips  # noqa: E402


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def pending() -> list[str]:
    out = []
    for p in sorted(SPECS.glob("*.yaml")):
        vid = p.stem
        if vid.startswith(("L", "T")):   # L = video panjang, T = spec uji (tidak pernah diupload otomatis)
            continue
        if (QUEUE / f"{vid}.uploaded.json").exists() or (HOLD / f"{vid}.hold").exists():
            continue
        if (QUEUE / f"{vid}.intent.json").exists():   # upload sebelumnya terputus: cek Studio dulu, jangan dobel
            print(f"lewati {vid}: hasil upload sebelumnya belum pasti (publish/queue/{vid}.intent.json)")
            continue
        if not plan_ready(vid):   # alur 10 langkah pemilik (2026-12-22): tanpa rencana produksi lengkap, tidak dibuat
            print(f"lewati {vid}: plans/{vid}.md belum 'Status: SIAP PRODUKSI'")
            continue
        if not release_ok(vid):
            print(f"lewati {vid}: plans/{vid}.md belum punya 'Izin tayang: YYYY-MM-DD'")
            continue
        out.append(vid)
    return out


def pending_long() -> list[str]:
    """Video panjang animasi (L..., anim: true) yang belum diupload/ditahan. Satu per hari lewat workflow long."""
    import yaml
    out = []
    for p in sorted(SPECS.glob("L*.yaml")):
        vid = p.stem
        if (QUEUE / f"{vid}.uploaded.json").exists() or (HOLD / f"{vid}.hold").exists():
            continue
        if (QUEUE / f"{vid}.intent.json").exists():   # upload sebelumnya terputus: cek Studio dulu, jangan dobel
            print(f"lewati {vid}: hasil upload sebelumnya belum pasti (publish/queue/{vid}.intent.json)")
            continue
        try:
            spec = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            if not spec.get("anim"):
                continue
        except Exception:
            continue
        if not plan_ready(vid):   # alur 10 langkah pemilik (2026-12-22) berlaku juga untuk video panjang
            continue
        if not release_ok(vid):
            print(f"lewati {vid}: plans/{vid}.md belum punya 'Izin tayang: YYYY-MM-DD'")
            continue
        bad = blender_clips.problems(spec)   # keputusan pemilik 2026-12-22: video panjang wajib punya adegan Blender
        if bad:
            print(f"lewati {vid}: aturan Blender belum terpenuhi: " + "; ".join(bad))
            continue
        out.append(vid)
    return out


PLAN_STEPS = [f"## STEP {n} " for n in range(1, 11)]


def plan_ready(vid: str) -> bool:
    """Keputusan pemilik 2026-12-22: video dibuat hanya setelah perencanaan (riset, naskah, storyboard, prompt visual,
    paket YouTube) tertulis di plans/<id>.md, semua 10 bagian ada, dan statusnya SIAP PRODUKSI."""
    p = ROOT / "plans" / f"{vid}.md"
    if not p.exists():
        return False
    t = p.read_text(encoding="utf-8")
    if not re.search(r"^Status: SIAP PRODUKSI\b", t, re.M):   # hanya baris status; komentar TEMPLATE tidak dihitung
        return False
    if all(h in t for h in PLAN_STEPS):
        return True
    # Short potongan video panjang (keputusan pemilik 2026-12-22): cukup merujuk rencana induk yang sudah siap
    m = re.search(r"Rencana induk:\s*plans/([\w-]+)\.md", t)
    return bool(m) and m.group(1) != vid and plan_ready(m.group(1))


def hold(vid: str, reason: str):
    HOLD.mkdir(parents=True, exist_ok=True)
    (HOLD / f"{vid}.hold").write_text(f"{now()} {reason}\n", encoding="utf-8")


def run_one(vid: str, do_upload: bool, auto_ok: bool) -> dict:
    res = {"id": vid, "build": None, "qc": None, "upload": None}
    left = blender_clips.fetch(SPECS / f"{vid}.yaml")
    if left:   # bukan kesalahan video: tidak ditahan, dicoba lagi setelah klipnya dirender
        res["build"] = "menunggu klip Blender: " + ", ".join(left)
        return res
    b = subprocess.run([PY, "-m", "mapwise.build", str(SPECS / f"{vid}.yaml"), "--encoder", "x264"], cwd=ROOT)
    qc_p = QC_REPORTS / f"{vid}.json"
    if not qc_p.exists() or b.returncode not in (0, 2):   # exit 2 = build selesai tapi QC gagal
        res["build"] = f"GAGAL (exit {b.returncode})"
        hold(vid, f"build gagal exit {b.returncode}; lihat log Actions")
        return res
    res["build"] = "OK"
    qc = json.loads(qc_p.read_text(encoding="utf-8"))
    res["qc"] = f"{qc['n_checks'] - qc['n_failed']}/{qc['n_checks']} lolos, {qc['n_warnings']} peringatan"
    if not qc.get("passed_automatic") or qc.get("n_failed"):
        hold(vid, f"QC gagal: {res['qc']}")
        res["upload"] = "ditahan: QC gagal"
        return res
    if not do_upload:
        res["upload"] = "tidak (upload belum diaktifkan)"
        return res
    appr = APPROVALS / f"{vid}.approved"
    if not appr.exists():
        if qc.get("n_warnings"):
            hold(vid, f"QC ada peringatan ({qc['n_warnings']}); butuh cek pemilik")
            res["upload"] = "ditahan: ada peringatan QC"
            return res
        if not auto_ok:
            res["upload"] = "menunggu persetujuan pemilik (.approved)"
            return res
        APPROVALS.mkdir(parents=True, exist_ok=True)
        appr.write_text(f"auto-approved {now()} under owner's standing approval (automation.yaml "
                        f"auto_approve_private, decision 2026-12-18T16:36:39Z): private upload only, QC 0 failed / 0 warnings\n",
                        encoding="utf-8")
    sched = maybe_schedule(vid, qc)
    if sched:
        res["jadwal"] = sched
    u = subprocess.run([PY, "-m", "mapwise.publish.uploader", vid], cwd=ROOT)
    rec_p = QUEUE / f"{vid}.uploaded.json"
    if u.returncode == 0 and rec_p.exists():
        rec = json.loads(rec_p.read_text(encoding="utf-8"))
        res["upload"] = f"{rec['privacy']} {rec['studio']}" + (f" (tayang publik {rec['publish_at']})" if rec.get("publish_at") else "")
    else:
        res["upload"] = f"GAGAL (exit {u.returncode})"
    return res


def load_cfg() -> dict:
    import yaml
    p = ROOT / "automation.yaml"
    return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}


def next_slot(slots: list[str], taken: set[datetime], after: datetime) -> datetime:
    from datetime import timedelta
    day = after.replace(hour=0, minute=0, second=0, microsecond=0)
    for d in range(60):
        for hm in sorted(slots):
            h, m = map(int, hm.split(":"))
            t = day + timedelta(days=d, hours=h, minutes=m)
            if t > after and t not in taken:
                return t
    raise RuntimeError("tidak ada slot kosong 60 hari ke depan")


def release_ok(vid: str) -> bool:
    """Keputusan pemilik 2026-12-22: tiap video tayang hanya setelah pemilik menonton dan setuju. Buktinya baris
    "Izin tayang: YYYY-MM-DD" di plans/<id>.md milik video itu sendiri (izin rencana induk tidak menular ke Short)."""
    p = ROOT / "plans" / f"{vid}.md"
    return p.exists() and bool(re.search(r"^Izin tayang: \d{4}-\d{2}-\d{2}\b", p.read_text(encoding="utf-8"), re.M))


def maybe_schedule(vid: str, qc: dict) -> str | None:
    """Tulis qc/approvals/<id>.schedule bila jadwal publik otomatis aktif dan video bersih. Kembalikan waktu (UTC).
    Video panjang (L...) punya slot sendiri (long_public_slots_utc) dan tidak memakan slot Shorts."""
    from datetime import timedelta
    cfg = load_cfg()
    is_long = vid.startswith("L")
    if not cfg.get("auto_public_schedule") or qc.get("n_failed") or qc.get("n_warnings") \
            or not plan_ready(vid) or not release_ok(vid):
        return None
    if (APPROVALS / f"{vid}.sensitive_ok").exists() or (APPROVALS / f"{vid}.public_ok").exists():
        return None
    taken, last = set(), datetime.now(timezone.utc)
    for r in QUEUE.glob("*.uploaded.json"):
        if r.name.startswith("L") != is_long:
            continue
        rec = json.loads(r.read_text(encoding="utf-8"))
        pa = None if rec.get("removed_on_youtube") else rec.get("publish_at")   # video dihapus pemilik: slotnya kosong
        if pa:
            t = datetime.fromisoformat(pa.replace("Z", "+00:00"))
            taken.add(t)
            last = max(last, t)
    after = max(datetime.now(timezone.utc) + timedelta(hours=1), last)
    slots = (cfg.get("long_public_slots_utc") or ["15:00"]) if is_long else (cfg.get("public_slots_utc") or ["13:00"])
    t = next_slot(slots, taken, after)
    iso = t.strftime("%Y-%m-%dT%H:%M:%SZ")
    APPROVALS.mkdir(parents=True, exist_ok=True)
    (APPROVALS / f"{vid}.schedule").write_text(iso + "\n", encoding="utf-8")
    return iso


def schedule_existing() -> int:
    """Video lama (sudah diupload, masih privat, tanpa jadwal) dijadwalkan tayang publik di slot kosong berikutnya.
    Keputusan pemilik 2026-12-20 (posting terjadwal tanpa izin per video). Dilewati: video L*, .sensitive_ok, ditahan."""
    sys.path.insert(0, str(ROOT))
    from datetime import timedelta
    from googleapiclient.discovery import build
    from mapwise.google_auth import credentials
    cfg = load_cfg()
    if not cfg.get("auto_public_schedule"):
        print("auto_public_schedule mati: tidak ada yang dijadwalkan")
        (ROOT / ".no_commit").write_text("schedule off\n", encoding="utf-8")
        return 0
    yt = build("youtube", "v3", credentials=credentials(interactive=False), cache_discovery=False)
    recs, resl = {}, {}
    for p in sorted(QUEUE.glob("*.uploaded.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        vid = r["id"]
        if vid.startswith("L") or not r.get("youtube_video_id") or r.get("removed_on_youtube"):
            continue
        if r.get("publish_at"):   # sudah terjadwal: ikut disusun ulang bila masih di masa depan (slot bisa berubah)
            if datetime.fromisoformat(r["publish_at"].replace("Z", "+00:00")) > datetime.now(timezone.utc) + timedelta(hours=1):
                resl[r["youtube_video_id"]] = (p, r)
            continue
        if (APPROVALS / f"{vid}.sensitive_ok").exists() or (HOLD / f"{vid}.hold").exists():
            continue
        recs[r["youtube_video_id"]] = (p, r)
    # Susun ulang jadwal masa depan ke slot public_slots_utc sekarang (urutan tayang dipertahankan), lalu video
    # privat tanpa jadwal di slot berikutnya. Keputusan pemilik 2026-12-21: Shorts 2x sehari.
    resl = dict(sorted(resl.items(), key=lambda kv: kv[1][1]["publish_at"]))
    recs = {**resl, **recs}
    live = {}
    ids = list(recs)
    for i in range(0, len(ids), 50):
        for it in yt.videos().list(part="status", id=",".join(ids[i:i + 50])).execute().get("items", []):
            live[it["id"]] = it["status"]
    taken = set()
    for p in QUEUE.glob("*.uploaded.json"):
        r0 = json.loads(p.read_text(encoding="utf-8"))
        pa = r0.get("publish_at")
        if pa and r0.get("youtube_video_id") not in resl and not r0.get("removed_on_youtube"):
            taken.add(datetime.fromisoformat(pa.replace("Z", "+00:00")))
    after = datetime.now(timezone.utc) + timedelta(hours=1)
    lines = ["| id | status | jadwal tayang (UTC) |", "|---|---|---|"]
    for yid, (p, r) in recs.items():
        st = live.get(yid)
        if not st:   # dihapus pemilik di Studio (keputusan 2026-12-21): catat, slotnya dipakai video berikutnya
            r["removed_on_youtube"] = now()
            p.write_text(json.dumps(r, indent=2), encoding="utf-8")
            lines.append(f"| {r['id']} | dihapus dari YouTube (dicatat, slot dikosongkan) | - |")
            continue
        moving = yid in resl
        if not plan_ready(r["id"]):   # alur 10 langkah (2026-12-22): tanpa rencana lengkap tidak ditayangkan; tetap privat
            if st.get("publishAt"):
                body = {"id": yid, "status": {k: v for k, v in st.items()
                                              if k in ("embeddable", "license", "publicStatsViewable",
                                                       "selfDeclaredMadeForKids", "containsSyntheticMedia")}}
                body["status"].update(privacyStatus="private")
                yt.videos().update(part="status", body=body).execute()
                r.setdefault("publish_at_history", []).append(r.get("publish_at"))
                r["publish_at"] = None
                r["unscheduled_no_plan_at"] = now()
                p.write_text(json.dumps(r, indent=2), encoding="utf-8")
                lines.append(f"| {r['id']} | jadwal dibatalkan, tetap privat (belum ada rencana 10 langkah) | - |")
            else:
                lines.append(f"| {r['id']} | {st.get('privacyStatus')}, tidak dijadwalkan (belum ada rencana 10 langkah) | - |")
            continue
        if st.get("privacyStatus") != "private" or (st.get("publishAt") and not moving):
            lines.append(f"| {r['id']} | {st.get('privacyStatus')} (dibiarkan) | {st.get('publishAt') or '-'} |")
            continue
        if not moving and not release_ok(r["id"]):   # jadwal yang sudah ada tidak disentuh; jadwal baru butuh izin
            lines.append(f"| {r['id']} | {st.get('privacyStatus')}, tidak dijadwalkan (belum ada izin tayang) | - |")
            continue
        t = next_slot(cfg.get("public_slots_utc") or ["13:00"], taken, after)
        taken.add(t)
        iso = t.strftime("%Y-%m-%dT%H:%M:%SZ")
        if moving and datetime.fromisoformat(r["publish_at"].replace("Z", "+00:00")) == t:
            lines.append(f"| {r['id']} | tetap | {iso} |")
            continue
        body = {"id": yid, "status": {k: v for k, v in st.items()
                                      if k in ("embeddable", "license", "publicStatsViewable", "selfDeclaredMadeForKids",
                                               "containsSyntheticMedia")}}
        body["status"].update(privacyStatus="private", publishAt=iso)
        resp = yt.videos().update(part="status", body=body).execute()
        got = resp.get("status", {}).get("publishAt")
        if moving:
            r.setdefault("publish_at_history", []).append(r.get("publish_at"))
        r["publish_at"] = got
        r["scheduled_existing_at"] = now()
        p.write_text(json.dumps(r, indent=2), encoding="utf-8")
        lines.append(f"| {r['id']} | dijadwalkan | {got or 'GAGAL'} |")
    out = "\n".join(lines)
    print(out)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(out + "\n")
    return 0


def next_long(vid: str) -> int:
    """Untuk workflow long: klip Blender mana yang harus dirender sebelum video panjang berikutnya dibuat."""
    vid = vid or next(iter(pending_long()), "")
    scenes = blender_clips.missing(SPECS / f"{vid}.yaml") if vid else []
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a", encoding="utf-8") as f:
        f.write(f"scenes={' '.join(scenes)}\n")
    print(f"video: {vid or '-'}; klip Blender yang perlu dirender: {', '.join(scenes) or 'tidak ada'}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=1)
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--id", default="")
    ap.add_argument("--long", action="store_true", help="antrean video panjang animasi (L..., anim: true)")
    ap.add_argument("--check-auth", action="store_true", help="hanya cek token YouTube (baca channel), tanpa build/upload")
    ap.add_argument("--schedule-existing", action="store_true",
                    help="jadwalkan tayang publik video yang sudah diupload dan masih privat (butuh scope youtube.force-ssl)")
    ap.add_argument("--next-long", action="store_true", help="tulis klip Blender yang belum ada ke GITHUB_OUTPUT, tanpa build")
    a = ap.parse_args()
    if a.next_long:
        return next_long(a.id)
    if a.schedule_existing:
        return schedule_existing()
    if a.check_auth:
        sys.path.insert(0, str(ROOT))
        from googleapiclient.discovery import build
        from mapwise.google_auth import credentials
        ch = build("youtube", "v3", credentials=credentials(interactive=False), cache_discovery=False)
        items = ch.channels().list(part="snippet", mine=True).execute().get("items", [])
        creds = ch._http.credentials
        msg = (f"AUTH OK: channel {items[0]['snippet']['title']}" if items else "AUTH OK tapi channel tidak ditemukan")
        msg += " | izin subtitle/jadwal: " + ("ADA" if "https://www.googleapis.com/auth/youtube.force-ssl" in (creds.scopes or []) else "belum")
        print(msg)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(msg + "\n")
        (ROOT / ".no_commit").write_text("auth check\n", encoding="utf-8")
        return 0
    auto_ok = os.environ.get("AUTO_APPROVE_PRIVATE", "").lower() == "true"
    queue = pending_long if a.long else pending
    ids = [a.id] if a.id else queue()
    if a.id and (QUEUE / f"{a.id}.uploaded.json").exists():
        # uji render ulang video yang sudah diupload: jangan upload dan jangan menimpa catatan aslinya
        (ROOT / ".no_commit").write_text("test render of an already-uploaded video\n", encoding="utf-8")
        a.upload = False
    if a.id and a.upload and not (plan_ready(a.id) and release_ok(a.id)):   # build boleh (uji), upload tidak
        print(f"{a.id}: rencana belum SIAP PRODUKSI atau belum ada Izin tayang, build saja tanpa upload")
        a.upload = False
    if a.upload and ids:
        sys.path.insert(0, str(ROOT))
        from mapwise.publish.uploader import breaker_open
        until = breaker_open()
        if until:   # batas upload channel: jangan render ulang tiap slot hanya untuk ditolak lagi
            print(f"Upload dijeda sampai {until} (batas upload YouTube). Antrean tetap: {', '.join(ids)}")
            return 0
    results = []
    for v in ids:   # video yang masih menunggu klip Blender tidak menghabiskan jatah putaran ini
        if sum(not (r["build"] or "").startswith("menunggu") for r in results) >= a.max:
            break
        results.append(run_one(v, a.upload, auto_ok))
    lines = ["| id | build | QC | upload |", "|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['build']} | {r['qc']} | {r['upload']} |" for r in results]
    if not ids:
        lines = ["Antrean kosong: tidak ada spec baru di scripts/approved." + (" (video panjang)" if a.long else "")]
    left = len(queue())
    lines.append(f"\nSisa antrean: {left} video.")
    text = "\n".join(lines)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## Mapwise produksi\n\n" + text + "\n")
    bad = [r for r in results if (r["build"] or "").startswith("GAGAL") or (r["upload"] or "").startswith("GAGAL")]
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
