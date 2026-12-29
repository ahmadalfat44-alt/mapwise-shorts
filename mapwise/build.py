"""Build satu Short dari spec YAML, lalu jalankan QC lanjutan.

    python -m mapwise.build D:\\ShortsFactory\\scripts\\approved\\0001_greenland.yaml [--voice af_heart] [--encoder qsv|x264]
"""
from pathlib import Path
import argparse
import json
import os
import re
import logging
import shutil
import sys
import time

import numpy as np
import soundfile as sf

from . import align, captions, dual_subs, facts as facts_mod, maps, media, metadata, monitor, motion, qc, render, tts, music
from .paths import AUDIO_VOICE, BUILD_CACHE, LOGS, RENDERS_DRAFT, ROOT
from .spec import fill, load_spec

FPS = maps.FPS
SCENE_PAD, END_PAD = 0.30, 0.70
SKIP_KEYS = {"type", "proj", "view", "color", "label_color", "select", "target", "values", "iso3", "move",
             "label_dy", "dy", "start", "duration", "reveal", "animate", "callouts_at", "big_text_at", "axis_min",
             "highlight_flag", "tissot", "graticule", "states", "extra", "lines", "highlight_extra", "dot", "width",
             "log", "_chapter", "media", "inset", "step", "glow_at", "y", "size",
             # animasi video panjang (mapwise.anim): kunci teknis, bukan teks layar
             "do", "camera", "pip", "to", "points", "lonlat", "focus", "pos", "from_prev", "pad", "zoom", "text_color",
             "until", "at", "dur", "rotate", "items_color", "_media", "locator", "xy", "bright"}
log = logging.getLogger("mapwise")


def _fill_deep(obj, facts):
    if isinstance(obj, str):
        return fill(obj, facts)
    if isinstance(obj, list):
        return [_fill_deep(x, facts) for x in obj]
    if isinstance(obj, dict):
        return {k: (_fill_deep(v, facts) if k not in ("select", "move", "target") else v) for k, v in obj.items()}
    return obj


def _screen_texts(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in SKIP_KEYS:
                _screen_texts(v, out)
    elif isinstance(obj, list):
        for x in obj:
            _screen_texts(x, out)
    elif isinstance(obj, str):
        out.append(obj)
    return out


def _setup_logging(vid):
    LOGS.mkdir(parents=True, exist_ok=True)
    log.setLevel(logging.DEBUG)
    log.handlers.clear()
    fh = logging.FileHandler(LOGS / f"build_{vid}.log", mode="w", encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    if hasattr(sys.stdout, "reconfigure"):   # konsol Windows cp1252: jangan crash pada karakter seperti '∅'
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sh = logging.StreamHandler(sys.stdout)
    sh.setLevel(logging.INFO)
    for h in (fh, sh):
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S"))
        log.addHandler(h)


def fmt_ts(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60:02d}:{sec % 60:02d}"


def thumbnail(spec, fs, fx, out_path):
    """Thumbnail 1280x720: frame peta dari spec['thumbnail']['visual'] + teks besar (judul pendek)."""
    from PIL import Image, ImageDraw
    th = spec["thumbnail"]
    if th.get("file"):   # gambar jadi dari Desainer (mis. assets/thumbnails/<id>.jpg), dipakai apa adanya
        img = Image.open(ROOT / th["file"]).convert("RGB").resize((1280, 720), Image.LANCZOS)
        img.save(out_path, quality=90)
        return {"path": str(out_path), "size": img.size, "bytes": out_path.stat().st_size}
    v = _fill_deep(th["visual"], fx)
    img = maps.scene_segments(v, 1.0, fs)[-1][2].convert("RGBA")
    d = ImageDraw.Draw(img)
    big = maps.font("Black", th.get("size", 150))
    for i, (line, col) in enumerate(th["lines"]):
        txt = fill(line, fx)
        w = d.textlength(txt, font=big)
        y = th.get("y", 40) + i * int(big.size * 1.08)
        d.text(((maps.W - w) / 2, y), txt, font=big, fill=maps.color(col), stroke_width=12, stroke_fill="#0b1220")
    img = img.convert("RGB").resize((1280, 720), Image.LANCZOS)
    img.save(out_path, quality=90)
    return {"path": str(out_path), "size": img.size, "bytes": out_path.stat().st_size}


def _srt_ts(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def narration_id(spec, scenes, fx) -> list[str] | None:
    """Terjemahan per scene dari spec lang_id.narration: dipakai di gambar (dua bahasa) dan di file .srt."""
    tr = (spec.get("lang_id") or {}).get("narration")
    if not tr:
        return None
    if len(tr) != len(scenes):
        raise ValueError(f"lang_id.narration punya {len(tr)} baris, scene ada {len(scenes)}")
    tr = [fill(x, fx) for x in tr]
    if "subscribe" in scenes[-1]["narration"].lower() and "subscribe" not in tr[-1].lower():
        tr[-1] = tr[-1].rstrip() + " Dan subscribe untuk kejutan peta lainnya."
    return tr


def scene_captions(sc, tr, i, word_times, dur, long_form):
    if tr:
        return dual_subs.timed(sc["narration"], tr[i], word_times, dur, long_form)
    return (captions.timed_aligned if long_form else captions.timed_words)(sc["narration"], word_times, dur)


def write_srt_id(spec, scenes, fx, starts, speech, out_path):
    """Subtitle Indonesia sebagai file .srt terpisah."""
    tr = narration_id(spec, scenes, fx)
    if not tr:
        if out_path.exists():
            out_path.unlink()
        return None
    cues = []
    for text, f0, sp in zip(tr, starts, speech):
        chunks = []
        for sent in re.split(r"(?<=[.?!])\s+", text.strip()):   # per kalimat, lalu potongan <= 8 kata seimbang
            w = sent.split()
            k = max(1, -(-len(w) // 8))
            size = -(-len(w) // k)
            chunks += [" ".join(w[i:i + size]) for i in range(0, len(w), size)]
        total = sum(len(c) for c in chunks) or 1
        t = f0 / FPS
        for c in chunks:   # waktu sebanding jumlah huruf
            d = sp * len(c) / total
            cues.append((t, t + d, c))
            t += d
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(f"{k}\n{_srt_ts(a)} --> {_srt_ts(b)}\n{c}\n" for k, (a, b, c) in enumerate(cues, 1)),
                        encoding="utf-8")
    return {"path": str(out_path), "cues": len(cues)}


def build(spec_path, voice=None, encoder="qsv") -> dict:
    t_all = time.perf_counter()
    spec = load_spec(spec_path)
    vid = spec["id"]
    _setup_logging(vid)
    long_form = spec.get("format") == "long"
    mon = monitor.Monitor().start()
    if long_form:   # video panjang 16:9: tata letak landscape, frasa subtitle lebih panjang
        maps.set_layout("landscape")
        captions.configure(max_words=7, max_chars=44, max_hold=3.2)
    mon.mark("facts")
    voice = voice or spec["voice"]
    timings = {}
    work = BUILD_CACHE / vid
    if work.exists():
        shutil.rmtree(work)
    (work / "frames").mkdir(parents=True)

    # 1. fakta dari data -> research/facts/<id>.json
    t = time.perf_counter()
    fs = facts_mod.compute(vid, spec.get("facts"))
    fs.save()
    fx = fs.template()
    log.info("fakta: %s", fx)
    scenes = [_fill_deep(sc, fx) for sc in spec["scenes"]]
    # ajakan subscribe di akhir setiap Short (keputusan pemilik 2026-12-20); spec bisa mematikan dengan cta: false
    # suara CTA default mati (analisa retensi 2026-12-20: penutup harus loop); teks "SUBSCRIBE" tetap tampil
    if not long_form and spec.get("cta_voice", False) and "subscribe" not in scenes[-1]["narration"].lower():
        scenes[-1]["narration"] = scenes[-1]["narration"].rstrip() + " And subscribe for more map surprises."
    timings["facts"] = time.perf_counter() - t
    chapter_names, cur = [], None   # bab: scene dengan field 'chapter' memulai bab baru
    for sc in scenes:
        if sc.get("chapter"):
            chapter_names.append(sc["chapter"])
            cur = sc["chapter"]
        if cur and long_form:
            sc["visual"]["_chapter"] = cur

    # 2. narasi per scene (Kokoro) + timestamp kata (Whisper)
    mon.mark("tts")
    t = time.perf_counter()
    parts, speech, sr = [], [], None
    for i, sc in enumerate(scenes, 1):
        x, sr = tts.synth(tts.respell(sc["narration"], spec.get("say")), work / f"scene_{i:02d}.wav", voice=voice, speed=float(spec["speed"]))
        pad = END_PAD if i == len(scenes) else SCENE_PAD
        speech.append(len(x) / sr)
        parts.append(np.concatenate([x, np.zeros(int(pad * sr), dtype=np.float32)]))
        log.info("scene %d: %.2f dtk narasi | %s", i, len(x) / sr, sc["narration"])
    timings["tts"] = time.perf_counter() - t
    mon.mark("whisper")
    t = time.perf_counter()
    whisper = [align.transcribe(work / f"scene_{i:02d}.wav", align.proper_nouns(sc["narration"]))
               for i, sc in enumerate(scenes, 1)]
    timings["whisper"] = time.perf_counter() - t
    audio, starts, durs, total_frames = [], [], [], 0
    for p in parts:
        f = int(round(len(p) / sr * FPS))
        n = int(round(f / FPS * sr))
        audio.append(np.pad(p, (0, max(0, n - len(p))))[:n])
        starts.append(total_frames)
        total_frames += f
        durs.append(f / FPS)
    narration_wav = work / "narration.wav"
    voice_track = np.concatenate(audio)
    sf.write(str(narration_wav), voice_track, sr, subtype="PCM_16")
    AUDIO_VOICE.mkdir(parents=True, exist_ok=True)
    shutil.copy(narration_wav, AUDIO_VOICE / f"{vid}_{voice}.wav")
    use_motion = not long_form and spec.get("motion", True)
    maps.DEFER_LEGEND = use_motion
    mix_wav = narration_wav
    if use_motion:   # whoosh di setiap pergantian scene, dicampur sebelum normalisasi loudness
        mix_wav = work / "mix.wav"
        mixed = motion.mix_sfx(voice_track, sr, [f0 / FPS for f0 in starts[1:]])
        sf.write(str(mix_wav), mixed, sr, subtype="PCM_16")
        if spec.get("music"):
            mix_wav = Path(music.with_music(str(mix_wav), str(work / "mix_music.wav")))
    log.info("total durasi: %.2f dtk (%d frame)", total_frames / FPS, total_frames)

    chapters = [{"start_sec": round(f0 / FPS, 2), "start": fmt_ts(f0 / FPS), "title": sc["chapter"]}
                for sc, f0 in zip(scenes, starts) if sc.get("chapter")]
    for k, c in enumerate(chapters):
        nxt = chapters[k + 1]["start_sec"] if k + 1 < len(chapters) else total_frames / FPS
        c["duration_sec"] = round(nxt - c["start_sec"], 2)
    spec["_chapters"] = chapters

    # 2b. video/foto asli untuk scene footage (berlisensi bebas; kredit masuk deskripsi)
    media_info = {}
    for i, sc in enumerate(scenes):
        if sc["visual"].get("type") == "footage":
            mspec = sc["visual"]["media"]
            if long_form:   # 16:9: utamakan foto mendatar (juga untuk cadangan)
                def _land(x):
                    return {**x, "orient": "landscape", **({"fallback": _land(x["fallback"])} if x.get("fallback") else {})}
                mspec = _land(mspec)
            info = media.fetch(mspec)
            if mspec.get("start"):   # video panjang: scene meneruskan klip yang sama dari detik ini, tidak diulang dari awal
                info = {**info, "start": float(mspec["start"])}
            media_info[i] = info
            sc["visual"]["_media"] = info   # untuk mesin anim (video panjang)
            if info["credit"] not in spec["sources"]:
                spec["sources"].append(info["credit"])
            if sc["visual"]["media"].get("ai_generated"):
                spec["_ai_generated"] = True   # -> containsSyntheticMedia saat upload
            if info["source"] not in spec.setdefault("sources_used", []):
                spec["sources_used"].append(info["source"])
    if spec.get("synthetic_realistic"):   # rekonstruksi 3D yang tampak nyata -> label konten sintetis YouTube menyala
        spec["_ai_generated"] = True
        spec["_synthetic_reason"] = "Ada rekonstruksi 3D (ilustrasi, bukan rekaman asli), diberi label di layar."
    if media_info and long_form and not spec.get("anim"):
        raise ValueError("scene footage di video panjang butuh anim: true")
    if media_info and not use_motion and not (long_form and spec.get("anim")):
        raise ValueError("scene footage butuh motion: true")

    if long_form and spec.get("anim"):   # video panjang animasi (mapwise.anim): render frame-per-frame
        return _build_anim(spec, vid, voice, scenes, fs, fx, whisper, speech, starts, durs, total_frames, sr,
                           voice_track, narration_wav, work, encoder, chapters, timings, mon, t_all)

    # 3. visual + subtitle (sinkron kata) -> frame unik + daftar concat
    mon.mark("visuals")
    t = time.perf_counter()
    tr = narration_id(spec, scenes, fx)
    entries, cache, cap_bottom_max, cap_log, disp_log, holds, plan = [], {}, 0, [], [], [], []
    for i, (sc, dur, f0) in enumerate(zip(scenes, durs, starts), 1):
        segs = maps.scene_segments(sc["visual"], dur, fs)
        # durasi terlama visual tanpa perubahan (subtitle tidak dihitung); segmen berurutan = gambar berbeda
        holds.append({"scene": i, "max_hold_sec": round(max(min(b, dur) - a for a, b, _ in segs), 2)})
        disp_log.append({"visible": list(maps.LAST_DISPUTED), "styled": bool(maps.LAST_DISPUTED)})
        wt = align.align(sc["narration"], whisper[i - 1], speech[i - 1])
        caps = scene_captions(sc, tr, i - 1, wt, dur, long_form)
        cap_log.append([(round(a, 2), round(b, 2), c if isinstance(c, str) else c[0]) for a, b, c in caps
                        if isinstance(c, str) or not c[1]])
        cuts = sorted({0.0, dur, *[s[0] for s in segs], *[s[1] for s in segs],
                       *[c[0] for c in caps], *[c[1] for c in caps]})
        cuts = [c for c in cuts if 0 <= c <= dur]
        for a, b in zip(cuts, cuts[1:]):
            fa, fb = f0 + int(round(a * FPS)), f0 + int(round(b * FPS))
            if fb <= fa:
                continue
            seg = next((s for s in segs if s[0] <= a + 1e-6 < s[1]), segs[-1])
            cap = next((c[2] for c in caps if c[0] <= a + 1e-6 < c[1]), caps[-1][2])
            key = (id(seg[2]), cap)
            if key not in cache:
                img, bottom = maps.caption_layer(seg[2], cap)
                cap_bottom_max = max(cap_bottom_max, bottom)
                path = work / "frames" / f"f{len(cache):05d}.png"
                (img if (i - 1) in media_info else img.convert("RGB")).save(path, compress_level=1)
                cache[key] = path
            entries.append((cache[key], (fb - fa) / FPS))
            plan.append((cache[key], fb - fa, i - 1, fa - f0, int(round(dur * FPS)), bool(disp_log[-1]["visible"]),
                         media_info.get(i - 1)))
    lst = work / "frames.ffconcat"
    with open(lst, "w", encoding="utf-8") as fh:
        fh.write("ffconcat version 1.0\n")
        for p, d in entries:
            fh.write(f"file '{p.as_posix()}'\nduration {d:.6f}\n")
        fh.write(f"file '{entries[-1][0].as_posix()}'\n")
    timings["visuals"] = time.perf_counter() - t
    log.info("frame unik: %d, segmen: %d", len(cache), len(entries))

    # 4. encode
    mon.mark("encode")
    t = time.perf_counter()
    RENDERS_DRAFT.mkdir(parents=True, exist_ok=True)
    out = RENDERS_DRAFT / f"{vid}.mp4"
    enc = render.encode(str(lst), str(mix_wav), str(out), encoder=encoder, comp=not spec.get("music"),
                        motion_plan=(plan, sum(x[1] for x in plan)) if use_motion else None)
    timings["encode"] = time.perf_counter() - t
    log.info("encode: %s -> %s", enc["encoder"], out)

    srt_id = write_srt_id(spec, scenes, fx, starts, speech, RENDERS_DRAFT / f"{vid}.id.srt")
    if srt_id:
        log.info("subtitle Indonesia: %s", srt_id)

    thumb = None
    if spec.get("thumbnail"):
        thumb = thumbnail(spec, fs, fx, RENDERS_DRAFT / f"{vid}_thumb.jpg")
        log.info("thumbnail: %s", thumb)

    # 5. metadata + artefak build + QC lanjutan
    mon.mark("qc")
    t = time.perf_counter()
    screen = _screen_texts([sc["visual"] for sc in scenes], [])
    meta = metadata.build(spec, fx, voice, enc, [sc["narration"] for sc in scenes], screen)
    summary = {"id": vid, "spec": spec["_path"], "output": str(out), "voice": voice, "encode": enc,
               "facts": fx, "scene_durations": [round(d, 3) for d in durs], "unique_frames": len(cache),
               "caption_bottom_max": cap_bottom_max, "disputed_style_version": 1, "disputed": disp_log,
               "pillar": spec.get("pillar"), "data_justification": spec.get("data_justification"),
               "format": "long" if long_form else "short", "chapters": chapters, "visual_holds": holds,
               "thumbnail": thumb, "derived_from": spec.get("derived_from"),
               "scenes": [{"narration": sc["narration"], "speech_sec": round(s, 3), "whisper_words": w,
                           "captions": c} for sc, s, w, c in zip(scenes, speech, whisper, cap_log)]}
    (LOGS / f"build_{vid}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    report = qc.run_all(vid)
    timings["qc"] = time.perf_counter() - t
    timings["total"] = time.perf_counter() - t_all
    summary["timings_sec"] = {k: round(v, 2) for k, v in timings.items()}
    summary["resources"] = mon.stop()
    log.info("beban: %s", summary["resources"])
    summary["qc_passed_automatic"] = report["passed_automatic"]
    (LOGS / f"build_{vid}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    for c in report["checks"]:
        tag = "OK" if c["ok"] else {"warn": "WARN", "info": "INFO"}.get(c.get("severity"), "GAGAL")
        log.info("QC %-9s %-5s %s: %s", c["group"], tag, c["check"], c["value"])
    log.info("selesai dalam %.1f dtk; QC otomatis: %s", timings["total"],
             "LOLOS" if report["passed_automatic"] else f"GAGAL ({report['n_failed']})")
    return summary


def _build_anim(spec, vid, voice, scenes, fs, fx, whisper, speech, starts, durs, total_frames, sr, voice_track,
                narration_wav, work, encoder, chapters, timings, mon, t_all):
    """Video panjang animasi: kamera, bentuk ukuran asli, rute, angka, maskot Pip (lihat mapwise.anim)."""
    from . import anim
    mon.mark("visuals")
    t = time.perf_counter()
    maps.L.update(cap_w=1360)   # subtitle lebih sempit: ruang untuk maskot di kiri bawah
    caps, cap_log, cap_bottom_max = [], [], 0
    tr = narration_id(spec, scenes, fx)
    for i, sc in enumerate(scenes):
        wt = align.align(sc["narration"], whisper[i], speech[i])
        c = scene_captions(sc, tr, i, wt, durs[i], True)
        caps.append([(a, b, x) for a, b, x in c])
        cap_log.append([(round(a, 2), round(b, 2), x if isinstance(x, str) else x[0]) for a, b, x in c])
        for _, _, x in c:
            from PIL import Image
            _, bottom = maps.caption_layer(Image.new("RGBA", (maps.W, maps.H)), x)
            cap_bottom_max = max(cap_bottom_max, bottom)
    a_scenes = [{"visual": sc["visual"], "dur": d, "chapter": sc.get("chapter")} for sc, d in zip(scenes, durs)]
    holds = anim.scene_info(a_scenes)
    video_only, info = anim.render(a_scenes, starts, total_frames, caps, voice_track, sr, work / "anim",
                                   workers=int(os.environ.get("MAPWISE_WORKERS", "0")) or None)
    timings["visuals"] = time.perf_counter() - t
    # audio: whoosh di awal bab + 'pop' kecil saat angka/penanda muncul
    cut_secs = [f0 / FPS for sc, f0 in zip(scenes, starts) if sc.get("chapter")][1:]
    pops = [f0 / FPS + float(st.get("at", 0)) for sc, f0 in zip(scenes, starts)
            for st in sc["visual"].get("steps", []) if st.get("do") in ("count", "pin", "year", "card")]
    mix_wav = work / "mix.wav"
    mixed = anim.mix_events(voice_track, sr, cut_secs, pops)
    sf.write(str(mix_wav), mixed, sr, subtype="PCM_16")
    comp = not spec.get("music")
    if not comp:   # musik dicampur sesudah kompresor narasi
        mix_wav = Path(music.with_music(str(mix_wav), str(work / "mix_music.wav")))
    mon.mark("encode")
    t = time.perf_counter()
    RENDERS_DRAFT.mkdir(parents=True, exist_ok=True)
    out = RENDERS_DRAFT / f"{vid}.mp4"
    m = render.fit_gain(str(mix_wav), comp)
    af = render.chain(m["gain_db"], comp)
    anim.mux(video_only, mix_wav, out, af)
    enc = {"encoder": "x264", "loudness_pre": m, "gain_db": m["gain_db"], "audio_chain": af, "fallback_used": False,
           "anim": True}
    timings["encode"] = time.perf_counter() - t
    srt_id = write_srt_id(spec, scenes, fx, starts, speech, RENDERS_DRAFT / f"{vid}.id.srt")
    thumb = thumbnail(spec, fs, fx, RENDERS_DRAFT / f"{vid}_thumb.jpg") if spec.get("thumbnail") else None
    mon.mark("qc")
    t = time.perf_counter()
    screen = _screen_texts([sc["visual"] for sc in scenes], [])
    meta = metadata.build(spec, fx, voice, enc, [sc["narration"] for sc in scenes], screen)
    disp = [{"visible": v, "styled": True} for v in info["disputed_per_scene"]]
    summary = {"id": vid, "spec": spec["_path"], "output": str(out), "voice": voice, "encode": enc,
               "facts": fx, "scene_durations": [round(d, 3) for d in durs], "unique_frames": total_frames,
               "caption_bottom_max": cap_bottom_max, "disputed_style_version": 1, "disputed": disp,
               "pillar": spec.get("pillar"), "data_justification": spec.get("data_justification"),
               "format": "long", "anim": True, "chapters": chapters, "visual_holds": holds,
               "thumbnail": thumb, "derived_from": spec.get("derived_from"), "srt_id": srt_id,
               "scenes": [{"narration": sc["narration"], "speech_sec": round(s_, 3), "whisper_words": w,
                           "captions": c} for sc, s_, w, c in zip(scenes, speech, whisper, cap_log)]}
    (LOGS / f"build_{vid}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    report = qc.run_all(vid)
    timings["qc"] = time.perf_counter() - t
    timings["total"] = time.perf_counter() - t_all
    summary["timings_sec"] = {k: round(v, 2) for k, v in timings.items()}
    summary["resources"] = mon.stop()
    summary["qc_passed_automatic"] = report["passed_automatic"]
    (LOGS / f"build_{vid}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    for c in report["checks"]:
        tag = "OK" if c["ok"] else {"warn": "WARN", "info": "INFO"}.get(c.get("severity"), "GAGAL")
        log.info("QC %-9s %-5s %s: %s", c["group"], tag, c["check"], c["value"])
    log.info("selesai dalam %.1f dtk; QC otomatis: %s", timings["total"],
             "LOLOS" if report["passed_automatic"] else f"GAGAL ({report['n_failed']})")
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build satu Mapwise Short dari spec YAML")
    ap.add_argument("spec")
    ap.add_argument("--voice")
    ap.add_argument("--encoder", choices=["qsv", "x264"], default=os.environ.get("MAPWISE_ENCODER", "qsv"))
    a = ap.parse_args(argv)
    s = build(a.spec, a.voice, a.encoder)
    return 0 if s["qc_passed_automatic"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
