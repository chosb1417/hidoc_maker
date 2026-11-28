"""하이웍스 등 웹 편집기에 붙여넣을 출장·외근·교육 신청서 HTML - 클립보드(HTML Format)에 넣음

양식은 hidoc/off_site_request/templates/hiworks/ 의 HTML 조각. 사용자가 준 하이웍스 원본(templates/레퍼런스.html,
비교용이라 절대 수정하지 않음)을 그대로 복사하고 바뀌는 부분만 {{빈칸}}으로 바꾼 것이라,
여기서는 빈칸에 글자만 채우고 양식(글꼴·크기·빈 줄·들여쓰기)은 건드리지 않음.
- page.html: 전체. {{title}} {{dept}} {{position}} {{name}}(성명·신청자) {{companions}}
  {{c_trip}} {{c_out}} {{c_edu}} {{c_etc}}(구분 ☑/□) {{etc}}(기타[ ] 안) {{start}} {{end}}(일시 두 줄)
  {{visits}} {{purposes}}(방문처·용무 줄들) {{kind_obj}}('위와 같이 출장을 신청합니다'의 '출장을') {{year}} {{month}} {{day}}(신청일)
- visit_line.html / purpose_line.html: 방문처·용무 한 줄 ('- ' 포함). 여러 줄이면 같은 칸에 쌓음
copy_html(doc) 로 호출. 복사할 때마다 프로그램 폴더의 hidoc_output/preview_off_site.html 에도 저장 (Live Server 로 미리보기).
"""

import datetime as dt
from html import escape
from pathlib import Path

from ..html_copy import copy_to_clipboard, fill, read_template, save_preview
from ..korean import eul_reul

PREVIEW_NAME = "preview_off_site.html"
TEMPLATE_DIR = Path(__file__).parent / "templates" / "hiworks"
KINDS = ["출장", "외근", "교육", "기타"]  # 구분 (양식의 ☑/□ 순서)
CHECKED, UNCHECKED = "☑", "□"
ETC_BLANK = "&nbsp; &nbsp; &nbsp; &nbsp; &nbsp;"  # 기타 내용이 없을 때 '기타[ ]' 안 (원본 그대로)


def when_text(date: dt.date, time: str) -> str:
    """일시 한 줄: '2026.10.15&nbsp;14:00' (시간이 없으면 날짜만). 원본처럼 날짜와 시간 사이는 줄바꿈 없는 공백"""
    return f"{date:%Y.%m.%d}" + (f"&nbsp;{time}" if time else "")


def kind_word(kind: str, etc: str) -> str:
    """'위와 같이 ○○을 신청합니다'의 ○○: 기타는 기타 내용(없으면 '기타')"""
    return (etc.strip() or "기타") if kind == "기타" else kind


def _lines(template_name: str, lines: list[str]) -> str:
    line = read_template(TEMPLATE_DIR, template_name)
    return "\n".join(fill(line, line=escape(ln.removeprefix("-").strip())) for ln in lines)


def build_html(doc: dict) -> str:
    """doc: title, dept, position, name, companions, kind(KINDS 중 하나), etc(기타 내용),
    start·end(when_text 로 만든 일시), visits·purposes(줄 목록), date(신청일 date)"""
    marks = {k: CHECKED if doc["kind"] == k else UNCHECKED for k in KINDS}
    etc = doc["etc"].strip() if doc["kind"] == "기타" else ""
    word = kind_word(doc["kind"], doc["etc"])
    date = doc["date"]
    return fill(read_template(TEMPLATE_DIR, "page.html"),
                title=escape(doc["title"]).replace(" ", "&nbsp;"),  # 원본처럼 제목 안 공백은 줄바꿈 없는 공백
                dept=escape(doc["dept"]),
                position=escape(doc["position"]),
                name=escape(doc["name"]),
                companions=escape(doc["companions"]),
                c_trip=marks["출장"], c_out=marks["외근"], c_edu=marks["교육"], c_etc=marks["기타"],
                etc=escape(etc) if etc else ETC_BLANK,
                start=doc["start"],
                end=doc["end"],
                visits=_lines("visit_line.html", doc["visits"]),
                purposes=_lines("purpose_line.html", doc["purposes"]),
                kind_obj=escape(word + eul_reul(word)),
                year=str(date.year), month=str(date.month), day=str(date.day))


def copy_html(doc: dict) -> str:
    html = build_html(doc)
    save_preview(html, PREVIEW_NAME, "출장·외근·교육 신청서 미리보기")
    copy_to_clipboard(html)
    return html
