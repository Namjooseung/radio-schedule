"""플랫폼용 명령줄 (app/cli.py): 계약 v1 결과 형식·종료 코드."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from app import cli
from app.config import migrations_dir
from app.db.connection import connect
from app.db.migrate import apply_migrations
from app.services import programs as program_svc
from app.services import schedule as svc

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "s.db"
    c = connect(path)
    apply_migrations(c, migrations_dir())
    r = program_svc.save_program(c, {"name": "골목살이 정류장", "category": "교양", "cycle_type": "weekly",
                                     "start_episode": 41,
                                     "slots": [{"weekday": 1, "hour": 11, "role": "본방", "valid_from": "2026-01-05"}]})
    assert r["ok"]
    assert svc.generate(c, 2026, 11, "first_week")["ok"] and svc.generate(c, 2026, 11, "rest")["ok"]
    c.commit()
    c.close()
    return path


def run(tmp_path, *argv):
    out = tmp_path / "result.json"
    code = cli.main([*argv, "--result", str(out)])
    return code, json.loads(out.read_text(encoding="utf-8"))


def test_lookup_회차는_get_month_계산과_같다(tmp_path, db):
    code, r = run(tmp_path, "lookup", "--db", str(db), "--date", "2026-11-10", "--hour", "11")
    assert code == 0 and r["status"] == "ok" and r["count"] == 1
    assert r["data"]["name"] == "골목살이 정류장" and r["data"]["episode"] == 42
    assert r["data"]["label"] == "골목살이 정류장 42회" and r["data"]["kind"] == "본방"
    assert r["data"]["month_status"] == "작성중" and "작성중" in r["message"]
    assert set(r) == {"status", "count", "data", "outputs", "skipped", "message"}


def test_lookup_입력_파일(tmp_path, db):
    inp = tmp_path / "in.json"
    inp.write_text(json.dumps({"db": str(db), "date": "2026-11-03", "hour": 11}), encoding="utf-8")
    code, r = run(tmp_path, "lookup", "--input", str(inp))
    assert code == 0 and r["data"]["episode"] == 41


@pytest.mark.parametrize("argv, words", [
    (["--date", "2026-11-03", "--hour", "15"], "빈칸"),
    (["--date", "11월3일", "--hour", "11"], "날짜"),
    (["--date", "2026-11-03", "--hour", "23"], "시각"),
])
def test_lookup_실패는_종료코드_1(tmp_path, db, argv, words):
    code, r = run(tmp_path, "lookup", "--db", str(db), *argv)
    assert code == 1 and r["status"] == "error" and words in r["message"]


def test_lookup_db_없음(tmp_path):
    code, r = run(tmp_path, "lookup", "--db", str(tmp_path / "없음.db"), "--date", "2026-11-03", "--hour", "11")
    assert code == 1 and "없습니다" in r["message"]


def test_month(tmp_path, db):
    code, r = run(tmp_path, "month", "--db", str(db), "--year", "2026", "--month", "11")
    assert code == 0 and r["data"]["cells"]["2026-11-17|11"]["episode"] == 43


def test_set_prep_바꾸고_조회에_반영(tmp_path, db):
    code, r = run(tmp_path, "set-prep", "--db", str(db), "--date", "2026-11-10", "--hour", "11", "--status", "송출완료")
    assert code == 0, r
    _, r = run(tmp_path, "lookup", "--db", str(db), "--date", "2026-11-10", "--hour", "11")
    assert r["data"]["prep_status"] == "송출완료"
    code, r = run(tmp_path, "set-prep", "--db", str(db), "--date", "2026-11-10", "--hour", "11", "--status", "아무거나")
    assert code == 1


def test_programs(tmp_path, db, monkeypatch):
    monkeypatch.setenv("SONEFM_HOME", str(tmp_path / "home"))
    c = connect(db)
    pid = c.execute("SELECT id FROM programs WHERE name = '골목살이 정류장'").fetchone()[0]
    c.execute("INSERT INTO program_aliases (id, program_id, alias, created_at, updated_at)"
              " VALUES ('a1', ?, '정류장', 'x', 'x')", (pid,))
    c.execute("UPDATE programs SET start_date = '2026-01-05' WHERE id = ?", (pid,))
    c.commit()
    c.close()
    code, r = run(tmp_path, "programs", "--db", str(db))
    assert code == 0 and r["count"] == len(r["data"]["programs"])
    p = next(x for x in r["data"]["programs"] if x["name"] == "골목살이 정류장")
    assert p["name"] == "골목살이 정류장" and p["aliases"] == ["정류장"]
    assert p["is_fixed"] is False and p["is_special"] is False and p["start_date"] == "2026-01-05"
    assert set(p) == {"id", "name", "aliases", "start_date", "end_date", "is_fixed", "is_special"}
    names = lambda d: [x["name"] for x in run(tmp_path, "programs", "--db", str(db), "--active-on", d)[1]["data"]["programs"]]
    assert "골목살이 정류장" in names("2026-11-16") and "골목살이 정류장" not in names("2025-12-31")
    code, r = run(tmp_path, "programs", "--db", str(db), "--active-on", "내일")
    assert code == 1 and "YYYY-MM-DD" in r["message"]


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    monkeypatch.setenv("SONEFM_HOME", str(h))
    monkeypatch.setattr("app.services.report.save_as_hwp", lambda *a, **k: False)   # 한글 프로그램 없이
    return h


@pytest.mark.parametrize("cmd, ext", [("journal", ".xlsx"), ("report", ".hwpx")])
def test_journal_report_성공과_기본_폴더(tmp_path, db, home, cmd, ext):
    code, r = run(tmp_path, cmd, "--db", str(db), "--year", "2026", "--month", "11")
    assert code == 0 and r["status"] == "ok"
    f = Path(r["data"]["file"])
    assert f.exists() and f.suffix == ext and f.parent == home / "보고서"
    assert r["data"]["files"] == [str(f)] == r["outputs"] and r["data"]["month"] == "2026-11"
    assert any("작성중" in w for w in r["data"]["warnings"])
    code, r2 = run(tmp_path, cmd, "--db", str(db), "--year", "2026", "--month", "11")   # 덮지 않고 번호
    assert code == 0 and r2["data"]["file"] != r["data"]["file"] and Path(r2["data"]["file"]).exists()


def test_journal_경고는_20줄까지만(tmp_path, db, home, monkeypatch):
    monkeypatch.setattr("app.services.journal.export_journal",
                        lambda c, y, m, p: {"ok": True, "path": p, "warnings": [f"빈칸 {i}" for i in range(50)]})
    code, r = run(tmp_path, "journal", "--db", str(db), "--year", "2026", "--month", "11", "--out-dir", str(tmp_path / "o"))
    w = r["data"]["warnings"]
    assert code == 0 and "작성중" in w[0] and w[1] == "빈칸 0" and w[-1] == "외 30건"
    assert len(w) == 1 + 20 + 1 and r["data"]["warnings_all_count"] == 51
    assert list((tmp_path / "o").glob("*.txt")) == []


def test_journal_입력파일_month_한칸_out_dir(tmp_path, db, home):
    out = tmp_path / "out"
    inp = tmp_path / "in.json"
    inp.write_text(json.dumps({"db": str(db), "month": "2026-11", "out_dir": str(out)}), encoding="utf-8")
    code, r = run(tmp_path, "journal", "--input", str(inp))
    assert code == 0 and Path(r["data"]["file"]).parent == out and not (home / "보고서").exists()


@pytest.mark.parametrize("cmd", ["journal", "report"])
@pytest.mark.parametrize("year, mon", [("2026", "13"), ("2026", "0"), ("2026", "가"), (None, "11")])
def test_journal_report_잘못된_월(tmp_path, db, home, cmd, year, mon):
    argv = [cmd, "--db", str(db), "--month", mon] + (["--year", year] if year else [])
    code, r = run(tmp_path, *argv)
    assert code == 1 and r["status"] == "error" and "월" in r["message"]
    assert not (home / "보고서").exists()


def _cell(r, day, hour):
    d = next(x for x in r["data"]["days"] if x["date"] == day)
    return next((c for c in d["cells"] if c["hour"] == hour), None)


def test_week_날짜로_주_찾기(tmp_path, db):
    code, r = run(tmp_path, "week", "--db", str(db), "--date", "2026-11-05")   # 목요일
    d = r["data"]
    assert code == 0 and d["week_start"] == "2026-11-02" and d["week_end"] == "2026-11-08"
    assert [x["date"] for x in d["days"]][0] == "2026-11-02" and len(d["days"]) == 7
    assert d["month"] == "2026-11" and d["week"] == 1 and d["month_status"] == "작성중"
    assert d["show_episode"] is False
    c = _cell(r, "2026-11-03", 11)
    assert c == {"hour": 11, "name": "골목살이 정류장", "kind": "본방"}   # 회차는 기본 숨김
    assert any("작성중" in w for w in d["warnings"])
    assert not any("actual_change_note" in json.dumps(x) for x in d["days"])


def test_week_month_week_와_show_episode(tmp_path, db):
    code, r = run(tmp_path, "week", "--db", str(db), "--month", "2026-11", "--week", "3", "--show-episode", "true")
    assert code == 0 and r["data"]["week_start"] == "2026-11-16" and r["data"]["show_episode"] is True
    assert _cell(r, "2026-11-17", 11)["episode"] == 43
    inp = tmp_path / "in.json"
    inp.write_text(json.dumps({"db": str(db), "month": "2026-11", "week": 2, "show_episode": True}), encoding="utf-8")
    code, r = run(tmp_path, "week", "--input", str(inp))
    assert code == 0 and _cell(r, "2026-11-10", 11)["episode"] == 42


def test_week_회차는_프로그램_설정이_숨기면_안_나감(tmp_path, db):
    c = connect(db)
    c.execute("UPDATE programs SET show_episode = 0")
    c.commit()
    c.close()
    _, r = run(tmp_path, "week", "--db", str(db), "--date", "2026-11-03", "--show-episode", "true")
    assert "episode" not in _cell(r, "2026-11-03", 11)


def test_week_다음_달에_걸친_주는_앞_달_소속(tmp_path, db):
    _, r = run(tmp_path, "week", "--db", str(db), "--date", "2026-11-30")   # 11/30~12/6, 11월 소속(12월 칸은 아직 없음)
    assert r["data"]["month"] == "2026-11" and r["data"]["week"] == 5
    _, r = run(tmp_path, "week", "--db", str(db), "--date", "2026-11-01")   # 일요일 → 10/26 주, 10월 소속
    assert r["data"]["week_start"] == "2026-10-26" and r["data"]["month"] == "2026-10"
    _, r = run(tmp_path, "week", "--db", str(db), "--month", "2026-11", "--week", "5")
    assert r["data"]["week_start"] == "2026-11-30" and r["data"]["week_end"] == "2026-12-06"


def test_week_빈_편성은_경고(tmp_path, db):
    code, r = run(tmp_path, "week", "--db", str(db), "--date", "2026-10-28")
    assert code == 0 and all(x["cells"] == [] for x in r["data"]["days"]) and r["count"] == 0
    assert "편성이 아직 없습니다" in r["data"]["warnings"][0] and r["data"]["month_status"] == "미작성"
    _, r = run(tmp_path, "week", "--db", str(db), "--date", "2026-11-03")   # 일부 빈칸
    assert any("빈칸" in w for w in r["data"]["warnings"])
    assert set(r) == {"status", "count", "data", "outputs", "skipped", "message"}


@pytest.mark.parametrize("argv", [
    ["--date", "내일"], ["--date", "2026-11-03", "--month", "2026-11", "--week", "1"],
    ["--month", "2026-11"], ["--month", "2026-11", "--week", "6"], ["--month", "2026-11", "--week", "0"],
    ["--month", "2026-13", "--week", "1"], ["--month", "2026-11", "--week", "첫"],
    ["--date", "2026-11-03", "--show-episode", "어쩌면"],
])
def test_week_잘못된_입력은_종료코드_1(tmp_path, db, argv):
    code, r = run(tmp_path, "week", "--db", str(db), *argv)
    assert code == 1 and r["status"] == "error" and r["message"]


def test_week_db_없음(tmp_path):
    code, r = run(tmp_path, "week", "--db", str(tmp_path / "없음.db"), "--date", "2026-11-03")
    assert code == 1 and "없습니다" in r["message"]


def test_check_db(tmp_path, db):
    assert run(tmp_path, "check-db", "--db", str(db))[0] == 0
    bad = tmp_path / "bad.db"
    bad.write_bytes(b"not sqlite" * 100)
    code, r = run(tmp_path, "check-db", "--db", str(bad))
    assert code == 1 and "아니" in r["message"]


def test_main_py_cli_진입점(tmp_path, db):
    """화면 없이 `app/main.py --cli`로 실행되고 표준출력 마지막 줄이 결과 JSON."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "app/main.py", "--cli", "lookup", "--db", str(db),
                        "--date", "2026-11-03", "--hour", "11"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout.strip().splitlines()[-1])["data"]["episode"] == 41


def test_매니페스트(tmp_path):
    m = json.loads((ROOT / "packaging" / "sonefm-app.json").read_text(encoding="utf-8"))
    assert m["contract"] == 1 and m["id"] == "sonefm-schedule"
    assert set(m["commands"]) == set(cli.COMMANDS)
    from app import APP_VERSION
    assert m["version"] == APP_VERSION
