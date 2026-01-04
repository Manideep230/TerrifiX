from flask import Flask, render_template, request, jsonify
import numpy as np
import json
from vosk import Model, KaldiRecognizer

from alert import trigger_alert
from audio_utils import calculate_intensity
from emotion_model import detect_fear   # make sure this file is updated as discussed
from speech_utils import detect_keywords

app = Flask(__name__)

SAMPLE_RATE = 16000
INTENSITY_THRESHOLD_DB = -15
CHUNK_DURATION = 0.25  # 250 ms
EXPECTED_SAMPLES = int(SAMPLE_RATE * CHUNK_DURATION)

print("🔄 Loading speech recognition model...")
model = Model("vosk-model")
print("✅ Model loaded. TerrifiX Web backend ready.")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/process-audio", methods=["POST"])
def process_audio():
    audio_bytes = request.data

    # --------- default values (so JSON always has valid fields) ----------
    text = ""
    partial = ""
    intensity_db = -60.0
    loud = False
    fear_detected = False
    keyword_detected = False
    keyword_word = None
    alert_reasons = []
    audio_np = np.zeros(1, dtype=np.float32)
    # ---------------------------------------------------------------------

    # Ignore ultra-small chunks
    if len(audio_bytes) < 128:
        response = {
            "text": text,
            "partial": partial,
            "intensity_db": float(intensity_db),
            "loud": bool(loud),
            "fear": bool(fear_detected),
            "keyword_detected": bool(keyword_detected),
            "keyword_word": keyword_word,
            "alert_reasons": [str(r) for r in alert_reasons],
            "samples": int(len(audio_np)),
        }
        return jsonify(response)

    # 1. Convert incoming bytes → int16 PCM → float32
    try:
        num_bytes = len(audio_bytes)

        # Make sure buffer length is even
        if num_bytes % 2 != 0:
            audio_bytes = audio_bytes[:-1]
            num_bytes -= 1

        # Take up to EXPECTED_SAMPLES samples (or less if chunk is smaller)
        max_samples = num_bytes // 2
        sample_count = min(max_samples, EXPECTED_SAMPLES)

        raw_int16 = np.frombuffer(audio_bytes, dtype=np.int16, count=sample_count)

        # Pad with zeros if smaller than EXPECTED_SAMPLES
        if sample_count < EXPECTED_SAMPLES:
            pad = np.zeros(EXPECTED_SAMPLES - sample_count, dtype=np.int16)
            raw_int16 = np.concatenate([raw_int16, pad])

        # Final float32 audio [-1, 1]
        audio_np = raw_int16.astype(np.float32) / 32768.0
        audio_pcm = raw_int16.tobytes()

        # Skip completely silent chunks early
        if np.abs(audio_np).max() < 0.01:
            intensity_db = float(calculate_intensity(audio_np))
            response = {
                "text": text,
                "partial": partial,
                "intensity_db": float(intensity_db),
                "loud": False,
                "fear": False,
                "keyword_detected": False,
                "keyword_word": None,
                "alert_reasons": [],
                "samples": int(len(audio_np)),
            }
            return jsonify(response)

    except Exception as e:
        print(f"[Audio error] len={len(audio_bytes)} err={e}")
        response = {
            "text": text,
            "partial": partial,
            "intensity_db": float(intensity_db),
            "loud": bool(loud),
            "fear": bool(fear_detected),
            "keyword_detected": bool(keyword_detected),
            "keyword_word": keyword_word,
            "alert_reasons": [str(r) for r in alert_reasons],
            "samples": int(len(audio_np)),
        }
        return jsonify(response)

    # 2. Speech recognition (per chunk recognizer to avoid crashes)
    try:
        recognizer = KaldiRecognizer(model, SAMPLE_RATE)
        recognizer.SetWords(True)

        if recognizer.AcceptWaveform(audio_pcm):
            result = json.loads(recognizer.Result())
            text = (result.get("text") or "").strip()

            if text:
                print(f"🗣️ '{text}'")

                # Keyword-based emergency detection
                keyword_detected, keyword_word = detect_keywords(text)
                if keyword_detected:
                    reason = f"Keyword '{keyword_word}' in \"{text}\""
                    alert_reasons.append(reason)
                    trigger_alert(reason)
        else:
            partial_result = json.loads(recognizer.PartialResult())
            partial = partial_result.get("partial", "") or ""
    except Exception as e:
        print(f"[Vosk error] {e}")

    # 3. Intensity + scream (fear) detection
    try:
        intensity_db = float(calculate_intensity(audio_np))
        loud = bool(intensity_db > INTENSITY_THRESHOLD_DB)

        # detect_fear should already be strict (loud + high pitch only)
        fear_detected = bool(detect_fear(audio_np, SAMPLE_RATE))
        if fear_detected and intensity_db > -20:  # extra loudness condition
            reason = f"SCREAM detected ({intensity_db:.1f} dB)"
            alert_reasons.append(reason)
            trigger_alert(reason)
    except Exception as e:
        print(f"[Analysis error] {e}")

    # Optional log for loud, non-emergency sounds
    if loud and not alert_reasons:
        print(f"🔊 Loud non-emergency sound: {intensity_db:.1f} dB")

    # 4. Build JSON-safe response
    response = {
        "text": str(text),
        "partial": str(partial),
        "intensity_db": float(intensity_db),
        "loud": bool(loud),
        "fear": bool(fear_detected),
        "keyword_detected": bool(keyword_detected),
        "keyword_word": str(keyword_word) if keyword_word is not None else None,
        "alert_reasons": [str(r) for r in alert_reasons],
        "samples": int(len(audio_np)),
    }

    return jsonify(response)

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
