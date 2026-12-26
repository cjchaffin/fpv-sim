"""Audit a read-only Kiln Win64 folder without running or loading any game code."""
import argparse
import configparser
import hashlib
import mmap
from pathlib import Path
import re
import stat
import struct
import sys


# Reviewed Windows dependencies, including the API contracts used by this build.
# A new runtime dependency needs review even if it exists on the build machine.
WINDOWS = {name+'.dll' for name in """
advapi32 avrt bcrypt combase crypt32 dinput8 dwmapi dwrite dxgi gdi32 hid imm32
iphlpapi kernel32 msvcrt ntdll ole32 oleaut32 shcore shell32 shlwapi
uiautomationcore user32 winmm ws2_32 wsock32
api-ms-win-core-processthreads-l1-1-0 api-ms-win-core-registry-l1-1-0
api-ms-win-core-synch-l1-2-0 api-ms-win-core-winrt-string-l1-1-0
api-ms-win-security-base-l1-1-0 api-ms-win-security-lsalookup-l2-1-0
""".split()}
WINDOWS.update('api-ms-win-crt-'+part+'-l1-1-0.dll' for part in
               'convert environment filesystem heap locale math private runtime stdio string time utility'.split())
LEGACY_BRIDGE = {'bf_'+name for name in """
abi apply arm_reason close configurator get_settings last_error open osd
port preview render reset step version
""".split()}
BRIDGE = LEGACY_BRIDGE | {'bf_step_mode'}
OPTIONAL_BRIDGE = BRIDGE | {'bf_can_reload', 'bf_shutdown'}
# ControllerModule.hpp stores a NUL-delimited record in the host itself.
STAMP_TAG = b'KILN.BRIDGE.'
STAMP_HEADER = STAMP_TAG + b'1\0bf_flight.dll\0'
STAMP_NAMES = b'\0'.join(name.encode('ascii') for name in sorted(OPTIONAL_BRIDGE)) + b'\0\0'
NATIVE = ('Kiln.exe', 'kiln.dll', 'bf_flight.dll')
# Exact release App ZIP and corresponding exported BuildInfo.gdc. Compressed
# bytecode is compared as data, without an interpreter or external decoder.
APP_PAIRS = {
    ('1a195c4cd198af3a50afb1fbe86d3aac9f713351256543dbdf65b55c486e1c6f',
     'e836a1351291c0e70635fbc0d865367bb83f30a0a151862d69b7c795d4e102c3'),
    # Both public checkout builds, with LF upstream text and a regenerated worker.
    ('f1cb6f039bc3f819d0f8b2c65fc11b2b277acb66c50688540bcbe4aa07d41289',
     '707b4a586d6a284fbb53a852eeb71e08f426e8edf4925dfe0ce21a2b11ce74ad'),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def regular(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    require(kind(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            f'Expected a local plain {"folder" if directory else "file"} for {path.name}')
    return info.st_size


class Image:
    """Little-endian PE32+ data directory reader for the release binaries."""
    def __init__(self, data, name):
        self.data = data
        self.name = name
        pe, = self.unpack('I', 60)
        signature, machine, count, optional, flags = self.unpack('4sHH12xHH', pe)
        require(data[:2] == b'MZ' and signature == b'PE\0\0' and machine == 0x8664
                and 0 < count <= 96 and bool(flags & 0x2000) == name.endswith('.dll'),
                f'{name} is not the expected Win64 image')
        header = pe+24
        magic, dirs = self.unpack('H106xI', header)
        require(magic == 0x20b and 14 <= dirs <= 16 and optional >= 112+dirs*8, 'Invalid PE32+ header')
        self.directory = header+112
        self.sections = []
        for i in range(count):
            title, mapped, rva, size, offset, flags = self.unpack('8sIIII12xI', header+optional+40*i)
            require(offset+size <= len(data), 'Section outside image')
            self.sections.append((rva, size, offset, title.rstrip(b'\0'), mapped, flags))

    def unpack(self, fmt, pos):
        return struct.unpack_from('<'+fmt, self.data, pos)

    def file_offset(self, address, length=1):
        for rva, size, offset, *_ in self.sections:
            if rva <= address and address+length <= rva+size:
                return address-rva+offset
        raise ValueError(f'{self.name} directory references unmapped data')

    def table(self, index):
        address, size = self.unpack('II', self.directory+index*8)
        require(bool(address) == bool(size), 'Incomplete PE directory')
        return address, size

    def text(self, address):
        pos = self.file_offset(address)
        end = self.data.find(b'\0', pos, pos+512)
        require(end > pos, 'Missing PE name')
        self.file_offset(address, end-pos+1)
        return self.data[pos:end].decode('ascii')

    def bridge_symbols(self, thunk):
        names = set()
        for i in range(256):
            pointer, = self.unpack('Q', self.file_offset(thunk+8*i, 8))
            if not pointer:
                return names
            require(pointer < (1 << 63), 'Ordinal firmware import requires ABI review')
            name = self.text(pointer+2)  # skip hint
            require(name not in names, 'Repeated firmware import')
            names.add(name)
        raise ValueError('Unterminated firmware import table')

    def imports(self, delay):
        address, size = self.table(13 if delay else 1)
        if not address:
            return
        width = 32 if delay else 20
        for i in range(min(size//width, 256)):
            fields = self.unpack('8I' if delay else '5I', self.file_offset(address+i*width, width))
            if not any(fields):
                return
            if delay:
                require(fields[0] == 1, 'Expected RVA-based Win64 delay descriptor')
                library, thunk = fields[1], fields[4]
            else:
                library, thunk = fields[3], fields[0] or fields[4]
            name = self.text(library).lower()
            require(re.fullmatch(r'[a-z0-9_.-]+\.dll', name), 'Path or invalid name in import table')
            yield name, self.bridge_symbols(thunk) if name == 'bf_flight.dll' else set()
        raise ValueError('Unterminated PE import table')

    def exports(self):
        start, size = self.table(0)
        require(size >= 40, 'Missing DLL exports')
        slots, count, funcs, names, ids = self.unpack('5I', self.file_offset(start, 40)+20)
        require(0 < count == slots <= 512, 'Unexpected DLL export count or unnamed export')
        symbols, indices = [], set()
        for i in range(count):
            index, = self.unpack('H', self.file_offset(ids+2*i, 2))
            require(index < slots and index not in indices, 'Invalid or repeated export index')
            indices.add(index)
            target, = self.unpack('I', self.file_offset(funcs+4*index, 4))
            require(target and not start <= target < start+size, 'Forwarded or missing DLL export')
            self.file_offset(target)
            addr, = self.unpack('I', self.file_offset(names+4*i, 4))
            symbols.append(self.text(addr))
        require(symbols == sorted(set(symbols)), 'Repeated or unordered DLL export name')
        return set(symbols)

    def controller_pin(self):
        """Return the exact opt-in controller digest, or None for a static host."""
        start = self.data.find(STAMP_TAG)
        if start < 0:
            return None
        require(self.data.find(STAMP_TAG, start+1) < 0, 'Multiple controller stamps')
        digest_at = start + len(STAMP_HEADER)
        end = digest_at + 65 + len(STAMP_NAMES)
        # The entire record must be mapped from one initialized, read-only
        # data section. Do not accept PE padding, overlays or writable copies.
        sections = [(size, offset, title, mapped, flags)
                    for _, size, offset, title, mapped, flags in self.sections
                    if size and offset < end and start < offset+size]
        require(len(sections) == 1, 'Controller stamp outside a single section')
        size, offset, title, mapped, flags = sections[0]
        # IMAGE_SCN_MEM_READ | IMAGE_SCN_CNT_INITIALIZED_DATA, no write or execute.
        require(title == b'.rdata' and (flags & 0xe0000040) == 0x40000040
                and offset <= start and end <= offset + min(size, mapped),
                'Controller stamp requires mapped read-only .rdata')
        digest = self.data[digest_at:digest_at+64]
        require(self.data[start:digest_at] == STAMP_HEADER, 'Unexpected controller stamp header')
        require(re.fullmatch(rb'[0-9a-f]{64}', digest) and self.data[digest_at+64] == 0,
                'Invalid controller SHA-256 stamp')
        require(self.data[digest_at+65:end] == STAMP_NAMES, 'Unexpected controller stamp symbols')
        return digest.decode('ascii')

    def host_bridge(self, direct, delay):
        require(self.exports() == {'kiln_init'}, 'Unexpected host export')
        require(not any(name == 'bf_flight.dll' for name, _ in delay), 'Delay-loaded firmware import')
        requests = [s for name, s in direct if name == 'bf_flight.dll']
        pin = self.controller_pin()
        if pin is not None:
            require(not requests, 'Stamped host must not import firmware directly')
            return OPTIONAL_BRIDGE, pin
        require(len(requests) == 1 and requests[0] in (BRIDGE, LEGACY_BRIDGE),
                'Expected a reviewed static firmware interface or a controller stamp')
        return requests[0], None

    def firmware_bridge(self):
        names = self.exports()
        require(names in (OPTIONAL_BRIDGE, BRIDGE, LEGACY_BRIDGE), 'Unexpected firmware interface')
        digest = hashlib.sha256(self.data).hexdigest() if names == OPTIONAL_BRIDGE else None
        return names, digest

    def diagnostics(self):
        # These references do not add modules to the loader's dependency list.
        paths = 0
        for _, size, offset, title, *_ in self.sections:
            if title == b'.rdata':
                pattern = rb'\b[a-zA-Z]:[\\/][^\x00\r\n]{1,512}\.(?:hpp|h|cpp|c|cc|pdb)\0'
                paths += sum(1 for _ in re.compile(pattern, re.I).finditer(self.data, offset, offset+size))
        address, size = self.table(6)
        require(size % 28 == 0 and size <= 28*128, 'Invalid debug directory')
        pdb = 0
        for i in range(0, size, 28):
            kind, length, _, pos = self.unpack('4I', self.file_offset(address+i, 28)+12)
            if kind == 2:
                require(pos+length <= len(self.data), 'Invalid CodeView data')
                header = {b'RSDS': 24, b'NB10': 16}.get(self.data[pos:pos+4])
                if header and length > header and self.data[pos+header]:
                    pdb += 1
        return paths, pdb


def native(path):
    require(0 < regular(path) <= 256 << 20, 'Unexpected image size')
    with path.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        pe = Image(data, path.name)
        allowed = WINDOWS | ({'bf_flight.dll'} if path.name == 'kiln.dll' else set())
        direct, delay = list(pe.imports(False)), list(pe.imports(True))
        for name, _ in direct+delay:
            require(name in allowed, f'{path.name} imports unreviewed module {name}')
        require(direct, 'Missing regular imports')
        bridge = None
        if path.name == 'kiln.dll':
            bridge = pe.host_bridge(direct, delay)
        if path.name == 'bf_flight.dll':
            bridge = pe.firmware_bridge()
        paths, pdb = pe.diagnostics()
        print(f'{path.name} | {len(set(n for n, _ in direct))} direct, {len(delay)} delay descriptors, '
              f'{paths} source/symbol literals, {pdb} CodeView filenames')
        return {name for name, _ in direct+delay} & WINDOWS, paths+pdb, bridge


def resources(root):
    # Read the declarations from the release pack itself. PackageAudit.py
    # separately checks all resource checksums, notices and asset provenance.
    pack = root/'Kiln.pck'
    length = regular(pack)
    with pack.open('rb') as f:
        header = struct.unpack('<4s5I2Q', f.read(40))
        base, index = header[-2:]
        require(header[:-1] == (b'GDPC', 4, 4, 8, 0, 2, 112) and base < index < length,
                'Expected a separate Godot 4.8 release pack')
        f.seek(index)
        count, = struct.unpack('<I', f.read(4))
        require(0 < count <= 2048, 'Unexpected resource count')
        entries = {}
        for _ in range(count):
            n, = struct.unpack('<I', f.read(4))
            require(0 < n <= 1024 and n % 4 == 0, 'Unexpected PCK filename')
            key = f.read(n).rstrip(b'\0').decode('ascii')
            offset, size, flags = struct.unpack('<QQ16xI', f.read(36))
            require(key not in entries and 0 < size and base+offset+size <= index and not flags,
                    'Duplicate or unreadable PCK entry')
            entries[key] = (base+offset, size)

        def read(key):
            require(key in entries, f'Missing packed declaration {key}')
            pos, size = entries[key]
            require(size <= 16384, f'Oversized declaration {key}')
            f.seek(pos)
            return f.read(size)

        require(read('.godot/extension_list.cfg').splitlines() == [b'res://kiln.gdextension'],
                'Unexpected extension list')
        declaration = configparser.ConfigParser(interpolation=None)
        declaration.read_string(read('kiln.gdextension').decode('utf8'))
        require(set(declaration.sections()) == {'configuration', 'libraries'}
                and declaration.get('configuration', 'entry_symbol', fallback='') == '"kiln_init"'
                and dict(declaration['libraries']) == {'windows.x86_64': '"res://bin/kiln.dll"'},
                'Unexpected native extension declaration')
        require(b'res://Main.tscn' in read('project.binary'), 'Missing main scene declaration')
        for key in ('Main.tscn', 'Main.gd', 'BuildInfo.gd', 'Tuning.gd', 'LocalApp.gd'):
            links = re.findall(rb'^path="res://([^"]+)"', read(key+'.remap'), re.M)
            require(len(links) == 1 and links[0].decode() in entries, 'Missing remap for '+key)
            if key.endswith('.gd'):
                require(links[0] == (key+'c').encode(), 'Unexpected script remap for '+key)
        for key in ('Northbank.site', 'Northbank-ground.site', 'Northbank-light.site', 'Northbank-canopy.png.import'):
            require(key in entries, 'Missing '+key)
        archive = root/'Betaflight-App.zip'
        require(0 < regular(archive) <= 32 << 20, 'Unexpected App ZIP size')
        pair = (hashlib.sha256(archive.read_bytes()).hexdigest(), hashlib.sha256(read('BuildInfo.gdc')).hexdigest())
        require(pair in APP_PAIRS, 'Unreviewed App ZIP or compiled companion declaration')
    print('Pack | main scene, terrain, extension and companion declaration pair present')


def check(root, strict=False):
    regular(root, directory=True)
    modules = {p.name for p in root.iterdir() if p.suffix.lower() in ('.exe', '.dll', '.pck')}
    require(modules == set(NATIVE) | {'Kiln.pck'} and not (root/'bin').exists(),
            'Missing or extra engine, library, pack or competing bin folder')
    windows = set()
    literals = 0
    interfaces = {}
    for name in NATIVE:
        dependencies, count, interfaces[name] = native(root/name)
        windows.update(dependencies)
        literals += count
    bridge, pin = interfaces['kiln.dll']
    exports, digest = interfaces['bf_flight.dll']
    require(bridge == exports, 'Firmware exports do not match host')
    require(pin == digest, 'Firmware SHA-256 does not match host stamp')
    resources(root)
    print('Windows contracts and DLLs |', ', '.join(sorted(windows)))
    if literals:
        print('Review source/symbol text separately from declared load dependencies.')
        require(not strict, 'Source/symbol text found in strict mode')
    binding = 'pinned opt-in' if pin else 'direct import'
    print(f'RUNTIME_CHECK PASS | {len(windows)} Windows names, {len(bridge)} named firmware calls, '
          f'{binding}, static inspection only')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', type=Path, required=True, help='stage or released Kiln folder')
    parser.add_argument('--strict-paths', action='store_true', help='also fail on detected source or symbol path text')
    options = parser.parse_args()
    try:
        check(options.stage, options.strict_paths)
    except (OSError, ValueError, struct.error, configparser.Error) as exc:
        sys.exit(f'RUNTIME_CHECK FAIL | {exc}')
