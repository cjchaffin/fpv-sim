"""Estimate a relative trend using UIUC APC Sport 8-inch wind-tunnel runs.

Source and limitations in docs/Flight.md. Retain only the two consecutive
(advance ratio, thrust coefficient) pairs around each zero-thrust crossing.
"""

def crossing(a, b):
    (j1, ct1), (j2, ct2) = a, b
    assert ct1 > 0 > ct2 and j2 > j1
    return j1 + ct1 * (j2 - j1) / (ct1 - ct2)


def main():
    low = crossing((0.752, 0.0022), (0.781, -0.0025))    # apcsp_8x5_2694rd_6012.txt
    high = crossing((0.937, 0.0014), (0.967, -0.0051))   # apcsp_8x7_2709rd_6011.txt
    slope = (high - low) / (7/8 - 5/8)
    baseline = 4.3 / 5.1
    at_reference = low + slope * (baseline - 5/8)
    factor = slope * baseline / at_reference
    print(f"J0 at P/D 5/8 {low:.6f}, 7/8 {high:.6f}. Relative slope {factor:.6f}")
    assert round(factor, 2) == 0.65
    held = crossing((0.878, 0.0035), (0.905, -0.0017))    # apcsp_8x6_2701rd_6012.txt
    predicted = low + slope * (6/8 - 5/8)
    print(f"8x6 held out. Observed {held:.6f}, estimated {predicted:.6f}, "
          f"error {100 * (predicted / held - 1):+.2f}%")


if __name__ == "__main__":
    main()
