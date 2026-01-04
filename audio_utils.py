import numpy as np
import librosa

def calculate_intensity(audio):
    rms = np.sqrt(np.mean(audio ** 2))
    db = 20 * np.log10(rms + 1e-6)
    return db

def extract_mfcc(audio, sr):
    mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)
    return mfcc.mean(axis=1)
