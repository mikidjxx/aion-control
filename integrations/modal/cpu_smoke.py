"""Manual CPU-only smoke test. No schedule or persistent endpoint.
Run only after verifying account free-credit balance and billing settings.
Usage: modal run integrations/modal/cpu_smoke.py
"""
import modal

app = modal.App('aion-cpu-smoke')

@app.function(cpu=0.25, memory=128, timeout=30, max_containers=1, retries=0)
def smoke():
    import hashlib
    return {'ok': True, 'sha256': hashlib.sha256(b'aion-modal').hexdigest()}

@app.local_entrypoint()
def main():
    result = smoke.remote()
    assert result['ok'] is True
    print(result)
