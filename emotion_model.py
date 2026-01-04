import librosa
import numpy as np

def detect_fear(audio, sr):
    """
    Detect HIGH-PITCHED loud screams only.
    Normal speech should not trigger this.
    """
    if audio is None or len(audio) == 0:
        return False

    # RMS energy
    rms_vals = librosa.feature.rms(y=audio)
    energy = float(np.mean(rms_vals))

    # Pitch
    pitches, magnitudes = librosa.piptrack(y=audio, sr=sr)
    voiced = pitches[pitches > 0]
    pitch_mean = float(np.mean(voiced)) if voiced.size > 0 else 0.0

    is_loud = energy > 0.1          # tune if needed
    is_high_pitch = pitch_mean > 400

    return bool(is_loud and is_high_pitch)
