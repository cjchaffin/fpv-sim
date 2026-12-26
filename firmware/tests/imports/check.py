"""Offline Betaflight import checks with synthetic inputs and fresh storage only."""
import argparse
import ctypes as ct
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = Path(__file__).resolve().parent
I, F = ct.c_int32, ct.c_float
OK, IO, REJECTED = 0, -4, -5


class Settings(ct.Structure):
    _fields_ = ([("rate", I), ("pid", I), ("family", I)]
                + [(name, I * 3) for name in ("rc", "srate", "expo", "limit", "p", "i", "d", "f")]
                + [(name, I) for name in ("warning", "critical", "vbat", "warnings", "hd", "reverse")])


class Input(ct.Structure):
    _fields_ = [
        ("rpy", F * 3), ("throttle", F), ("arm", I), ("gyro", F * 3), ("attitude", F * 4),
        ("accel", F * 3), ("position", F * 3), ("velocity", F * 3), ("rpm", F * 4),
        ("volts", F), ("open_volts", F), ("amps", F), ("mah", F), ("cells", I),
    ]


class Output(ct.Structure):
    _fields_ = ([("motors", F * 4), ("target", F * 3), ("gyro", F * 3)]
                + [(name, I) for name in ("armed", "failsafe", "reverse", "clients", "blocked", "modes", "battery")])


class Canvas(ct.Structure):
    _fields_ = [("cols", I), ("rows", I), ("cells", ct.c_ubyte * (60 * 22))]


def files(folder):
    return {p.relative_to(folder): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
            for p in folder.rglob("*")}


def pos(x, y, flags=2048):
    return (x & 31) | ((x & 32) << 5) | (y << 5) | flags


class Virtual:
    def __init__(self, library):
        self.d = ct.CDLL(str(library))
        self.d.bf_last_error.restype = self.d.bf_version.restype = ct.c_char_p
        self.d.bf_close.restype = None
        assert self.d.bf_abi() == 1
        self.input = Input()
        self.input.attitude[3] = 1.
        self.input.accel[1] = 9.80665
        self.input.volts = self.input.open_volts = 25.2
        self.input.cells = 6

    def open(self, path, hd, expected=OK):
        status = self.d.bf_open(str(path).encode("utf-8"), hd)
        assert status == expected, (status, self.d.bf_last_error())
        assert self.d.bf_port() == 0
        if status == OK:
            self.folder = path
            assert self.read().hd == hd

    def close(self):
        self.d.bf_close()

    def read(self):
        result = Settings()
        assert self.d.bf_get_settings(ct.byref(result)) == OK
        return result

    def apply(self, text, expected=OK, *, preview=False):
        buf = ct.create_string_buffer(65537)
        action = self.d.bf_preview if preview else self.d.bf_apply
        code = action(text.encode("utf-8"), buf, len(buf))
        report = buf.value.decode("utf-8")
        assert code == expected, (code, expected, report[:170], self.d.bf_last_error())
        assert self.d.bf_port() == 0
        return report

    def blocked(self, text, why):
        before = bytes(self.read()), files(self.folder)
        for preview in (True, False):
            report = self.apply(text, REJECTED, preview=preview)
            assert why in report, report
            assert (bytes(self.read()), files(self.folder)) == before

    def tick(self, roll=0., count=270):
        out = Output()
        self.input.rpy[0] = roll
        for _ in range(count):
            assert self.d.bf_step(ct.byref(self.input), ct.byref(out)) == OK
        assert not out.armed and not out.clients
        return out.target[0]

    def row(self, y):
        c = Canvas()
        assert self.d.bf_osd(ct.byref(c)) == OK
        return bytes(c.cells[y * 60:y * 60 + c.cols])


def fixture(fc, run, hd):
    name = "current.dump.txt" if hd else "legacy-4x.diff.txt"
    source = (FIXTURES / name).read_text(encoding="utf-8")
    # Exercise both a BOM and CRLF in the virtual controller's byte parser.
    text = "\ufeff" + source.replace("\n", "\r\n")
    original = run / f"source-{hd}"
    clone = run / f"aircraft-{hd}"
    fc.open(original, hd)
    fc.apply("set pitch_expo = 42\nset roll_srate = 91")
    fc.open(original, 1 - hd)
    fc.apply("set osd_vbat_pos = 2149")
    fc.open(original, hd)
    before = bytes(fc.read()), files(original)
    preview = fc.apply(text, preview=True)
    assert (bytes(fc.read()), files(original)) == before
    assert "osd_profile omitted" in preview and "vbat_max_cell_voltage omitted" in preview
    assert "SYNTHETIC" not in preview and "DSHOT" not in preview
    if not hd:
        assert "defaults ignored" in preview
    # Every non-comment line appears in sequence in an unshortened report.
    expected = [n for n, line in enumerate(source.splitlines(), 1) if line.split("#")[0].strip()]
    assert [int(n) for n in re.findall(r"^L(\d+) ", preview, re.M)] == expected
    fc.close()
    assert files(original) == before[1]
    assert {p.name for p in original.iterdir()} == {"controller.eeprom", "hd.osd", "analog.osd"}
    shutil.copytree(original, clone)
    fc.open(clone, hd)
    result = fc.apply(text)
    assert result == (preview.replace(" to apply,", " applied,").replace(" to translate,", " translated,")
                      .replace(" apply  ", " applied  ").replace(" translate  ", " translated  "))
    first = fc.read()
    fc.close()
    fc.open(clone, hd)
    s = fc.read()
    assert bytes(s) == bytes(first)
    assert (s.rate, s.pid, s.family) == ((3, 2, 3) if hd else (0, 1, 0))
    assert (s.warning, s.critical, s.reverse) == ((359, 329, 0) if hd else (351, 325, 1))
    assert (s.vbat, s.warnings) == ((3301, 2436) if hd else (18563, 2404))
    full = fc.tick(1.)
    assert abs(full - (810. if hd else 200. / .30)) < .1, full
    fc.tick()
    x, y = (37, 7) if hd else (3, 4)
    assert fc.row(y)[x + 1:x + 5] == b"25.2"
    assert fc.row(y + 1)[x + 1:x + 3] == b"4."
    for i in range(4):
        fc.apply(f"profile {i}\nrateprofile {i}")
        p = fc.read()
        assert (p.pid, p.rate) == (i, i)
        if hd:
            actual = i % 2 == 1
            assert p.family == (3 if actual else 0)
            for field, base in (("p", 47), ("i", 77), ("d", 23), ("f", 118),
                                ("rc", 12 if actual else 98), ("srate", 72 if actual else 61),
                                ("expo", 18), ("limit", 1290)):
                values = [0 if field == "d" and axis == 2 else base + i * 3 + axis for axis in range(3)]
                assert list(getattr(p, field)) == values, (field, i, values)
        elif i == 0:
            assert [p.p[0], p.i[0], p.d[0], p.f[0]] == [52, 85, 38, 130]
            assert list(p.rc) == [100, 98, 92] and list(p.srate) == [70, 69, 61]
            assert list(p.expo) == [15, 14, 12] and list(p.limit) == [1250, 1998, 1998]
        elif i == 1:
            assert [p.p[1], p.i[1], p.d[1], p.f[1]] == [54, 89, 42, 142]
            assert [p.rc[0], p.srate[0], p.expo[0]] == [13, 81, 19]
    fc.open(clone, 1 - hd)
    assert fc.read().vbat == 2149
    fc.open(clone, hd)
    assert fc.read().vbat == s.vbat
    fc.close()
    assert files(original) == before[1]
    print(f"{name} | {full:.3f} deg/s | {result.splitlines()[0]}")


def boundaries(fc, run, hd):
    fc.open(run / f"bounds-{hd}", hd)
    cols, rows = (53, 20) if hd else (30, 16)
    elements = ("vbat avg_cell_voltage warnings current mah_drawn wh_drawn crosshairs ah ah_sbar "
                "flymode throttle craft_name tim_1 tim_2 g_force gps_speed gps_sats home_dir home_dist "
                "flight_dist compass_bar altitude disarmed pid_roll pid_pitch pid_yaw flip_arrow "
                "motor_diag battery_usage").split()
    clear = "\n".join(f"set osd_{name}_pos = 0" for name in elements)
    assert fc.apply(clear).startswith("29 applied, 0 translated, 0 skipped, 0 hardware-specific")
    for key in ("vbat", "avg_cell_voltage"):
        label = "osd_" + key + "_pos"
        # No X translation or visibility-bit guessing, including type bits.
        for flags in (2048, 4096, 8192, 14336, 14336 | 32768):
            for x in range(cols - 5, cols):
                fc.blocked(f"set {label} = {pos(x, 7, flags)}", "needs 6 cells")
        fc.blocked(f"set {label} = {pos(cols, 7)}", "outside active")
        fc.blocked(f"set {label} = {pos(3, rows)}", "outside active")
        fc.apply(f"set {label} = {pos(cols - 1, 7, 0)}")
        fc.tick()
        assert fc.row(7)[-1] == 0
        for flags in (4096, 8192, 2048, 14336):
            word = pos(cols - 6, 7, flags)
            fc.apply(f"set {label} = {word}")
            fc.tick()
            glyphs = fc.row(7)[-6:]
            if flags & 2048:
                assert glyphs[-1] != 0 and glyphs[1:3] == (b"25" if key == "vbat" else b"4.")
            else:
                assert not any(glyphs)
            if key == "vbat":
                assert fc.read().vbat == word
        fc.apply(f"set {label} = 0")
    for minimum in (430, 431, 450, 500):
        fc.blocked("set roll_srate = 87\nset vbat_max_cell_voltage = 500\n"
                   f"set vbat_warning_cell_voltage = 500\nset vbat_min_cell_voltage = {minimum}", "430 cV")
    fc.blocked("set vbat_warning_cell_voltage = 324\nset vbat_min_cell_voltage = 329", "warning")
    fc.apply("set vbat_warning_cell_voltage = 429\nset vbat_min_cell_voltage = 429")
    assert fc.read().critical == fc.read().warning == 429
    fc.close()
    print(("HD" if hd else "PAL") + " | all profile bits, six-cell margins and battery limits passed")


def partial(fc, folder):
    fc.open(folder, 1)
    fc.blocked("serial 0 1 115200 57600 0 115200\nresource MOTOR 1 A00\n"
               "set motor_pwm_protocol = DSHOT600\nsave", "3 hardware-specific")
    fc.blocked("set rates_type = QUICK\nset roll_srate = 91", "unsupported rates_type")
    fc.blocked("set rates_type = KISS\nset roll_rc_rate = 69", "unsupported rates_type")
    fc.blocked("set roll_srate = 205;save\nset p_yaw = 10=20", "2 skipped")
    fc.blocked("set roll_srate = 130\nset rates_type = BETAFLIGHT", "clamp")
    fc.apply("set roll_srate = 89\nset yaw_expo = 47")
    mixed = ("defaults nosave\nset roll_srate = 84\nset roll_srate = 85\nset roll_srate = 399\n"
             "set manufacturer_id = PRIVATE_SYNTHETIC\nset rates_type = 3\nset pitch_rc_expo = 22\n"
             "profile 4\nset p_pitch = 80\nrateprofile 5\nset yaw_rc_rate = 101\n"
             "profile 1\nset p_pitch = 58\nprofile +0\nset p_pitch = 81\n"
             "rateprofile 2\nset rates_type = QUICK\nset roll_rc_rate = 160\n"
             "rateprofile 0\nset rates_type = 3\nset yaw_motors_reversed = 1\n"
             "set d_min_yaw = 31\nset d_max_pitch = 47\nset osd_profile = 2\n"
             "set osd_vbat_pos = 3316\nsave")
    result = fc.apply(mixed)
    for message in ("defaults ignored", "osd_profile omitted", "needs 6 cells", "d_min_yaw omitted",
                    "d_max_pitch omitted", "translated  set pitch_expo = 22", "profile outside 0",
                    "unsupported rates_type", "unavailable rate profile", "unavailable PID profile"):
        assert message in result, message
    assert "PRIVATE_SYNTHETIC" not in result and "set manufacturer" not in result
    s = fc.read()
    assert (s.rate, s.pid, s.family, s.reverse, s.vbat) == (0, 1, 3, 1, 2081)
    assert (s.srate[0], s.rc[2], s.expo[1], s.expo[2], s.p[1]) == (85, 12, 22, 47, 58)
    fc.apply("profile 0\nrateprofile 2")
    assert fc.read().p[1] == 47 and fc.read().rc[0] == 7
    fc.apply("rateprofile 1\nset rates_type = 0\nset roll_rc_rate = 255\nset roll_srate = 100")
    assert fc.read().family == 0 and fc.read().rc[0] == 255
    fc.blocked("set rates_type = ACTUAL", "clamp")
    fc.apply("set rates_type = 3\nset roll_rc_rate = 200\nset roll_srate = 200\n"
             "set roll_expo = 100\nset roll_rate_limit = 200\nset f_pitch = 1000\nset p_roll = 250")
    s = fc.read()
    assert (s.family, s.rc[0], s.srate[0], s.expo[0], s.limit[0], s.f[1], s.p[0]) == (3, 200, 200, 100, 200, 1000, 250)
    fc.close()
    print("Partial | mixed contexts, limits, duplicates, aliases, hardware omission and redaction passed")


def rollback(fc, run):
    live = run / "live"
    fc.open(live, 1)
    fc.apply("set roll_srate = 86\nset p_roll = 53\nset osd_vbat_pos = 2147")
    image = (live / "controller.eeprom").read_bytes()
    expected = bytes(fc.read())
    for desc, broken in (("truncated", image[:100]),
                         ("changed", image[:12] + bytes([image[12] ^ 1]) + image[13:]),
                         ("oversize", image + b"!")):
        folder = run / desc
        folder.mkdir()
        (folder / "controller.eeprom").write_bytes(broken)
        prior = files(folder)
        fc.open(folder, 1, IO)
        assert files(folder) == prior and bytes(fc.read()) == expected
    # A directory in the staging path prevents commit without modifying ACLs.
    (live / "controller.eeprom.new").mkdir()
    prior = files(live)
    attempted = ("set roll_srate = 73\nset p_roll = 49\nset osd_vbat_pos = 2313\n"
                 "set vbat_warning_cell_voltage = 359\nprofile 2\nrateprofile 3")
    fc.apply(attempted, preview=True)
    report = fc.apply(attempted, IO)
    assert "rolled back" in report and files(live) == prior and bytes(fc.read()) == expected
    fc.close()
    fc.open(live, 1)
    assert bytes(fc.read()) == expected and files(live) == prior
    fc.close()
    print("Rollback | malformed EEPROMs refused, forced write failure restored memory and disk")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dll", required=True, type=Path)
    parser.add_argument("--scratch", required=True, type=Path)
    args = parser.parse_args()
    folder = args.scratch.resolve()
    if not __debug__:
        parser.error("Run without -O so that all assertions execute.")
    if not args.scratch.is_absolute() or folder.is_relative_to(ROOT):
        parser.error("Choose an absolute local scratch directory outside the project.")
    folder.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="imports-", dir=folder))
    fc = Virtual(args.dll.resolve(strict=True))
    try:
        for hd in (0, 1):
            fixture(fc, run, hd)
            boundaries(fc, run, hd)
        partial(fc, run / "mixed")
        rollback(fc, run)
    finally:
        fc.close()
    print("IMPORT PASS | offline synthetic copies only")


if __name__ == "__main__":
    main()
