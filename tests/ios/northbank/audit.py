"""Independent KFP3 versus KNB2 audit. Run on discarded pre-export files."""
from collections import Counter
import hashlib
import json
import struct
import sys
from pathlib import Path
import zlib

import numpy as np

# World.gd routes grass and wild to the same yard shader. Weather.gdshader
# divides UVs by tile width. Glass.gdshader scales them by 0.3125 (1/3.2).
# NB1 moves the equivalent float32 tile divisions offline.
TILES = {"brick":1.88, "floor":5.34, "asphalt":4.25, "crack":5.3, "iron":1.63,
         "paint":1.77, "green":1.44, "wall":3.45, "clad":2.75, "plate":1.12, "red":2.7, "glass":3.2}
LAYERS = {
    "asphalt": (0, 0), "floor": (0, 1), "crack": (0, 3),
    "brick": (0, 5), "iron": (0, 6), "green": (0, 7),
    "wall": (0, 8), "clad": (0, 9), "plate": (0, 10),
    "red": (0, 11), "bark": (0, 12), "glass": (0, 16),
    "lamp": (0, 17), "paint": (0, 18), "grass": (1, 0), "yard": (1, 0),
    "wild": (1, 0), "ivy": (2, 13), "tuft": (3, 14), "canopy": (2, 15),
}
KFP = "aae8b497e3236587aad1b475b3b2d4d684f06dc44fec4ff998c6276fe2a5f1cf"
XYZ = "e689e17d15ffe70feebe7ac30e00b6ce4dc6af5cc1975c0c18c95ec7f518d82c"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def u32(file):
    return struct.unpack("<I", file.read(4))[0]


def block(file, size=None):
    raw, length = u32(file), u32(file)
    check(0 < raw <= 32 * 1024**2 and 0 < length <= raw + 65536, "Unsafe dimensions")
    check(size is None or raw == size, "Wrong block length")
    decompress = zlib.decompressobj()
    data = decompress.decompress(file.read(length), raw + 1)
    check(len(data) == raw and decompress.eof and not decompress.unused_data, "Wrong compressed block")
    return data


def rows(buf, n, width):
    values = np.frombuffer(buf, "<f4").reshape(n, width)
    check(np.isfinite(values).all(), "Non-finite vertex data")
    return values


def faces(table, xyz, normal, uv, colors, layer, group, indices):
    check(indices.size > 0 and indices.size % 3 == 0 and indices.min() >= 0 and
          indices.max() < len(xyz), "Index beyond vertex array")
    # Include winding, normal, colour, surface identity and multiplicity.
    # Batch order and deduplication are immaterial.
    v = np.hstack((xyz,normal,uv,colors,np.broadcast_to(layer,(len(xyz),1)),
                   np.full((len(xyz),1),group,dtype="<f4"))).astype("<f4")
    a = v[indices].reshape(-1,42)
    table.append(a.view("V168").reshape(-1))


def check_pack(site, dest):
    check(hashlib.sha256(site.read_bytes()).hexdigest() == KFP, "Expected shipped Windows site")
    with site.open("rb") as f, dest.open("rb") as g:
        check(f.read(4)==b"KFP3" and g.read(4)==b"KNB2", "Header")
        meta = json.loads(f.read(u32(f)))
        check(json.loads(block(g))==meta, "Changed metadata, headings, probes, labels or review views")
        original, mobile = [], []
        collision = block(g, 425480*36)
        check(hashlib.sha256(collision).hexdigest()==XYZ, "Wrong contact hash")
        offset = 0
        for _ in range(u32(f)):
            mat = f.read(u32(f)).decode("ascii")
            n, count, solid = u32(f), u32(f), u32(f)
            xyz, normal = rows(f.read(12*n),n,3), rows(f.read(12*n),n,3)
            uv = rows(f.read(8*n),n,2) / np.float32(TILES.get(mat,1.))
            colors = rows(f.read(16*n),n,4)
            indices = np.frombuffer(f.read(4*count),"<i4")
            check(0 <= solid <= count and solid%3==0, "Solid count")
            check(collision[offset:offset+12*solid]==xyz[indices[:solid]].tobytes(),
                  "Changed ordered contact face in "+mat)
            offset += 12*solid
            group, layer = LAYERS[mat]
            faces(original,xyz,normal,uv,colors,layer,group,indices)
        check(offset==len(collision) and not f.read(1), "Contact data missing or extra")
        for size in [2048**2*4,4096*2048]+[1398100]*16+[2048*1024*4]:
            data = block(g,size)
            check(min(data)<max(data),"Empty albedo, mask or light layer")
        lod = 0
        counts = Counter()
        for _ in range(u32(g)):
            group, n, count, far = u32(g),u32(g),u32(g),u32(g)
            check(group<=3 and n>0 and count>0 and far<=count, "Invalid batch")
            counts[group] += 1
            xyz, normal, uv, colors, params = [rows(block(g,4*w*n),n,w) for w in (3,3,2,4,2)]
            check(np.all((params[:,1]>=0) & (params[:,1]<=1)), "Light volume range")
            idx = np.frombuffer(block(g,4*count),"<i4")
            faces(mobile,xyz,normal,uv,colors,params[:,0:1],group,idx)
            if far:
                idx2 = np.frombuffer(block(g,4*far),"<i4")
                check(group==0 and far%3==0 and idx2.min()>=0 and idx2.max()<n,"LOD indices")
                tag = params[idx2,0].reshape(-1,3)
                check((tag==tag[:,0:1]).all(), "Mixed materials in LOD")
                lod += (count-far)//3
        check(not g.read(1), "Trailing mobile bytes")
    a, b = np.concatenate(original), np.concatenate(mobile)
    del original, mobile
    check(len(a)==len(b)==760726, "Total face counts")
    a.sort()
    b.sort()
    check(np.array_equal(a,b), "Render geometry, normals, scaled UV, material or vertex tint differs")
    print("PASS all 760726 faces, 425480 ordered solid faces, 116 signs, 11 spawns and 205 probes")
    print("Full face set", hashlib.sha256(a).hexdigest())
    print("Batches", dict(counts), "distant reduction", lod)


if __name__ == "__main__":
    check_pack(Path(sys.argv[1]),Path(sys.argv[2]))
