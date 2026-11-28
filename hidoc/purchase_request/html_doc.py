"""하이웍스 등 웹 편집기에 붙여넣을 품의서 HTML - 클립보드(HTML Format)에 넣음

양식은 hidoc/purchase_request/templates/hiworks/ 의 HTML 조각. 사용자가 준 하이웍스 원본(hidoc/purchase_request/templates/레퍼런스.html,
비교용이라 절대 수정하지 않음)을 그대로 복사하고 바뀌는 부분만 {{빈칸}}으로 바꾼 것이라,
여기서는 빈칸에 글자만 채우고 양식(글꼴·크기·빈 줄·들여쓰기)은 건드리지 않음.
- page.html: 전체. {{title}} {{unit}} {{money_unit}}(표 위 '단위 : 개, 원'의 수량·금액 단위) {{target}} {{vendor}}
  {{amount_num}} {{amount_kor}} {{vat_note}}(견적금액 '금1,000,000원 (금일백만원)') {{rows}} {{sum_*}} {{items_4}} {{attach}}
  레퍼런스와 다른 곳: 2. 사용기간 줄은 뺌(사용자 결정), 표 상자 높이 고정 -> 최소 높이(품목이 많으면 겹침), 금액 칸 줄바꿈 금지
- row.html: 견적내역 한 줄 (레퍼런스의 둘째 품목 줄)
- item_line.html: 4번부터 항목 한 줄 (지급방식·구매처)
- attach_first.html / attach_next.html: 붙임 첫 줄('붙 임 :' 포함) / 둘째 줄부터
copy_html(doc, items) 로 호출. 복사할 때마다 프로그램 폴더의 hidoc_output/preview.html 에도 저장 (Live Server 로 미리보기).
"""

from html import escape
from pathlib import Path

from .money import attach_lines, in_unit, payment_lines, split_amount, won_to_korean
from ..korean import eul_reul
from ..html_copy import copy_to_clipboard, fill as _fill, read_template, save_preview

PREVIEW_NAME = "preview.html"  # 프로그램 폴더의 hidoc_output 안 (html_copy.PREVIEW_DIR)
TEMPLATE_DIR = Path(__file__).parent / "templates" / "hiworks"


def _template(name):
    return read_template(TEMPLATE_DIR, name)


def build_html(doc: dict, items: list[dict]) -> str:
    amounts = [split_amount(it["qty"], it["price"], it["vat"]) for it in items]
    total = sum(s + t for s, t in amounts)
    vat_note = " VAT포함" if doc.get("vat_note") else ""
    money_unit = doc.get("money_unit") or "원"

    def m(won):  # 표 안 금액은 금액 단위(천원 등)로, 견적금액 문장은 원 그대로
        return f"{in_unit(won, money_unit):,}"

    row = _template("row.html")
    rows = []
    for i, (it, (supply, tax)) in enumerate(zip(items, amounts), 1):
        note = escape(it["note"]) if it["note"] else "<br>"
        rows.append(_fill(row, no=str(i), name=escape(it["name"]), qty=f"{it['qty']:,}", price=m(it["price"]),
                          supply=m(supply), tax=m(tax), total=m(supply + tax), note=note))

    # 4번부터 항목(지급방식·구매처): 입력하지 않았으면 빠짐
    line = _template("item_line.html")
    items_4 = "\n".join(_fill(line, line=escape(ln)) for ln in
                        payment_lines(doc["payment"], doc["payment_detail"], doc.get("shop", "")))

    # 마지막 붙임 뒤 '끝.'은 두 칸 띄움 (공문서 양식 '견적서 1부.  끝.'). 하이웍스는 공백을 한 칸으로 줄여서 &nbsp; 사용
    attach = [escape(ln) for ln in attach_lines(doc["attach"])]
    if attach and not attach[-1].endswith("끝."):
        attach[-1] += "&nbsp; 끝."
    first, nxt = _template("attach_first.html"), _template("attach_next.html")
    attach_html = "\n".join(_fill(first if i == 0 else nxt, line=ln) for i, ln in enumerate(attach))

    return _fill(_template("page.html"),
                 title=escape(doc["title"]),
                 unit=escape(doc.get("unit") or "개"),
                 money_unit=escape(money_unit),
                 target=escape(f"{doc['target']}{eul_reul(doc['target'])}"),
                 vendor=escape(doc["vendor"]),
                 amount_num=f"{total:,}", amount_kor=won_to_korean(total), vat_note=vat_note,
                 rows="\n".join(rows),
                 sum_supply=m(sum(s for s, _ in amounts)),
                 sum_tax=m(sum(t for _, t in amounts)),
                 sum_total=m(total),
                 items_4=items_4,
                 attach=attach_html)


def copy_html(doc: dict, items: list[dict]):
    html = build_html(doc, items)
    save_preview(html, PREVIEW_NAME, "품의서 미리보기")
    copy_to_clipboard(html)
    return html
