#!/usr/bin/env python3
"""Run trusted local fixtures through the actual CLI and verify their outputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

BENCH = Path(__file__).resolve().parent
ROOT = BENCH.parent
MAIN = ROOT / "main.py"
RUNS = ROOT / "workspace" / "bench"
RESULTS = BENCH / "results"


def run(argv, cwd, timeout, env):
    with tempfile.TemporaryFile() as output:
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=output, stderr=subprocess.STDOUT,
                                start_new_session=os.name != "nt")
        try:
            rc = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], timeout=8, check=False,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                os.killpg(proc.pid, signal.SIGINT)
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)
            rc = 124
        output.seek(max(0, output.tell() - 1000))
        return rc, output.read().decode("utf-8", "replace")


def run_one(task, model, timeout, keep):
    RUNS.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=task.name + "-", dir=RUNS))
    env = dict(os.environ)
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
    prompt = (task / "task.md").read_text(encoding="utf-8")
    setup, checker = task / "setup.sh", task / "check.sh"
    bash = shutil.which("bash")
    if not bash:
        raise SystemExit("Для бенчмарка нужен Bash")
    rec = {"task": task.name, "ok": False, "dir": str(work), "agent_rc": None, "check_rc": None}
    try:
        rc, out = run([bash, "-e", str(setup)], work, 120, env) if setup.exists() else (0, "")
        if rc:
            return dict(rec, stage="setup", error=out)
        # Snapshot the verifier and protected test fixtures before starting the model.
        verify = checker.read_bytes()
        protected = {p.relative_to(work): p.read_bytes() for p in work.glob("test_*.py")}
        with tempfile.TemporaryDirectory(prefix="coagent-runner-") as tmp:
            control = Path(tmp)
            report = control / "stats.json"
            env["COAGENT_DATA_DIR"] = str(control / "data")
            argv = [sys.executable, str(MAIN), "--new", "--no-save", "--no-sync", "--no-anim",
                    "-y", "--tools", "freehand", "-C", str(work), "--report", str(report), "-m", model, "--", prompt]
            rc, out = run(argv, work, timeout, env)
            rec.update(agent_rc=rc, agent_tail=out)
            if report.exists():
                rec["usage"] = json.loads(report.read_text(encoding="utf-8"))
            if rc:
                return dict(rec, stage="agent")
            if any(not (work / p).is_file() or (work / p).read_bytes() != body for p, body in protected.items()):
                return dict(rec, stage="protected-fixture")
            script = control / "check.sh"
            script.write_bytes(verify)
            rc, out = run([bash, str(script)], work, 120, env)
            rec.update(ok=rc == 0, check_rc=rc, check=out, stage="verified")
        return rec
    finally:
        if rec["ok"] and not keep:
            shutil.rmtree(work)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-m", "--model")
    parser.add_argument("-n", "--limit", type=int, default=0)
    parser.add_argument("-k", "--filter", default="")
    parser.add_argument("-t", "--timeout", type=int, default=300)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()
    if args.limit < 0 or args.timeout < 1:
        parser.error("Лимиты должны быть неотрицательными, timeout >= 1")
    sys.path.insert(0, str(ROOT))
    from coagent_pkg.app import VERSION, base_url, load_cfg
    cfg = load_cfg()
    model = args.model or cfg["model"]
    tasks = sorted(p for p in (BENCH / "tasks").iterdir() if (p / "task.md").is_file() and args.filter in p.name)
    if args.limit:
        tasks = tasks[:args.limit]
    if not tasks or not model:
        parser.error("Не найдена модель или задача")
    checksum = hashlib.sha256()
    for task in tasks:
        for file in sorted(p for p in task.rglob("*") if p.is_file()):
            checksum.update(str(file.relative_to(BENCH)).encode() + b"\0" + file.read_bytes())
    results = []
    for task in tasks:
        start = time.monotonic()
        row = run_one(task, model, args.timeout, args.keep)
        row["sec"] = round(time.monotonic() - start, 2)
        results.append(row)
        print(task.name, "PASS" if row["ok"] else "FAIL", row["stage"], flush=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}.json"
    passed = sum(r["ok"] for r in results)
    path.write_text(json.dumps({"agent_version": VERSION, "dataset_sha256": checksum.hexdigest(),
                                "model": model, "endpoint": base_url(cfg), "effort": cfg["efforts"].get(model, cfg["effort"]),
                                "timeout_s": args.timeout, "max_steps": cfg["max_steps"], "passed": passed,
                                "total": len(tasks), "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{passed}/{len(tasks)} · {path}")
    return int(passed != len(tasks))


if __name__ == "__main__":
    sys.exit(main())
