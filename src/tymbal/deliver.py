"""Delivery: hand the result to a person. An mp3 for the chat, or a one-file player page when there is no chat."""
import base64
import json
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from .listening import encode_mp3

_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{color-scheme:dark}*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0A0A0C;color:#F3F2EC;font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{width:min(720px,100% - 32px);padding:28px;border-radius:16px;background:#1B1B21}
header{display:flex;align-items:center;gap:14px;margin-bottom:6px}
h1{margin:0;font-size:22px;font-weight:800;letter-spacing:-.01em}
p{margin:0 0 18px;color:#B9B8C4;font:13px ui-monospace,Menlo,monospace}
.row{display:flex;align-items:center;gap:16px}
button{width:56px;height:56px;border:0;border-radius:50%;background:#5B3DF5;color:#F3F2EC;cursor:pointer;display:grid;place-items:center;flex:none}
button:focus-visible{outline:2px solid #FF5340;outline-offset:3px}
canvas{flex:1;min-width:0;height:72px;cursor:pointer}
time{font:13px ui-monospace,Menlo,monospace;color:#B9B8C4;min-width:84px;text-align:right}
</style></head><body><main>
<header><svg width="36" height="34" viewBox="0 0 69 64" fill="none" stroke="#F3F2EC" stroke-width="8" aria-hidden="true"><path d="M8 6 Q20 32 8 58"/><path d="M21 6 Q33 32 21 58"/><path d="M43 6 Q31 32 43 58" stroke="#FF5340"/><path d="M55 6 Q67 32 55 58"/></svg><h1>__TITLE__</h1></header>
<p>__SUBTITLE__</p>
<div class="row"><button id="b" aria-label="Play"><svg id="i" width="20" height="20" viewBox="0 0 16 16" fill="currentColor"><path d="M4 2.5v11l9-5.5z"/></svg></button><canvas id="c"></canvas><time id="t">0:00</time></div>
<audio id="a" preload="auto" src="data:audio/__MIME__;base64,__DATA__"></audio>
</main><script>
const P=__PEAKS__,a=document.getElementById('a'),c=document.getElementById('c'),b=document.getElementById('b'),t=document.getElementById('t'),i=document.getElementById('i');
const f=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
function draw(){const w=c.clientWidth,h=c.clientHeight,r=devicePixelRatio||1;c.width=w*r;c.height=h*r;const g=c.getContext('2d');g.scale(r,r);const k=a.duration?a.currentTime/a.duration:0,bw=w/P.length;
for(let n=0;n<P.length;n++){const v=Math.max(.04,Math.pow(P[n],.7))*(h-2);g.fillStyle=(n+.5)/P.length<=k?'#FF5340':'#4A4A57';g.fillRect(n*bw+.5,(h-v)/2,Math.max(1,bw-1),v)}
t.textContent=f(a.currentTime)+' / '+f(a.duration||0)}
function loop(){draw();if(!a.paused)requestAnimationFrame(loop)}
b.onclick=()=>{if(a.paused){a.play();i.innerHTML='<path d="M3.5 2.5h3v11h-3zM9.5 2.5h3v11h-3z"/>';b.setAttribute('aria-label','Pause');loop()}else{a.pause();i.innerHTML='<path d="M4 2.5v11l9-5.5z"/>';b.setAttribute('aria-label','Play')}};
a.onended=()=>{i.innerHTML='<path d="M4 2.5v11l9-5.5z"/>';draw()};a.onloadedmetadata=draw;addEventListener('resize',draw);
c.onpointerdown=e=>{const r=c.getBoundingClientRect();if(a.duration){a.currentTime=(e.clientX-r.left)/r.width*a.duration;draw()}};draw();
</script></body></html>
"""


def _peaks(x, n=160):
    a = np.max(np.abs(x), axis=1) if x.ndim == 2 else np.abs(x)
    k = int(np.ceil(len(a) / n))
    p = np.pad(a, (0, k * n - len(a))).reshape(n, k).max(axis=1)
    return [round(float(v), 3) for v in p / (p.max() + 1e-9)]


def player_page(audio_path, title, out_html, subtitle=""):
    """One self-contained HTML file with the audio inside it: for when there is no chat to send a file to."""
    audio_path, out_html = Path(audio_path), Path(out_html)
    x, _ = sf.read(audio_path, always_2d=True) if audio_path.suffix.lower() != ".mp3" else (None, None)
    with tempfile.TemporaryDirectory() as d:
        if audio_path.suffix.lower() == ".mp3":
            from .video import audio
            x, data, mime = audio(audio_path), audio_path.read_bytes(), "mpeg"
        else:
            try:
                mp3 = Path(d) / "a.mp3"
                encode_mp3(audio_path, mp3)
                data, mime = mp3.read_bytes(), "mpeg"
            except RuntimeError:                      # no ffmpeg: embed the wav itself
                data, mime = audio_path.read_bytes(), "wav"
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    html = (_PAGE.replace("__TITLE__", esc(title)).replace("__SUBTITLE__", esc(subtitle)).replace("__MIME__", mime)
            .replace("__PEAKS__", json.dumps(_peaks(x))).replace("__DATA__", base64.b64encode(data).decode("ascii")))
    out_html.write_text(html, encoding="utf-8")
    return out_html
