"""Trains one network. Start the same command again after a pause or a crash: it carries on exactly where it was.

  python learning/train.py first --sets simple=0.5 realistic=0.5
  python learning/train.py pause          saves and stops within seconds

Everything about it is in runs/<name>/: settings.json, curve.csv, log.txt, pictures.npz (which pictures), last.pt, best.pt."""
import argparse
import csv
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import numpy as np
import torch

from learning import heat
from learning.data import KEYS, ROOT, Batches, held_out, prepare, read
from learning.nets import Net, find, loss
from learning.score import points_score, predict

RUNS = ROOT / "runs"
PAUSE = RUNS / "PAUSE"


def rate(step, s):
    """One cycle: up in the first part, then slowly down to almost nothing."""
    up = max(1, int(s["warm"] * s["steps"]))
    return s["lr"] * ((step + 1) / up if step < up else 0.5 * (1 + math.cos(math.pi * (step - up) / max(1, s["steps"] - up))) + 1e-3)


def save(file, what):
    torch.save(what, f"{file}.new")
    os.replace(f"{file}.new", file)


def pictures(out, s):
    """The sets of this run. Written down at the start, so that a set that is still growing doesn't change it."""
    names, file = list(s["sets"]), out / "pictures.npz"
    if not file.exists():
        sets = {}
        for name in names:
            a = read(ROOT / "pictures" / name if (ROOT / "pictures" / name).exists() else name)
            if held_out(a).any():
                sys.exit(f"{name} contains pictures of a test set. Never train on them")
            many = s["limit"].get(name)
            sets[name] = {k: v[:many] for k, v in a.items()}
        np.savez_compressed(file, **{f"{i}/{k}": v for i, name in enumerate(names) for k, v in sets[name].items()})
    kept = np.load(file)
    return [{k: kept[f"{i}/{k}"] for k in KEYS} for i in range(len(names))]


def calm(_):
    """Loading processes don't listen to Ctrl+C or a stop: the training saves first and then ends them itself."""
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, signal.SIG_IGN)


def train(s, out):
    out.mkdir(parents=True, exist_ok=True)
    PAUSE.unlink(missing_ok=True)
    if (out / "settings.json").exists():
        old = {"start": "", "dark": 0.0, **json.loads((out / "settings.json").read_text())}  # runs from before these existed
        different = {k: (old.get(k), v) for k, v in s.items() if old.get(k) != v and k not in ("workers", "commit", "started", "torch")}
        if different:
            sys.exit(f"{out} exists with other settings {different}. Take another name")
        s = {**old, "workers": s["workers"]}
    else:
        (out / "settings.json").write_text(json.dumps(s, indent=1))
    log = open(out / "log.txt", "a")

    def say(*words):
        line = time.strftime("%d %b %H:%M:%S ") + " ".join(map(str, words))
        print(line, flush=True)
        print(line, file=log, flush=True)

    torch.manual_seed(s["seed"])
    torch.backends.cudnn.benchmark = True
    torch.set_float32_matmul_precision("high")
    sets = pictures(out, s)
    folder = ROOT / "pictures" / s["val"]
    val = read(folder if folder.exists() else s["val"]) if s["val"] else None
    if val:
        val = {k: v[: s["val_many"]] for k, v in val.items()}
    batches = Batches(sets, list(s["sets"].values()), s["batch"], s["seed"])
    net = Net(s["encoder"], s["layers"], s["wide"]).cuda().to(memory_format=torch.channels_last)
    average = Net(s["encoder"], s["layers"], s["wide"], pretrained=False).cuda().to(memory_format=torch.channels_last).requires_grad_(False)
    if s["start"]:  # a finished run: its averaged weights, but a new learning rate cycle
        net.load_state_dict(torch.load(ROOT / s["start"] / "best.pt", map_location="cuda", weights_only=False)["average"])
    average.load_state_dict(net.state_dict())
    thin = [p for p in net.parameters() if p.ndim < 2]
    opt = torch.optim.AdamW([dict(params=[p for p in net.parameters() if p.ndim > 1]), dict(params=thin, weight_decay=0)], s["lr"], weight_decay=s["decay"], fused=True)
    step, best, trained = 0, float("inf"), 0.0
    if (out / "last.pt").exists():
        kept = torch.load(out / "last.pt", map_location="cuda", weights_only=False)
        net.load_state_dict(kept["net"])
        average.load_state_dict(kept["average"])
        opt.load_state_dict(kept["opt"])
        step, best, trained = kept["step"], kept["best"], kept["trained"]
        rows = [r for r in csv.reader(open(out / "curve.csv")) if r[0] == "step" or int(r[0]) <= step] if (out / "curve.csv").exists() else []
        csv.writer(open(out / "curve.csv", "w")).writerows(rows)
    say(f"{'carrying on at' if step else 'starting at'} step {step} of {s['steps']},", ", ".join(f"{name}: {m} of each batch, {len(a['number'])} pictures" for name, m, a in zip(s["sets"], batches.many, sets)))
    if not (out / "curve.csv").exists():
        csv.writer(open(out / "curve.csv", "w")).writerow("step,hours,loss,lr,pictures_per_second,val_median_px,val_capped_px,val_within5,gpu_c,cpu_c".split(","))
    if step >= s["steps"]:
        return say("finished already")
    run = torch.compile(net) if s["compile"] else net
    stop, watch = [], heat.Watch()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.append("asked to stop"))

    def keep():
        save(out / "last.pt", dict(net=net.state_dict(), average=average.state_dict(), opt=opt.state_dict(), step=step, best=best, trained=trained, settings=s))

    loader = iter(torch.utils.data.DataLoader(batches, batch_size=None, sampler=range(step, s["steps"]), num_workers=s["workers"], prefetch_factor=3, pin_memory=True, worker_init_fn=calm))
    net.train()
    since, begin, losses = step, time.time(), []
    try:
        for batch in loader:
            assert int(batch[0]) == step
            for group in opt.param_groups:
                group["lr"] = rate(step, s)
            with torch.no_grad():
                x, points, visible = prepare(batch, s["size"], s["seed"], s["strong"], dark=s["dark"])
            with torch.autocast("cuda", torch.bfloat16):
                maps = run(x.contiguous(memory_format=torch.channels_last))
            this = loss(maps, points, visible, s["size"], s["spot"], s["hidden"])
            this.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), s["clip"], foreach=True)
            opt.step()
            opt.zero_grad(set_to_none=True)
            step += 1
            with torch.no_grad():
                d = min(s["average"], (1 + step) / (10 + step))
                a, b = list(average.parameters()), list(net.parameters())
                torch._foreach_lerp_(a, b, 1 - d)
                for to, now in zip(average.buffers(), net.buffers()):
                    to.copy_(now) if not to.is_floating_point() else to.lerp_(now, 1 - d)
            losses.append(this.detach())
            end = step == s["steps"]
            if step % s["look"] == 0 or end:
                mean = float(torch.stack(losses).mean())
                now = time.time()
                trained += now - begin
                speed = (step - since) * s["batch"] / (now - begin)
                p = {}
                if val:
                    average.eval()
                    p = points_score(predict(average, val, s["size"], workers=min(4, s["workers"]))[0], val, s["size"])[1]
                with open(out / "curve.csv", "a") as f:
                    csv.writer(f).writerow([step, f"{trained / 3600:.3f}", f"{mean:.4f}", f"{rate(step - 1, s):.2e}", f"{speed:.0f}", *(f"{p[k]:.3f}" if p else "" for k in ("median", "capped", "within5")), *watch.last])
                left = (s["steps"] - step) * s["batch"] / speed / 3600
                say(f"step {step}, loss {mean:.3f}, {speed:.0f} pictures/s, {left:.1f} h left, card {watch.last[0]} °C, processor {watch.last[1]} °C", f"| val: {p['median']:.2f} px, {100 * p['within5']:.0f}% within 5 px" if p else "")
                if watch.blind():
                    say("WARNING: the temperature can't be read, nobody watches the heat")
                if not np.isfinite(mean):
                    sys.exit("The loss isn't a number any more")
                if p.get("capped", 0 if not val else np.inf) <= best:
                    best = p.get("capped", 0)
                    save(out / "best.pt", dict(average=average.state_dict(), step=step, settings=s))
                keep()
                since, losses, begin = step, [], time.time()
            if watch.hot and not end:
                trained += time.time() - begin
                keep()
                say(f"too hot: card {watch.last[0]} °C, processor {watch.last[1]} °C. Waiting")
                watch.cool_down(lambda: stop or PAUSE.exists())
                say(f"cool again: card {watch.last[0]} °C, processor {watch.last[1]} °C. Going on")
                since, losses, begin = step, [], time.time()
            if stop or step % 10 == 0 and PAUSE.exists():
                trained += time.time() - begin
                keep()
                say(f"{stop[0] if stop else 'paused'} at step {step}, saved. The same command carries on")
                return
    finally:
        signal.signal(signal.SIGCHLD, signal.SIG_DFL)
        for w in loader._workers:
            w.kill()
    say(f"finished after {trained / 3600:.2f} hours. Hottest: card {watch.highest[0]:.0f} °C, processor {watch.highest[1]:.0f} °C")


def pairs(words, kind=float):
    return {k: kind(v) for k, v in (w.split("=") for w in words)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name")
    p.add_argument("--sets", nargs="+", default=["simple=0.5", "realistic=0.5"], help="folder=share of every batch")
    p.add_argument("--limit", nargs="*", default=[], help="folder=how many pictures, the first ones")
    p.add_argument("--val", default="val", help="a set to choose with, or '' for none")
    p.add_argument("--val-many", type=int, default=1000)
    p.add_argument("--encoder", default="resnet18.a1_in1k")
    for name, value in dict(layers=3, wide=256, size=384, batch=32, steps=80000, look=2000, seed=1, workers=8).items():
        p.add_argument(f"--{name}", type=int, default=value)
    for name, value in dict(lr=1e-3, decay=0.02, warm=0.05, average=0.9995, spot=1.5, hidden=0.3, strong=1.0, clip=5.0).items():
        p.add_argument(f"--{name}", type=float, default=value)
    p.add_argument("--dark", type=float, default=0.0, help="share of pictures that stay dark, as at night")
    p.add_argument("--start", default="", help="begin with the weights of a finished run, for example runs/first_S")
    p.add_argument("--compile", type=int, default=0)
    s = vars(p.parse_args())
    name = s.pop("name")
    if name == "pause":
        RUNS.mkdir(exist_ok=True)
        PAUSE.touch()
        sys.exit("Every training saves and stops within seconds. To carry on, start it with the same command")
    s["sets"], s["limit"] = pairs(s["sets"]), pairs(s["limit"], int)
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    s.update(commit=git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain") else ""), started=time.strftime("%Y-%m-%d %H:%M"), torch=torch.__version__)
    train(s, RUNS / name)
