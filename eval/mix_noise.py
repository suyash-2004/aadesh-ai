"""Mix recorded noise into speech at a target SNR (dB)."""
import numpy as np, soundfile as sf

def mix(speech_path, noise_path, snr_db, out_path):
    s, sr = sf.read(speech_path, dtype="float32")
    n, _ = sf.read(noise_path, dtype="float32")
    n = np.resize(n, s.shape)
    ps, pn = np.mean(s**2), np.mean(n**2) + 1e-12
    n *= np.sqrt(ps / (pn * 10 ** (snr_db / 10)))
    y = np.clip(s + n, -1, 1)
    sf.write(out_path, y, sr, subtype="PCM_16")
