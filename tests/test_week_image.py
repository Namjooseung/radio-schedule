"""비치용 주간 편성표 이미지: 첫째 주를 고르고, Edge가 있으면 실제 PNG까지 만든다."""
from pathlib import Path

import pytest

from app import edge
from app.config import migrations_dir
from app.db.connection import connect
from app.db.migrate import apply_migrations
from app.services import excel as excel_svc
from app.services import week_image as svc

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "samples.xlsx"


@pytest.fixture
def conn(tmp_path):
    c = connect(tmp_path / "s.db")
    apply_migrations(c, migrations_dir())
    a = excel_svc.analyze(c, str(SAMPLE))
    mapping = {n["name"]: {"action": "new", "category": "교양"} for n in a["names"] if n["status"] != "matched"}
    assert excel_svc.run_import(c, str(SAMPLE), ["2611"], mapping)["ok"]
    c.commit()
    yield c
    c.close()


def test_첫째_주는_그_달_첫_월요일부터(conn):
    d = svc.week_data(conn, 2026, 11)      # 11/1(일)은 10월 소속 주
    assert d["month"] == "2026-11"
    assert [d["days"][0]["date"], d["days"][-1]["date"]] == ["2026-11-02", "2026-11-08"]
    assert all([c["hour"] for c in day["cells"]] == list(range(6, 23)) for day in d["days"])


def test_이름의_태그가_스크립트를_끊지_않음():
    html = svc.render_html({"month": "2026-11", "days": [{"date": "x", "cells": [{"hour": 6, "name": "</script><b>"}]}]})
    assert "</script><b>" not in html and "/*DATA*/" not in html


def test_편성이_없으면_안내(conn, tmp_path):
    r = svc.export_week_image(conn, 2030, 1, str(tmp_path / "a.png"))
    assert not r["ok"] and "편성이 없습니다" in r["errors"][0]
    assert not (tmp_path / "a.png").exists()


def test_이미지_만들기(conn, tmp_path):
    try:
        edge.find_edge()
    except edge.EdgeError:
        pytest.skip("Edge 없음")
    out = tmp_path / "주간편성표.png"
    r = svc.export_week_image(conn, 2026, 11, str(out))
    assert r["ok"], r
    assert r["empty"] == 0 and edge.png_size(out) == (1080, 1080)
