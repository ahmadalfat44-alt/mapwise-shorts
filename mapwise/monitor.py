"""Pemantau beban CPU/RAM selama build (Windows, ctypes; tanpa paket tambahan).

CPU = beban seluruh sistem (termasuk FFmpeg/ONNX di proses anak); RAM = memori sistem terpakai + RSS proses Python.
"""
import ctypes
import os
import threading
import time
from ctypes import wintypes


class _FT(ctypes.Structure):
    _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]


class _MEM(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD), ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


class _PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + \
               [(n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                               "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                                               "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]


def _ft(f):
    return (f.hi << 32) | f.lo


def _sys_times():
    i, k, u = _FT(), _FT(), _FT()
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
    return _ft(i), _ft(k) + _ft(u)


def _mem():
    m = _MEM()
    m.dwLength = ctypes.sizeof(_MEM)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return (m.ullTotalPhys - m.ullAvailPhys) / 2**30, m.ullTotalPhys / 2**30


def _rss():
    pmc = _PMC()
    pmc.cb = ctypes.sizeof(_PMC)
    k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
    k32.GetCurrentProcess.restype = wintypes.HANDLE   # pseudo-handle -1: tanpa restype terpotong jadi int
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return pmc.WorkingSetSize / 2**30


class Monitor:
    def __init__(self, interval=1.0):
        self.interval, self.samples, self.stage = interval, [], "start"
        self._stop = threading.Event()
        self.ok = os.name == "nt"

    def _run(self):
        idle0, tot0 = _sys_times()
        while not self._stop.wait(self.interval):
            idle1, tot1 = _sys_times()
            cpu = 100.0 * (1 - (idle1 - idle0) / max(1, tot1 - tot0))
            idle0, tot0 = idle1, tot1
            used, total = _mem()
            self.samples.append((self.stage, cpu, used, total, _rss()))

    def start(self):
        if self.ok:
            threading.Thread(target=self._run, daemon=True).start()
        return self

    def mark(self, stage):
        self.stage = stage

    def stop(self) -> dict:
        self._stop.set()
        time.sleep(self.interval * 1.2)
        out = {"cpu_logical": os.cpu_count(), "ram_total_gb": round(self.samples[0][3], 1) if self.samples else None,
               "stages": {}}
        for st in dict.fromkeys(s[0] for s in self.samples):
            xs = [s for s in self.samples if s[0] == st]
            out["stages"][st] = {"cpu_avg_pct": round(sum(x[1] for x in xs) / len(xs), 1),
                                 "cpu_max_pct": round(max(x[1] for x in xs), 1),
                                 "ram_used_max_gb": round(max(x[2] for x in xs), 2),
                                 "python_rss_max_gb": round(max(x[4] for x in xs), 2), "samples": len(xs)}
        return out
