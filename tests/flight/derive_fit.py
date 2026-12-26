"""Recreate Flight.hpp Bench5140 knots. No dependencies, file access or web calls.

Manufacturer static measurements reproduced in the Rotorama manual, p. 7 (PDF page 8).
See docs/Flight.md. We deliberately leave the 70% and 90% rows out of this calculation.
"""
from math import pi, sqrt

POINTS = [(0.50, 7.53, 713), (0.60, 10.56, 909), (0.80, 20.30, 1231), (1.00, 33.53, 1436)]
KV, V, D, G, RHO = 1855, 24, 5.1 * 0.0254, 9.80665, 1.225
EFF = 0.965
R = 0.16 * (1 + 0.0039 * (56 - 25))
KT = 60 / (2 * pi * KV)


def main():
    _, amps_max, gf_max = POINTS[-1]
    n_max = KV * (V - R * EFF * amps_max) / 60
    ct = gf_max * G * 0.001 / (RHO * D**4 * n_max**2)
    print(f"CT = {ct:.10f}")
    for command, bus_amps, thrust_gf in POINTS:
        n = sqrt(thrust_gf * G * 0.001 / (ct * RHO * D**4))
        emf = 60 * n / KV
        # Positive solution of Vmotor^2 - emf*Vmotor - R*Pmotor = 0.
        duty = (emf + sqrt(emf**2 + 4 * R * V * EFF * bus_amps)) / (2 * V)
        torque = KT * EFF * bus_amps / duty - 0.000007 * n
        cp = 2 * pi * torque / (RHO * D**5 * n**2)
        print(f"{{{command:.2f}, {duty:.10f}, {n:.6f}, {cp:.10f}}},")


if __name__ == "__main__":
    main()
