"""Read-only runtime audit tests with synthetic strings and PE directory tables."""
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import RuntimeCheck as audit


NAMES = """bf_abi bf_apply bf_arm_reason bf_can_reload bf_close bf_configurator
bf_get_settings bf_last_error bf_open bf_osd bf_port bf_preview bf_render
bf_reset bf_shutdown bf_step bf_step_mode bf_version""".split()
CONTROLLER = b'synthetic controller bytes'
DIGEST = hashlib.sha256(CONTROLLER).hexdigest()


def stamp(digest=DIGEST, names=NAMES):
    return b'\0'.join(s.encode('ascii') for s in ['KILN.BRIDGE.1', 'bf_flight.dll', digest, *names]) + b'\0\0'


def section(data, title=b'.rdata', flags=0x40000040, mapped=None):
    # Only a raw data range. No executable image, loader or filesystem involved.
    pe = audit.Image.__new__(audit.Image)
    pe.name, pe.data = 'kiln.dll', data
    size = len(data)
    pe.sections = [(0x1000, size, 0, title, size if mapped is None else mapped, flags)]
    pe.exports = lambda: {'kiln_init'}
    return pe


def firmware(names=NAMES, data=CONTROLLER):
    pe = section(data)
    pe.exports = lambda: set(names)
    return pe.firmware_bridge()


def check_pair(host, controller, paths=0, strict=True):
    root = MagicMock()
    root.iterdir.return_value = [Path(name) for name in (*audit.NATIVE, 'Kiln.pck')]
    root.__truediv__.return_value.exists.return_value = False
    modules = [(set(), 0, None), (set(), paths, host), (set(), 0, controller)]
    with patch.object(audit, 'regular'), patch.object(audit, 'native', side_effect=modules), \
            patch.object(audit, 'resources') as resources, redirect_stdout(io.StringIO()) as output:
        audit.check(root, strict)
        resources.assert_called_once_with(root)
        return output.getvalue()


class Stamps(unittest.TestCase):
    def test_exact_record(self):
        self.assertEqual(len(stamp()), 290)
        self.assertEqual(section(b'prefix' + stamp() + b'other data').controller_pin(), DIGEST)
        self.assertIsNone(section(b'old host').controller_pin())

    def test_malformed_stamp_is_never_a_static_fallback(self):
        valid = stamp()
        for bad in (valid + valid, valid + b'KILN.BRIDGE.2', valid[:-1], valid[:-5],
                    valid.replace(b'.1\0', b'.2\0'), valid.replace(b'bf_flight.dll', b'BF_flight.dll'),
                    stamp(DIGEST.upper()), stamp(DIGEST[1:]), stamp(DIGEST+'a'), stamp('g'*64),
                    stamp(names=NAMES[:-1]), stamp(names=NAMES+['extra']),
                    stamp(names=NAMES+[NAMES[0]]), stamp(names=NAMES[::-1]),
                    stamp(names=[NAMES[0], *NAMES[:-1]])):
            with self.subTest(length=len(bad)):
                with self.assertRaises(ValueError):
                    section(bad).controller_pin()
                with self.assertRaises(ValueError):
                    section(bad).host_bridge([('bf_flight.dll', audit.BRIDGE)], [])

    def test_read_only_section_and_complete_coverage(self):
        for options in (dict(title=b'.data'), dict(flags=0xc0000040), dict(flags=0x60000040),
                        dict(flags=0x40), dict(flags=0x40000000), dict(mapped=len(stamp())-1)):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, 'read-only'):
                section(stamp(), **options).controller_pin()
        for ranges in ([], [(0x1000, 10, 0, b'.rdata', 10, 0x40000040)],
                       section(stamp()).sections*2):
            pe = section(stamp())
            pe.sections = ranges
            with self.assertRaises(ValueError):
                pe.controller_pin()


class ControllerPairs(unittest.TestCase):
    def test_pin_and_exports_must_match(self):
        host = section(stamp()).host_bridge([('kernel32.dll', set())], [])
        self.assertEqual(host, (set(NAMES), DIGEST))
        self.assertIn('18 named firmware calls, pinned opt-in', check_pair(host, firmware()))
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            check_pair(host, firmware(data=b'other controller'))
        with self.assertRaisesRegex(ValueError, 'exports'):
            check_pair(host, firmware(audit.BRIDGE))
        with self.assertRaisesRegex(ValueError, 'strict mode'):
            check_pair(host, firmware(), paths=1)
        for names in (NAMES[:-1], [*NAMES, 'other'], NAMES[1:]+['other']):
            with self.assertRaisesRegex(ValueError, 'Unexpected firmware interface'):
                firmware(names)

    def test_static_history_and_mixed_packages(self):
        for count, names in ((15, audit.LEGACY_BRIDGE), (16, audit.BRIDGE)):
            host = section(b'legacy').host_bridge([('bf_flight.dll', names)], [])
            self.assertIn(f'{count} named firmware calls, direct import', check_pair(host, firmware(names)))
            for other in (audit.LEGACY_BRIDGE, audit.BRIDGE, audit.OPTIONAL_BRIDGE):
                if names != other:
                    with self.assertRaisesRegex(ValueError, 'exports'):
                        check_pair(host, firmware(other))

    def test_no_ambiguous_binding_or_alternative_host_export(self):
        old = [('bf_flight.dll', audit.BRIDGE)]
        new = [('bf_flight.dll', set(NAMES))]
        for data, direct, delay in ((stamp(), old, []), (stamp(), new, []), (stamp(), [], new),
                                    (stamp(), [], old), (b'old', old, old), (b'old', old*2, []),
                                    (b'old', [], []), (b'old', new, [])):
            with self.assertRaises(ValueError):
                section(data).host_bridge(direct, delay)
        pe = section(stamp())
        pe.exports = lambda: {'kiln_init', 'probe'}
        with self.assertRaisesRegex(ValueError, 'host export'):
            pe.host_bridge([], [])


class Tables(unittest.TestCase):
    def test_ordinary_and_delay_controller_descriptors(self):
        for delay in (False, True):
            width = 32 if delay else 20
            library = b'BF_FLIGHT.DLL\0'
            name = 0x1000 + 2*width
            thunk = name + len(library)
            entry = (struct.pack('<8I', 1, name, 0, 0, thunk, 0, 0, 0) if delay else
                     struct.pack('<5I', thunk, 0, 0, name, 0))
            table = entry + bytes(width) + library + struct.pack('<2Q', thunk+16, 0) + b'\0\0bf_abi\0'
            pe = section(table)
            pe.table = lambda i: (0x1000, 2*width) if i == (13 if delay else 1) else (0, 0)
            self.assertEqual(list(pe.imports(delay)), [('bf_flight.dll', {'bf_abi'})])
            self.assertEqual(list(pe.imports(not delay)), [])

    def exports(self, labels=('a', 'b'), slots=2, indices=(0, 1), targets=(0x1028, 0x1029)):
        # Export directory at RVA 0x1000, two function, name and ordinal entries.
        header = bytes(20) + struct.pack('<5I', slots, 2, 0x1028, 0x1030, 0x1038)
        tables = struct.pack('<4I2H', *targets, 0x103c, 0x103e, *indices)
        data = header + tables + ('\0'.join(labels)+'\0').encode('ascii')
        pe = section(data)
        pe.table = lambda index: (0x1000, 40)
        return audit.Image.exports(pe)

    def test_export_slots_names_and_forwarders(self):
        self.assertEqual(self.exports(), {'a', 'b'})
        for bad in (dict(slots=3), dict(indices=(1, 1)), dict(indices=(0, 2)),
                    dict(labels=('a', 'a')), dict(labels=('b', 'a')),
                    dict(targets=(0, 0x1029)), dict(targets=(0x1001, 0x1029)),
                    dict(targets=(0x9999, 0x1029))):
            with self.subTest(options=bad), self.assertRaises(ValueError):
                self.exports(**bad)

    def test_named_imports_only_once(self):
        for second in (0x1021, 0x1018, 1 << 63):
            data = struct.pack('<3Q', 0x1018, second, 0) + b'\0\0bf_abi\0\0\0bf_open\0'
            if second == 0x1021:
                self.assertEqual(section(data).bridge_symbols(0x1000), {'bf_abi', 'bf_open'})
            else:
                with self.assertRaises(ValueError):
                    section(data).bridge_symbols(0x1000)


if __name__ == '__main__':
    unittest.main()
