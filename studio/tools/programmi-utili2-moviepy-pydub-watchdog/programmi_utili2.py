"""ProgrammiUtili2: applicazioni gratuite integrate dentro AION.
MoviePy MIT (montaggio), pydub MIT (audio), watchdog Apache-2.0 (auto-import).
Vendor fuori repo: ~/workspace/aion-programmi-utili2/vendor
"""
import os, sys, time
os.environ.setdefault("FFMPEG_BINARY", "ffmpeg")
sys.path.insert(0, os.path.expanduser("~/workspace/aion-programmi-utili2/vendor"))

REGISTRO = [
    {"nome": "MoviePy", "versione": "2.2.1", "licenza": "MIT",
     "uso_aion": "montaggio sequenziale, compositing, titoli, export",
     "fonte": "https://github.com/Zulko/moviepy"},
    {"nome": "pydub", "versione": "0.25.1", "licenza": "MIT",
     "uso_aion": "taglio/fade/overlay/normalizzazione audio cue",
     "fonte": "https://github.com/jiaaro/pydub"},
    {"nome": "watchdog", "versione": "7.1.1", "licenza": "Apache-2.0",
     "uso_aion": "monitor cartella import: clip nuova -> coda QA AION",
     "fonte": "https://github.com/gorakhargosh/watchdog"},
]

def monta_sequenza(clip_paths, out_mp4, fps=12):
    """Concatena clip con MoviePy (azioni sequenziali dentro AION)."""
    from moviepy import VideoFileClip, concatenate_videoclips
    clips = [VideoFileClip(p) for p in clip_paths]
    final = concatenate_videoclips(clips, method="compose")
    final.write_videofile(out_mp4, fps=fps, codec="libx264",
                          audio_codec="aac", logger=None)
    dur = final.duration
    final.close(); [c.close() for c in clips]
    return dur

def mix_audio_cue(base_wav, cue_wav, out_wav, cue_ms=1000, gain_db=-3):
    """Overlay cue (ruggito/morso) su base con fade, via pydub."""
    from pydub import AudioSegment
    base = AudioSegment.from_file(base_wav)
    cue = AudioSegment.from_file(cue_wav) + gain_db
    mixed = base.overlay(cue.fade_in(50).fade_out(200), position=cue_ms)
    mixed = mixed.normalize(headroom=1.0)
    mixed.export(out_wav, format="wav")
    return {"durata_ms": len(mixed), "peak_dbfs": round(mixed.max_dBFS, 2),
            "rms_dbfs": round(mixed.rms and __import__('math').log10(mixed.rms/32768)*20, 2)}

def watch_import_once(folder, timeout_s=5):
    """watchdog: rileva primo file nuovo nella cartella import AION."""
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    found = []
    class H(FileSystemEventHandler):
        def on_created(self, e):
            if not e.is_directory: found.append(e.src_path)
    os.makedirs(folder, exist_ok=True)
    obs = Observer(); obs.schedule(H(), folder, recursive=False); obs.start()
    time.sleep(0.8)  # warmup inotify: senza, il primo evento si perde (misurato)
    t0 = time.time()
    try:
        while time.time() - t0 < timeout_s and not found:
            time.sleep(0.05)
    finally:
        obs.stop(); obs.join()
    return found
