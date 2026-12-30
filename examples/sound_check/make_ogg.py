"""Makes Ogg Vorbis test files from generated sound, and what two decoders make of them.

usage: make_ogg.py FOLDER. Needs ffmpeg with libvorbis (BSD-3-Clause). Every input is a formula.
"""
import pathlib, struct, subprocess, sys, math, random
from concurrent.futures import ThreadPoolExecutor
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)

def pcm(rate, channels, seconds, f):
    n = int(rate * seconds)
    return b"".join(struct.pack("<%df" % channels, *[f(i / rate, c) for c in range(channels)]) for i in range(n))

rnd = random.Random(5)
noise = [rnd.uniform(-1, 1) for _ in range(200000)]
def hiss(t, rate, c): return noise[(int(t * rate) * 2 + c * 7919) % len(noise)]
def bells(rate):
    def f(t, c):
        hit = t % 0.21
        return (0.4 * math.sin(6.2831853 * (220 + 110 * c) * t) * math.exp(-hit * 9) + 0.5 * hiss(t, rate, c) * math.exp(-hit * 220)
                + 0.12 * math.sin(6.2831853 * (300 * t + 2500 * t * t)))
    return f
def tones(t, c): return sum(0.2 / k * math.sin(6.2831853 * 97 * (k + c) * t + k) for k in range(1, 9))
def quiet(t, c): return 0.0 if t < 0.15 or c == 1 else 0.3 * math.sin(6.2831853 * 440 * t)

files = {
    # name: rate, channels, seconds, sound, encoder arguments
    "bells_stereo_q5": (44100, 2, 0.6, bells(44100), ["-c:a", "libvorbis", "-q:a", "5"]),
    "tones_mono_q3": (22050, 1, 0.7, tones, ["-c:a", "libvorbis", "-q:a", "3"]),
    "hiss_stereo_q9": (48000, 2, 0.4, lambda t, c: 0.3 * hiss(t, 48000, c), ["-c:a", "libvorbis", "-q:a", "9"]),
    "silence_then_left_q2": (44100, 2, 0.5, quiet, ["-c:a", "libvorbis", "-q:a", "2"]),
    "low_rate_mono_q0": (8000, 1, 0.8, tones, ["-c:a", "libvorbis", "-q:a", "0"]),
    "six_channels_q4": (48000, 6, 0.5, lambda t, c: 0.25 * math.sin(6.2831853 * (180 + 90 * c) * t), ["-c:a", "libvorbis", "-q:a", "4"]),
    "other_encoder_stereo": (44100, 2, 0.5, bells(44100), ["-c:a", "vorbis", "-strict", "-2", "-b:a", "128k"]),
    "long_stereo_q4": (44100, 2, 6.0, bells(44100), ["-c:a", "libvorbis", "-q:a", "4"]),
}
def run(args, data=None):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], input=data, capture_output=True)
    if p.returncode: sys.exit(p.stderr.decode())
    return p.stdout
def one(item):
    name, (rate, ch, sec, f, enc) = item
    ogg = out / (name + ".ogg")
    run(["-f", "f32le", "-ar", str(rate), "-ac", str(ch), "-i", "pipe:0", *enc, "-fflags", "+bitexact", "-map_metadata", "-1", str(ogg)], pcm(rate, ch, sec, f))
    (out / (name + ".s16")).write_bytes(run(["-c:a", "libvorbis", "-i", str(ogg), "-f", "s16le", "pipe:1"]))
    (out / (name + ".f32")).write_bytes(run(["-c:a", "vorbis", "-i", str(ogg), "-f", "f32le", "pipe:1"]))
    return name, ogg.stat().st_size, (out / (name + ".s16")).stat().st_size // (2 * ch), (out / (name + ".f32")).stat().st_size // (4 * ch), int(rate * sec)
with ThreadPoolExecutor(3) as pool:
    for r in pool.map(one, files.items()): print("%-24s %7d bytes, %7d frames by libvorbis, %7d by ffmpeg, %7d went in" % r)

# With a second argument it also writes the small files that the tests of `engine/vorbis` carry.
if len(sys.argv) > 2:
    import base64
    small = {
        "BELLS": (44100, 2, 0.26, bells(44100), ["-c:a", "libvorbis", "-q:a", "2"]),
        "TONES": (22050, 1, 0.3, tones, ["-c:a", "libvorbis", "-q:a", "3"]),
        "OTHER": (44100, 2, 0.2, bells(44100), ["-c:a", "vorbis", "-strict", "-2", "-b:a", "96k"]),
    }
    text = '/// Small files made from formulas by `examples/sound_check/make_ogg.py`, and what libvorbis\n/// (BSD-3-Clause, through ffmpeg) decodes them to. In base64.\nnamespace vorbis\n'
    for name, item in small.items():
        one((name.lower(), item))
        ch = item[1]
        ogg = (out / (name.lower() + ".ogg")).read_bytes()
        raw = (out / (name.lower() + ".s16")).read_bytes()
        frames = len(raw) // (2 * ch)
        some = b"".join(raw[i * 2 * ch:(i + 1) * 2 * ch] for i in range(0, frames, 13))
        print(name, len(ogg), "bytes,", frames, "frames")
        text += '\n/// %d frames of %d channels at %d a second.\npriv const %s: str = "%s"\n' % (int(item[0] * item[2]), ch, item[0], name, base64.b64encode(ogg).decode())
        text += '/// Every 13th frame of it by libvorbis, as 16-bit numbers.\npriv const %s_SAMPLES: str = "%s"\n' % (name, base64.b64encode(some).decode())
    text += '\npriv fn bytes_of(text: str) -> Vec<u8> { std.enc.base64_decode_vec(text, .Standard) ?? [] }\n'
    text += '\n/// A small OGG Vorbis file for tests: 6615 frames of a tone, one channel at 22050 frames a second.\npub fn sample_file() -> Vec<u8> { bytes_of(TONES) }\n'
    pathlib.Path(sys.argv[2]).write_text(text, newline="\n")
