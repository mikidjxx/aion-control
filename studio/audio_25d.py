import subprocess
def mux(video,audio,target):
    subprocess.run(["ffmpeg","-nostdin","-n","-i",str(video),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-af","apad","-shortest",str(target)],check=True,timeout=120)
