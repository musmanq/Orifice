"""Orifice plate steam-flow calculation (ISO 5167-2 style). Pure Python."""
import math
from steam_if97 import steam_state

ATM_BAR = 1.01325

PRESSURE_TO_BAR = {"bar": 1.0, "kPa": 0.01, "MPa": 10.0,
                   "kg/cm²": 0.980665, "psi": 0.0689476}
DP_TO_PA = {"mbar": 100.0, "kPa": 1000.0, "bar": 100000.0,
            "mmH2O": 9.80665, "inH2O": 249.0889, "psi": 6894.76}


def discharge_coeff(beta, Re_D, D_mm, taps):
    """Reader-Harris/Gallagher (1998), ISO 5167-2:2003."""
    if taps == "Corner":
        L1 = L2 = 0.0
    elif taps == "Flange":
        L1 = L2 = 25.4 / D_mm
    else:  # D and D/2
        L1, L2 = 1.0, 0.47
    A = (19000.0 * beta / Re_D) ** 0.8
    M2 = 2.0 * L2 / (1.0 - beta)
    C = (0.5961 + 0.0261 * beta**2 - 0.216 * beta**8
         + 0.000521 * (1e6 * beta / Re_D) ** 0.7
         + (0.0188 + 0.0063 * A) * beta**3.5 * (1e6 / Re_D) ** 0.3
         + (0.043 + 0.080 * math.exp(-10 * L1) - 0.123 * math.exp(-7 * L1))
         * (1 - 0.11 * A) * beta**4 / (1 - beta**4)
         - 0.031 * (M2 - 0.8 * M2**1.1) * beta**1.3)
    if D_mm < 71.12:
        C += 0.011 * (0.75 - beta) * (2.8 - D_mm / 25.4)
    return C


def expansibility(beta, p1, p2, kappa):
    tau = p2 / p1
    return 1.0 - (0.351 + 0.256 * beta**4 + 0.93 * beta**8) * (
        1.0 - tau ** (1.0 / kappa))


def calc_steam_flow(D_mm, d_mm, taps, p1_abs_bar, t_c, kappa=None,
                    dp_pa=None, p2_abs_bar=None, saturated=False,
                    fixed_cd=None):
    """Give either dp_pa or p2_abs_bar. kappa=None -> computed from IF97."""
    if d_mm <= 0 or D_mm <= 0:
        raise ValueError("Diameters must be positive.")
    beta = d_mm / D_mm
    if not 0.1 <= beta <= 0.75:
        raise ValueError(f"Beta ratio {beta:.3f} is outside 0.1 - 0.75 "
                         "(ISO 5167 range).")
    if p1_abs_bar <= 0:
        raise ValueError("Upstream absolute pressure must be positive.")

    if dp_pa is None:
        if p2_abs_bar is None:
            raise ValueError("Provide dP or downstream pressure.")
        if p2_abs_bar <= 0:
            raise ValueError("Downstream absolute pressure must be positive.")
        if p2_abs_bar >= p1_abs_bar:
            raise ValueError("P2 must be lower than P1.")
        dp_pa = (p1_abs_bar - p2_abs_bar) * 1e5
    else:
        if dp_pa <= 0:
            raise ValueError("Differential pressure must be positive.")
        p2_abs_bar = p1_abs_bar - dp_pa / 1e5
        if p2_abs_bar <= 0:
            raise ValueError("dP is larger than the upstream pressure.")

    st = steam_state(p1_abs_bar, t_c, saturated)
    rho, mu = st["rho"], st["mu"]
    k_used = kappa if kappa else st["kappa"]
    eps = expansibility(beta, p1_abs_bar, p2_abs_bar, k_used)

    d, D = d_mm / 1000.0, D_mm / 1000.0
    area = math.pi / 4.0 * d**2
    E = 1.0 / math.sqrt(1.0 - beta**4)

    C = fixed_cd if fixed_cd else 0.605
    for _ in range(100):
        qm = C * E * eps * area * math.sqrt(2.0 * dp_pa * rho)
        Re = 4.0 * qm / (math.pi * mu * D)
        if fixed_cd:
            break
        C_new = discharge_coeff(beta, Re, D_mm, taps)
        if abs(C_new - C) < 1e-7:
            C = C_new
            break
        C = C_new
    qm = C * E * eps * area * math.sqrt(2.0 * dp_pa * rho)
    Re = 4.0 * qm / (math.pi * mu * D)

    warnings = []
    if st["t_c"] - st["tsat_c"] < 2:
        warnings.append("Near saturation: wet steam makes the meter over-read.")
    if not fixed_cd and Re < 5000:
        warnings.append("Re_D < 5000: below ISO 5167 limit, result uncertain.")
    if p2_abs_bar / p1_abs_bar < 0.75:
        warnings.append("P2/P1 < 0.75: outside ISO 5167 expansibility range.")

    return {"qm_kg_s": qm, "qm_kg_h": qm * 3600.0, "qm_t_h": qm * 3.6,
            "rho": rho, "mu": mu, "beta": beta, "C": C, "eps": eps,
            "kappa": k_used, "Re": Re, "dp_pa": dp_pa, "p2_abs_bar": p2_abs_bar,
            "t_c": st["t_c"], "tsat_c": st["tsat_c"],
            "velocity": qm / (rho * math.pi / 4.0 * D**2),
            "warnings": warnings}
