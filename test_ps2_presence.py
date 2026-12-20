import os, tempfile
from ps2_presence import parse_title, serial_by_name, clock_offset, is_newer


def test_parse_title():
    assert parse_title("Gran Turismo 4 [SCUS-97328] | PCSX2 v2.2.0")[:2] == ("Gran Turismo 4", "SCUS-97328")
    assert parse_title("Ratchet & Clank | SCUS_971.99 | PCSX2 2.1.5 | 60.0 FPS")[0] == "Ratchet & Clank"
    assert parse_title("PCSX2 v2.2.0")[0] == ""
    assert parse_title("Need for Speed - Underground - PCSX2 v2.8.2")[0] == "Need for Speed - Underground"


def test_serial_prefers_us():
    d = tempfile.mkdtemp()
    os.makedirs(d + "/resources")
    with open(d + "/resources/GameIndex.yaml", "w") as f:
        f.write('SLES-51967:\n  name: "Need for Speed - Underground"\nSLUS-20811:\n  name: "Need for Speed - Underground"\n')
    assert serial_by_name("Need for Speed - Underground", d + "/pcsx2.exe") == "SLUS-20811"


def test_clock_offset():
    assert abs(clock_offset()) < 300


def test_is_newer():
    assert is_newer('v1.2.0', '1.1.0') and is_newer('1.10.0', '1.9.0')
    assert not is_newer('v1.1.0', '1.1.0') and not is_newer('1.0.9', '1.1.0')
