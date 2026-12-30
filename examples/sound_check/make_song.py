"""Makes a song of 30 minutes in three kinds of file, for `blood run --release sound_check.song.main`.

usage: make_song.py FOLDER. Needs ffmpeg. The song is a formula: three drifting tones and some noise.
"""
import pathlib, subprocess, sys
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
song = ("aevalsrc='0.2*sin(2*PI*110*t+3*sin(0.2*t))+0.1*sin(2*PI*331*t)+0.05*(random(0)-0.5)"
        "|0.2*sin(2*PI*110*t)+0.1*sin(2*PI*440*t+2*sin(0.3*t))+0.05*(random(1)-0.5)':s=44100:d=1800")
kinds = {"half_hour.ogg": ["-c:a", "libvorbis", "-q:a", "4"], "half_hour.flac": ["-c:a", "flac", "-sample_fmt", "s16"], "half_hour.wav": ["-c:a", "pcm_s16le"]}
args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", song]
for name, how in kinds.items(): args += ["-map", "0:a", *how, str(out / name)]
subprocess.run(args, check=True)
for name in kinds: print(name, (out / name).stat().st_size, "bytes")
