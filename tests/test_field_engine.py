"""5K 정밀 엔진의 빠른 시험(긴 시험은 tools/phase5k_judge.py)."""

import copy

import numpy as np
import pytest

from semifab import spc
from semifab.field.enclosure import exchange_matrix, ring_edges
from semifab.field.gas import HA, SI, FieldGas
from semifab.field.plant import FieldPlant
from semifab.field.thermal import N_PED, FieldThermal
from semifab.furnace.config import MTORR, Config
from semifab.furnace.machine import Furnace
from semifab.radiation import coaxial_disks
from semifab.ui.library import Library
from semifab.ui.session import Session


def test_exchange_matrix_sum_and_total():
    S, A = exchange_matrix(0.15, 0.006, 12)
    assert np.allclose(S.sum(axis=1), A, rtol=1e-12)
    assert np.array_equal(S, S.T) and S.min() >= 0
    assert S[:12, 12:24].sum() == pytest.approx(np.pi * 0.15**2 * coaxial_disks(0.15, 0.15, 0.006), rel=1e-12)
    e = ring_edges(0.15, 12)
    assert e[0] == 0 and e[-1] == pytest.approx(0.15) and np.all(np.diff(e, 2) < 0)


def test_isothermal_stays_isothermal():
    th = FieldThermal(Config(), 883.15)
    th.scale["loss"], th.cap_K = 0.0, 883.15
    for _ in range(100):
        th.advance(0.5, [0.0] * 5, 1.0)
    assert np.abs(th.D - 883.15).max() < 1e-9


def test_energy_balance_with_loading():
    f = Furnace(plant="field")
    th = f.thermal
    s, i, o = th.stored(), th.energy_in, th.energy_loss
    th.set_load([False] * 120)
    th.set_load([True] * 60 + [False] * 60)
    for k in range(400):
        th.advance(0.5, [300.0] * 5, min(1.0, k / 300))
    assert (th.energy_in - i) - (th.energy_loss - o) - (th.stored() - s) == pytest.approx(0.0, abs=3e-3 * (th.energy_in - i))


@pytest.mark.parametrize("load", [120, 40])
def test_atoms_are_conserved(load):
    G = FieldGas(Config())
    on = np.zeros(128, dtype=bool)
    on[: N_PED + load] = True
    G.set_stack(on, None)
    Tg, Ta = np.full(G.V_gap.shape, 883.15), np.full(G.nz, 883.15)
    G.fill(10.0 * MTORR, Tg, Ta)
    n0, film = G.inventory(), 0.0
    for k in range(300):
        G.film_dt = 0.0
        G.step(0.5, (120.0 if k < 200 else 0.0, 0, 0, 0), 0.01, Tg, Ta, Tg[0], 1.0)
        film += G.film_moles * G.film_dt if G.growing else 0.0
    if G.acc["n"]:
        G._species(Tg, Ta, Tg[0])
        film += G.film_moles * G.film_dt
    d = G.totals["in"] + G.totals["leak"] - G.totals["out"] - (G.inventory() - n0)
    assert abs(d @ SI - film) < 1e-12 * (G.totals["in"] @ SI)
    assert abs(d @ HA) < 1e-12 * (G.totals["in"] @ HA)
    assert film > 0


def test_wall_film_survives_wafer_change():
    p = FieldPlant(Config(), 883.15)
    p.gas.wall_film[:] = 6e-6
    p.film_top[N_PED:] = 1e-7
    p.set_load([False] * 120)
    p.set_load([True] * 120)
    assert p.pm_status() == "warn" and not p.film_top[N_PED:].any()
    p.clean_tube()
    assert p.pm_status() == "ok"


def test_default_session_is_lumped_and_unchanged_api():
    s = Session()
    assert s.furnace.field is None and "physics" not in [n["screen"] for n in s.nav()]
    assert "library_lines" not in s.header()


def test_field_session_screens_have_confidence():
    s = Session("field")
    names = [n["screen"] for n in s.nav()]
    assert {"physics", "lab", "spc", "train", "library"} <= set(names)
    for scr in ("physics", "train", "library"):
        for b in s.view(scr)["screen"]["blocks"]:
            if b["type"] == "kv":
                assert all(r["conf"] for r in b["rows"]), (scr, b["title"])
            if b["type"] == "table":
                assert "확신도" in b["columns"], b["id"]


def test_sensor_drift_is_neutral_when_absent_and_real_when_set():
    f = Furnace(warmup_s=0.0)
    assert f.mfc_gain == 1.0 and f.chamber.gauge_gain == 1.0
    f.inject("tc_drift", (2, 5.0))
    a = f.read_tc("profile", 2)
    f.clear("tc_drift")
    assert a - f.read_tc("profile", 2) == pytest.approx(5.0)
    f.inject("mfc_drift", 0.25)
    f.inject("gauge_drift", -0.2)
    assert f.mfc_gain == 1.25 and f.chamber.gauge_gain == pytest.approx(0.8)
    f.clear("mfc_drift")
    f.clear("gauge_drift")
    assert f.mfc_gain == 1.0 and f.chamber.gauge_gain == 1.0


def test_library_hash_chain():
    r = {"sih4_sccm": 120.0, "temperature_C": 610.0, "pressure_mTorr": 250.0, "dep_time_s": 1800.0, "zone_offset_C": [0.0] * 5}
    lib = Library()
    for a in ("save", "submit", "approve"):
        assert lib.do(a, 3, 0.0, 1, r)[0]
    d = lib.export()
    assert Library().restore(copy.deepcopy(d))
    d["audit"][1]["t"] = 99.0
    assert not Library().restore(d)


def test_western_electric_and_ewma():
    assert spc.western_electric([0, 0, 3.1], 0.0, 1.0)[1] == [2]
    d = spc.ewma_time_control([0.9] * 5, 100.0, 1.0, 0.5)
    assert d["rate_est"][-1] - 0.9 == pytest.approx(0.1 * 0.5**5)
