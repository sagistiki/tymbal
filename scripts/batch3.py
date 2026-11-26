"""Round-3 batch: 80s, modern and analog presets. Writes them as pending presets for listening round 3."""
import copy

from tymbal import presets
from tymbal.presets import Preset

G = lambda pid: copy.deepcopy(presets.get(pid).params)
ROOM = {"bass": 0.05, "keys": 0.12, "pad": 0.12, "lead": 0.12}
OUT = []


def add(pid, kind, role, title, title_he, character, character_he, params, chain=(), genres=(), **aud):
    a = dict(aud)
    if kind in presets.store.SYNTH_KINDS:
        a.setdefault("phrase", role)
        a.setdefault("room", ROOM.get(role, 0.12))
    OUT.append(Preset(id=pid, kind=kind, role=role, title=title, title_he=title_he, character=character,
                      character_he=character_he, params=params, chain=tuple((n, d) for n, d in chain),
                      genres=tuple(genres), status="pending", round=3, audition=a))


def hits(pattern, total, target, **kw):
    return dict(phrase="hits", pattern=pattern, total=total, target=target, **kw)


E80, MOD, ANA = ("80s", "synthwave"), ("modern",), ("analog",)

# ============================================================ 80s
add("pad_80s_juno", "sub", "pad", "Juno pad", "פאד ג'ונו",
    "One saw and a slowly moving pulse through a gentle filter, low end thinned, wide chorus: the soft 80s poly pad.",
    "מסור ופולס עם PWM, פילטר עדין, קורוס רחב",
    dict(osc1="saw", osc1_lv=0.8, osc2="pulse", osc2_lv=0.7, osc2_cents=5, pw=0.5, pwm=0.3, pwm_rate=0.35, sub_lv=0.12,
         sub_wave="pulse", filt="ladder", cutoff=1100, res=0.1, drive=0.15, env_amt=1.0, keytrack=0.45, vel_env=0.2,
         fa=0.5, fd=1.5, fs=0.7, fr=1.2, aa=0.35, ad=1.0, as_=0.9, ar=1.3, hpf=120.0, drift=3.0, gain=0.8),
    [["ensemble", {"mix": 0.6}]], E80)
add("pad_80s_ob", "sub", "pad", "Oberheim-style pad", "פאד אוברהיים",
    "Two fat detuned saws per voice, slow filter, no chorus: big, brassy and warm.",
    "שני מסורים עבים בדיטיון, פילטר איטי, בלי קורוס",
    dict(osc1="saw", osc2="saw", osc2_lv=1.0, osc2_cents=12, unison=2, detune=8, spread=0.9, filt="svf", cutoff=1500,
         res=0.1, env_amt=1.4, keytrack=0.4, vel_env=0.2, fa=0.9, fd=1.8, fs=0.6, fr=1.4, aa=0.5, ad=1.0, as_=0.9,
         ar=1.4, drift=5.0, gain=0.5),
    [["phaser", {"rate": 0.08, "fmin": 400.0, "fmax": 1600.0, "stages": 4, "feedback": 0.15, "mix": 0.2}]], E80)
add("keys_80s_brass", "sub", "keys", "Synth brass", "ברס סינתי",
    "Two detuned saws whose filter swells open on every hit: the stadium brass stab.",
    "שני מסורים, פילטר שנפתח עם כל מכה",
    dict(osc1="saw", osc2="saw", osc2_lv=0.9, osc2_cents=9, unison=2, detune=10, spread=0.6, filt="ladder", cutoff=300,
         res=0.12, drive=0.4, env_amt=3.6, keytrack=0.4, vel_env=0.5, fa=0.06, fd=0.35, fs=0.55, fr=0.2,
         aa=0.01, ad=0.3, as_=0.85, ar=0.22, drift=4.0),
    [["chorus", {"rate": 0.5, "depth_ms": 2.0, "mix": 0.25}]], E80, phrase="stabs")
add("keys_80s_poly", "sub", "keys", "Poly synth", "פולי סינת",
    "Narrow pulse and saw with a plucked filter and chorus: the bright 80s poly keyboard.",
    "פולס צר ומסור, פילטר פרוט, קורוס",
    dict(osc1="pulse", pw=0.35, osc2="saw", osc2_lv=0.7, osc2_cents=6, filt="ladder", cutoff=700, res=0.2, drive=0.3,
         env_amt=3.0, keytrack=0.5, vel_env=0.5, fa=0.002, fd=0.35, fs=0.25, fr=0.4, aa=0.002, ad=0.9, as_=0.3,
         ar=0.5, hpf=90.0),
    [["chorus", {"rate": 0.6, "depth_ms": 2.5, "mix": 0.35}]], E80)
add("keys_fm_crystal", "fm", "keys", "Crystal keys", "קלידי קריסטל",
    "Glassy digital keys: a soft body with a bright octave partial that rings on top.",
    "FM זכוכיתי: גוף רך וצליל גבוה שמצלצל מעליו",
    dict(ops=[dict(ratio=1.0, level=1.0, d=2.6, s=0.0, r=0.6, vel=0.3), dict(ratio=2.0, level=1.2, d=0.8, s=0.05, r=0.5, vel=0.7),
              dict(ratio=4.0, level=0.35, d=1.3, s=0.0, r=0.6, vel=0.5), dict(ratio=9.0, level=0.6, d=0.25, s=0.0, r=0.2, vel=0.8)],
         mod=[(1, 0, 1.0), (3, 2, 1.0)], out=[1, 0, 1, 0], keyscale=0.45, stereo_cents=3.0, gain=0.4),
    [["chorus", {"rate": 0.45, "depth_ms": 2.0, "mix": 0.3}]], E80)
add("bass_fm_slap", "fm", "bass", "FM slap bass", "באס סלאפ FM",
    "Hard digital slap: a bright knock at the start that drops to a round tone.",
    "מכה בהירה בהתחלה שיורדת לטון עגול",
    dict(ops=[dict(ratio=1.0, level=1.0, d=0.5, s=0.35, r=0.08, vel=0.3), dict(ratio=3.0, level=2.8, d=0.06, s=0.0, r=0.05, vel=0.8),
              dict(ratio=1.0, level=1.6, d=0.2, s=0.2, r=0.08, vel=0.6), dict(ratio=0.5, level=0.4, d=0.6, s=0.6, r=0.08, vel=0.2)],
         mod=[(1, 0, 1.0), (2, 0, 1.0), (1, 1, 0.3)], out=[1, 0, 0, 1], keyscale=0.0, stereo_cents=0.0, width=0.0, gain=0.5),
    [], E80 + ("funk",), mode="line", glide=0.0)
add("bass_80s_arp", "sub", "bass", "Arp bass", "באס ארפ",
    "Tight pulse bass with a quick filter blip, made for sixteenth-note octave lines.",
    "פולס הדוק עם מעטפת פילטר קצרה",
    dict(osc1="pulse", pw=0.3, sub_lv=0.5, sub_wave="pulse", filt="ladder", cutoff=350, res=0.3, drive=0.45, env_amt=3.0,
         keytrack=0.3, vel_env=0.5, fa=0.002, fd=0.12, fs=0.1, fr=0.06, aa=0.002, ad=0.25, as_=0.4, ar=0.06, drift=1.5),
    [], E80 + ("italo",), mode="line", glide=0.0)
add("lead_80s_sync", "sub", "lead", "Sync lead", "ליד סינק",
    "Hard-sync lead: every note opens with a tearing sweep, then settles. The 80s solo sound.",
    "אוסילטור בסינק קשיח: כל תו נפתח בסוויפ קורע",
    dict(sync=7.0, sync_env=17.0, sync_decay=0.5, osc1_lv=1.0, osc2="saw", osc2_lv=0.3, osc2_cents=6, filt="ladder",
         cutoff=5000, res=0.1, drive=0.4, env_amt=0.5, keytrack=0.3, fa=0.004, fd=0.5, fs=0.6, fr=0.2, aa=0.004, ad=0.4,
         as_=0.85, ar=0.16, vib=0.15, vib_rate=5.6, vib_delay=0.3, drift=2.0, gain=0.8),
    [["delay", {"time_l": 0.36, "time_r": 0.36, "feedback": 0.3, "lowpass": 3500, "mix": 0.22}]], E80, mode="line", glide=0.04)
add("lead_80s_square", "sub", "lead", "Square lead", "ליד ריבועי",
    "Hollow square lead with slow pulse-width movement, vibrato and echo.",
    "ריבוע חלול עם PWM, ויברטו ואקו",
    dict(osc1="pulse", pw=0.5, pwm=0.15, pwm_rate=0.8, sub_lv=0.2, filt="ladder", cutoff=1800, res=0.2, drive=0.3,
         env_amt=1.2, keytrack=0.5, fa=0.004, fd=0.4, fs=0.6, fr=0.2, aa=0.004, ad=0.4, as_=0.9, ar=0.15, vib=0.2,
         vib_rate=5.4, vib_delay=0.3),
    [["chorus", {"rate": 0.5, "depth_ms": 1.8, "mix": 0.2}],
     ["delay", {"time_l": 0.3, "time_r": 0.45, "feedback": 0.28, "lowpass": 3000, "mix": 0.2}]], E80, mode="line", glide=0.03)
add("kick_80s", "kick", "kick", "80s kick", "קיק 80s",
    "Short, clicky drum-machine kick with a mid punch.", "קצר, עם קליק ופאנץ' באמצע",
    dict(len=0.35, f_start=220, f_end=68, p_tau=0.015, a_tau=0.09, hold=0.01, click=0.9, click_fc=4500, drive=6.0,
         kind="tanh", knock=[150, 1.2, 4.0], lp=9000), [], E80, **hits("kick", 3.6, -20))
add("snare_80s_gated", "snare", "snare", "Gated snare", "סנר גייטד",
    "Fat snare in a big plate that is chopped off by a gate: the 80s drum sound.",
    "סנר שמן בפלייט גדול שנחתך בגייט",
    dict(len=0.3, modes=[[195, 0.9, 0.045], [340, 0.5, 0.03]], drop=0.3, n_hp=1200, n_bp=3200, n_q=0.25, n_tau=0.09,
         n_lv=1.1, drive=6.0, kind="tanh", lp=12000),
    [["gated_reverb", {"decay": 0.8, "hold": 0.22, "mix": 0.55}]], E80, **hits("clap_big", 3.4, -20))
add("tom_80s", "tom", "perc", "Electronic tom", "טום אלקטרוני",
    "Electronic tom with a long downward pitch sweep and a gated room.", "טום עם נפילת פיץ' ארוכה וחדר גייטד",
    dict(f0=150.0, decay=0.2, drop=1.1), [["gated_reverb", {"decay": 0.7, "hold": 0.18, "mix": 0.35}]], E80,
    **hits("perc", 3.6, -20, vary={"f0": [200.0, 150.0, 110.0]}))
add("clap_80s", "clap", "snare", "80s clap", "קלאפ 80s",
    "Bright clap with a short gated plate.", "קלאפ בהיר עם פלייט גייטד קצר",
    dict(fc=1300, tail=0.1, bright=0.6), [["gated_reverb", {"decay": 0.7, "hold": 0.15, "mix": 0.4}]], E80,
    **hits("clap_big", 3.2, -20))
add("hat_80s_closed", "hat", "hat", "80s closed hat", "האט סגור 80s",
    "Thin, high, clean drum-machine hat.", "דק, גבוה ונקי",
    dict(decay=0.03, bp=9500.0, hp=7500.0, noise_lv=0.15, tune=1.25), [], E80, **hits("hat", 2.8, -24))
add("hat_80s_open", "hat", "hat", "80s open hat", "האט פתוח 80s",
    "Open drum-machine hat, 160 ms.", "פתוח, 160 מ\"ש",
    dict(decay=0.16, bp=9000.0, hp=7000.0, noise_lv=0.2, tune=1.25), [], E80,
    **hits("hat", 3.0, -24, fill={"preset": "hat_80s_closed", "vel": 0.8, "main_when": [4, 2]}))
add("perc_clave", "blip", "perc", "Clave", "קלאבה",
    "Short wooden click at 2.5 kHz.", "קליק עץ קצר ב-2.5k", dict(f0=2500.0, decay=0.025, noise=0.2), [], E80,
    **hits("perc", 3.0, -22))
add("perc_zap", "blip", "perc", "Zap", "זאפ",
    "Laser zap: a tone that falls four octaves in a few milliseconds.", "לייזר: טון שצונח ארבע אוקטבות",
    dict(f0=180.0, decay=0.06, drop=14.0, drive=4.0), [], E80 + ("electro",), **hits("perc", 3.0, -22))

# ============================================================ modern
add("keys_modern_pluck", "sub", "keys", "Supersaw pluck", "פלאק סופרסו",
    "Five detuned saws cut short by the filter, with echo and hall: the modern pop and future-bass pluck.",
    "חמישה מסורים שנחתכים מהר, עם אקו ואולם",
    dict(osc1="saw", osc2="saw", osc2_lv=0.4, osc2_semi=12, unison=5, detune=20, spread=1.0, filt="svf", cutoff=900,
         res=0.12, env_amt=4.5, keytrack=0.5, vel_env=0.5, fa=0.002, fd=0.18, fs=0.0, fr=0.3, aa=0.002, ad=0.45,
         as_=0.0, ar=0.5, hpf=150.0, gain=0.8),
    [["delay", {"time_l": 0.225, "time_r": 0.3, "feedback": 0.3, "lowpass": 5000, "pingpong": True, "mix": 0.2}],
     ["hall", {"mix": 0.22}]], MOD, dur=0.3)
add("pad_modern_wide", "sub", "pad", "Wide modern pad", "פאד רחב מודרני",
    "Seven-voice supersaw, bright and very wide, low end cleared for the bass.",
    "סופרסו של שבעה קולות, בהיר ורחב מאוד",
    dict(osc1="saw", osc2="saw", osc2_lv=0.4, osc2_semi=12, unison=7, detune=30, spread=1.0, filt="svf", cutoff=2600,
         res=0.05, env_amt=1.0, keytrack=0.3, fa=0.4, fd=1.5, fs=0.8, fr=1.5, aa=0.25, ad=1.0, as_=0.95, ar=1.6,
         hpf=180.0, drift=5.0, gain=0.7),
    [["chorus", {"mix": 0.3}], ["hall", {"mix": 0.3}]], MOD)
add("bass_808_clean", "bass808", "bass", "Clean 808", "808 נקי",
    "Pure, long sub with almost no distortion.", "סאב טהור וארוך, כמעט בלי דיסטורשן",
    dict(drive=3.0, a_tau=1.4, glide=0.08, tone=600.0), [], MOD + ("trap",), phrase="bass808")
add("bass_808_dist", "bass808", "bass", "Distorted 808", "808 דיסטורשן",
    "808 driven hard so it speaks on small speakers.", "808 מעוות שנשמע גם ברמקולים קטנים",
    dict(drive=16.0, a_tau=1.0, glide=0.07, tone=1400.0),
    [["saturate", {"drive_db": 8.0, "kind": "tube"}], ["lowpass", {"fc": 6000.0, "order": 2}]], MOD + ("trap",),
    phrase="bass808")
add("bass_808_short", "bass808", "bass", "Short 808", "808 קצר",
    "Punchy 808 that gets out of the way: 280 ms.", "808 קצר ופאנצ'י", dict(drive=8.0, a_tau=0.28, glide=0.05),
    [], MOD + ("trap",), phrase="bass808")
add("bass_modern_growl", "wt", "bass", "Growl bass", "באס גראול",
    "Two detuned formant voices with a fast-moving vowel and distortion: it talks.",
    "שני קולות פורמנט עם תנועה מהירה ודיסטורשן",
    dict(table="formant", unison=2, detune=22, spread=0.2, pos=0.4, pos_lfo=0.35, pos_rate=2.2, cutoff=900, res=0.35,
         env_amt=1.0, keytrack=0.2, fa=0.01, fd=0.4, fs=0.6, fr=0.1, aa=0.004, ad=0.3, as_=1.0, ar=0.07, sub_lv=0.7, sub_oct=0),
    [["saturate", {"drive_db": 10.0, "kind": "tanh"}], ["lowpass", {"fc": 5000.0, "order": 2}], ["highpass", {"fc": 25.0, "order": 1}]],
    MOD + ("dubstep",),
    mode="line", glide=0.03, gate=1.0)
add("bass_wobble", "sub", "bass", "Wobble bass", "באס וובל",
    "Filter swept by an LFO in eighth notes at 100 BPM.", "פילטר שנע ב-LFO בשמיניות",
    dict(osc1="saw", osc2="pulse", osc2_lv=0.6, osc2_cents=8, sub_lv=0.3, filt="ladder", cutoff=420, res=0.45,
         drive=0.6, env_amt=0.3, keytrack=0.2, lfo_rate=3.3333, lfo_cut=1.8, aa=0.004, ad=0.3, as_=0.95, ar=0.08, drift=1.0),
    [["saturate", {"drive_db": 6.0, "kind": "tube"}]], MOD + ("dubstep",), mode="line", glide=0.02, gate=1.0)
add("lead_modern_saw", "sub", "lead", "Supersaw lead", "ליד סופרסו",
    "Bright five-voice saw lead with glide, echo and hall.", "ליד מסור בהיר של חמישה קולות",
    dict(osc1="saw", unison=5, detune=18, spread=0.8, filt="svf", cutoff=4200, res=0.1, env_amt=0.8, keytrack=0.4,
         fa=0.004, fd=0.4, fs=0.7, fr=0.2, aa=0.004, ad=0.3, as_=0.9, ar=0.18, hpf=200.0, vib=0.12, gain=0.8),
    [["delay", {"time_l": 0.3, "time_r": 0.45, "feedback": 0.3, "lowpass": 4500, "mix": 0.2}], ["hall", {"mix": 0.15}]],
    MOD, mode="line", glide=0.05)
_bell = G("keys_fm_bell_v2")
for o in _bell["ops"]:
    o["d"], o["r"] = o["d"] * 0.35, min(o["r"], 0.6)
add("keys_trap_bell", "fm", "keys", "Trap bell", "פעמון טראפ",
    "Dark, short bell with a dotted echo.", "פעמון כהה וקצר עם אקו מנוקד", _bell,
    [["lowpass", {"fc": 5000.0, "order": 2}],
     ["delay", {"time_l": 0.3214, "time_r": 0.3214, "feedback": 0.35, "lowpass": 2800, "pingpong": True, "mix": 0.28}]],
    MOD + ("trap",), transpose=12, vel=0.8, extra=1)
add("keys_lofi_ep", "fm", "keys", "Lo-fi electric piano", "רודס לו-פיי",
    "The tine piano through a wobbling tape: soft, dull and slightly out of true.",
    "פסנתר חשמלי דרך טייפ מתנדנד: רך ועמום", G("keys_fm_epiano_v2"),
    [["tape", {"wow": 0.35, "flutter": 0.12, "drive_db": 5.0, "lowpass": 3800.0}], ["tremolo", {"rate": 4.2, "depth": 0.15}]],
    MOD + ("lo-fi",), vel=0.75)
_organ = dict(ops=[dict(ratio=1.0, level=1.0, a=0.003, d=3.0, s=0.9, r=0.08, vel=0.2), dict(ratio=2.0, level=0.6, a=0.003, d=3.0, s=0.9, r=0.08, vel=0.2),
                   dict(ratio=3.0, level=0.35, a=0.003, d=2.0, s=0.8, r=0.08, vel=0.2), dict(ratio=1.0, level=0.9, d=0.03, s=0.0, r=0.03, vel=0.5)],
              mod=[(3, 0, 1.0)], out=[1, 0.6, 0.35, 0], keyscale=0.2, stereo_cents=2.0, gain=0.4)
add("keys_house_organ", "fm", "keys", "House organ", "אורגן האוס",
    "Three drawbar-like sine partials with a key click: the organ stab of 90s house.",
    "שלושה סינוסים כמו דרובארים, עם קליק", copy.deepcopy(_organ), [["chorus", {"rate": 0.9, "depth_ms": 1.2, "mix": 0.2}]],
    MOD + ("house",), phrase="stabs")
_ob = copy.deepcopy(_organ)
for o, r, lv in zip(_ob["ops"], (1.0, 0.5, 2.0, 1.0), (1.0, 0.55, 0.35, 0.9)):
    o["ratio"], o["level"] = r, lv
_ob["out"] = [1, 0.55, 0.35, 0]
_ob.update(stereo_cents=0.0, width=0.0, gain=0.5)
add("bass_house_organ", "fm", "bass", "Organ bass", "באס אורגן",
    "Hollow, bouncy organ bass.", "באס אורגן חלול וקופצני", _ob, [], MOD + ("house",), mode="line", glide=0.0)
add("pad_modern_air", "wt", "pad", "Air pad", "פאד אוויר",
    "Breathy vowel pad with the lows removed; sits above everything like a choir of air.",
    "פאד תנועות נשימתי בלי נמוכים",
    dict(table="vowel", unison=4, detune=12, pos=0.7, pos_lfo=0.25, pos_rate=0.09, cutoff=7000, res=0.05, aa=0.9,
         ad=1.0, as_=0.9, ar=1.8, drift=5.0, gain=0.8),
    [["highpass", {"fc": 250.0, "order": 2}], ["chorus", {"mix": 0.3}], ["hall", {"mix": 0.35}]], MOD)
add("keys_modern_delay_pluck", "wt", "keys", "Delay pluck", "פלאק עם דיליי",
    "Glassy single-voice pluck with a ping-pong echo.", "פלאק זכוכיתי עם אקו פינג-פונג", G("keys_wt_digital_v2"),
    [["delay", {"time_l": 0.45, "time_r": 0.45, "feedback": 0.42, "lowpass": 4500, "pingpong": True, "mix": 0.35}]], MOD,
    dur=0.3)
add("kick_house", "kick", "kick", "House kick", "קיק האוס",
    "Round four-on-the-floor kick with a soft click.", "קיק עגול לארבע על הרצפה",
    dict(len=0.4, f_start=190, f_end=52, p_tau=0.02, a_tau=0.14, hold=0.02, click=0.5, click_fc=3500, drive=5.0,
         kind="tanh", knock=[100, 1.2, 2.0], lp=7000), [], MOD + ("house",), **hits("kick", 3.6, -20))
add("kick_lofi", "kick", "kick", "Lo-fi kick", "קיק לו-פיי",
    "Soft, dull kick through tape.", "קיק רך ועמום דרך טייפ",
    dict(len=0.4, f_start=120, f_end=58, p_tau=0.025, a_tau=0.12, hold=0.01, click=0.25, click_fc=1200, drive=5.0,
         kind="tape", knock=[140, 1.0, 3.0], lp=2500),
    [["tape", {"wow": 0.2, "flutter": 0.05, "drive_db": 5.0, "lowpass": 3500.0}]], MOD + ("lo-fi",), **hits("kick", 3.6, -20))
add("snare_lofi", "snare", "snare", "Lo-fi snare", "סנר לו-פיי",
    "Soft, papery snare through tape.", "סנר רך דרך טייפ",
    dict(len=0.34, modes=[[180, 0.9, 0.05], [300, 0.4, 0.035]], drop=0.2, n_hp=800, n_bp=2200, n_q=0.2, n_tau=0.1,
         n_lv=0.8, drive=4.0, kind="tape", lp=6000),
    [["tape", {"wow": 0.2, "flutter": 0.05, "drive_db": 4.0, "lowpass": 5000.0}]], MOD + ("lo-fi",), **hits("snare", 3.2, -20))
add("clap_house", "clap", "snare", "House clap", "קלאפ האוס",
    "Bright, tight clap with a touch of plate.", "קלאפ בהיר והדוק",
    dict(fc=1500, tail=0.07, bright=0.7), [["plate", {"decay": 0.3, "mix": 0.15}]], MOD + ("house",), **hits("clap", 3.2, -20))
add("hat_trap", "hat", "hat", "Trap hat", "האט טראפ",
    "Very short, crisp hat that stays clean in fast rolls.", "קצר מאוד וחד, נשאר נקי ברולים",
    dict(decay=0.018, bp=11500.0, hp=9000.0, noise_lv=0.08), [], MOD + ("trap",), **hits("hat", 2.8, -24))
add("hat_house_open", "hat", "hat", "House open hat", "האט פתוח האוס",
    "Off-beat open hat, 120 ms.", "האט פתוח לאופביט",
    dict(decay=0.12, bp=9500.0, hp=7500.0, noise_lv=0.2), [], MOD + ("house",),
    **hits("hat", 3.0, -24, fill={"preset": "hat_trap", "vel": 0.8, "main_when": [4, 2]}))

# ============================================================ analog
add("bass_analog_deep", "sub", "bass", "Deep analog bass", "באס אנלוגי עמוק",
    "Saw, pulse and a sub through a driven ladder filter kept low: heavy and round.",
    "מסור, פולס וסאב, פילטר סולם נמוך עם דרייב",
    dict(osc1="saw", osc2="pulse", osc2_lv=0.8, osc2_semi=0, osc2_cents=5, pw=0.5, sub_lv=0.2, filt="ladder", cutoff=210,
         res=0.2, drive=0.7, env_amt=2.6, keytrack=0.3, vel_env=0.5, fa=0.002, fd=0.28, fs=0.25, fr=0.1, aa=0.002,
         ad=0.4, as_=0.8, ar=0.08, drift=3.0),
    [], ANA, mode="line", glide=0.03)
add("bass_analog_sh", "sub", "bass", "Snappy mono bass", "באס מונו חד",
    "Pulse, sub and a little noise with a very fast, resonant filter snap.",
    "פולס, סאב ומעט רעש עם מעטפת פילטר מהירה ורזוננטית",
    dict(osc1="pulse", pw=0.4, sub_lv=0.6, sub_wave="pulse", noise_lv=0.05, filt="ladder", cutoff=300, res=0.45,
         drive=0.5, env_amt=3.2, keytrack=0.3, vel_env=0.6, fa=0.002, fd=0.14, fs=0.05, fr=0.08, aa=0.002, ad=0.2,
         as_=0.5, ar=0.06, drift=2.0),
    [], ANA, mode="line", glide=0.0)
_acid = G("bass_sub_acid")
_acid.update(osc1="pulse", pw=0.5)
add("bass_acid_square", "sub", "bass", "Square acid", "אסיד ריבועי",
    "The acid line on a square wave: hollower and woodier than the saw.", "קו האסיד על גל ריבועי", _acid,
    [["saturate", {"drive_db": 7, "kind": "tube"}]], ANA + ("acid",), octave=1, slides=[5, 11, 13], mode="line",
    glide=0.05, room=0.08)
add("lead_analog_soft", "sub", "lead", "Soft triangle lead", "ליד משולש רך",
    "Triangle with a sine sub, slow glide and vibrato: a whistle-like lead.", "משולש עם סאב, גלייד איטי וויברטו",
    dict(osc1="tri", sub_lv=0.25, filt="ladder", cutoff=2500, res=0.1, drive=0.2, env_amt=0.6, keytrack=0.5, fa=0.01,
         fd=0.5, fs=0.7, fr=0.3, aa=0.015, ad=0.4, as_=0.9, ar=0.22, vib=0.25, vib_rate=5.2, vib_delay=0.25),
    [], ANA, mode="line", glide=0.08)
add("lead_analog_fifth", "sub", "lead", "Fifth lead", "ליד קווינטה",
    "Two saws tuned a fifth apart: the classic stacked lead.", "שני מסורים במרחק קווינטה",
    dict(osc1="saw", osc2="saw", osc2_lv=0.8, osc2_semi=7, osc2_cents=3, filt="ladder", cutoff=1500, res=0.25,
         drive=0.5, env_amt=1.8, keytrack=0.5, fa=0.004, fd=0.5, fs=0.5, fr=0.2, aa=0.004, ad=0.4, as_=0.85, ar=0.15,
         vib=0.14),
    [], ANA, mode="line", glide=0.04)
add("pad_analog_sweep", "sub", "pad", "Sweep pad", "פאד סוויפ",
    "Resonant filter moving slowly up and down under a phaser.", "פילטר רזוננטי שנע לאט, עם פייזר",
    dict(osc1="saw", osc2="pulse", osc2_lv=0.7, osc2_cents=7, pw=0.45, unison=2, detune=9, spread=0.8, filt="ladder",
         cutoff=700, res=0.55, drive=0.2, env_amt=0.4, keytrack=0.3, lfo_rate=0.12, lfo_cut=1.6, aa=0.6, ad=1.0,
         as_=0.9, ar=1.4, drift=4.0, gain=0.7),
    [["phaser", {"rate": 0.15, "mix": 0.35}]], ANA)
add("keys_analog_clav", "sub", "keys", "Analog clav", "קלאב אנלוגי",
    "Thin pulse with a hard, fast filter and no low end: funky and percussive.",
    "פולס דק עם פילטר מהיר וקשה, בלי נמוכים",
    dict(osc1="pulse", pw=0.18, filt="ladder", cutoff=1400, res=0.35, drive=0.5, env_amt=2.5, keytrack=0.5, vel_env=0.7,
         fa=0.001, fd=0.12, fs=0.1, fr=0.08, aa=0.001, ad=0.5, as_=0.0, ar=0.1, hpf=180.0),
    [["phaser", {"rate": 0.4, "fmin": 500.0, "fmax": 2500.0, "stages": 4, "feedback": 0.3, "mix": 0.3}]], ANA + ("funk",),
    dur=0.3)

# ============================================================ effects
add("fx_gated_reverb", "fx", "fx", "Gated reverb", "ריוורב גייטד",
    "Big plate cut off by a gate after 220 ms.", "פלייט גדול שנחתך בגייט אחרי 220 מ\"ש", {},
    [["gated_reverb", {"decay": 0.8, "hold": 0.22, "mix": 0.55}]], E80, phrase="fx", source="snare")
add("fx_tape", "fx", "fx", "Tape", "טייפ",
    "Wow, flutter, saturation and a rolled-off top.", "וואו, פלאטר, סטורציה וגבוהים מעוגלים", {},
    [["tape", {"wow": 0.4, "flutter": 0.15, "drive_db": 5.0, "lowpass": 6000.0}]], ("lo-fi",), phrase="fx", source="pluck")
add("fx_tremolo", "fx", "fx", "Tremolo", "טרמולו",
    "Volume pulsing at 5 Hz.", "עוצמה שפועמת ב-5 הרץ", {}, [["tremolo", {"rate": 5.0, "depth": 0.6}]], (), phrase="fx",
    source="pad")
add("fx_autopan", "fx", "fx", "Auto-pan", "אוטו-פאן",
    "The sound swings slowly between left and right.", "הסאונד נע לאט בין שמאל לימין", {},
    [["tremolo", {"rate": 1.2, "depth": 0.0, "pan": 0.9}]], (), phrase="fx", source="pad")

if __name__ == "__main__":
    for p in OUT:
        presets.save(p)
    print(len(OUT), "presets written")
