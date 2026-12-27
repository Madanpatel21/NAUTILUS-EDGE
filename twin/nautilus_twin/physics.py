"""Physics-based marine diesel engine model (mean-value model, MVM) — twin v2 core.

This replaces the v1 twin's random-walk signals for *engine* quantities with a
first-principles simulation:

  crankshaft:  J * dω/dt = T_indicated - T_propeller - T_friction - T_auxiliary
  propeller:   T_prop = k_prop * ω^2          (fixed-pitch, cubic power law P ∝ n^3)
  indicated:   imep = η_i(λ) * q_f * LHV / V_swept_per_cylinder;  T = imep*V_d/(4π)  [4-stroke]
  air/boost:   first-order turbo lag toward a speed/fuelling-dependent manifold pressure;
               λ (excess air) derates η_i when the smoke limit is approached
  thermal:     lumped coolant+metal ODE, heat rejection ∝ fuel power, cooling
               effectiveness reduced by cooling fouling
  governor:    PI fuel controller tracking a speed demand (telegraph in propulsion
               mode; constant-speed + load torque in genset mode)

Degradation knobs (fault injection): `wear` (η loss + friction rise + oil-pressure
drop), `prop_fouling` (k_prop multiplier), `cooling_fouling` (UA reduction),
`injector_degradation` (extra η/combustion loss).

Output `state()` is a monitoring view (advisory only). Quantities marked
`_proxy` (vibration, oil pressure shape, alternator/current style signals) are
documented empirical proxies — an MVM does not predict vibration. All parameters
are simulator assumptions for a representative medium-speed marine diesel;
they are NOT calibrated to a specific engine. Synthetic ≠ field-validated.
"""
from __future__ import annotations
import math, random
from dataclasses import dataclass

R_AIR = 287.0
LHV = 42.7e6          # J/kg, diesel
FUEL_DENSITY = 840.0  # kg/m3
P_AMB = 101325.0      # Pa
T_AMB = 298.0         # K

@dataclass
class EngineParams:
    rated_rpm: float = 1800.0
    rated_power_kw: float = 450.0
    n_cyl: int = 6
    bmep_rated_bar: float = 16.0      # brake mean effective pressure at rated point
    eta_e_rated: float = 0.40        # brake efficiency at rated point (sizing assumption)
    eta_vol: float = 0.88
    t_im: float = 330.0              # manifold temperature after intercooler (K)

    @property
    def omega_rated(self): return self.rated_rpm * 2 * math.pi / 60.0
    @property
    def v_disp(self):  # total swept volume, from P = bmep * Vd * N/120 (4-stroke)
        return (self.rated_power_kw * 1000.0) * 120.0 / (self.bmep_rated_bar * 1e5 * self.rated_rpm)
    @property
    def torque_rated(self): return self.rated_power_kw * 1000.0 / self.omega_rated
    @property
    def q_rated_mg(self):  # fuel per cylinder per cycle at rated point (mg)
        m_fuel = self.rated_power_kw * 1000.0 / (self.eta_e_rated * LHV)  # kg/s
        cycles_per_s = self.n_cyl * self.rated_rpm / 120.0
        return m_fuel / cycles_per_s * 1e6
    @property
    def k_prop(self):  # propeller torque coef (torque at rated minus friction share)
        return 0.92 * self.torque_rated / self.omega_rated ** 2

class PhysicsEngine:
    """Mean-value marine diesel with governor + propeller/genset load."""

    PROXY_NOTE = "vibration/oil-pressure/current are empirical proxies; core torque, fuel, boost, thermal are physics-integrated"

    def __init__(self, params: EngineParams | None = None, seed=0, mode="propulsion",
                 wear=0.0, prop_fouling=0.0, cooling_fouling=0.0, injector_degradation=0.0,
                 inertia=180.0, coolant_inlet_c=36.0):
        self.p = params or EngineParams()
        self.rng = random.Random(seed)
        self.mode = mode
        self.wear = float(wear); self.prop_fouling = float(prop_fouling)
        self.cooling_fouling = float(cooling_fouling); self.injector_degradation = float(injector_degradation)
        self.J = float(inertia)
        self.coolant_inlet_c = float(coolant_inlet_c)
        self.idle_rpm = 0.32 * self.p.rated_rpm
        # dynamic states (cold start, engine idling)
        self.omega = self.idle_rpm * 2 * math.pi / 60.0
        self.p_im = P_AMB
        self.t_coolant_c = 40.0
        self.t_oil_c = 40.0
        self.engine_on = True
        self.telegraph_pct = 0.0        # propulsion: 0..100 -> idle..rated speed demand
        self.load_kw = 0.0              # genset: electrical load demand
        # governor state
        self.q_f_mg = 0.35 * self.p.q_rated_mg
        self._int_err = 0.0
        # thermal sizing: reject ~28% of rated fuel power at ΔT=49K (85C vs 36C inlet)
        q_reject_rated = 0.28 * (self.p.rated_power_kw * 1000.0 / self.p.eta_e_rated)
        self.ua_nominal = q_reject_rated / 49.0     # W/K
        self.c_th = 600e3                          # J/K lumped coolant+metal
        self.t = 0.0

    # -- commands ------------------------------------------------------------
    def set_telegraph(self, pct: float):
        self.telegraph_pct = max(0.0, min(100.0, float(pct)))
    def set_load_kw(self, kw: float):
        self.load_kw = max(0.0, float(kw))
    def stop_engine(self):
        self.engine_on = False
    def start_engine(self):
        self.engine_on = True

    # -- internal physics (one substep of h seconds) --------------------------
    def _substep(self, h):
        p = self.p
        n_rpm = self.omega * 60.0 / (2 * math.pi)
        n_cmd = self.idle_rpm if self.mode == "propulsion" else 0.833 * p.rated_rpm
        if self.mode == "propulsion":
            n_cmd = self.idle_rpm + (p.rated_rpm - self.idle_rpm) * (self.telegraph_pct / 100.0)
        if not self.engine_on:
            n_cmd = 0.0
        # governor PI on fueling (mg/cycle), feedforward from propeller law
        frac = n_cmd / p.rated_rpm
        if self.mode == "propulsion":
            q_ff = p.q_rated_mg * frac * frac
        else:  # genset: fuel feedforward ~ load fraction (PI trims the rest)
            q_ff = p.q_rated_mg * min(1.35, 0.22 + 0.95 * (self.load_kw / p.rated_power_kw))
        err = n_cmd - n_rpm
        self._int_err += err * h
        self._int_err = max(-4000.0, min(4000.0, self._int_err))
        q_cmd = q_ff + 0.45 * err + 0.02 * self._int_err
        q_max = 1.45 * p.q_rated_mg
        self.q_f_mg = 0.0 if not self.engine_on else max(18.0, min(q_max, q_cmd))
        # air path: turbo lag toward target manifold pressure
        load_factor = (n_rpm / p.rated_rpm) * (self.q_f_mg / p.q_rated_mg) if p.q_rated_mg else 0.0
        pr_target = 1.0 + 1.75 * max(0.0, min(1.3, load_factor)) ** 1.2
        p_target = P_AMB * pr_target
        self.p_im += (p_target - self.p_im) * (h / 1.4)
        # air mass per cylinder-cycle and excess-air factor
        v_cyl = p.v_disp / p.n_cyl
        m_air = p.eta_vol * self.p_im * v_cyl / (R_AIR * p.t_im)
        afr = m_air / (self.q_f_mg * 1e-6) if self.q_f_mg > 0 else 999.0
        lam = afr / 14.5
        eta_i = 0.46 * (1.0 - 0.16 * self.wear) * (1.0 - 0.22 * self.injector_degradation)
        if lam < 1.4:
            eta_i *= 0.82 + 0.18 * (lam / 1.4)
        imep = eta_i * (self.q_f_mg * 1e-6 * LHV) / v_cyl if self.q_f_mg > 0 else 0.0
        t_ind = imep * p.v_disp / (4 * math.pi)
        t_prop = p.k_prop * (1.0 + 0.45 * self.prop_fouling) * self.omega ** 2 if self.mode == "propulsion" else 0.0
        t_fric = p.torque_rated * (0.030 + 0.055 * (self.omega / p.omega_rated)) * (1.0 + 0.9 * self.wear)
        if not self.engine_on:  # compression/pumping braking when stopped (MVM addition)
            t_fric += p.torque_rated * 0.050 * (1.0 + self.omega / p.omega_rated)
        t_aux = (self.load_kw * 1000.0 / self.omega) if (self.mode == "genset" and self.omega > 1) else 0.0
        domega = (t_ind - t_prop - t_fric - t_aux) / self.J
        self.omega = max(0.0, self.omega + domega * h)
        if self.engine_on and self.omega < 1.0:
            self.omega = 1.0
        # fuel flow + thermal
        cycles_per_s = p.n_cyl * max(n_rpm, 0.0) / 120.0
        m_fuel = self.q_f_mg * 1e-6 * cycles_per_s  # kg/s
        fuel_power_w = m_fuel * LHV
        ua = self.ua_nominal * (1.0 - 0.40 * self.cooling_fouling)
        q_reject = 0.30 * fuel_power_w + ua * 0.0  # heat to coolant ∝ fuel power
        q_out = ua * (self.t_coolant_c - self.coolant_inlet_c)
        self.t_coolant_c += (q_reject - q_out) / self.c_th * h
        self.t_coolant_c = max(self.t_coolant_c, self.coolant_inlet_c - 5.0)
        self.t_oil_c += ((self.t_coolant_c + 6.0) - self.t_oil_c) * (h / 120.0)
        self._last = {"lambda": lam, "eta_i": eta_i, "imep_bar": imep / 1e5,
                      "t_ind": t_ind, "t_prop": t_prop, "t_fric": t_fric, "t_aux": t_aux,
                      "m_fuel_kg_s": m_fuel, "n_rpm": n_rpm}
        self.t += h

    def step(self, dt=1.0):
        """Advance dt seconds (internal substeps ≤0.1 s), return monitoring state."""
        remaining = float(dt)
        while remaining > 1e-9:
            h = min(0.1, remaining)
            self._substep(h)
            remaining -= h
        return self.state()

    # -- outputs ---------------------------------------------------------------
    def state(self):
        p = self.p; L = getattr(self, "_last", {"lambda": 0, "m_fuel_kg_s": 0, "t_ind": 0, "t_prop": 0, "t_fric": 0, "t_aux": 0, "imep_bar": 0})
        n_rpm = self.omega * 60.0 / (2 * math.pi)
        shaft_torque = max(0.0, L["t_prop"] + L["t_aux"]) if self.engine_on else 0.0
        shaft_power_kw = shaft_torque * self.omega / 1000.0 if self.engine_on else 0.0
        if self.mode == "genset":
            shaft_power_kw = self.load_kw
        fuel_lph = L["m_fuel_kg_s"] / FUEL_DENSITY * 3.6e6 if self.engine_on else 0.0  # kg/s -> m3/h -> L/h
        sfc = (L["m_fuel_kg_s"] * 3.6e6 / shaft_power_kw) if shaft_power_kw > 5 else None  # kg/s -> g/h (x1000 x3600) / kW
        load_frac = shaft_power_kw / p.rated_power_kw if p.rated_power_kw else 0.0
        # documented proxies (not predicted by the MVM):
        oil_pressure_bar = (5.4 * (max(n_rpm, 0) / p.rated_rpm) ** 0.7 *
                            math.exp(-0.004 * max(0.0, self.t_oil_c - 80.0)) * (1.0 - 0.22 * self.wear)) if self.engine_on else 0.0
        vibration = (1.1 + 1.6 * load_frac + 11.0 * self.wear ** 2 +
                     0.6 * self.prop_fouling) if self.engine_on else 0.0
        return {
            "id": "ME-PHYS-01", "kind": "marine_engine_physics", "mode": self.mode,
            "online": self.engine_on, "t": round(self.t, 1),
            "rpm": round(n_rpm, 1), "temperature_c": round(self.t_coolant_c, 2),
            "oil_temp_c": round(self.t_oil_c, 2), "oil_pressure_bar": round(oil_pressure_bar, 2),
            "pressure_bar": round(oil_pressure_bar, 2),
            "vibration_mm_s": round(vibration, 2), "vibration_proxy": True,
            "boost_pressure_pa": round(self.p_im), "boost_pressure_bar": round(self.p_im / 1e5, 2),
            "shaft_power_kw": round(shaft_power_kw, 1), "torque_nm": round(shaft_torque, 1),
            "fuel_lph": round(fuel_lph, 2), "sfc_g_per_kwh": (round(sfc, 1) if sfc else None),
            "lambda": round(L["lambda"], 2),
            "operating_hours": int(self.t // 3600),
            "wear": round(self.wear, 3), "prop_fouling": round(self.prop_fouling, 3),
            "cooling_fouling": round(self.cooling_fouling, 3),
            "telegraph_pct": self.telegraph_pct if self.mode == "propulsion" else None,
            "load_kw": self.load_kw if self.mode == "genset" else None,
            "proxy_note": self.PROXY_NOTE,
        }

    def to_twin_state(self):
        """Project onto the v1 twin Asset.state() key shape (for bridge/monitor consumers)."""
        s = self.state()
        load_frac = s["shaft_power_kw"] / self.p.rated_power_kw
        alarms = []
        if s["temperature_c"] > 95: alarms.append("TEMP_HIGH")
        if s["vibration_mm_s"] > 7.1: alarms.append("VIB_HIGH")
        return {
            "id": s["id"], "kind": s["kind"], "mode": self.mode, "online": s["online"], "t": s["t"],
            "rpm": s["rpm"], "temperature_c": s["temperature_c"], "vibration_mm_s": s["vibration_mm_s"],
            "pressure_bar": s["pressure_bar"],
            "current_a": round(8 + load_frac * 42 + self.wear * 18, 2),
            "voltage_v": round(24 - load_frac * 1.8 - self.wear * 2.5, 2),
            "fuel_lph": s["fuel_lph"], "flow_lpm": round(40 + load_frac * 80 - self.wear * 15, 1),
            "operating_hours": s["operating_hours"], "wear": s["wear"],
            "health": 0.0, "alarms": alarms,
            "efficiency": {"est_kw_proxy": s["shaft_power_kw"],
                           "est_sfc_g_per_kwh": s["sfc_g_per_kwh"] or 0.0,
                           "label": "physics-model", "proxy_basis": "MVM physics model (synthetic params)"},
        }
