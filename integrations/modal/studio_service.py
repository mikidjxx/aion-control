"""The studio's workshop on Modal: processor only, one job at a time, started by AION's Worker and by nobody else.

Deployed by .github/workflows/modal-studio.yml. The rules on spending are in docs/studio-modal.md.
`start` answers on the web. It is tiny, one copy at most, and starts `work` only for an order signed by the Worker a moment ago.
`work` makes one thing with studio/workshop.py and sends it back to AION with a pass that ends by itself.
"""
import hashlib, hmac, json, os, time
import modal

# src/modal-studio.mjs counts the spending with these same numbers: tests/modal-studio.test.mjs keeps them equal.
CORES, MEMORY_MIB, MAX_SECONDS = 4, 8192, 1800
ORDER_SECONDS = 300
AION = "https://aion-control.mikistassi97.workers.dev/api/studio/runner"
KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"

app = modal.App("aion-studio")
seen = modal.Dict.from_name("aion-studio-orders", create_if_missing=True)
gate_image = modal.Image.debian_slim("3.13").pip_install("fastapi[standard]")
work_image = (
    modal.Image.debian_slim("3.13")
    .apt_install("ffmpeg", "curl")
    .pip_install_from_requirements("studio/requirements.txt")
    .add_local_file("studio/models.sha256", "/models/models.sha256", copy=True)
    .run_commands("cd /models && curl -sSfLO %skokoro-v1.0.onnx && curl -sSfLO %svoices-v1.0.bin && sha256sum -c models.sha256" % (KOKORO, KOKORO))
    # The machine has many more processors than this job may use: without this render.py would start one process for each.
    .env({"KOKORO": "/models", "PYTHON_CPU_COUNT": str(CORES * 2), "OMP_NUM_THREADS": str(CORES)})
    .add_local_dir("studio", "/studio")
)


def read_order(item, key, now):
    """The order inside a signed message, or None. Nothing of what is wrong is told to who asks."""
    text, signature = item.get("text"), item.get("signature")
    if not isinstance(text, str) or not isinstance(signature, str) or len(text) > 2000:
        return None
    if not hmac.compare_digest(hmac.new(key.encode(), text.encode(), hashlib.sha256).hexdigest().encode(), signature.encode()):
        return None
    order = json.loads(text)
    if abs(now - order["at"] / 1000) > ORDER_SECONDS or order["kind"] not in ("edit", "scene", "montage") or (order["kind"] == "montage" and order["episode"] != -2):
        return None
    return order


@app.function(image=work_image, cpu=(CORES, CORES), memory=(MEMORY_MIB, MEMORY_MIB), timeout=MAX_SECONDS, retries=0, max_containers=1, single_use_containers=True)
def work(order):
    import subprocess, sys, tempfile
    begun, error, extra = time.time(), None, {}
    env = {**os.environ, "STUDIO_PASS": order["pass"]}
    os.environ["STUDIO_PASS"] = order["pass"]
    sys.path.insert(0, "/studio")
    import workshop
    os.chdir(tempfile.mkdtemp())
    try:
        # A little before Modal's own end, so that AION still hears what happened.
        limit = MAX_SECONDS - 120
        if order["kind"] == "edit":
            subprocess.run([sys.executable, "/studio/workshop.py", "edit", str(order["episode"])], env=env, check=True, timeout=limit)
        elif order["kind"] == "montage":
            from recover_raptor import recover
            result = recover("the-last-escape.mp4", order["pass"])
            # This is a technical recovery, not editorial approval. Missing audio is
            # explicit in the queue; the owner still watches and approves the file.
            workshop.film(order["episode"], result["file"],
                          "Recupero delle sette clip originali; audio: " + result["audio"] + "; revisione del proprietario necessaria.")
            extra = {"film_seconds": result["seconds"]}
        else:
            extra = workshop.make_scene(order["episode"], order["name"], limit)
    except Exception as e:
        error = type(e).__name__ + ": " + str(e)[:200]
        print(error)
    workshop.aion(action="modal_done", run=order["run"], seconds=round(time.time() - begun, 1), error=error, **extra)


@app.function(image=gate_image, cpu=(0.125, 0.25), memory=(256, 512), timeout=20, max_containers=1, scaledown_window=5, secrets=[modal.Secret.from_name("aion-studio-gate", required_keys=["GATE_KEY"])])
@modal.concurrent(max_inputs=20)
@modal.fastapi_endpoint(method="POST", label="aion-studio")
def start(item: dict):
    try:
        order = read_order(item, os.environ["GATE_KEY"], time.time())
    except (ValueError, KeyError, TypeError):
        order = None
    # The same order never starts two jobs.
    if not order or not seen.put(order["run"], 1, skip_if_exists=True):
        return {"ok": False}
    work.spawn(order)
    return {"ok": True}

