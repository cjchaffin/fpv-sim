"""Win64 virtual-FC regression. Uses only a fresh directory and a verified private listener."""
import argparse
import base64
import ctypes as ct
import math
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import time
import uuid


class Input(ct.Structure):
    _fields_ = [
        ('rpy', ct.c_float * 3), ('throttle', ct.c_float), ('arm', ct.c_int),
        ('gyro', ct.c_float * 3), ('attitude', ct.c_float * 4), ('accel', ct.c_float * 3),
        ('position', ct.c_float * 3), ('velocity', ct.c_float * 3), ('rpm', ct.c_float * 4),
        ('volts', ct.c_float), ('open_volts', ct.c_float), ('amps', ct.c_float),
        ('mah', ct.c_float), ('cells', ct.c_int)
    ]


class Output(ct.Structure):
    _fields_ = [
        ('motors', ct.c_float * 4), ('target', ct.c_float * 3), ('gyro', ct.c_float * 3),
        ('armed', ct.c_int), ('failsafe', ct.c_int), ('reversed', ct.c_int),
        ('clients', ct.c_int), ('blocked', ct.c_uint32), ('mode', ct.c_uint32), ('battery', ct.c_int)
    ]


class Canvas(ct.Structure):
    _fields_ = [('cols', ct.c_int), ('rows', ct.c_int), ('glyphs', ct.c_ubyte * (60 * 22))]


def local_listeners():
    # TCP_TABLE_OWNER_PID_LISTENER. Only retain the endpoints of this process.
    table = ct.windll.iphlpapi.GetExtendedTcpTable
    n = ct.c_ulong()
    for _ in range(5):
        buf = ct.create_string_buffer(n.value) if n.value else None
        err = table(buf, ct.byref(n), False, socket.AF_INET, 3, 0)
        if err == 122:  # insufficient buffer, e.g. count changed in between calls
            continue
        if err:
            raise ct.WinError(err)
        count = struct.unpack_from('I', buf.raw)[0]
        mine = []
        for j in range(count):
            _, ip, port, _, _, pid = struct.unpack_from('6I', buf.raw, 4 + j * 24)
            if pid == os.getpid():
                mine.append((socket.inet_ntoa(struct.pack('I', ip)), socket.ntohs(port & 65535)))
        return mine
    raise RuntimeError("Could not verify TCP listener ownership")


def handshake(port, origin, expected):
    assert local_listeners() == [('127.0.0.1', port)]
    key = base64.b64encode(os.urandom(16)).decode()
    req = (f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nOrigin: {origin}\r\n"
           f"Upgrade: websocket\r\nConnection: Upgrade\r\n"
           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
    sock = socket.create_connection(('127.0.0.1', port), timeout=3)
    sock.sendall(req.encode('ascii'))
    try:
        response = sock.recv(2048)
    except ConnectionResetError:
        response = b''
    assert response.startswith(b'HTTP/1.1 101') == expected, (origin, response[:55])
    return sock


class Controller:
    def __init__(self, dll, profile):
        self.profile = str(profile).encode('utf-8')
        self.d = ct.CDLL(str(dll))
        for fn in [self.d.bf_version, self.d.bf_last_error, self.d.bf_arm_reason]:
            fn.restype = ct.c_char_p
        self.d.bf_close.restype = None
        assert self.d.bf_abi() == 1
        self.i = Input()
        self.o = Output()
        self.i.attitude[3] = 1
        self.i.accel[1] = 9.80665
        self.i.volts = self.i.open_volts = 25.2
        self.i.cells = 6

    def ok(self, rc):
        assert rc == 0, (rc, self.d.bf_last_error())

    def step(self, ticks, inhibited=False):
        for _ in range(ticks):
            self.ok(self.d.bf_step(ct.byref(self.i), ct.byref(self.o)))
            if inhibited:
                assert not self.o.armed and not any(self.o.motors)
                assert self.d.bf_arm_reason() == b'Configurator'

    def open(self, hd):
        self.ok(self.d.bf_open(self.profile, hd))
        assert not local_listeners() and self.d.bf_port() == 0

    def verify_stored(self, hd, expected_rate):
        self.i.arm = 0
        self.i.throttle = 0
        self.i.rpy[0] = 1
        self.step(200)
        assert abs(self.o.target[0] - expected_rate) < 1, (self.o.target[0], expected_rate)
        self.i.rpy[0] = 0
        self.step(120)
        assert not self.o.armed and not self.o.blocked and not self.o.clients
        c = Canvas()
        self.ok(self.d.bf_osd(ct.byref(c)))
        assert (c.cols, c.rows) == ((53, 20) if hd else (30, 16))
        x, y = (37, 17) if hd else (5, 3)
        offset = 60 * y + x + 1  # voltage follows the Betaflight battery glyph
        assert bytes(c.glyphs)[offset:offset + 4] == b'25.2'

    def verify_port(self):
        with socket.socket() as occupied:
            occupied.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            occupied.bind(('127.0.0.1', 0))
            occupied.listen()
            port = occupied.getsockname()[1]
            assert self.d.bf_configurator(port) == -6 and self.d.bf_port() == 0
        assert not local_listeners()
        self.ok(self.d.bf_configurator(port))
        assert self.d.bf_port() == port
        self.ok(self.d.bf_configurator(port))
        assert local_listeners() == [('127.0.0.1', port)]
        for origin in ['https://example.invalid', 'http://localhost.evil.invalid', 'http://127.0.0.1:80/path']:
            handshake(port, origin, False).close()
        handshake(port, 'http://localhost:8080', True).close()
        return port

    def msp_session(self, hd):
        self.open(hd)
        port = self.verify_port()
        self.i.arm = 1
        self.i.throttle = .82
        self.i.rpy[0] = .7
        # Host quaternion for 35 degrees right yaw, 15 nose down,
        # 20 right bank. MSP reports roll and pitch in tenths of a degree.
        x, y, z = [-math.radians(a) / 2 for a in (15, 35, 20)]
        sx, sy, sz = map(math.sin, (x, y, z))
        cx, cy, cz = map(math.cos, (x, y, z))
        self.i.attitude[:] = [cy*sx*cz + sy*cx*sz, sy*cx*cz - cy*sx*sz,
                              cy*cx*sz - sy*sx*cz, cy*cx*cz + sy*sx*sz]
        self.i.amps, self.i.mah = 12.34, 233
        self.step(150, inhibited=True)
        assert abs(self.o.target[0]) < 1
        assert self.d.bf_reset() == -3
        assert self.d.bf_open(self.profile, int(not hd)) == -3
        assert self.d.bf_preview(b'set roll_srate = 99', None, 0) == -3
        assert self.d.bf_apply(b'set roll_srate = 99', None, 0) == -3
        # Configurator reconnects sometimes overlap. Establish an older
        # connection, then let the newest client perform the real MSP save.
        with handshake(port, 'https://app.betaflight.com', True):
            self.step(10, inhibited=True)
            assert self.o.clients >= 1
            assert local_listeners() == [('127.0.0.1', port)]
            env = dict(os.environ, FPV_TEST_LOOPBACK_PORT=str(port), FPV_TEST_HD=str(hd))
            proc = subprocess.Popen(['node', str(Path(__file__).with_name('msp.mjs'))], env=env)
            deadline = time.perf_counter() + 18
            try:
                while proc.poll() is None:
                    self.step(5, inhibited=True)
                    if time.perf_counter() > deadline:
                        raise TimeoutError('MSP test timed out')
                    time.sleep(.005)
                assert proc.returncode == 0, proc.returncode
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
            # One path stops while the older client is still connected.
            if hd:
                self.d.bf_close()
            else:
                self.ok(self.d.bf_configurator(0))
                self.ok(self.d.bf_reset())
        assert self.d.bf_port() == 0 and not local_listeners()
        if hd:
            self.open(hd)
        self.i.attitude[:] = [0, 0, 0, 1]
        self.i.amps = self.i.mah = 0
        self.verify_stored(hd, 910 if hd else 810)
        for _ in range(4):
            self.ok(self.d.bf_configurator(port))
            assert local_listeners() == [('127.0.0.1', port)]
            self.step(5, inhibited=True)
            self.ok(self.d.bf_configurator(0))
            assert not local_listeners()
        self.verify_stored(hd, 910 if hd else 810)
        self.i.arm = 1
        self.step(80)
        assert self.o.armed and all(m > 0 for m in self.o.motors)
        self.i.arm = 0
        self.step(100)
        assert not self.o.armed and not any(self.o.motors)
        self.d.bf_close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dll', required=True, type=Path)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--reopen', type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Use Python without optimization so all validation runs")
    assert args.dll.is_absolute() and args.dll.is_file()
    assert args.work.is_absolute() and 'work' in args.work.parts
    os.chdir(args.work)
    assert (ct.sizeof(Input), ct.sizeof(Output), ct.sizeof(Canvas)) == (120, 68, 1328)
    if args.reopen:
        assert args.reopen.parent.parent == args.work and args.reopen.name == 'msp'
        fc = Controller(args.dll, args.reopen)
        try:
            for hd in [1, 0, 1]:
                fc.open(hd)
                fc.verify_stored(hd, 910)
                fc.d.bf_close()
            print('Fresh process reopened both OSD banks with the shared 910 deg/s tune')
        finally:
            fc.d.bf_close()
        return
    run = args.work / ('verify-' + uuid.uuid4().hex[:10])
    run.mkdir()
    subprocess.run([str(args.dll.with_name('controller.exe')), str(run / 'native')], check=True, timeout=60)
    fc = Controller(args.dll, run / 'msp')
    try:
        # The demonstration profile must never bind a virtual UART, even
        # when a caller deliberately tries to enable a Configurator link.
        fc.ok(fc.d.bf_open(b':demo:', 1))
        assert fc.d.bf_configurator(5761) == -3
        fc.step(40)
        assert not local_listeners() and fc.d.bf_port() == 0 and not fc.o.clients
        fc.ok(fc.d.bf_reset())
        fc.d.bf_close()
        assert not local_listeners()
        for hd in [0, 1]:
            fc.msp_session(hd)
        assert not local_listeners()
    finally:
        fc.d.bf_close()
    subprocess.run([sys.executable, '-B', __file__, '--dll', str(args.dll), '--work', str(args.work),
                    '--reopen', str(run / 'msp')], check=True, timeout=20)
    print('PASS: PID-owned IPv4 loopback, origins, port conflict, MSP, inhibits, reconnect, process restart')


if __name__ == '__main__':
    main()
