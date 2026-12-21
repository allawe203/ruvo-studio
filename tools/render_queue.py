"""Shared render queue with work stealing, for several machines rendering one episode together.

Frames are split into chunks of CHUNK frames. Before rendering a chunk, a machine claims it by adding a file NNN.txt
to the `claims` branch on origin. A push lands only if nobody else pushed in between, so two machines can
never claim the same chunk.
Each machine walks the chunks in its own order (for example the laptop from frame 0 upwards, the cloud from the
end downwards). When its own direction runs out, it carries on with whatever chunks are still unclaimed anywhere,
so every machine stays busy until the whole episode is done.

usage:  python tools/render_queue.py <name> <order> <out_dir> [W H SAMPLES] [--push]
  name    short machine name: laptop, vps, cloud ...
  order   up:<frame>   start at <frame> and go up, then take what is left below, going down
          down:<frame> start at <frame> and go down, then take what is left above, going up
  --push  every PUSH_EVERY chunks (and at the end), upload frames with tools/push_frames.sh <out_dir> <name>
env:    RUVO_THREADS, RUVO_JPEG=1 (recommended), NICE=10 (Linux), RUVO_BASH=<path to bash> (Windows, optional)
        RUVO_SCENE (default src3d/ep01_3d.py), RUVO_NFRAMES (default 5933), RUVO_CHUNK (default 30)

Frames already present in <out_dir> are skipped, and the chunks a machine claimed are kept in
<out_dir>/.claims-<name>.txt, so a stopped queue can simply be started again and finishes its own chunks first. A chunk claimed by a machine that died stays claimed; the merge
step lists missing frames and they are rendered at the end.
"""
import os, sys, subprocess, shutil, time, datetime

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENE = os.environ.get("RUVO_SCENE", "src3d/ep01_3d.py")
NFRAMES = int(os.environ.get("RUVO_NFRAMES", "5933"))
CHUNK = int(os.environ.get("RUVO_CHUNK", "30"))
PUSH_EVERY = 4
NCH = (NFRAMES + CHUNK - 1) // CHUNK


def git(*a, check=True):
    r = subprocess.run(["git", *a], cwd=REPO, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {r.stderr.strip()}")
    return r


BR = "claims"   # one branch holds a file per claimed chunk; a push only lands if nobody pushed in between


def _remote_tree():
    r = git("fetch", "-q", "origin", f"+refs/heads/{BR}:refs/remotes/origin/{BR}", check=False)
    if r.returncode:
        return None, set()
    head = git("rev-parse", f"refs/remotes/origin/{BR}").stdout.strip()
    names = git("ls-tree", "--name-only", head).stdout.split()
    return head, {int(n.split(".")[0]) for n in names if n.split(".")[0].isdigit()}


def claimed():
    return _remote_tree()[1]


def claim(name, c):
    for _ in range(120):
        head, taken = _remote_tree()
        if c in taken:
            return False
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(REPO, ".git", "claims-index"))
        run = lambda *a, inp=None: subprocess.run(["git", *a], cwd=REPO, env=env, input=inp, capture_output=True, text=True, check=True).stdout.strip()
        if head:
            run("read-tree", head)
        else:
            run("read-tree", "--empty")
        note = f"{name} {datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")}Z\n"
        blob = run("hash-object", "-w", "--stdin", inp=note)
        run("update-index", "--add", "--cacheinfo", f"100644,{blob},{c:03d}.txt")
        tree = run("write-tree")
        sha = run("commit-tree", tree, *(["-p", head] if head else []), "-m", f"{name} claims chunk {c}")
        r = git("push", "-q", "origin", f"{sha}:refs/heads/{BR}", check=False)
        if r.returncode == 0:
            return True
        err = r.stderr.lower()
        if any(k in err for k in ("authentication", "permission", "403", "could not read username")):
            raise RuntimeError("could not claim (sign-in problem): " + r.stderr.strip())
        # a lost connection (sleep, Wi-Fi drop) or a conflicting push: wait and try again
        print(f"claim of chunk {c} did not land, retrying: {r.stderr.strip()[-160:]}", flush=True)
        time.sleep(1 if "rejected" in err or "fetch first" in err else 60)
    raise RuntimeError(f"could not claim chunk {c} after many tries")


def order(spec):
    d, f = spec.split(":"); s = min(NCH - 1, int(f) // CHUNK)
    if d == "up":
        return list(range(s, NCH)) + list(range(s - 1, -1, -1))
    return list(range(s, -1, -1)) + list(range(s + 1, NCH))


def ext():
    return "jpg" if os.environ.get("RUVO_JPEG") == "1" else "png"


def done(out, c):
    f0, f1 = c * CHUNK, min(NFRAMES, (c + 1) * CHUNK)
    return all(os.path.exists(os.path.join(out, f"f{f:04d}.{ext()}")) for f in range(f0, f1))


def find_bash():
    for p in [os.environ.get("RUVO_BASH"), shutil.which("bash") if os.name != "nt" else None,
              os.path.expandvars(r"%LOCALAPPDATA%\Programs\Git\bin\bash.exe"), r"C:\Program Files\Git\bin\bash.exe"]:
        if p and os.path.exists(p):
            return p
    return None


def push(out, name):
    b = find_bash()
    if not b:
        print("push skipped: no bash found (set RUVO_BASH)", flush=True); return
    r = subprocess.run([b, "tools/push_frames.sh", out, name], cwd=REPO, capture_output=True, text=True)
    print("push:", (r.stdout + r.stderr).strip()[-300:], flush=True)


def render(out, c, w, h, smp):
    f0, f1 = c * CHUNK, min(NFRAMES, (c + 1) * CHUNK)
    cmd = [sys.executable, os.path.join("tools", "run_scene.py"), SCENE, out, str(f0), str(f1), str(w), str(h), str(smp)]
    print(f"[{time.strftime('%H:%M:%S')}] chunk {c}: frames {f0}-{f1 - 1}", flush=True)
    t = time.time()
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    if p.returncode:
        print((p.stdout + p.stderr)[-1500:], flush=True)
        raise RuntimeError(f"render of chunk {c} failed")
    print(f"   done in {time.time() - t:.0f} s ({(time.time() - t) / (f1 - f0):.1f} s/frame)", flush=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    do_push = "--push" in sys.argv
    name, spec, out = args[0], args[1], os.path.abspath(args[2])
    w, h, smp = (int(args[3]), int(args[4]), int(args[5])) if len(args) >= 6 else (1280, 720, 10)
    os.makedirs(out, exist_ok=True)
    if os.environ.get("NICE") and hasattr(os, "nice"):
        os.nice(int(os.environ["NICE"]))
    mine_file = os.path.join(out, f".claims-{name}.txt")   # chunks this machine claimed, kept across restarts
    mine = set(int(x) for x in open(mine_file).read().split()) if os.path.exists(mine_file) else set()
    n = 0
    while True:
        taken = claimed()
        todo = [c for c in order(spec) if c not in taken or c in mine]
        todo = [c for c in todo if not done(out, c)]
        if not todo:
            break
        c = todo[0]
        if c not in mine:
            if not claim(name, c):
                continue
            mine.add(c)
            with open(mine_file, "a") as fh:
                fh.write(f"{c}\n")
        render(out, c, w, h, smp)
        n += 1
        if do_push and n % PUSH_EVERY == 0:
            push(out, name)
    if do_push:
        push(out, name)
    print("queue empty: every chunk is claimed and this machine's chunks are rendered", flush=True)


if __name__ == "__main__":
    main()
