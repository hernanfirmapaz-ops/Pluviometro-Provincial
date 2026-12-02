"""Reglas críticas puras (SDD §3.3, §6.5, §14.3, §22.4) — datos sintéticos de prueba."""
from datetime import date
from decimal import Decimal

import pytest

from app.domain.rain import (MeasurementStatus as S, RainValueError, calendar, check_coherence, parse_mm,
                             summarize, summarize_stations)


@pytest.mark.parametrize("raw,exp", [("12,4", "12.40"), ("12.4", "12.40"), (0, "0.00"), ("0,0", "0.00"), (" 7 ", "7.00")])
def test_parse_mm_acepta_coma_y_punto(raw, exp):
    assert parse_mm(raw) == Decimal(exp)


@pytest.mark.parametrize("raw", ["-1", "abc", "NaN", "inf", "", "1e9", True])
def test_parse_mm_rechaza_invalidos(raw):
    with pytest.raises(RainValueError):
        parse_mm(raw)


def test_coherencia_estado_valor():
    check_coherence(S.RECORDED_ZERO, Decimal(0))
    check_coherence(S.RECORDED_RAIN, Decimal("0.2"))
    for st, mm in [(S.RECORDED_ZERO, Decimal(1)), (S.RECORDED_RAIN, Decimal(0)), (S.MISSING, Decimal(0))]:
        with pytest.raises(RainValueError):
            check_coherence(st, mm)


def test_dia_faltante_no_es_cero():
    days = calendar(date(2026, 12, 1), date(2026, 12, 3),
                    {date(2026, 12, 1): (S.RECORDED_RAIN, Decimal("10")),
                     date(2026, 12, 2): (S.RECORDED_ZERO, Decimal("0"))})
    assert days[2].status == S.MISSING and days[2].mm is None
    s = summarize(days)
    assert (s.days_with_data, s.days_missing, s.days_zero, s.days_with_rain) == (2, 1, 1, 1)
    assert s.total_observed_mm == Decimal("10")
    assert s.mean_per_observed_day_mm == Decimal("5.00")  # 10/2 días con dato, no 10/3
    assert s.label == "Acumulado observado: 10 mm · 2/3 días con dato"


def test_rechazados_no_computan():
    days = calendar(date(2026, 1, 1), date(2026, 1, 2),
                    {date(2026, 1, 1): (S.REJECTED, Decimal("99")), date(2026, 1, 2): (S.RECORDED_RAIN, Decimal("5"))})
    s = summarize(days)
    assert s.total_observed_mm == Decimal("5") and s.days_with_data == 1 and s.days_missing == 0


def test_ejemplo_sdd_82mm_24_de_30():
    rows = {date(2026, 11, d): (S.RECORDED_RAIN if d <= 8 else S.RECORDED_ZERO,
                                Decimal("10.25") if d <= 8 else Decimal(0)) for d in range(1, 25)}
    s = summarize(calendar(date(2026, 11, 1), date(2026, 11, 30), rows))
    assert s.label == "Acumulado observado: 82 mm · 24/30 días con dato"
    assert s.coverage_pct == 80.0


def test_entre_estaciones_no_se_suma():
    r = summarize_stations([Decimal(10), Decimal(20), Decimal(60)])
    assert r == {"n_stations": 3, "mean": 30.0, "median": 20.0, "min": 10.0, "max": 60.0}
    assert "sum" not in r and "total" not in r


def test_database_url_pegada_desde_neon():
    from app.config import clean_database_url
    u = "postgresql://u:p@ep-x.sa-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    assert clean_database_url(u) == u
    assert clean_database_url(f"  psql '{u}'\n") == u
    assert clean_database_url(f'"{u}"') == u
    import pytest
    with pytest.raises(RuntimeError) as e:
        clean_database_url("ep-x.neon.tech/neondb")
    assert "u:p" not in str(e.value)
