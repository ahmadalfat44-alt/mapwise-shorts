import sys

from . import run_all

r = run_all(sys.argv[1])
for c in r["checks"]:
    tag = "OK   " if c["ok"] else {"warn": "WARN ", "info": "INFO "}.get(c.get("severity"), "GAGAL")
    print(f"{tag} [{c['group']}] {c['check']}: {c['value']}")
print("QC otomatis:", ("LOLOS" if r["passed_automatic"] else f"GAGAL ({r['n_failed']})"),
      f"| {r['n_checks']} cek, {r['n_warnings']} peringatan")
sys.exit(0 if r["passed_automatic"] else 2)
