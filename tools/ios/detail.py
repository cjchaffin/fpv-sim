"""Northbank render-only index optimizations. No change to the KFP3 contact stream."""
import numpy as np


def weld(rows, indices):
    """Merge only bit-identical vertices, including colour, normal and both UV sets."""
    values = np.ascontiguousarray(np.concatenate(rows, axis=1))
    records = values.view(np.dtype((np.void, values.strides[0]))).reshape(-1)
    _, keep, inverse = np.unique(records, return_index=True, return_inverse=True)
    order = np.argsort(keep)
    first = keep[order]
    remap = np.empty(len(keep), dtype="<i4")
    remap[order] = np.arange(len(order), dtype="<i4")
    to_unique = remap[inverse.reshape(-1)]
    if not np.array_equal(records[first[to_unique]], records):
        raise ValueError("Unsafe vertex weld")
    return [row[first] for row in rows], to_unique[indices], to_unique


# One capped side emitted by tools/site/mesh.py::Site.tube. Caps use distinct
# normals, so a far ring has to reconnect both cap fans as well as its wall.
SIDE = np.array([0, 2, 1, 0, 3, 2, 4, 6, 5, 7, 9, 8])


def distant(xyz, indices):
    """Replace pairs of distant tube panels with their chord. Skip unknown patterns.

    Keep original ring vertices and normals, seams, hard-edged caps and UV endpoints.
    Never omit an object. Sagitta is bounded by 60 mm even on the larger stacks.
    """
    if len(indices) < 12:
        return indices
    windows = np.lib.stride_tricks.sliding_window_view(indices, 12)[::3]
    starts = np.flatnonzero(np.all(windows == windows[:, :1]+SIDE, axis=1))*3
    if len(starts)<4:
        return indices
    b = indices[starts]
    same = np.all(xyz[b[:-1]+4] == xyz[b[1:]+4], axis=1)
    same &= np.all(xyz[b[:-1]+7] == xyz[b[1:]+7], axis=1)
    same &= (np.diff(starts)==12) & (np.diff(b)==10)
    split = np.r_[0, np.flatnonzero(~same)+1, len(b)]
    result = indices.copy()
    keep = np.ones(len(indices), dtype=bool)
    for i, j in zip(split[:-1], split[1:]):
        count = j-i
        if count<8 or count%2:
            continue
        ring = b[i:j]
        following = np.roll(ring,-1)
        if not np.array_equal(xyz[ring+1],xyz[following]) or not np.array_equal(xyz[ring+2],xyz[following+3]):
            continue
        # Compute actual chord errors on every second vertex of both rings,
        # including tapered supports. Do not rely on a presumed circle radius.
        left, right = ring[::2], ring[1::2]
        bottom = (xyz[left]+xyz[right+1])*.5-xyz[right]
        top = (xyz[left+3]+xyz[right+2])*.5-xyz[right+3]
        if max(np.sum(bottom**2,axis=1).max(),np.sum(top**2,axis=1).max())>.06**2:
            continue
        offsets = np.arange(12)
        quads = np.stack((left,right+2,right+1,left,left+3,right+2,
                          left+4,left+6,right+5,left+7,right+9,left+8),axis=1)
        result[starts[i:j:2,None]+offsets]=quads
        keep[starts[i+1:j:2,None]+offsets]=False
    return result[keep]
