from scipy.signal import butter
import numpy as np

FS = 250
HIGHPASS = np.array(butter(4, 0.1, "highpass", fs=FS, output="sos"))
LOWPASS = np.array(butter(4, 10, fs=FS, output="sos"))