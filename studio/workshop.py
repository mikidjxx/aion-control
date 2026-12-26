"""The workshop: with the pass in STUDIO_PASS it asks AION for an episode to edit, makes it, sends back the preview and the measurements.

steps N    asks AION to work N turns now (training or episode), one after the other
waiting    says whether an episode waits for its editing
edit       edits the episode that waits, if there is one
"""
import base64, json, os, subprocess, sys, time, urllib.error, urllib.request

AION = "https://aion-control.mikistassi97.workers.dev/api/studio/runner"
HERE = os.path.dirname(os.path.abspath(__file__))


def post(url, body, headers, timeout):
    # Cloudflare refuses Python's own name.
    request = urllib.request.Request(url, body, {"User-Agent": "AION-Studio/1.0", **headers})
    with urllib.request.urlopen(request, timeout=timeout) as r:
        return json.load(r)


def aion(tries=3, timeout=240, **body):
    for n in range(tries):
        try:
            return post(AION, json.dumps(body).encode(), {"Authorization": "Bearer " + os.environ["STUDIO_PASS"], "Content-Type": "application/json"}, timeout)
        except urllib.error.HTTPError as e:
            if e.code < 500 or n + 1 == tries:
                raise RuntimeError("AION answered %d: %s" % (e.code, e.read()[:200].decode(errors="replace")))
        except OSError:
            if n + 1 == tries:
                raise
        time.sleep(5 * 2 ** n)


def steps(count, start):
    for n in range(count):
        # A turn is never repeated by itself: it may have been done even if its answer got lost.
        try:
            r = aion(tries=1, action="step", start=start and n == 0)
        except (RuntimeError, OSError) as e:
            r = {"did": "error", "error": str(e)[:200]}
        print(json.dumps(r, ensure_ascii=False), flush=True)
        if r.get("why") in ("waiting", "disabled"):
            break
        time.sleep(45 if r.get("why") == "busy" or r["did"] == "error" else 3)


def playable(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "8000", "-"], capture_output=True)
    return r.returncode == 0 and len(r.stdout) > 8000 * 2 * 5 and any(r.stdout)


def edit():
    job = aion(action="job")["job"]
    if not job:
        print("Nothing to edit")
        return
    episode, folder, out = job["episode"], "job", "out"
    os.makedirs(folder, exist_ok=True)
    used, path = {}, os.path.join(folder, "track")
    if os.path.exists(path):
        os.remove(path)  # Left by an earlier episode: it was used there.
    try:
        for i in range(len(job["lines"])):
            name = "s%02d" % (i + 1)
            with open(os.path.join(folder, name), "wb") as f:
                f.write(base64.b64decode(aion(action="picture", episode=episode, name=name)["data"]))
        if job.get("track"):
            # Mirko's own music, offered from the console, takes the place of the computed one.
            used = {"track": job["track"]["id"]}
            data = "".join(aion(action="track", episode=episode, track=used["track"], part=p)["data"] for p in range(job["track"]["parts"]))
            with open(path, "wb") as f:
                f.write(base64.b64decode(data))
            used["track_played"] = playable(path)
            if not used["track_played"]:
                os.remove(path)
        with open(os.path.join(folder, "job.json"), "w") as f:
            json.dump(job, f, ensure_ascii=False)
        subprocess.run([sys.executable, os.path.join(HERE, "render.py"), folder, out], check=True)
        with open(os.path.join(out, "anteprima.mp4"), "rb") as f:
            data = base64.b64encode(f.read()).decode()
        for part, at in enumerate(range(0, len(data), 900000)):
            aion(action="preview", episode=episode, part=part, data=data[at: at + 900000])
        with open(os.path.join(out, "report.json")) as f:
            report = json.load(f)
        print(aion(action="result", episode=episode, report=report, **used))
    except Exception as e:
        aion(action="result", episode=episode, error=type(e).__name__ + ": " + str(e)[:150], **used)
        raise


if __name__ == "__main__":
    if sys.argv[1] == "steps":
        steps(int(sys.argv[2]), "--start" in sys.argv)
    elif sys.argv[1] == "waiting":
        print("waiting=" + ("yes" if aion(action="job")["job"] else "no"))
    else:
        edit()
