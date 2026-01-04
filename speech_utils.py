EMERGENCY_WORDS = [
    # English
    "help", "save me", "emergency", "danger",
    "call police", "call ambulance",
    "please help", "stop", "leave me",

    # Hinglish (partial support)
    "madad", "bachao"
]

def detect_keywords(text):
    text = text.lower()
    for word in EMERGENCY_WORDS:
        if word in text:
            return True, word
    return False, None
