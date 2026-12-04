import pytest
from auth_logic import login
from stress_logic import map_stress, create_stress_record

def test_complete_system_flow():
    assert login("admin", "admin123") == True

    detected_emotion = "sad"
    stress_level = map_stress(detected_emotion)
    assert stress_level == "High"

    record = create_stress_record(detected_emotion, stress_level)
    assert record["emotion"] == "sad"
    assert record["stress_level"] == "High"
