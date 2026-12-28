import subprocess
from pathlib import Path
import tempfile
def concatenate(clips,target):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"list.txt"
        paths=[str(Path(c).resolve()) for c in clips]
        if not paths or any("'" in x or "\n" in x or "\r" in x for x in paths): raise ValueError("clip paths")
        p.write_text("".join("file '"+x+"'\n" for x in paths))
        subprocess.run(["ffmpeg","-nostdin","-n","-f","concat","-safe","0","-i",str(p),"-c","copy",str(target)],check=True,timeout=180)
