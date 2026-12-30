"""가상 편성 데이터를 만든다. 등장하는 프로그램 이름은 모두 지어낸 것이다.

- app/seed/schedule_seed.db : 첫 실행 때 복사되는 데이터. 2026-12 ~ 2027-12, 매일 06~22시 빈칸 없음
- tests/samples/samples.xlsx  : 테스트용 편성표 엑셀 (2026-09 ~ 2026-11)

앱의 서비스 함수로만 만들고, 끝에 빈칸·오류가 없는지 검사한다.
실행: python tools/make_demo_data.py
"""
from __future__ import annotations

import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import openpyxl  # noqa: E402

from app.config import migrations_dir  # noqa: E402
from app.db.connection import connect  # noqa: E402
from app.db.migrate import apply_migrations  # noqa: E402
from app.domain.models import HOURS  # noqa: E402
from app.repository import schedule_repo, settings_repo  # noqa: E402
from app.services import cell_edit, excel, programs, schedule  # noqa: E402

BASE = "2026-08-31"          # 편성 자리 시작 (월요일)
REFORM = date(2027, 6, 28)   # 여름 개편 (월요일)
WD = "월화수목금토일"

# 이름, 분야, 주기, 시작 회차, 본방 자리, 추가 속성
MUSIC = {"show_episode": False}
JOIN = {"is_listener_participation": True}
OUT = {"producer_type": "외부"}
BIWEEKLY = {"cycle_anchor_date": "2026-12-07"}
DAILY = [
    ("아침을 여는 멜로디", "오락", "multi_weekly", 1, "월7 화7 수7 목7 금7 토7 일7", MUSIC),
    ("점심 신청곡", "오락", "multi_weekly", 211, "월12 화12 수12 목12 금12", JOIN),
    ("퇴근길 플레이리스트", "오락", "multi_weekly", 164, "월18 화18 수18 목18 금18", JOIN),
    ("963 음악다방", "오락", "multi_weekly", 1, "토13 일13 토18 일18", MUSIC),
    ("그 사이 노래", "오락", "multi_weekly", 1, "화16 목16 토16 일16", MUSIC),
]
WEEKLY = [
    ("골목살이정류장", "교양", "weekly", 24, "월10", JOIN),
    ("시장통 사람들", "교양", "weekly", 58, "월11", JOIN),
    ("[NBS] 오늘의 날씨", "교양", "weekly", 118, "월14", OUT),
    ("그림책 읽는 오후", "교양", "weekly", 37, "월15", {}),
    ("퇴근 후 경제 수다", "교양", "weekly", 71, "월19", {}),
    ("동네는 지금", "교양", "biweekly", 75, "월20", BIWEEKLY),
    ("동네 의사의 건강수첩", "교양", "weekly", 92, "화10", {}),
    ("할머니의 레시피", "교양", "weekly", 45, "화11", JOIN),
    ("우리말 산책로", "교양", "weekly", 63, "화14", {}),
    ("작은 도서관 이야기", "교양", "biweekly", 19, "화15", BIWEEKLY),
    ("청년 창업 일기", "교양", "weekly", 16, "화19", JOIN),
    ("인디 음악 발굴단", "오락", "weekly", 88, "화20", {}),
    ("텃밭 라디오", "교양", "weekly", 33, "수10", JOIN),
    ("옛날 옛적 우리 동네", "교양", "weekly", 51, "수11", {}),
    ("이웃집 티타임", "교양", "weekly", 27, "수14", JOIN),
    ("고전 한 스푼", "교양", "weekly", 40, "수15", {}),
    ("[이웃교통] 밤길 안내소", "교양", "weekly", 105, "수19", OUT),
    ("영화관 옆 라디오", "오락", "weekly", 66, "수20", {}),
    ("반려동물 고민상담", "교양", "weekly", 29, "목10", JOIN),
    ("마을 기자단 리포트", "교양", "weekly", 82, "목11", JOIN),
    ("과학 한입", "교양", "weekly", 48, "목14", {}),
    ("자전거로 출근합니다", "교양", "biweekly", 13, "목19", BIWEEKLY),
    ("라디오 극장 달빛", "오락", "monthly_nth", 9, "목20", {"monthly_nth": 2}),
    ("여행 가방을 싸며", "교양", "weekly", 54, "금10", {}),
    ("어르신 스마트폰 교실", "교양", "weekly", 21, "금11", JOIN),
    ("한 주의 시", "교양", "weekly", 77, "금14", {}),
    ("청소년 방송반", "교양", "weekly", 35, "금15", JOIN),
    ("직장인 밴드 연습실", "오락", "weekly", 42, "금19", JOIN),
    ("재즈가 있는 밤", "오락", "weekly", 96, "금20", {}),
    ("주말엔 뒷산으로", "교양", "weekly", 31, "토10", {}),
    ("온 가족 퀴즈", "오락", "weekly", 60, "토11", JOIN),
    ("바다 건너온 부엌", "교양", "weekly", 18, "토14", JOIN),
    ("일요 책방", "교양", "weekly", 73, "일10", {}),
    ("클래식 첫걸음", "오락", "weekly", 56, "일14", {}),
    ("[마을제작단] 그 길이다", "교양", "irregular", 7, "목21", JOIN),
]
# 여름 개편: (끝나는 프로그램, 그 자리를 이어받는 새 프로그램)
REFORMS = [
    ("고전 한 스푼", ("한여름 추리 서가", "교양", {})),
    ("청년 창업 일기", ("첫 월급 상담소", "교양", JOIN)),
]
SPECIALS = [
    ("2026-12-31", 20, "송년 특집 올해의 사연"), ("2027-01-01", 10, "새해 특집 첫 해를 기다리며"),
    ("2027-02-07", 10, "설 특집 온 동네 세배"), ("2027-03-01", 11, "삼일절 특집 그날의 골목"),
    ("2027-05-05", 14, "어린이날 특집 꼬마 디제이"), ("2027-06-16", 19, "개국 기념 공개방송"),
    ("2027-08-15", 14, "광복절 특집 노래로 듣는 역사"), ("2027-09-15", 11, "한가위 특집 달맞이 노래자랑"),
    ("2027-10-09", 11, "한글날 특집 우리말 겨루기 한마당"), ("2027-12-24", 20, "성탄 전야 특집 캐럴 신청소"),
]
CANCELS = [
    ("2027-01-18", 10, "진행자 개인 사정"), ("2027-02-23", 14, "녹음실 점검"), ("2027-04-14", 10, "출연자 일정 변경"),
    ("2027-05-20", 11, "취재 일정 연기"), ("2027-07-23", 15, "방학 중 녹음 연기"), ("2027-08-18", 20, "장비 교체"),
    ("2027-10-22", 10, "진행자 개인 사정"), ("2027-11-15", 19, "녹음실 점검"),
]
REPLACES = [
    ("2027-03-16", 11, "클래식 첫걸음"), ("2027-04-30", 14, "일요 책방"), ("2027-09-28", 10, "시장통 사람들"),
    ("2027-11-25", 14, "우리말 산책로"),
]
IRREGULAR_MAIN = ["2026-12-17", "2027-01-21", "2027-03-11", "2027-04-22", "2027-06-10", "2027-08-26",
                  "2027-10-14", "2027-12-02"]   # 비정기 프로그램의 본방 날짜


def need(result: dict) -> dict:
    if not result["ok"]:
        raise SystemExit(f"실패: {result['errors']}")
    return result


def parse(spots: str) -> list[tuple[int, int]]:
    return [(WD.index(s[0]), int(s[1:])) for s in spots.split()]


def slot(spot: tuple[int, int], role: str, start: str = BASE, end: str | None = None) -> dict:
    return {"weekday": spot[0], "hour": spot[1], "role": role, "valid_from": start, "valid_to": end}


def rerun_spots() -> dict[str, list[tuple[int, int]]]:
    """본방이 없는 자리를 주간 프로그램의 재방으로 돌아가며 채운다 (본방·다른 재방과 같은 요일은 피함)."""
    mains = {p[0]: parse(p[4]) for p in DAILY + WEEKLY}
    used = {s for spots in mains.values() for s in spots}
    free = [(w, h) for h in HOURS[1:-1] for w in range(7) if (w, h) not in used]
    out: dict[str, list[tuple[int, int]]] = {p[0]: [] for p in WEEKLY}
    for w, h in free:
        ok = [n for n in out if w not in {x for x, _ in mains[n] + out[n]}]
        out[min(ok, key=lambda n: len(out[n]))].append((w, h))
    return out


def build(conn) -> None:
    apply_migrations(conn, migrations_dir())
    reruns = rerun_spots()
    replaced = dict(REFORMS)
    last_main = (REFORM - timedelta(days=1)).isoformat()
    rerun_start = REFORM + timedelta(days=7)       # 새 프로그램 재방은 첫 본방 다음 주부터
    last_rerun = (rerun_start - timedelta(days=1)).isoformat()
    for name, category, cycle, start, spots, extra in DAILY + WEEKLY:
        ends = name in replaced
        slots = [slot(s, "본방", end=last_main if ends else None) for s in parse(spots)]
        slots += [slot(s, "재방", end=last_rerun if ends else None) for s in reruns.get(name, [])]
        need(programs.save_program(conn, {
            "name": name, "category": category, "cycle_type": cycle, "start_episode": start, "slots": slots,
            "end_date": last_rerun if ends else None, **extra}))
        if ends:
            new_name, new_category, new_extra = replaced[name]
            slots = [slot(s, "본방", REFORM.isoformat()) for s in parse(spots)]
            slots += [slot(s, "재방", rerun_start.isoformat()) for s in reruns[name]]
            need(programs.save_program(conn, {
                "name": new_name, "category": new_category, "cycle_type": "weekly", "start_episode": 1,
                "start_date": REFORM.isoformat(), "slots": slots, **new_extra}))
    ids = program_ids(conn)
    music = settings_repo.get(conn, "fixed_program_ids", []) + [ids[p[0]] for p in DAILY if p[5] is MUSIC]
    settings_repo.set_value(conn, "music_program_ids", music)


def program_ids(conn) -> dict[str, str]:
    return {p["name"]: p["id"] for p in programs.list_programs(conn, "", True)}


def add_events(conn) -> None:
    ids = program_ids(conn)
    for d in IRREGULAR_MAIN:
        need(cell_edit.set_kind(conn, d, 21, "본방"))
    for d, h, name in SPECIALS:
        need(cell_edit.put_special(conn, d, h, {"name": name, "category": "오락" if "노래" in name else "교양"}))
    for d, h, reason in CANCELS:
        need(cell_edit.cancel(conn, d, h, "rerun", reason))
    for d, h, name in REPLACES:
        need(cell_edit.replace(conn, d, h, ids[name], "재방"))


def check(conn, first: date, last: date, months: list[tuple[int, int]]) -> int:
    """기간 안의 모든 칸이 차 있고, 월별 검증에 걸리는 것이 없는지."""
    filled = {c.key for c in schedule_repo.cells_between(conn, first, last)}
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    empty = [(d.isoformat(), h) for d in days for h in HOURS if (d, h) not in filled]
    assert not empty, f"빈칸 {len(empty)}개: {empty[:5]}"
    for y, m in months:
        month = schedule.get_month(conn, y, m)
        assert month["totals"]["minutes"] == month["totals"]["expected_minutes"], (y, m)
        assert not month["issues"], (y, m, month["issues"][:3])
    return len(filled)


def make_seed(path: Path) -> None:
    path.parent.mkdir(exist_ok=True)
    path.unlink(missing_ok=True)
    conn = connect(path)
    build(conn)
    months = [(2026, 12)] + [(2027, m) for m in range(1, 13)]
    for y, m in [(2026, 11)] + months:      # 12/1(화)이 든 주는 11월 소속이라 11월부터 만든다
        need(schedule.generate(conn, y, m, "all"))
    add_events(conn)
    n = check(conn, date(2026, 12, 1), date(2027, 12, 31), months)
    schedule_repo.set_month_status(conn, "2026-12", "확정")
    schedule_repo.set_month_status(conn, "2027-01", "확정")
    conn.commit()
    conn.execute("VACUUM")
    conn.close()
    print(f"{path.relative_to(ROOT)}: 2026-12-01 ~ 2027-12-31, {n}칸, 빈칸 0")


def make_sample(path: Path) -> None:
    path.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        conn = connect(Path(tmp) / "sample.db")
        build(conn)
        months = [(2026, 11), (2026, 10), (2026, 9)]
        for y, m in reversed(months):
            need(schedule.generate(conn, y, m, "all"))
        need(excel.export_months(conn, months, str(path)))
        conn.close()
    # 손으로 만든 엑셀에 흔한 것: 편성표가 아닌 시트, 같은 프로그램의 다른 표기  (앞쪽 칸은 9월 소속 주라 건너뜀)
    wb = openpyxl.load_workbook(path)
    wb.create_sheet("프로그램_정보")["A1"] = "프로그램 메모"
    cells = [c for row in wb["2610"].iter_rows() for c in row
             if isinstance(c.value, str) and c.value.startswith("[NBS] 오늘의 날씨_")]
    cells[4].value = cells[4].value.replace("[NBS]", "[NBS7")
    cells[-1].value = "[NBS] 오늘의 날씨 119화_119화"
    wb.save(path)
    print(f"{path.relative_to(ROOT)}: {', '.join(wb.sheetnames)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    make_seed(ROOT / "app" / "seed" / "schedule_seed.db")
    make_sample(ROOT / "tests" / "samples" / "samples.xlsx")
