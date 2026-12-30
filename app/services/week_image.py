"""비치용 주간 편성표 이미지: 그 달 첫째 주(월~일)를 1080x1080 PNG 한 장으로 만든다. 읽기만 함."""
from __future__ import annotations

import json
import shutil
import sqlite3
import tempfile
from pathlib import Path
from typing import Any

from app.config import resource_dir
from app.domain.weeks import nth_week_of_month, week_dates
from app.edge import EdgeError, screenshot
from app.services import schedule as schedule_service

SIZE = 1080
HOURS = range(6, 23)


def week_data(conn: sqlite3.Connection, year: int, month: int) -> dict[str, Any]:
    """템플릿에 넣을 {month, days[{date, cells[{hour, name}]}]}. 회차는 넣지 않는다."""
    cells = schedule_service.get_month(conn, year, month)["cells"]
    days = []
    for d in week_dates(nth_week_of_month(year, month, 1)):
        found = ((h, cells.get(f"{d.isoformat()}|{h}")) for h in HOURS)
        days.append({"date": d.isoformat(), "cells": [{"hour": h, "name": c["name"]} for h, c in found if c]})
    return {"month": f"{year}-{month:02d}", "days": days}


def render_html(data: dict[str, Any]) -> str:
    html = (resource_dir() / "app" / "templates" / "week_image.html").read_text(encoding="utf-8")
    # 프로그램 이름에 </script>가 있어도 스크립트가 끊기지 않게 <를 바꾼다
    return html.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


def export_week_image(conn: sqlite3.Connection, year: int, month: int, path: str) -> dict[str, Any]:
    data = week_data(conn, year, month)
    conn.rollback()   # 이미지를 그리는 몇 초 동안 DB를 잡고 있지 않는다
    filled = sum(len(d["cells"]) for d in data["days"])
    if not filled:
        return {"ok": False, "errors": [f"{month}월 첫째 주 편성이 없습니다. 편성을 먼저 만들어 주세요."]}
    res = resource_dir()
    with tempfile.TemporaryDirectory(prefix="sonefm-week-", ignore_cleanup_errors=True) as tmp:
        work = Path(tmp)
        (work / "page.html").write_text(render_html(data), encoding="utf-8")
        shutil.copy(res / "app" / "templates" / "logo.png", work)
        shutil.copy(res / "frontend" / "src" / "assets" / "fonts" / "PretendardVariable.woff2", work)
        try:
            screenshot(work / "page.html", work / "out.png", SIZE, SIZE)
        except EdgeError as e:
            return {"ok": False, "errors": [str(e)]}
        try:
            shutil.copy(work / "out.png", path)
        except OSError:
            return {"ok": False, "errors": ["이미지를 저장하지 못했습니다. 같은 이름의 파일이 열려 있으면 닫고 다시 시도해 주세요."]}
    empty = len(data["days"]) * len(HOURS) - filled
    first, last = data["days"][0]["date"], data["days"][-1]["date"]
    message = f"{month}월 첫째 주({first} ~ {last}) 편성표 이미지를 만들었습니다."
    if empty:
        message += f" 빈칸 {empty}개가 있습니다."
    return {"ok": True, "message": message, "path": path, "empty": empty}
