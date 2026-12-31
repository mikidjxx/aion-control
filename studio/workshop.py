"""The workshop: with the pass in STUDIO_PASS it asks AION for an episode to edit, makes it, sends back the preview and the measurements.

steps N    asks AION to work N turns now (training or episode), one after the other
waiting    says whether an episode waits for its editing
sketch     asks for the episode that waits for its drawings; draw.py makes them
deliver F  sends the drawings with the verdicts in F, one per scene
times      reads the script aloud and writes how long each scene lasts, so that motion.py paints no more than that
render25d DIR  renders local authored 2.5D rigs without network or publication
edit [N]   edits the episode that waits, or only N, if there is one, and sends the film to the control centre for Master's approval
scene25d N sNN DIR  leaves a scene for Modal: DIR holds sNN.json (puppet_25d.py) or sNN.rig.json with its pictures, or a whole job for render.py as a trial
film N F [CREDITS]  sends the finished film F of episode N there; it replaces one not approved yet
"""
import base64, io, json, os, shutil, subprocess, sys, tarfile, time, urllib.error, urllib.request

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


def sketch():
    job = aion(action="drawing")["job"]
    if not job:
        print("Nothing to draw")
        return
    folder = "drawings/%d" % job["episode"]
    os.makedirs(folder, exist_ok=True)
    for p in job["portraits"]:
        path = os.path.join(folder, "ref-%s.png" % p["name"])
        try:
            # A character already drawn in an earlier episode keeps that portrait.
            data = base64.b64decode(aion(action="portrait", episode=job["episode"], who=p["name"])["data"])
        except RuntimeError as e:
            if "404" not in str(e):
                raise
            continue  # Not in AION yet: one drawn here a moment ago stays.
        with open(path, "wb") as f:
            f.write(data)
    with open(os.path.join(folder, "job.json"), "w") as f:
        json.dump(job, f, ensure_ascii=False)
    print(folder)


def deliver(checks_file):
    """checks_file: {"episode": 2, "by": "who looked", "checks": [{"name": "s01", "mark": 8, "text": false, "body": false}]}"""
    from io import BytesIO
    from PIL import Image
    with open(checks_file) as f:
        x = json.load(f)
    folder = "drawings/%d" % x["episode"]
    with open(os.path.join(folder, "job.json")) as f:
        job = json.load(f)
    for key, name in [("who", p["name"]) for p in job["portraits"]] + [("name", s["name"]) for s in job["scenes"]]:
        out = BytesIO()
        Image.open(os.path.join(folder, ("ref-" if key == "who" else "") + name + ".png")).convert("RGB").save(out, "JPEG", quality=93)
        aion(action="drawn", episode=x["episode"], data=base64.b64encode(out.getvalue()).decode(), **{key: name})
    print(aion(action="drawings", **x))


def film(episode, path, credits=""):
    """Only Master approves: this puts the film where it can be watched."""
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout)
    job = aion(action="video", episode=episode, bytes=os.path.getsize(path), seconds=seconds, credits=credits)
    with open(path, "rb") as f:
        for part in range(job["parts"]):
            data = f.read(job["part_bytes"])
            for n in range(4):
                request = urllib.request.Request("%s/video?episode=%d&version=%s&part=%d" % (AION, episode, job["version"], part), data, {"User-Agent": "AION-Studio/1.0", "Authorization": "Bearer " + os.environ["STUDIO_PASS"], "Content-Type": "application/octet-stream"}, method="PUT")
                try:
                    with urllib.request.urlopen(request, timeout=120) as r:
                        state = json.load(r)["state"]
                    break
                except urllib.error.HTTPError as e:
                    if e.code < 500 or n == 3:
                        raise RuntimeError("AION answered %d: %s" % (e.code, e.read()[:200].decode(errors="replace")))
                except OSError:
                    if n == 3:
                        raise
                time.sleep(3 * 2 ** n)
    print("film", episode, state)


def times():
    """After "deliver" and before motion.py: only the voices say how long a scene lasts."""
    job = aion(action="job")["job"]
    if not job:
        print("Nothing to time")
        return
    sys.path.insert(0, HERE)
    import render
    path = os.path.join("drawings", str(job["episode"]), "job.json")
    with open(path) as f:
        drawn = json.load(f)
    scenes, total = render.timeline(job, render.engine(), os.path.dirname(path))[1:]
    for s, (start, end, *_) in zip(drawn["scenes"], scenes):
        s["seconds"] = round(end - start, 2)
    with open(path, "w") as f:
        json.dump(drawn, f, ensure_ascii=False)
    print(len(scenes), "scenes,", round(total, 1), "seconds")


def moving(episode, name, path):
    """The clip that AION had made by Hugging Face, if there is one: without it the scene stays a drawing."""
    request = urllib.request.Request(AION, json.dumps({"action": "clip", "episode": episode, "name": name}).encode(), {"User-Agent": "AION-Studio/1.0", "Authorization": "Bearer " + os.environ["STUDIO_PASS"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        return False
    with open(path, "wb") as f:
        f.write(data)
    return True


SCENE_BYTES = 12 * 1024 * 1024  # As much as AION keeps for a clip.


def raw(method, path, data=None, timeout=180):
    """For what is too big for JSON: scenes to make and clips made."""
    request = urllib.request.Request(AION + path, data, {"User-Agent": "AION-Studio/1.0", "Authorization": "Bearer " + os.environ["STUDIO_PASS"], "Content-Type": "application/octet-stream"}, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError("AION answered %d: %s" % (e.code, e.read()[:200].decode(errors="replace")))


def scene25d(episode, name, folder):
    """AION has it made on Modal by itself; the clip then stays beside those of Hugging Face, where `edit` finds it."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as tar:
        for file in sorted(os.listdir(folder)):
            path = os.path.join(folder, file)
            if os.path.isfile(path) and not file.endswith(".mp4"):
                tar.add(path, file)
    if out.tell() > SCENE_BYTES:
        raise SystemExit("The scene weighs %d bytes, the limit is %d" % (out.tell(), SCENE_BYTES))
    print(raw("PUT", "/scene?episode=%d&name=%s" % (episode, name), out.getvalue()).decode())


def make_scene(episode, name, limit):
    """On Modal: fetches the scene, makes it, sends back the clip. A folder with job.json is a trial of render.py: its preview comes back."""
    where = "?episode=%d&name=%s" % (episode, name)
    with tarfile.open(fileobj=io.BytesIO(raw("GET", "/scene" + where)), mode="r:gz") as tar:
        if sum(m.size for m in tar.getmembers()) > 300 * 1024 * 1024:
            raise ValueError("The scene is too big once opened")
        tar.extractall("scene", filter="data")
    if os.path.exists("scene/job.json"):
        subprocess.run([sys.executable, os.path.join(HERE, "render.py"), "scene", "out"], check=True, timeout=limit)
        path = "out/anteprima.mp4"
    else:
        path = "scene/%s.mp4" % name
        if os.path.exists("scene/%s.json" % name):  # Soft bends, from the layers of cut_25d.py.
            subprocess.run([sys.executable, os.path.join(HERE, "puppet_25d.py"), "scene/%s.json" % name, path], check=True, timeout=limit)
        else:
            subprocess.run([sys.executable, os.path.join(HERE, "workshop.py"), "render25d", "scene"], check=True, timeout=limit)
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout)
    with open(path, "rb") as f:
        raw("PUT", "/clip" + where, f.read())
    return {"film_seconds": round(seconds, 2)}


def playable(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "8000", "-"], capture_output=True)
    return r.returncode == 0 and len(r.stdout) > 8000 * 2 * 5 and any(r.stdout)


def edit(only=None):
    job = aion(action="job", **({} if only is None else {"episode": only}))["job"]
    if not job:
        print("Nothing to edit")
        return
    episode, folder, out = job["episode"], "job", "out"
    os.makedirs(folder, exist_ok=True)
    # Lines spoken by another voice AI belong to this episode only: those of the one before must not stay.
    shutil.rmtree(os.path.join(folder, "voices"), ignore_errors=True)
    ready = os.path.join("drawings", str(episode), "voices")
    if os.path.isdir(ready):
        shutil.copytree(ready, os.path.join(folder, "voices"))
    used, credits, path = {}, "", os.path.join(folder, "track")
    if os.path.exists(path):
        os.remove(path)  # Left by an earlier episode: it was used there.
    try:
        for i in range(len(job["lines"])):
            name = "s%02d" % (i + 1)
            with open(os.path.join(folder, name), "wb") as f:
                f.write(base64.b64decode(aion(action="picture", episode=episode, name=name)["data"]))
            # The clips of motion.py stay in this workshop, beside the drawings they come from.
            clip = os.path.join("drawings", str(episode), name + ".mp4")
            if os.path.exists(os.path.join(folder, name + ".mp4")):
                os.remove(os.path.join(folder, name + ".mp4"))
            if os.path.exists(clip):
                shutil.copy(clip, os.path.join(folder, name + ".mp4"))
            else:
                moving(episode, name, os.path.join(folder, name + ".mp4"))
        if job.get("track"):
            # Master's own music, offered from the console, takes the place of the computed one.
            used = {"track": job["track"]["id"]}
            data = "".join(aion(action="track", episode=episode, track=used["track"], part=p)["data"] for p in range(job["track"]["parts"]))
            with open(path, "wb") as f:
                f.write(base64.b64decode(data))
            used["track_played"] = playable(path)
            if not used["track_played"]:
                os.remove(path)
        # Music made for this episode in the workshop (ACE Music) comes after Master's own and before the computed one.
        made = os.path.join("drawings", str(episode), "music.wav")
        if not os.path.exists(path) and os.path.exists(made) and playable(made):
            shutil.copy(made, path)
            credits = "Musica: ACE Music, https://acemusic.ai"
        with open(os.path.join(folder, "job.json"), "w") as f:
            json.dump(job, f, ensure_ascii=False)
        subprocess.run([sys.executable, os.path.join(HERE, "render.py"), folder, out], check=True)
        with open(os.path.join(out, "anteprima.mp4"), "rb") as f:
            data = base64.b64encode(f.read()).decode()
        for part, at in enumerate(range(0, len(data), 900000)):
            aion(action="preview", episode=episode, part=part, data=data[at: at + 900000])
        with open(os.path.join(out, "report.json")) as f:
            report = json.load(f)
        done = aion(action="result", episode=episode, report=report, **used)
        print(done)
    except Exception as e:
        aion(action="result", episode=episode, error=type(e).__name__ + ": " + str(e)[:150], **used)
        raise
    # A film that cannot be sent now is still finished: `film` sends it later.
    if done["stage"] == "ready":
        film(episode, os.path.join(out, "episodio.mp4"), credits)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: workshop.py steps|waiting|times|sketch|deliver|render25d|scene25d|film|edit [args]")
    if sys.argv[1] == "steps":
        steps(int(sys.argv[2]), "--start" in sys.argv)
    elif sys.argv[1] == "waiting":
        print("waiting=" + ("yes" if aion(action="job")["job"] else "no"))
    elif sys.argv[1] == "times":
        times()
    elif sys.argv[1] == "sketch":
        sketch()
    elif sys.argv[1] == "deliver":
        deliver(sys.argv[2])
    elif sys.argv[1] == "render25d":
        if len(sys.argv) != 3:
            raise SystemExit("Usage: workshop.py render25d EPISODE_DIR")
        from director_25d import direct
        results = direct(sys.argv[2])
        print(json.dumps(results, ensure_ascii=False))
        if not results or any(r["status"] not in ("technical_pass", "existing_preserved") for r in results):
            raise SystemExit(2)
    elif sys.argv[1] == "scene25d":
        scene25d(int(sys.argv[2]), sys.argv[3], sys.argv[4])
    elif sys.argv[1] == "film":
        film(int(sys.argv[2]), sys.argv[3], *sys.argv[4:5])
    elif sys.argv[1] == "edit":
        edit(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    else:
        raise SystemExit("Unknown command: " + sys.argv[1])

