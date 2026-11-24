"""플랫폼용 명령줄 (SoneFM 앱 계약 v1, 상위 폴더 APP_CONTRACT.md).

    python app/main.py --cli lookup --date 2026-11-16 --hour 14 [--db 사본.db]
    python app/main.py --cli month --year 2026 --month 11
    python app/main.py --cli set-prep --date 2026-11-16 --hour 14 --status 송출완료
    python app/main.py --cli check-db --db 받은파일.db
    python app/main.py --cli programs [--active-on 2026-11-16] [--db 사본.db]
    python app/main.py --cli journal|report --year 2026 --month 11 [--out-dir 폴더] [--db 사본.db]
    python app/main.py --cli week [--date 2026-11-16 | --month 2026-11 --week 1] [--show-episode true] [--db 사본.db]
    (플랫폼은 --input 입력.json --result 결과.json 으로 부른다)

결과는 --result 파일과 표준출력 마지막 줄에 JSON 한 줄. 종료 코드 0 성공 / 1 실패.
--db를 주지 않으면 config.json의 DB(이 PC의 편성 데이터)를 쓴다.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from app.config import data_root, load_config
from app.db.connection import open_db
from app.domain.weeks import month_of_week, monday_of, nth_week_of_month, week_dates, week_index_in_month
from app.repository import schedule_repo
from app.services import cell_edit, data
from app.services import journal as journal_svc
from app.services import programs as program_svc
from app.services import report as report_svc
from app.services import schedule as schedule_svc

EXIT = {"ok": 0, "partial": 2, "error": 1}


def _result(status: str, message: str, data_: dict | None = None, count: int = 0) -> dict[str, Any]:
    return {"status": status, "count": count, "data": data_ or {}, "outputs": [], "skipped": [], "message": message}


def _error(message: str) -> dict[str, Any]:
    return _result("error", message)


def _db(args: dict[str, Any]) -> Path | None:
    if args.get("db"):
        return Path(args["db"])
    p = Path(load_config().db_path)
    return p if p.exists() else None


def _date_hour(args: dict[str, Any]) -> tuple[date, int] | None:
    try:
        d, h = date.fromisoformat(str(args["date"])), int(args["hour"])
    except (KeyError, TypeError, ValueError):
        return None
    return (d, h) if 6 <= h <= 22 else None


def lookup(args: dict[str, Any]) -> dict[str, Any]:
    dh = _date_hour(args)
    if dh is None:
        return _error("날짜(YYYY-MM-DD)와 시각(6~22)을 확인해 주세요.")
    d, h = dh
    db = _db(args)
    if db is None or not db.exists():
        return _error("편성 데이터 파일이 없습니다.")
    with open_db(db) as conn:
        m = schedule_svc.get_month(conn, d.year, d.month)   # 회차는 반드시 get_month 계산을 거친다
        cell = m["cells"].get(f"{d.isoformat()}|{h}")
        status = schedule_repo.month_status_of(conn, f"{d.year:04d}-{d.month:02d}") or schedule_svc.STATUS_NONE
    if cell is None:
        return _error(f"{d.isoformat()} {h}시는 편성표에 빈칸입니다.")
    show = cell["episode"] is not None and cell["show_episode"] and not cell["is_fixed"]
    label = f"{cell['name']} {cell['episode']}회" if show else cell["name"]
    out = {"date": d.isoformat(), "hour": h, "name": cell["name"], "episode": cell["episode"] if show else None,
           "kind": cell["kind"], "label": label, "category": cell["category"], "program_id": cell["program_id"],
           "prep_status": cell["prep_status"], "month_status": status}
    msg = f"{d.isoformat()} {h}시: {label} ({cell['kind']})"
    if status != "확정" and status != "마감":
        msg += f" · {d.month}월 편성은 아직 '{status}' 상태입니다"
    return _result("ok", msg, out, 1)


def month(args: dict[str, Any]) -> dict[str, Any]:
    db = _db(args)
    if db is None or not db.exists():
        return _error("편성 데이터 파일이 없습니다.")
    with open_db(db) as conn:
        m = schedule_svc.get_month(conn, args.get("year"), args.get("month"))
    if not m.get("ok"):
        return _error(" ".join(m.get("errors", [])) or "월 편성을 읽지 못했습니다.")
    return _result("ok", f"{m['year']}년 {m['month']}월 편성 ({m['status']})", m, len(m["cells"]))


def set_prep(args: dict[str, Any]) -> dict[str, Any]:
    db = _db(args)
    if db is None or not db.exists():
        return _error("편성 데이터 파일이 없습니다.")
    with open_db(db) as conn:
        r = cell_edit.set_prep(conn, args.get("date"), args.get("hour"), str(args.get("status", "")))
        if not r.get("ok"):
            conn.rollback()
            return _error(" ".join(r.get("errors", [])) or "준비 상태를 바꾸지 못했습니다.")
    return _result("ok", r["message"], {"date": args.get("date"), "hour": args.get("hour"),
                                        "prep_status": args.get("status")}, 1)


def check_db(args: dict[str, Any]) -> dict[str, Any]:
    if not args.get("db"):
        return _error("검사할 데이터 파일(db)을 주세요.")
    problem = data.check_db_file(args["db"])
    if problem:
        return _error(problem)
    data._migrate(args["db"])   # noqa: SLF001  받은 사본을 이 버전 형식으로 맞춘다 (원본이 아니라 사본에만 쓴다)
    with open_db(args["db"]) as conn:
        statuses = schedule_repo.month_statuses(conn, date.today().year)
    return _result("ok", "편성 데이터 파일 확인", {"month_statuses": statuses}, 1)


def programs(args: dict[str, Any]) -> dict[str, Any]:
    active_on = args.get("active_on")
    if active_on:
        try:
            active_on = date.fromisoformat(str(active_on)).isoformat()
        except ValueError:
            return _error("active_on은 YYYY-MM-DD 형식으로 주세요.")
    db = _db(args)
    if db is None or not db.exists():
        return _error("편성 데이터 파일이 없습니다.")
    with open_db(db) as conn:
        items = program_svc.list_for_platform(conn, active_on or None)
    return _result("ok", f"프로그램 {len(items)}개", {"programs": items}, len(items))


MAX_WARNINGS = 20


def _progress(pct: int, msg: str) -> None:
    if sys.stderr is not None:
        try:
            print(f"@progress {pct} {msg}", file=sys.stderr, flush=True)
        except (OSError, ValueError):
            pass


def _year_month(args: dict[str, Any]) -> tuple[int, int] | None:
    """year+month(정수) 또는 month: "2026-11" 한 칸을 받는다."""
    try:
        m = str(args.get("month", "")).strip()
        if "-" in m and not args.get("year"):
            y, mo = m.split("-", 1)
            year, mon = int(y), int(mo)
        else:
            year, mon = int(args["year"]), int(m)
    except (KeyError, TypeError, ValueError):
        return None
    return (year, mon) if 2000 <= year <= 2100 and 1 <= mon <= 12 else None


def _free_path(folder: Path, stem: str, exts: tuple[str, ...]) -> Path:
    """기존 파일을 덮지 않는다: 이미 있으면 '이름 (2).확장자'. exts[0]이 대표 파일, 나머지 확장자도 겹치지 않게 본다."""
    n = 1
    while True:
        name = stem if n == 1 else f"{stem} ({n})"
        if not any((folder / (name + e)).exists() for e in exts):
            return folder / (name + exts[0])
        n += 1


def _export(args: dict[str, Any], kind: str) -> dict[str, Any]:
    ym = _year_month(args)
    if ym is None:
        return _error('연도와 월을 확인해 주세요. (예: year 2026, month 11 또는 month "2026-11")')
    year, mon = ym
    db = _db(args)
    if db is None or not db.exists():
        return _error("편성 데이터 파일이 없습니다.")
    folder = Path(args["out_dir"]) if args.get("out_dir") else data_root() / "보고서"
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return _error(f"저장 폴더를 만들 수 없습니다: {e}")
    label, exts = ("방송일지", (".xlsx",)) if kind == "journal" else ("방송실시결과", (".hwpx", ".hwp"))
    path = _free_path(folder, f"{label}_{year}-{mon:02d}", exts)
    _progress(10, "편성표 읽는 중")
    with open_db(db) as conn:   # 읽기만 한다 (받은 사본에 쓰지 않음)
        status = schedule_repo.month_status_of(conn, f"{year:04d}-{mon:02d}") or schedule_svc.STATUS_NONE
        _progress(40, f"{label} 만드는 중")
        if kind == "journal":
            r = journal_svc.export_journal(conn, year, mon, str(path))
        else:
            r = report_svc.export_report(conn, year, mon, str(path))
        conn.rollback()
    if not r.get("ok"):
        return _error(" ".join(r.get("errors", [])) or f"{label}를 만들지 못했습니다.")
    files = [str(path)] + ([r["hwp_path"]] if r.get("hwp_path") else [])
    svc_warnings = list(r.get("warnings") or [])
    head: list[str] = []
    if status == schedule_svc.STATUS_NONE:
        head.append(f"{mon}월 편성이 아직 없습니다. 빈 {label}일 수 있습니다.")
    elif status not in ("확정", "마감"):
        head.append(f"{mon}월 편성이 아직 '{status}' 상태입니다. 확정 전 내용으로 만들었습니다.")
    all_count = len(head) + len(svc_warnings)
    # 상태 경고는 맨 앞, 서비스 경고는 최대 20줄 + "외 N건" (전체 개수만 알려 주고 파일은 따로 만들지 않는다)
    shown = svc_warnings[:MAX_WARNINGS]
    if len(svc_warnings) > MAX_WARNINGS:
        shown.append(f"외 {len(svc_warnings) - MAX_WARNINGS}건")
    warnings = head + shown
    _progress(100, "끝")
    out = {"file": str(path), "files": files, "year": year, "month": f"{year}-{mon:02d}",
           "month_status": status, "warnings": warnings, "warnings_all_count": all_count}
    if kind == "report":
        out["summary"] = r.get("summary")
    msg = f"{year}년 {mon}월 {label} 파일을 만들었습니다: {path.name}" + (" (hwp도 저장)" if len(files) > 1 else "")
    res = _result("ok", msg, out, len(files))
    res["outputs"] = files
    return res


def journal(args: dict[str, Any]) -> dict[str, Any]:
    return _export(args, "journal")


def report(args: dict[str, Any]) -> dict[str, Any]:
    return _export(args, "report")


def _bool(v: Any) -> bool | None:
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    return True if s in ("true", "1", "yes", "y", "예") else False if s in ("false", "0", "no", "n", "아니오", "") else None


def _week_monday(args: dict[str, Any]) -> tuple[date | None, str]:
    """입력에서 주의 월요일을 구한다. 실패하면 (None, 이유)."""
    has_date, has_month = bool(args.get("date")), bool(args.get("month"))
    if has_date and has_month:
        return None, "date와 month+week 중 하나만 주세요."
    if has_month:
        ym = _year_month(args)
        if ym is None:
            return None, '연도와 월을 확인해 주세요. (예: month "2026-11", week 1)'
        try:
            n = int(args["week"])
        except (KeyError, TypeError, ValueError):
            return None, "week(그 달의 몇째 주, 1~6)를 주세요."
        monday = nth_week_of_month(ym[0], ym[1], n)
        if monday is None:
            return None, f"{ym[0]}년 {ym[1]}월에는 {n}째 주가 없습니다. (주는 월요일이 그 달에 있는 주만 셉니다)"
        return monday, ""
    try:
        d = date.fromisoformat(str(args["date"])) if has_date else date.today()
    except ValueError:
        return None, "날짜는 YYYY-MM-DD 형식으로 주세요."
    return monday_of(d), ""


def week(args: dict[str, Any]) -> dict[str, Any]:
    """주간 편성표 이미지(sonefm-media schedule-week)에 그대로 넘길 data. 계획 기준, 읽기만 함."""
    monday, why = _week_monday(args)
    if monday is None:
        return _error(why)
    show_ep = _bool(args.get("show_episode", False))
    if show_ep is None:
        return _error("show_episode는 true 또는 false로 주세요.")
    db = _db(args)
    if db is None or not db.exists():
        return _error("편성 데이터 파일이 없습니다.")
    y, mo = month_of_week(monday)   # 주의 소속 달 화면(get_month)에 그 주가 들어 있다
    with open_db(db) as conn:
        m = schedule_svc.get_month(conn, y, mo)
        status = m.get("status") or schedule_svc.STATUS_NONE
        conn.rollback()
    if not m.get("ok"):
        return _error(" ".join(m.get("errors", [])) or "월 편성을 읽지 못했습니다.")
    days: list[dict[str, Any]] = []
    empties: list[str] = []
    filled = 0
    for d in week_dates(monday):
        cells: list[dict[str, Any]] = []
        empty = 0
        for h in range(6, 23):
            c = m["cells"].get(f"{d.isoformat()}|{h}")
            if c is None:
                empty += 1
                continue
            filled += 1
            out: dict[str, Any] = {"hour": h, "name": c["name"],
                                   # 화면과 같은 규칙: 본방 자리에 나가는 재방은 '재' 표시 없음
                                   "kind": "재방" if c["kind"] == "재방" and c["rerun_mark"] else "본방"}
            if show_ep and c["episode"] is not None and c["show_episode"] and not c["is_fixed"]:
                out["episode"] = c["episode"]
            cells.append(out)
        if empty:
            empties.append(f"{d.month}/{d.day}({schedule_svc.WEEKDAY_LABELS[d.weekday()]}) 빈칸 {empty}칸")
        days.append({"date": d.isoformat(), "cells": cells})
    head: list[str] = []
    if filled == 0:
        head.append(f"{monday.isoformat()} 주 편성이 아직 없습니다. 빈 편성표 이미지가 됩니다.")
        empties = []
    if status == schedule_svc.STATUS_NONE:
        if filled:
            head.append(f"{mo}월 편성이 아직 없습니다.")
    elif status not in ("확정", "마감"):
        head.append(f"{mo}월 편성이 아직 '{status}' 상태입니다. 확정 전 내용으로 만들었습니다.")
    allw = head + empties
    warnings = allw[:MAX_WARNINGS] + ([f"외 {len(allw) - MAX_WARNINGS}건"] if len(allw) > MAX_WARNINGS else [])
    end = monday + timedelta(days=6)
    idx = week_index_in_month(monday)
    out_data = {"week_start": monday.isoformat(), "week_end": end.isoformat(), "month": f"{y}-{mo:02d}",
                "week": idx, "month_status": status, "show_episode": show_ep, "days": days,
                "warnings": warnings, "warnings_all_count": len(allw)}
    msg = f"{monday.month}월 {monday.day}일~{end.month}월 {end.day}일 주 편성표 ({y}년 {mo}월 {idx}째 주, {filled}칸)"
    return _result("ok", msg, out_data, filled)


COMMANDS = {"lookup": lookup, "month": month, "set-prep": set_prep, "check-db": check_db,
            "programs": programs, "journal": journal, "report": report, "week": week}


def _emit(result: dict[str, Any], result_path: str | None) -> None:
    line = json.dumps(result, ensure_ascii=False, default=str)
    if result_path:
        Path(result_path).write_text(line, encoding="utf-8")
    if sys.stdout is not None:   # 콘솔 없는 exe에서는 표준출력이 없다 → 결과 파일이 기준
        try:
            sys.stdout.write(line + "\n")
            sys.stdout.flush()
        except (OSError, ValueError):
            pass   # 화면용 exe에서 처리 안 된 예외는 오류 창을 띄우고 멈춘다 → 출력 실패도 삼킨다


def main(argv: list[str] | None = None) -> int:
    # 설치판 exe는 PYTHONIOENCODING을 무시하고 cp949로 연다 → 결과 JSON(UTF-8) 출력 전에 맞춘다
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="SoneFM --cli", description="SoneFM 편성표 명령줄")
    p.add_argument("command", choices=sorted(COMMANDS))
    p.add_argument("--input", help="입력 JSON 파일")
    p.add_argument("--result", help="결과 JSON을 쓸 파일")
    for name in ("db", "date", "hour", "year", "month", "status", "active_on", "out_dir", "week", "show_episode"):
        p.add_argument(f"--{name.replace('_', '-')}", dest=name)
    ns = p.parse_args(argv)

    args: dict[str, Any] = {}
    try:
        if ns.input:
            args.update(json.loads(Path(ns.input).read_text(encoding="utf-8")))
        args.update({k: v for k, v in vars(ns).items()
                     if v is not None and k not in ("command", "input", "result")})
        result = COMMANDS[ns.command](args)
    except Exception as e:  # noqa: BLE001  어떤 오류든 계약 형식으로 돌려준다
        if sys.stderr is not None:
            traceback.print_exc()
        result = _error(f"처리 중 오류: {e}")
    _emit(result, ns.result)
    return EXIT[result["status"]]
