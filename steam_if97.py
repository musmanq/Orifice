"""
Pure-Python steam properties (no NumPy / SciPy) for the Orifice Calculator.

Implements IAPWS-IF97:
  - Region 2 (superheated / saturated vapour) basic equation
  - Saturation line (Tsat <-> Psat)
and IAPWS-2008 viscosity (without the negligible critical enhancement).

Valid range: 0.000611 MPa <= P <= 16.5 MPa and T up to 800 C, in the
vapour region (T >= Tsat, and on/right of the Region 2/3 boundary line).
"""
from math import log, exp

R = 0.461526          # kJ/kg/K
TC = 647.096          # K
RHOC = 322.0          # kg/m3

_J0 = [0, 1, -5, -4, -3, -2, -1, 2, 3]
_N0 = [-0.96927686500217E+01, 0.10086655968018E+02, -0.56087911283020E-02,
       0.71452738081455E-01, -0.40710498223928E+00, 0.14240819171444E+01,
       -0.43839511319450E+01, -0.28408632460772E+00, 0.21268463753307E-01]

_LI = [1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 5, 6, 6, 6, 7, 7,
       7, 8, 8, 9, 10, 10, 10, 16, 16, 18, 20, 20, 20, 21, 22, 23, 24, 24, 24]
_LJ = [0, 1, 2, 3, 6, 1, 2, 4, 7, 36, 0, 1, 3, 6, 35, 1, 2, 3, 7, 3, 16, 35,
       0, 11, 25, 8, 36, 13, 4, 10, 14, 29, 50, 57, 20, 35, 48, 21, 53, 39,
       26, 40, 58]
_NR = [-0.0017731742473212999, -0.017834862292357999, -0.045996013696365003,
       -0.057581259083432, -0.050325278727930002, -3.3032641670203e-05,
       -0.00018948987516315, -0.0039392777243355001, -0.043797295650572998,
       -2.6674547914087001e-05, 2.0481737692308999e-08, 4.3870667284435001e-07,
       -3.2277677238570002e-05, -0.0015033924542148, -0.040668253562648998,
       -7.8847309559367001e-10, 1.2790717852285001e-08, 4.8225372718507002e-07,
       2.2922076337661001e-06, -1.6714766451061001e-11, -0.0021171472321354998,
       -23.895741934103999, -5.9059564324270004e-18, -1.2621808899101e-06,
       -0.038946842435739003, 1.1256211360459e-11, -8.2311340897998004,
       1.9809712802088e-08, 1.0406965210174e-19, -1.0234747095929e-13,
       -1.0018179379511e-09, -8.0882908646984998e-11, 0.10693031879409,
       -0.33662250574170999, 8.9185845355420999e-25, 3.0629316876231997e-13,
       -4.2002467698208001e-06, -5.9056029685639003e-26, 3.7826947613457002e-06,
       -1.2768608934681e-15, 7.3087610595061e-29, 5.5414715350778001e-17,
       -9.4369707241209998e-07]

_NS = (0, 0.11670521452767E+04, -0.72421316703206E+06, -0.17073846940092E+02,
       0.12020824702470E+05, -0.32325550322333E+07, 0.14915108613530E+02,
       -0.48232657361591E+04, 0.40511340542057E+06, -0.23855557567849E+00,
       0.65017534844798E+03)


def psat(T):
    """Saturation pressure [MPa] from temperature [K]."""
    if T < 273.15 or T > TC:
        raise ValueError("Temperature outside saturation-line range.")
    n = _NS
    th = T + n[9] / (T - n[10])
    A = th**2 + n[1] * th + n[2]
    B = n[3] * th**2 + n[4] * th + n[5]
    C = n[6] * th**2 + n[7] * th + n[8]
    return (2 * C / (-B + (B * B - 4 * A * C) ** 0.5)) ** 4


def tsat(P):
    """Saturation temperature [K] from pressure [MPa]."""
    if P < 611.212677e-6 or P > 22.064:
        raise ValueError("Pressure outside saturation-line range "
                         "(0.0006 - 22 MPa abs).")
    n = _NS
    b = P ** 0.25
    E = b * b + n[3] * b + n[6]
    F = n[1] * b * b + n[4] * b + n[7]
    G = n[2] * b * b + n[5] * b + n[8]
    D = 2 * G / (-F - (F * F - 4 * E * G) ** 0.5)
    return (n[10] + D - ((n[10] + D) ** 2 - 4 * (n[9] + n[10] * D)) ** 0.5) / 2


def p23(T):
    """Region 2/3 boundary pressure [MPa] for T >= 623.15 K."""
    return 0.34805185628969e3 - 0.11671859879975e1 * T + 0.10192970039326e-2 * T * T


def region2(T, P):
    """Return (v [m3/kg], w [m/s]) for steam at T [K], P [MPa]."""
    Tr = 540.0 / T
    Pr = P
    got = sum(n * j * Tr ** (j - 1) for n, j in zip(_N0, _J0))
    gott = sum(n * j * (j - 1) * Tr ** (j - 2) for n, j in zip(_N0, _J0))
    x = Tr - 0.5
    grp = grpp = grt = grtt = grpt = 0.0
    for n, i, j in zip(_NR, _LI, _LJ):
        pi_ = Pr ** (i - 1)
        grp += n * i * pi_ * x ** j
        grpp += n * i * (i - 1) * Pr ** (i - 2) * x ** j
        grt += n * j * Pr ** i * x ** (j - 1)
        grtt += n * j * (j - 1) * Pr ** i * x ** (j - 2)
        grpt += n * i * j * pi_ * x ** (j - 1)
    gop = 1.0 / Pr
    v = Pr * (gop + grp) * R * T / P / 1000.0
    w = (R * T * 1000 * (1 + 2 * Pr * grp + Pr**2 * grp**2)
         / (1 - Pr**2 * grpp + (1 + Pr * grp - Tr * Pr * grpt) ** 2
            / Tr**2 / (gott + grtt))) ** 0.5
    return v, w


def viscosity(rho, T):
    """Dynamic viscosity [Pa.s] (IAPWS 2008, no critical enhancement)."""
    Tr = T / TC
    Dr = rho / RHOC
    H = [1.67752, 2.20462, 0.6366564, -0.241605]
    mu0 = 100 * Tr ** 0.5 / sum(h / Tr ** i for i, h in enumerate(H))
    li = [0, 1, 2, 3, 0, 1, 2, 3, 5, 0, 1, 2, 3, 4, 0, 1, 0, 3, 4, 3, 5]
    lj = [0, 0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 4, 4, 5, 6, 6]
    Hij = [0.520094, 0.850895e-1, -0.108374e1, -0.289555, 0.222531, 0.999115,
           0.188797e1, 0.126613e1, 0.120573, -0.281378, -0.906851, -0.772479,
           -0.489837, -0.257040, 0.161913, 0.257399, -0.325372e-1, 0.698452e-1,
           0.872102e-2, -0.435673e-2, -0.593264e-3]
    mu1 = exp(Dr * sum((1 / Tr - 1) ** i * h * (Dr - 1) ** j
                       for i, j, h in zip(li, lj, Hij)))
    return mu0 * mu1 * 1e-6


def steam_state(p_abs_bar, t_c=None, saturated=False):
    """
    Properties of steam at absolute pressure [bar] and temperature [C].
    If saturated=True the temperature is taken as Tsat(P).
    Returns dict: rho [kg/m3], mu [Pa.s], kappa [-], t_c [C], tsat_c [C].
    """
    P = p_abs_bar / 10.0
    if P > 16.5:
        raise ValueError("Pressure above 165 bar(a) is not supported.")
    ts = tsat(P)
    if saturated:
        T = ts
    else:
        T = t_c + 273.15
        if T < ts - 0.01:
            raise ValueError(
                f"{t_c:.1f} °C is below saturation temperature "
                f"({ts - 273.15:.1f} °C) at {p_abs_bar:.2f} bar(a): not steam.")
        T = max(T, ts)
    if T > 1073.15:
        raise ValueError("Temperature above 800 °C is not supported.")
    if T > 623.15 and P > p23(T):
        raise ValueError("State is outside the supported steam region "
                         "(high pressure / temperature).")
    v, w = region2(T, P)
    rho = 1.0 / v
    return {
        "rho": rho,
        "mu": viscosity(rho, T),
        "kappa": w * w * rho / (P * 1e6),
        "t_c": T - 273.15,
        "tsat_c": ts - 273.15,
    }
