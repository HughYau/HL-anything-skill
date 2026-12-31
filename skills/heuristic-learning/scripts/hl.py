#!/usr/bin/env python3
"""Bookkeeping for a heuristic-learning project. Standard library only.

  hl.py init DIR --name N --metric M --direction higher|lower [--aggregate mean] [--balance COLUMN]
  hl.py lock ideas|eval|policy
  hl.py log --kind K --scores S.csv --note "..." [--idea I1] [--decision keep] [--code DIR]
  hl.py decide T004 drop --note "why"
  hl.py compare OLD.csv NEW.csv [--metric M] [--margin E] [--fail T]
  hl.py regress SCORES.csv
  hl.py audit
  hl.py final --scores OUT.csv [--baseline NAME=OUT2.csv ...] -- COMMAND ...
  hl.py status

All commands except init and compare find the project by looking upwards for hl.json.
Score files: one row per case, columns case, group (optional), then metrics.
"""
import argparse
import ast
import csv
import datetime
import hashlib
import json
import math
import random
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "project"
KINDS = ["baseline", "structure", "tune", "probe", "oracle", "simplify", "combine"]
LOCKS = {"ideas": ["ideas.md"], "eval": ["eval", "splits.csv"],
         "policy": ["policy", "baselines", "eval", "task.md", "splits.csv"]}
SNAPSHOT_MAX = 1_000_000  # bytes per file kept with a trial
SKIP = {"__pycache__", ".git", ".DS_Store"}


def die(msg):
    sys.exit(f"error: {msg}")


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def find_root():
    for d in [Path.cwd(), *Path.cwd().parents]:
        if (d / "hl.json").is_file():
            return d
    die("no hl.json here or above; run `hl.py init DIR` or cd into the project")


def load(root):
    return json.loads((root / "hl.json").read_text(encoding="utf8"))


def save(root, cfg):
    tmp = root / "hl.json.tmp"
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    tmp.replace(root / "hl.json")


def files_under(path):
    if path.is_file():
        return [path]
    return sorted(p for p in path.rglob("*") if p.is_file()
                  and not SKIP & set(p.parts) and p.suffix != ".pyc")


def digest(root, names):
    h = hashlib.sha256()
    for name in names:
        for p in files_under(root / name):
            h.update(str(p.relative_to(root)).encode() + b"\0")
            with open(p, "rb") as f:
                while chunk := f.read(1 << 20):
                    h.update(chunk)
            h.update(b"\0")
    return h.hexdigest()[:16]


def trials(root):
    f = root / "trials.jsonl"
    if not f.exists():
        return []
    out = []
    for x in f.read_text(encoding="utf8").splitlines():
        if not x.strip():
            continue
        t = json.loads(x)
        if "amends" in t:  # a later decision about an earlier trial
            next(o for o in out if o["id"] == t["amends"])["decision"] = t["decision"]
        else:
            out.append(t)
    return out


def read_scores(path, metric=None):
    """Return metric name and {case: (group, value)}; NaN or empty means failed."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            cols = reader.fieldnames or []
            rows = list(reader)
    except OSError as e:
        die(e)
    if "case" not in cols:
        die(f"{path}: needs a 'case' column, found {cols}")
    if metric is None:
        metric = next((c for c in cols if c not in ("case", "group")), None)
    if metric not in cols:
        die(f"{path}: no metric column '{metric}', found {cols}")
    out = {}
    for r in rows:
        if r["case"] in out:
            die(f"{path}: case {r['case']} appears twice")
        try:
            v = float(r[metric])
        except (TypeError, ValueError):
            v = math.nan
        out[r["case"]] = (r.get("group") or r["case"], v)
    if not out:
        die(f"{path}: no rows")
    return metric, out


def is_binary(vals):
    return set(vals) <= {0.0, 1.0}


def read_strata(path, column):
    """{case: stratum} from a column of the score file."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if rows and column not in rows[0]:
        die(f"{path}: needs a '{column}' column, because hl.json balances the ranking by it")
    return {r["case"]: r[column] for r in rows}


def summarise(scores, higher, strata=None, agg="median"):
    vals = [v for _, v in scores.values() if math.isfinite(v)]
    failed = sorted(c for c, (_, v) in scores.items() if not math.isfinite(v))
    s = {"n": len(scores), "groups": len({g for g, _ in scores.values()}), "failed": failed}
    if vals and strata:
        by = {}
        for c, (_, v) in scores.items():
            by.setdefault(strata[c], []).append(v)
        f = statistics.median if agg == "median" else statistics.fmean
        s["strata"] = {}
        for k, vs in sorted(by.items()):
            fin = [v for v in vs if math.isfinite(v)]
            s["strata"][k] = round(f(fin), 6) if fin else None
        if None not in s["strata"].values():
            s["balanced"] = round(statistics.fmean(s["strata"].values()), 6)
    if vals:
        ok = [(c, v) for c, (_, v) in scores.items() if math.isfinite(v)]
        s.update(mean=round(statistics.fmean(vals), 6), median=round(statistics.median(vals), 6))
        if not is_binary(vals):
            s["worst"] = [[c, v] for c, v in sorted(ok, key=lambda x: x[1], reverse=not higher)[:3]]
    return s


CHECK_EVERY = 10  # dev looks after which a gain needs confirmation on other cases


def tuning_streak(ts):
    n = 0
    for t in reversed([t for t in ts if t["kind"] not in ("baseline", "simplify")]):
        if t["kind"] != "tune":
            break
        n += 1
    return n


# ---------------------------------------------------------------- commands

def stuck(ts, key, higher, current, window=6):
    """Reminders to leave the present line of work: the best score stands still, or every recent trial belongs to one idea."""
    out, sign = [], 1 if higher else -1
    for split in ("dev", "fit"):
        t = [x for x in ts if x["split"] == split and x["eval_hash"] == current and (x["result"] or {}).get(key) is not None]
        n = max((x["result"]["n"] for x in t), default=0)
        mine = [sign * x["result"][key] for x in t if x["result"]["n"] == n and x["kind"] not in ("baseline", "oracle", "probe")]
        rivals = [sign * x["result"][key] for x in t if x["result"]["n"] == n and x["kind"] == "baseline"]
        if len(mine) <= window:
            continue
        before, best = max(mine[:-window]), max(mine)
        step = .1 * (max(rivals) - before) if rivals and max(rivals) > before else .01 * abs(before)
        if best - before < step:
            out.append(f"plateau on {split}: the last {window} trials improved the best by {max(best - before, 0):.3g} only. "
                       "Do not refine further: write down what these trials all assume, then test a branch that does not (explore.md, 'Notice the plateau')")
    recent = [x["idea"] for x in ts if x["kind"] not in ("baseline", "oracle", "probe")][-window:]
    if len(recent) == window and recent[0] and len(set(recent)) == 1:
        out.append(f"the last {window} trials all belong to idea {recent[0]}: spend the next one on a branch that differs in kind")
    return out


def cmd_init(a):
    root = Path(a.dir).resolve()
    if root.exists() and any(root.iterdir()):
        die(f"{root} is not empty; choose a new or empty folder")
    shutil.copytree(TEMPLATE, root, dirs_exist_ok=True)
    (root / "gitignore").rename(root / ".gitignore")
    (root / "runs").mkdir()
    for name in ("task.md", "report.md"):
        p = root / name
        s = p.read_text(encoding="utf8")
        for k, v in (("NAME", a.name), ("METRIC", a.metric), ("DIRECTION", a.direction), ("AGGREGATE", a.aggregate)):
            s = s.replace("{{" + k + "}}", v)
        p.write_text(s, encoding="utf8")
    (root / "splits.csv").write_text("case,group,split\n", encoding="utf8")
    (root / "trials.jsonl").touch()
    save(root, {"name": a.name, "metric": a.metric, "direction": a.direction,
                "aggregate": a.aggregate, "balance": a.balance,
                "created": now(), "locks": {}, "final": []})
    print(f"created {root}\nnext: fill sota.md and task.md, then write eval/evaluate.py")


def cmd_lock(a):
    root = find_root()
    cfg = load(root)
    if a.what == "ideas":
        if "ideas" in cfg["locks"]:
            die("ideas are already locked; add new ones under 'Later ideas' with a date")
        n = len(re.findall(r"^## I\d+\.(?! <title>)", (root / "ideas.md").read_text(encoding="utf8"), re.M))
        if n < 5 and not a.force:
            die(f"found {n} ideas headed '## I1. title'; write at least 5, or use --force and say why in ideas.md")
    if a.what == "policy" and len(files_under(root / "policy")) < 2:
        die("policy/ holds no method yet")
    entry = {"hash": digest(root, LOCKS[a.what]), "time": now()}
    if a.what == "ideas":
        (root / "locked").mkdir(exist_ok=True)
        shutil.copy2(root / "ideas.md", root / "locked" / "ideas.md")
    old = cfg["locks"].get(a.what)
    cfg["locks"][a.what] = entry
    save(root, cfg)
    print(f"locked {a.what}: {entry['hash']}")
    if a.what == "eval" and old and old["hash"] != entry["hash"]:
        print("the evaluation changed: re-score earlier methods before comparing with them")


def snapshot(root, code, tid):
    """Keep the code behind a trial. Large files are listed by hash only."""
    dest, big = root / "snapshots" / tid, []
    for p in files_under(code):
        rel = p.relative_to(code) if code.is_dir() else Path(p.name)
        if "runs" in rel.parts:
            continue
        if p.stat().st_size > SNAPSHOT_MAX:
            big.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}")
            continue
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest / rel)
    if big:
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "LARGE_FILES.sha256").write_text("\n".join(big) + "\n", encoding="utf8")
    return str(dest.relative_to(root)) if dest.exists() else None


def add_trial(root, cfg, code=None, **kw):
    ts = trials(root)
    tid = f"T{len(ts) + 1:03d}"
    t = {"id": tid, "time": now(), **kw, "code": snapshot(root, code, tid) if code else None,
         "eval_hash": digest(root, LOCKS["eval"])}
    with open(root / "trials.jsonl", "a", encoding="utf8") as f:
        f.write(json.dumps(t, ensure_ascii=False) + "\n")
    return t, ts + [t]


def cmd_log(a):
    cwd = Path.cwd()
    root = find_root()
    cfg = load(root)
    res, path = None, None
    code = (cwd / a.code).resolve() if a.code else None
    if code and not code.exists():
        die(f"{code} does not exist")
    if not code and a.kind in ("structure", "tune", "simplify", "combine"):
        code = root / "policy"
    if a.scores:
        path = (cwd / a.scores).resolve()
        _, sc = read_scores(path, cfg["metric"])
        res = summarise(sc, cfg["direction"] == "higher", cfg.get("balance") and read_strata(path, cfg["balance"]),
                        cfg.get("aggregate", "median"))
    t, ts = add_trial(root, cfg, code=code, kind=a.kind, idea=a.idea, split=a.split, looks=a.looks, parent=a.parent,
                      decision=a.decision, note=a.note, scores=str(path) if path else None, result=res)
    print(t["id"], a.kind, json.dumps(res, ensure_ascii=False) if res else "(no scores)")
    if a.kind not in ("baseline", "probe", "oracle") and "ideas" not in cfg["locks"]:
        print("note: ideas.md is not locked yet, so predictions cannot be told from hindsight")
    if (n := tuning_streak(ts)) >= 2:
        print(f"note: {n} tuning trials in a row. Question the assumption all variants share before tuning on.")


def cmd_decide(a):
    root = find_root()
    if a.trial not in {t["id"] for t in trials(root)}:
        die(f"no trial {a.trial}")
    with open(root / "trials.jsonl", "a", encoding="utf8") as f:
        f.write(json.dumps({"amends": a.trial, "time": now(), "decision": a.decision, "note": a.note},
                           ensure_ascii=False) + "\n")
    print(f"{a.trial}: {a.decision}")


def cmd_regress(a):
    root = find_root()
    cfg = load(root)
    higher = cfg["direction"] == "higher"
    _, sc = read_scores(a.scores, cfg["metric"])
    if not (root / "regress" / "cases.csv").is_file():
        die("regress/cases.csv is missing: create it with columns case,limit,rule")
    with open(root / "regress" / "cases.csv", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        die("regress/cases.csv is empty: add case,limit,rule")
    bad = 0
    for r in rows:
        v = sc.get(r["case"], (None, math.nan))[1]
        limit = float(r["limit"])
        ok = math.isfinite(v) and (v >= limit if higher else v <= limit)
        bad += not ok
        if not ok:
            print(f"BROKEN {r['case']}: {v:.5g}, limit {limit:g}, rule: {r['rule']}")
    print(f"{len(rows) - bad} of {len(rows)} regression cases hold")
    return 1 if bad else 0


def cmd_compare(a):
    metric, direction = a.metric, a.direction
    if not metric or not direction:
        for d in [Path.cwd(), *Path.cwd().parents]:
            if (d / "hl.json").is_file():
                cfg = load(d)
                metric, direction = metric or cfg["metric"], direction or cfg["direction"]
                break
        else:
            die("outside a project, give both --metric and --direction")
    higher = direction == "higher"
    _, old = read_scores(a.old, metric)
    _, new = read_scores(a.new, metric)
    lost, extra = sorted(old.keys() - new.keys()), sorted(new.keys() - old.keys())
    if lost or extra:
        msg = f"different cases. Only in OLD: {lost[:10]} ({len(lost)}); only in NEW: {extra[:10]} ({len(extra)})"
        if not a.common_only:
            die(msg + ". Missing cases are often crashes. Give them a row, or pass --common-only.")
        print("WARNING " + msg)
    both = sorted(old.keys() & new.keys())
    if not both:
        die("no common cases")
    clash = [c for c in both if old[c][0] != new[c][0]]
    if clash:
        die(f"group differs between the files for {clash[:5]}")
    sign = 1 if higher else -1
    ok = [c for c in both if math.isfinite(old[c][1]) and math.isfinite(new[c][1])]
    gain = {c: sign * (new[c][1] - old[c][1]) for c in ok}

    binary = bool(ok) and is_binary([x[c][1] for c in ok for x in (old, new)])
    if binary and a.fail is None:
        a.fail = 0.5

    def bad(v):
        return not math.isfinite(v) or (a.fail is not None and (v < a.fail if higher else v > a.fail))

    print(f"{metric} ({direction} is better), {len(both)} cases, "
          f"{len({old[c][0] for c in both})} groups; gain > 0 means NEW is better")
    if len(ok) < len(both):
        print(f"WARNING {len(both) - len(ok)} cases failed in OLD or NEW and are NOT in the gain below; see fixed/BROKEN")
    if ok:
        by = {}
        for c in ok:
            by.setdefault(old[c][0], []).append(gain[c])
        means = [statistics.fmean(v) for v in by.values()]
        line = (f"gain per group: mean {statistics.fmean(means):+.5g}, "
                f"median {statistics.median(means):+.5g}")
        if len(means) > 1:
            rng = random.Random(0)
            reps = int(min(5000, max(500, 2e7 // len(means))))
            boot = sorted(statistics.fmean(rng.choices(means, k=len(means))) for _ in range(reps))
            line += f", 95% bootstrap interval [{boot[int(.025 * reps)]:+.5g}, {boot[int(.975 * reps) - 1]:+.5g}]"
        print(line)
        if len(means) < 10:
            print(f"  only {len(means)} groups: the interval is unreliable, read every case")
        up = sum(g > a.margin for g in gain.values())
        down = sum(g < -a.margin for g in gain.values())
        print(f"better {up}, worse {down}, within margin {a.margin:g}: {len(ok) - up - down}")
    st = {c: (bad(old[c][1]), bad(new[c][1])) for c in both}
    label = "failure = no value" + (f" or beyond {a.fail:g}" if a.fail is not None else " (set --fail for a threshold)")
    print(label)
    for name, key in (("fixed", (True, False)), ("BROKEN", (False, True)), ("still failing", (True, True))):
        cs = [c for c in both if st[c] == key]
        print(f"  {name}: {len(cs)}" + (f"  {', '.join(cs[:a.top])}" + (" ..." if len(cs) > a.top else "") if cs else ""))

    def show(title, cs):
        print(title)
        for c in cs:
            print(f"  {c}: {old[c][1]:.5g} -> {new[c][1]:.5g}")

    if binary:
        return
    show("largest losses:", [c for c in sorted(ok, key=gain.get) if gain[c] < 0][:a.top])
    show("largest gains:", [c for c in sorted(ok, key=gain.get, reverse=True) if gain[c] > 0][:a.top])
    show("worst in NEW:", sorted(ok, key=lambda c: sign * new[c][1])[:a.top])


NN = re.compile(r"^(torch\.nn|torch\.optim|torch\.jit|torchvision\.models|torch_geometric|tensorflow|keras|"
                r"flax|haiku|optax|onnx|onnxruntime|openvino|tflite_runtime|timm|transformers|monai|nnunet\w*|"
                r"sklearn\.neural_network|jax\.(grad|value_and_grad|nn)|lasagne|theano|mxnet|paddle|segment_anything)(\.|$)", re.I)
TEXT = re.compile(r"(nn\.(Module|Linear|Conv\w*|Sequential)|\.backward\(|\bautograd\b|\bnnunet\w*|MLPClassifier|"
                  r"MLPRegressor|\bonnx\w*|readNetFrom\w+|hub\.load|\btorch\.(nn|optim|jit|hub|load)\b|"
                  r"\bjax\.(grad|value_and_grad|nn)\b)", re.I)
MODEL = {".pt", ".pth", ".onnx", ".safetensors", ".h5", ".keras", ".tflite", ".pb", ".ckpt", ".caffemodel"}
CODE = {".py", ".sh", ".c", ".cc", ".cpp", ".h", ".hpp", ".m", ".jl", ".r", ".rs", ".pyx", ".cu"}


def cmd_audit(a):
    root = find_root()
    hits, imports, code, data, big = [], set(), 0, 0, []
    for p in files_under(root / "policy"):
        rel = p.relative_to(root)
        if p.suffix.lower() not in CODE:
            if p.name != "README.md":
                data += p.stat().st_size
                big.append((p.stat().st_size, str(rel)))
            if p.suffix.lower() in MODEL:
                hits.append(f"{rel}: file type used for network weights")
            continue
        code += p.stat().st_size
        src = p.read_text(encoding="utf8", errors="replace")
        for i, line in enumerate(src.splitlines(), 1):
            if (m := TEXT.search(line)) and not line.lstrip().startswith(("#", "//")):
                hits.append(f"{rel}:{i}: {m.group(0)}")
        if p.suffix == ".py":
            try:
                tree = ast.parse(src)
            except SyntaxError as e:
                hits.append(f"{rel}: cannot parse ({e})")
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [x.name for x in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                    names = [node.module] + [f"{node.module}.{x.name}" for x in node.names]
                else:
                    continue
                imports.update(n.split(".")[0] for n in names)
                if bad := next((n for n in names if NN.match(n)), None):
                    hits.append(f"{rel}:{node.lineno}: imports {bad}")
    third = sorted(i for i in imports if i not in sys.stdlib_module_names)
    print(f"shipped: code {code:,} bytes, data {data:,} bytes (dependencies not counted)")
    for n, f in sorted(big, reverse=True)[:5]:
        print(f"  {n:>14,}  {f}")
    print("external or local imports to check by hand:", ", ".join(third) or "none")
    print("\n".join(["possible neural or gradient code:"] + ["  " + h for h in hits]) if hits
          else "no neural code found. Not proof: also check external programs, models in dependencies, and where tables came from")
    return 1 if hits else 0


def cmd_final(a):
    root = find_root()
    cfg = load(root)
    cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not cmd:
        die("give the evaluation command after --")
    lock = cfg["locks"].get("policy")
    if not lock:
        die("run `hl.py lock policy` first")
    if digest(root, LOCKS["policy"]) != lock["hash"]:
        die("policy/, eval/, task.md or splits.csv changed since `lock policy`")
    if cfg["final"] and not a.reason:
        die(f"the sealed test was already run ({cfg['final'][-1]['time']}). A repeat needs --reason and must be reported.")
    outs = [(None, (Path.cwd() / a.scores).resolve())]
    for b in a.baseline:
        name, eq, path = b.partition("=")
        if not eq:
            die("--baseline takes NAME=FILE.csv")
        outs.append((name, (Path.cwd() / path).resolve()))
    for _, out in outs:
        if out.exists():
            die(f"{out} already exists")
    entry = {"time": now(), "policy": lock["hash"], "command": cmd, "reason": a.reason, "exit": None}
    cfg["final"].append(entry)
    save(root, cfg)  # recorded before running, so an aborted look still counts
    code = subprocess.call(cmd)
    entry["exit"] = code
    save(root, cfg)
    missing = [str(out) for _, out in outs if not out.is_file()]
    if code or missing:
        die(f"command ended with {code}, missing score files: {missing}; this attempt is on record")
    for name, out in outs:
        _, sc = read_scores(out, cfg["metric"])
        res = summarise(sc, cfg["direction"] == "higher", cfg.get("balance") and read_strata(out, cfg["balance"]),
                        cfg.get("aggregate", "median"))
        t, _ = add_trial(root, cfg, kind="final", idea=None, split="sealed", parent=None, decision=None,
                         note=name or a.reason or "our method", scores=str(out), result=res)
        print(t["id"], name or "our method", json.dumps(res, ensure_ascii=False))


def cmd_status(a):
    root = find_root()
    cfg = load(root)
    ts = trials(root)
    higher, agg = cfg["direction"] == "higher", cfg.get("aggregate", "median")
    key = "balanced" if cfg.get("balance") else agg
    print(f"{cfg['name']}  [{agg} {cfg['metric']}, {cfg['direction']} is better"
          + (f", mean over {cfg['balance']}" if cfg.get("balance") else "") + f"]  {root}")
    for name, paths in LOCKS.items():
        lk = cfg["locks"].get(name)
        state = "not locked" if not lk else f"locked {lk['time'][:16]}"
        if lk and digest(root, paths) != lk["hash"]:
            state += (", edited since (original in locked/ideas.md)" if name == "ideas" else ", CHANGED SINCE")
        print(f"  {name}: {state}")
    problems = []
    with open(root / "splits.csv", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    seen = {}
    for r in rows:
        seen.setdefault(r.get("group") or r["case"], set()).add(r["split"])
    counts = {}
    for s in seen.values():
        for x in s:
            counts[x] = counts.get(x, 0) + 1
    print("  groups per split:", counts or "splits.csv is empty")
    if leak := [g for g, s in seen.items() if len(s) > 1]:
        problems.append(f"groups in more than one split: {leak[:10]}")
    looks = sum(t.get("looks", 1) for t in ts if t["split"] == "dev" and t["result"] is not None)
    checks = [t for t in ts if t["split"] == "check" and t["result"] is not None and t["kind"] != "baseline"]
    print(f"  trials: {len(ts)}, dev looks: {looks}, check looks: {len(checks)}, sealed runs: {len(cfg['final'])}")
    last = max((i for i, t in enumerate(ts) if checks and t["id"] == checks[-1]["id"]), default=-1)
    since = sum(t.get("looks", 1) for t in ts[last + 1:] if t["split"] == "dev" and t["result"] is not None and t["kind"] != "baseline")
    if since >= CHECK_EVERY:
        problems.append(f"{since} dev looks without a check: score the current best and the baselines on cases not used for any decision")
    for t in checks[-3:]:
        v = t["result"].get(key)
        print(f"  check {t['id']}: {key} {v:.5g} {t['decision'] or ''} {t['note'][:80]}" if v is not None else f"  check {t['id']}: no {key} score")
    if len(checks) > 5:
        problems.append(f"the check cases were used {len(checks)} times: they are becoming dev cases, find new ones")
    current = digest(root, LOCKS["eval"])
    dev = [t for t in ts if t["split"] == "dev" and (t["result"] or {}).get("median") is not None]
    if any(t["eval_hash"] != current for t in dev):
        problems.append("some trials were scored with a different evaluation or split; they are left out below")
    dev = [t for t in dev if t["eval_hash"] == current]
    for title, group in (("baselines", [t for t in dev if t["kind"] == "baseline"]),
                         ("best methods on dev", [t for t in dev if t["kind"] not in ("baseline", "oracle", "probe")])):
        if lost := [t["id"] for t in group if t["result"].get(key) is None]:
            problems.append(f"{', '.join(lost)}: no {key} score (a whole stratum failed or is missing), not ranked")
        group = sorted((t for t in group if t["result"].get(key) is not None), key=lambda t: t["result"][key], reverse=higher)[:5]
        if group:
            print(f"  {title}:")
        for t in group:
            r = t["result"]
            bal = f"balanced {r['balanced']:.5g} {r['strata']} " if key == "balanced" else ""
            print(f"    {t['id']} {bal}median {r['median']:.5g} mean {r['mean']:.5g} n={r['n']} failed={len(r['failed'])}"
                  f" {t['idea'] or ''} {t['decision'] or ''} {t['note'][:70]}")
    if len({t["result"]["n"] for t in dev}) > 1:
        problems.append("trials cover different numbers of cases; use `compare` rather than these numbers")
    if agg == "median" and dev and len({t["result"]["median"] for t in dev}) == 1 < len({t["result"]["mean"] for t in dev}):
        problems.append("all medians are equal but means differ: set \"aggregate\": \"mean\" in hl.json")
    if (n := tuning_streak(ts)) >= 2:
        problems.append(f"{n} tuning trials in a row: question the assumption all variants share")
    problems += stuck(ts, key, higher, current)
    if len(cfg["final"]) > 1:
        problems.append("the sealed test was run more than once; the report must say so")
    for p in problems:
        print("  ! " + p)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init")
    s.add_argument("dir")
    s.add_argument("--name", required=True)
    s.add_argument("--metric", required=True)
    s.add_argument("--direction", required=True, choices=["higher", "lower"])
    s.add_argument("--aggregate", default="median", choices=["median", "mean"],
                   help="how cases are summarised; use mean for right/wrong metrics such as accuracy")
    s.add_argument("--balance", metavar="COLUMN",
                   help="rank by the mean over the values of this score-file column (such as dataset), so no dataset dominates")
    s = sub.add_parser("lock")
    s.add_argument("what", choices=list(LOCKS))
    s.add_argument("--force", action="store_true", help="lock fewer than five ideas")
    s = sub.add_parser("log")
    s.add_argument("--kind", required=True, choices=KINDS)
    s.add_argument("--note", required=True, help="what changed, what was predicted, what happened")
    s.add_argument("--scores")
    s.add_argument("--idea")
    s.add_argument("--parent")
    s.add_argument("--split", default="dev", choices=["fit", "dev", "check"],
                   help="check: cases looked at only at milestones, to see whether a dev gain carries over")
    s.add_argument("--decision", choices=["keep", "drop", "change", "merge", "pending"])
    s.add_argument("--code", help="code behind this trial, kept in snapshots/ (default: policy/)")
    s.add_argument("--looks", type=int, default=1, help="dev evaluations behind this trial, e.g. size of a sweep")
    s = sub.add_parser("decide")
    s.add_argument("trial")
    s.add_argument("decision", choices=["keep", "drop", "change", "merge", "pending"])
    s.add_argument("--note", required=True)
    s = sub.add_parser("regress")
    s.add_argument("scores")
    s = sub.add_parser("compare")
    s.add_argument("old")
    s.add_argument("new")
    s.add_argument("--metric")
    s.add_argument("--direction", choices=["higher", "lower"])
    s.add_argument("--margin", type=float, default=0.0, help="noise floor")
    s.add_argument("--fail", type=float, help="a value worse than this counts as a failure")
    s.add_argument("--top", type=int, default=5)
    s.add_argument("--common-only", action="store_true")
    sub.add_parser("audit")
    s = sub.add_parser("final")
    s.add_argument("--scores", required=True)
    s.add_argument("--baseline", action="append", default=[], metavar="NAME=CSV")
    s.add_argument("--reason")
    s.add_argument("command", nargs=argparse.REMAINDER)
    sub.add_parser("status")
    a = p.parse_args()
    sys.exit(globals()["cmd_" + a.cmd](a))


if __name__ == "__main__":
    main()
