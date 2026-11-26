"""Measurement: loudness, peaks, the descriptive metrics that stand in for ears, and the mix report.

Every function takes audio shaped (n,) or (n, 2) at 48 kHz.
"""
import numpy as np
from scipy import ndimage, signal

from .core import SR, db, secs, to_stereo

_K1_B = [1.53512485958697, -2.69169618940638, 1.19839281085285]
_K1_A = [1.0, -1.69065929318241, 0.73248077421585]
_K2_B = [1.0, -2.0, 1.0]
_K2_A = [1.0, -1.99004745483398, 0.99007225036621]


def _mono(x):
    x = np.asarray(x, dtype=float)
    return x.mean(axis=1) if x.ndim == 2 else x


# ---------------------------------------------------------------- loudness
def lufs(x):
    """Integrated loudness, ITU-R BS.1770-4 with gating."""
    x = to_stereo(x)
    y = signal.lfilter(_K1_B, _K1_A, x, axis=0)
    y = signal.lfilter(_K2_B, _K2_A, y, axis=0)
    blk, hop = secs(0.4), secs(0.1)
    if len(y) < blk:
        y = np.vstack([y, np.zeros((blk - len(y), 2))])
    p = np.array([np.sum(np.mean(y[i:i + blk] ** 2, axis=0)) for i in range(0, len(y) - blk + 1, hop)])
    l = -0.691 + 10 * np.log10(p + 1e-12)
    keep = p[l > -70.0]
    if len(keep) == 0:
        return -70.0
    rel = -0.691 + 10 * np.log10(np.mean(keep)) - 10.0
    keep = p[(l > -70.0) & (l > rel)]
    return float(-0.691 + 10 * np.log10(np.mean(keep)))


def true_peak_db(x):
    y = signal.resample_poly(to_stereo(x), 4, 1, axis=0)
    return float(20 * np.log10(np.max(np.abs(y)) + 1e-12))


def level(x, target_lufs, ceiling_db=-1.0):
    """Gain to a loudness target. Transients that would pass the ceiling are limited, not turned down."""
    x = to_stereo(x)
    y = x * db(target_lufs - lufs(x))
    if true_peak_db(y) > ceiling_db:
        from .fx.dynamics import limit
        y = limit(y, ceiling_db - 0.5)
        over = true_peak_db(y) - ceiling_db
        if over > 0:
            y = y * db(-over)
    return y


# ---------------------------------------------------------------- spectrum
def _power(x):
    m = _mono(x)
    return np.abs(np.fft.rfft(m)) ** 2, np.fft.rfftfreq(len(m), 1.0 / SR)


def band_db(x, lo, hi):
    """Energy in [lo, hi) Hz relative to the total, in dB. 0 dB means all of it."""
    p, f = _power(x)
    return float(10 * np.log10(p[(f >= lo) & (f < hi)].sum() / (p.sum() + 1e-30) + 1e-12))


def centroid(x):
    p, f = _power(x)
    return float((p * f).sum() / (p.sum() + 1e-30))


def f0(x, hint=None):
    """Strongest spectral peak under 5 kHz. With a hint, the peak is folded down to the fundamental."""
    m = _mono(x)
    n = len(m)
    w = np.abs(np.fft.rfft(m * np.hanning(n)))
    f = np.fft.rfftfreq(n, 1.0 / SR)
    w[f > 5000.0] = 0.0
    k = int(np.clip(np.argmax(w), 1, len(w) - 2))
    a, b, c = (np.log(w[i] + 1e-20) for i in (k - 1, k, k + 1))
    peak = (k + 0.5 * (a - c) / (a - 2 * b + c)) * SR / n
    return float(peak / max(1, round(peak / hint)) if hint else peak)


def cents(a, b):
    return float(1200.0 * np.log2(a / b))


# ---------------------------------------------------------------- envelope
def envelope(x, ms=10.0):
    """Mono peak envelope: sliding maximum, then a one-pole smoother."""
    a = np.abs(_mono(x))
    a = ndimage.maximum_filter1d(a, size=max(1, secs(ms / 1000.0)), mode="constant")
    c = np.exp(-1.0 / (ms / 2000.0 * SR))
    return signal.lfilter([1 - c], [1, -c], a)


def decay_time(x, drop_db=40.0):
    """Seconds from the envelope's peak until it last sits above peak - drop_db."""
    e = envelope(x)
    k = int(np.argmax(e))
    above = np.nonzero(e[k:] > e[k] * db(-drop_db))[0]
    return float(above[-1] / SR) if len(above) else 0.0


def release_time(x, gate_s, drop_db=40.0):
    """Like decay_time, but measured from gate_s and relative to the level there."""
    e = envelope(x)
    k = min(len(e) - 1, secs(gate_s))
    above = np.nonzero(e[k:] > e[k] * db(-drop_db))[0]
    return float(above[-1] / SR) if len(above) else 0.0


def onset_share(x, window_s=0.03):
    """Share of the total energy that falls in the first window after the sound starts."""
    m = _mono(x)
    start = int(np.argmax(np.abs(m) > 0.1 * np.abs(m).max()))
    return float((m[start:start + secs(window_s)] ** 2).sum() / ((m ** 2).sum() + 1e-30))


def tail_db(x, t0, t1):
    """RMS between t0 and t1 seconds, relative to the peak, in dB."""
    m = _mono(x)
    seg = m[secs(t0):secs(t1)]
    rms = np.sqrt(np.mean(seg ** 2)) if len(seg) else 0.0
    return float(20 * np.log10(rms / (np.abs(m).max() + 1e-30) + 1e-12))


def env_bumps(x, rise_db=1.5, floor_db=-50.0):
    """How many times the envelope swells again by more than rise_db after its peak."""
    e = envelope(x)[::48]
    k = int(np.argmax(e))
    d = 20 * np.log10(e[k:] / (e[k] + 1e-30) + 1e-12)
    bumps, low, high, rising = 0, 0.0, 0.0, False
    for v in d:
        if v < floor_db:
            break
        if rising:
            high = max(high, v)
            if v < high - rise_db:
                rising, low = False, v
        else:
            low = min(low, v)
            if v > low + rise_db:
                bumps, rising, high = bumps + 1, True, v
    return bumps


def crest_db(x):
    m = to_stereo(x)
    return float(20 * np.log10(np.abs(m).max() / (np.sqrt(np.mean(m ** 2)) + 1e-30) + 1e-12))


def width(x):
    """1 - correlation between left and right. 0 is mono."""
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or np.std(x[:, 0]) < 1e-12 or np.std(x[:, 1]) < 1e-12:
        return 0.0
    return float(1.0 - np.corrcoef(x[:, 0], x[:, 1])[0, 1])


# ---------------------------------------------------------------- fingerprint
_FP_EDGES = np.geomspace(30.0, 16000.0, 25)


def motion(x, frame_s=0.05, floor_db=-50.0):
    """How much the tone moves: the standard deviation (Hz) of the power-weighted spectral centroid above 150 Hz
    over 50 ms frames, ignoring frames quieter than floor_db. A held note is near 0; a filter sweep or a talking bass is high."""
    m = signal.sosfilt(signal.butter(2, 150.0 / (SR / 2), "high", output="sos"), _mono(x))   # a steady sub hides movement above it
    k = secs(frame_s)
    n = len(m) // k
    if n < 2:
        return 0.0
    frames = m[:n * k].reshape(n, k) * np.hanning(k)
    loud = np.sqrt(np.mean(frames ** 2, axis=1)) > db(floor_db)
    if loud.sum() < 2:
        return 0.0
    mag = np.abs(np.fft.rfft(frames[loud], axis=1)) ** 2
    freqs = np.fft.rfftfreq(k, 1.0 / SR)
    cent = (mag * freqs).sum(axis=1) / (mag.sum(axis=1) + 1e-20)
    return float(np.std(cent))


def fingerprint(x):
    """40 numbers describing a clip's spectrum (24 bands) and shape over time (16 slices), level-independent."""
    m = _mono(x)
    p, f = _power(m)
    total = p.sum() + 1e-30
    bands = [10 * np.log10(p[(f >= lo) & (f < hi)].sum() / total + 1e-12) for lo, hi in zip(_FP_EDGES[:-1], _FP_EDGES[1:])]
    rms = np.sqrt(np.mean(m ** 2)) + 1e-30
    slices = [20 * np.log10(np.sqrt(np.mean(s ** 2)) / rms + 1e-12) for s in np.array_split(m, 16)]
    return [round(float(max(v, -60.0)), 1) for v in bands + slices]


def fingerprint_distance(a, b):
    return float(np.max(np.abs(np.asarray(a, dtype=float) - np.asarray(b, dtype=float))))


# ---------------------------------------------------------------- mix report
BANDS = {"sub": (20, 60), "bass": (60, 250), "mid": (250, 2000), "presence": (2000, 6000), "air": (6000, 20000)}


def bands(x):
    """Percent of the energy between 20 Hz and 20 kHz that falls in each of five bands."""
    p, f = _power(x)
    total = p[(f >= 20) & (f < 20000)].sum() + 1e-30
    return {name: round(float(100.0 * p[(f >= lo) & (f < hi)].sum() / total), 1) for name, (lo, hi) in BANDS.items()}


def report(mix, stems=None, sections=(), target_lufs=-14.0, ceiling_db=-1.0, targets=None, pre_limit_peak_db=None):
    """Everything an agent that cannot hear needs to know about a mix, plus a list of problems in plain words."""
    mix = to_stereo(mix)
    rep = {
        "seconds": round(len(mix) / SR, 3), "lufs": round(lufs(mix), 2), "true_peak_db": round(true_peak_db(mix), 2),
        "crest_db": round(crest_db(mix), 1), "width": round(width(mix), 3), "dc": round(float(abs(mix.mean())), 5),
        "bands": bands(mix), "sections": [], "stems": {}, "problems": [],
    }
    prob = rep["problems"]
    for name, start, end in sections:
        seg = mix[secs(start):secs(end)]
        rep["sections"].append({"name": name, "start": round(start, 3), "end": round(end, 3),
                                "lufs": round(lufs(seg), 1) if len(seg) else None})
    for name, st in (stems or {}).items():
        peak = float(np.abs(st).max()) if len(st) else 0.0
        if peak < 1e-6:
            rep["stems"][name] = {"lufs": None, "peak_db": None}
            prob.append(f"track '{name}' is silent")
        else:
            rep["stems"][name] = {"lufs": round(lufs(st), 1), "peak_db": round(20 * np.log10(peak), 1)}
    if rep["true_peak_db"] > ceiling_db + 0.1:
        prob.append(f"true peak {rep['true_peak_db']:.1f} dBTP is over the ceiling of {ceiling_db:.1f}")
    if abs(rep["lufs"] - target_lufs) > 1.0:
        prob.append(f"loudness {rep['lufs']:.1f} LUFS misses the target of {target_lufs:.1f} by more than 1 LU")
    if rep["dc"] > 0.002:
        prob.append("the mix has a DC offset")
    if rep["width"] > 1.0:
        prob.append("left and right are out of phase: the mix will thin out in mono")
    if pre_limit_peak_db is not None:
        rep["limiter_reduction_db"] = round(max(0.0, pre_limit_peak_db - ceiling_db), 1)
        if rep["limiter_reduction_db"] > 6.0:
            prob.append(f"the limiter is taking {rep['limiter_reduction_db']:.0f} dB off the peaks: expect audible "
                        "distortion. Lower the loudest track or the loudness target")
    for band, (lo, hi) in ((targets or {}).get("bands") or {}).items():
        v = rep["bands"][band]
        if not lo <= v <= hi:
            prob.append(f"{band} holds {v:.1f}% of the energy, outside the target of {lo}-{hi}%")
    return rep


def spectrogram_png(x, path, width_px=1200, height_px=320):
    """Write a log-frequency spectrogram (30 Hz to 20 kHz, 70 dB range) as a PNG, with no plotting library."""
    import struct
    import zlib
    m = _mono(x)
    if len(m) < 4096:
        m = np.pad(m, (0, 4096 - len(m)))
    hop = max(256, len(m) // width_px)
    f, _, s = signal.spectrogram(m, SR, nperseg=4096, noverlap=4096 - hop, mode="magnitude")
    d = 20 * np.log10(s + 1e-9)
    rows = np.geomspace(30.0, 20000.0, height_px)[::-1]
    img = d[np.clip(np.searchsorted(f, rows), 0, len(f) - 1)]
    cols = np.linspace(0, img.shape[1] - 1, width_px).astype(int)
    v = np.clip((img[:, cols] - (img.max() - 70.0)) / 70.0, 0.0, 1.0)
    stops = np.array([[10, 10, 12], [91, 61, 245], [255, 83, 64], [243, 242, 236]], dtype=float)   # ink, violet, coral, bone
    pos = v * (len(stops) - 1)
    i = np.clip(pos.astype(int), 0, len(stops) - 2)
    rgb = (stops[i] + (stops[i + 1] - stops[i]) * (pos - i)[..., None]).astype(np.uint8)
    raw = b"".join(b"\x00" + rgb[r].tobytes() for r in range(height_px))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width_px, height_px, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return path
