"""Effects. Every effect takes audio (n,) or (n, 2) and returns (m, 2); reverbs and delays return a longer array."""
from .aggro import clipper, fold, multiband_drive, ott
from .delay import delay
from .dynamics import compress, duck, gate, limit, master
from .eq import highpass, highshelf, lowpass, lowshelf, peak
from .motion import comb, filter_sweep, flanger, formant, freqshift, pump, ringmod, stutter, tapestop
from .modulation import chorus, ensemble, growl, phaser, tape, tremolo, widen
from .reverb import cathedral, fdn_reverb, gated_reverb, hall, plate, room, rumble
from .saturation import bitcrush, saturate, sp1200

FX = {f.__name__: f for f in (plate, fdn_reverb, room, hall, cathedral, rumble, gated_reverb, gate, tape, tremolo, delay, chorus, ensemble, phaser, widen, growl,
                              saturate, bitcrush, sp1200, compress, duck, limit, master, peak, lowshelf,
                              highshelf, lowpass, highpass, fold, multiband_drive, clipper, ott,
                              formant, flanger, comb, ringmod, freqshift, pump, stutter, tapestop, filter_sweep)}

__all__ = sorted(FX) + ["FX"]
