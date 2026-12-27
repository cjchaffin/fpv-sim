"""Check one SDK's two cold runs of every Gate C scenario. Python 3.10+, stdlib."""
import hashlib, json, math, struct, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROW = struct.Struct("<I4fi24fi10f4iIIi")
STEPS = 3000
FROZEN = [
    "8a49dd11daadb1bf3a47d0a338ad809a961a19e01a8c6b712c36b4c06efdf8d7",
    "3cb518056720d22cd332d902ae40ba8418804c7da559b042198455d9d8f8bde5",
    "0a077b9feef5fb8a4607def74259c5de6a26ee51de01e1bcd2195bf2230e0be7",
]
# Absolute per-channel limits for this short, controlled replay only.
GROUPS = {
    "index_sticks_arm": (0,6,0), "rates_dps": (6,9,0.5),
    "attitude_deg": (9,13,0.1), "accel_mps2": (13,16,0.25),
    "position_m": (16,19,0.02), "velocity_mps": (19,22,0.03),
    "rpm": (22,26,100), "volts": (26,28,0.05), "amps": (28,29,0.5),
    "mah": (29,30,0.02), "cells": (30,31,0), "motor": (31,35,0.003),
    "setpoint_dps": (35,38,0.1), "gyro_dps": (38,41,0.5), "status": (41,48,0)
}

def digest(b):
    return hashlib.sha256(b).hexdigest()

def angle(a,b):
    na, nb = math.hypot(*a), math.hypot(*b)
    if max(abs(na-1),abs(nb-1)) > 0.0001:
        raise ValueError("non-unit attitude")
    if a == b:
        return 0.
    dot = abs(sum(x*y for x,y in zip(a,b))/(na*nb))
    return math.degrees(2*math.acos(min(1.,dot)))

def check(case, one, two):
    ref = (BASE/"windows"/f"case{case}.bin").read_bytes()
    if digest(ref) != FROZEN[case]:
        raise ValueError("modified Windows baseline")
    if any(len(x) != STEPS * ROW.size for x in (ref,one,two)):
        raise ValueError("expected 3000 records of 192 bytes per run")
    peaks = {k:0. for k in GROUPS}
    result = dict(case=case, sha256=[digest(one),digest(two)], repeat_equal=one==two,
                  windows_equal=one==two==ref, first_byte_tick=None, first_repeat_tick=None,
                  first_failure=None, peak=peaks)
    for t in range(STEPS):
        i = t*ROW.size
        exact = ref[i:i+ROW.size]
        first,second = one[i:i+ROW.size],two[i:i+ROW.size]
        if first != second and result["first_repeat_tick"] is None:
            result["first_repeat_tick"] = t
        if not exact == first == second and result["first_byte_tick"] is None:
            result["first_byte_tick"] = t
        a = ROW.unpack(exact)
        for n,row in enumerate((first,second) if first!=second else (first,),1):
            b = ROW.unpack(row)
            if not all(map(math.isfinite,b)):
                raise ValueError(f"run {n}, tick {t} nonfinite")
            for name,(lo,hi,limit) in GROUPS.items():
                if name=="attitude_deg":
                    error=angle(a[lo:hi], b[lo:hi])
                else:
                    error=max(abs(x-y) for x,y in zip(a[lo:hi],b[lo:hi]))
                peaks[name]=max(peaks[name],error)
                if error>limit and result["first_failure"] is None:
                    result["first_failure"]=dict(tick=t,run=n,field=name,reference=a[lo:hi],
                                                 actual=b[lo:hi],error=error,limit=limit)
    result["pass"]=result["repeat_equal"] and result["first_failure"] is None
    return result

if __name__=="__main__":
    if len(sys.argv)!=2:
        sys.exit("python3 -B compare.py SDK_OUTPUT_DIRECTORY")
    folder=Path(sys.argv[1])
    results=[]
    for case in range(3):
        try:
            results.append(check(case,*[(folder/f"case{case}-{n}.bin").read_bytes() for n in (1,2)]))
        except (OSError, ValueError) as exc:
            results.append({"case":case,"pass":False,"error":str(exc)})
    print(json.dumps(results,indent=2,allow_nan=False))
    sys.exit(0 if all(r["pass"] for r in results) else 1)
