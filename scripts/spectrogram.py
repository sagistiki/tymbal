"""Draw waveform + spectrogram rows for WAV files and print band balance. Usage: spectrogram.py out.png a.wav b.wav ..."""
import sys, numpy as np, soundfile as sf
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal
ids = sys.argv[2:]
fig, axes = plt.subplots(len(ids), 2, figsize=(15, 2.6*len(ids)), gridspec_kw={"width_ratios":[1,2]})
if len(ids)==1: axes=np.array([axes])
for r, cid in enumerate(ids):
    x, sr = sf.read(cid); x = x if x.ndim == 2 else np.stack([x, x], axis=1); m = x.mean(axis=1)
    t = np.arange(len(m))/sr
    axes[r,0].plot(t, x[:,0], lw=.3); axes[r,0].set_ylim(-1,1); axes[r,0].set_title(cid, fontsize=9)
    f, tt, S = signal.spectrogram(m, sr, nperseg=4096, noverlap=3072)
    axes[r,1].pcolormesh(tt, f, 10*np.log10(S+1e-12), vmin=-110, vmax=-30, shading="auto", cmap="magma")
    axes[r,1].set_yscale("log"); axes[r,1].set_ylim(25, 20000)
    # numbers
    P = np.abs(np.fft.rfft(m))**2; fr = np.fft.rfftfreq(len(m), 1/sr)
    def band(a,b): return P[(fr>=a)&(fr<b)].sum()
    tot = P.sum()
    bands = [band(20,60),band(60,250),band(250,2000),band(2000,6000),band(6000,20000)]
    corr = np.corrcoef(x[:,0],x[:,1])[0,1]
    crest = 20*np.log10(np.max(np.abs(x))/np.sqrt(np.mean(x**2)))
    print(f"{cid:22s} sub/bass/mid/pres/air % = " + " ".join(f"{100*b/tot:5.1f}" for b in bands) + f" | L/R corr {corr:+.2f} | crest {crest:4.1f} dB")
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=70)
