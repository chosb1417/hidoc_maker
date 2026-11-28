"""신청서를 쓴 뒤 등록하는 일정 글자 (txt) - 클립보드에 넣음

양식은 templates/schedule/ 의 txt 조각. 사용자가 준 원본(templates/레퍼런스_일정.txt, 비교용이라 절대 수정하지 않음)을
그대로 복사하고 바뀌는 부분만 {{빈칸}}으로 바꾼 것. 원본처럼 줄바꿈은 CRLF, 끝에 줄바꿈 없음.
- schedule.txt: 전체. {{when}}(일정) {{places}}(장소 = 방문처) {{purposes}}(목적 = 용무, '- ' 붙임)
  {{attendees}}(참석자 = 성명+직위, 동행자) {{external}}(외부참석자 부분, 비우면 통째로 빠짐)
- external.txt: 외부참석자 부분. {{lines}}
copy_schedule(doc) 로 호출 (doc 는 form._collect 결과).
"""

import datetime as dt
import re
from pathlib import Path

from ..html_copy import copy_text, fill

TEMPLATE_DIR = Path(__file__).parent / "templates" / "schedule"
CRLF = "\r\n"


def _template(name: str) -> str:
    return (TEMPLATE_DIR / name).read_text(encoding="utf-8", newline="")  # CRLF 그대로


def when_line(start: dt.date, start_time: str, end: dt.date, end_time: str) -> str:
    """'2026-10-15, 14:00 ~ 15:00'. 끝이 다른 날이면 '2026-10-15, 14:00 ~ 2026-10-16, 16:00'"""
    head = f"{start:%Y-%m-%d}, {start_time} ~ "
    return head + (end_time if end == start else f"{end:%Y-%m-%d}, {end_time}")


def attendees(name: str, position: str, companions: str) -> list[str]:
    """신청자('성명 직위')를 맨 위에, 동행자 칸은 쉼표마다 한 줄 ('김국세 대리, 최지은 연구원')"""
    first = f"{name} {position}".strip()
    return [first] + [c.strip() for c in re.split(r"[,，、]", companions) if c.strip()]


def build_schedule(doc: dict) -> str:
    external = doc.get("external") or []
    return fill(_template("schedule.txt"),
                when=when_line(doc["start_date"], doc["start_time"], doc["end_date"], doc["end_time"]),
                places=CRLF.join(ln.removeprefix("-").strip() for ln in doc["visits"]),
                purposes=CRLF.join(f"- {ln.removeprefix('-').strip()}" for ln in doc["purposes"]),
                attendees=CRLF.join(attendees(doc["name"], doc["position"], doc["companions"])),
                external=fill(_template("external.txt"), lines=CRLF.join(external)) if external else "")


def copy_schedule(doc: dict) -> str:
    text = build_schedule(doc)
    copy_text(text)
    return text
