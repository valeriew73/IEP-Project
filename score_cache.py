"""Use a lossless score only when the synthesis, timeline and data match."""
import hashlib
import json
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def revision():
    h = hashlib.sha256()
    for filename in ('typhoon_music.py', 'land_v2.py', 'cma_typhoons.py'):
        h.update((ROOT/filename).read_bytes().replace(b'\r\n', b'\n'))
    return h.hexdigest()


def load(scene, destination):
    from land_v2 import SCENES
    from typhoon_music import SR
    key = next((k for k,(_,_,length) in SCENES.items() if length == scene.length), None)
    if key is None:
        return False
    folder = ROOT/'ready'
    try:
        info = json.loads((folder/'index.json').read_text(encoding='utf8'))
        if info['revision'] != revision():
            return False
        take = folder/f'Undertow_{key}.flac'
        if hashlib.sha256(take.read_bytes()).hexdigest() != info['tracks'][key]:
            return False
        import imageio_ffmpeg as ff
        subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-y','-i',str(take),
                        '-acodec','pcm_s16le',str(destination)],check=True)
        with wave.open(str(destination),'rb') as src:
            return (src.getnframes()==round(scene.length*SR) and
                    src.getsampwidth()==2 and src.getframerate()==SR and src.getnchannels()==2)
    except (OSError, ImportError, ValueError, RuntimeError, KeyError,
            EOFError, wave.Error, subprocess.CalledProcessError):
        return False

