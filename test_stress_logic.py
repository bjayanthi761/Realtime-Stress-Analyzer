import pytest
from stress_logic import map_stress, create_stress_record

# -------------------
# Unit Test: map_stress
# -------------------

def test_map_stress_high():
    assert map_stress("angry") == "High"
    assert map_stress("fear") == "High"


def test_map_stress_medium():
    assert map_stress("neutral") == "Medium"
    assert map_stress("surprise") == "Medium"


def test_map_stress_low():
    assert map_stress("happy") == "Low"


def test_map_stress_unknown():
    assert map_stress("confused") == "Unknown"


# -------------------
# Unit Test: create_stress_record
# -------------------

def test_create_stress_record():
    record = create_stress_record("sad", "High")
    assert record["emotion"] == "sad"
    assert record["stress_level"] == "High"
