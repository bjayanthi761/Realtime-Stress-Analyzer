# stress_logic.py

def map_stress(emotion):
    if emotion in ["angry", "fear", "sad", "disgust"]:
        return "High"
    elif emotion in ["neutral", "surprise"]:
        return "Medium"
    elif emotion in ["happy"]:
        return "Low"
    else:
        return "Unknown"


def create_stress_record(emotion, stress_level):
    return {
        "emotion": emotion,
        "stress_level": stress_level
    }
