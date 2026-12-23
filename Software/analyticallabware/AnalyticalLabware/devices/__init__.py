# physical instruments
from .Agilent.chromatogram import AgilentHPLCChromatogram
from .Agilent.hplc import HPLCController

# chemputer-related instruments
from .chemputer_devices import *  # noqa: F403
from .DrDAQ.pH_module import DrDaqPHModule
from .IDEX.mxii_valve import IDEXMXIIValve
from .Magritek.Spinsolve.spectrum import SpinsolveNMRSpectrum
from .Magritek.Spinsolve.spinsolve import SpinsolveNMR
from .OceanOptics.IR.NIRQuest512 import NIRQuest512
from .OceanOptics.Raman.raman_control import OceanOpticsRaman

# classes for spectra processing
from .OceanOptics.Raman.raman_spectrum import RamanSpectrum
from .OceanOptics.UV.QEPro2192 import QEPro2192
