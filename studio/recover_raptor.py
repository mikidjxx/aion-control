"""Recover existing clips without inference. Requires Python 3, ffmpeg, ffprobe.
Set AION_STUDIO_PASS to an existing short-lived workshop pass. No upload by default.
"""
import os, json, subprocess, tempfile, pathlib, urllib.request, argparse

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", default="the-last-escape.mp4")
    args = p.parse_args()
    token = os.environ["AION_STUDIO_PASS"]
    url = "https://aion-control.mikistassi97.workers.dev/api/studio/runner"
    output = pathlib.Path(args.output).resolve()
    if output.exists():
        raise SystemExit("Output already exists; choose another path")
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        for i in range(1, 8):
            name = f"s{i:02}"
            req = urllib.request.Request(url, data=json.dumps({"action":"clip","episode":-2,"name":name}).encode(), headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=60) as response:
                data = response.read(12*1048576+1)
                if response.headers.get_content_type() != "video/mp4" or not 0 < len(data) <= 12*1048576:
                    raise RuntimeError("Invalid clip "+name)
            source = root / (name+".mp4")
            source.write_bytes(data)
            subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(source),"-map","0:v:0","-an","-vf","scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30","-c:v","libx264","-pix_fmt","yuv420p",str(root/(name+"-norm.mp4"))],check=True)
        listing = root/"concat.txt"
        listing.write_text("".join(f"file 's{i:02}-norm.mp4'\n" for i in range(1,8)))
        candidate = root/"montage.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-f","concat","-safe","1","-i",str(listing),"-c","copy","-movflags","+faststart",str(candidate)],check=True)
        probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(candidate)]))
        duration = float(probe["format"]["duration"])
        if not 15 <= duration <= 25:
            raise RuntimeError("Unexpected montage duration")
        with output.open("xb") as f:
            f.write(candidate.read_bytes())
        print(json.dumps({"file":str(output),"seconds":duration,"clips":7,"status":"silent_montage_requires_audio_and_review"}))

if __name__ == "__main__":
    main()
