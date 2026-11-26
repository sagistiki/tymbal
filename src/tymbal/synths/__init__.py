"""Synth engines. A voice is voice(freq_hz, dur_s, vel, seed) -> array (n, 2)."""
from .acoustic import ACOUSTIC_DEFAULT, acoustic_note, acoustic_voice
from .fm import fm_line, fm_note, fm_voice
from .physical import KS_DEFAULT, MODAL_DEFAULT, ks_note, ks_voice, modal_note, modal_voice
from .play import line_arrays, play_poly
from .sub import SUB_DEFAULT, sub_line, sub_note, sub_voice
from .wavetable import WT_DEFAULT, make_tables, wt_line, wt_note, wt_voice

ENGINES = {"sub": sub_note, "fm": fm_note, "wt": wt_note, "ks": ks_note, "modal": modal_note, "acoustic": acoustic_note}
