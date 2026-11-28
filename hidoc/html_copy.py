"""하이웍스용 복사에 여러 문서가 함께 쓰는 것 - 양식 빈칸 채우기, 클립보드(HTML Format)에 넣기, 브라우저 미리보기 저장

각 문서의 html_doc.py 가 양식(templates/hiworks/)을 채운 뒤 copy_to_clipboard·save_preview 를 부름.
"""

from pathlib import Path

import win32clipboard

from .settings import DEFAULT_SAVE_DIR, output_dir

PREVIEW_DIR = output_dir(DEFAULT_SAVE_DIR)  # 개발용 미리보기라 저장 경로 설정과 상관없이 프로그램 폴더의 hidoc_output


def read_template(folder: Path, name: str) -> str:
    return (folder / name).read_text(encoding="utf-8")


def fill(template: str, **values) -> str:
    """{{이름}} 빈칸에 글자를 넣음. 나머지 양식은 그대로"""
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template


def _cf_html(fragment: str) -> bytes:
    """클립보드 HTML Format: 앞머리에 바이트 위치를 적어야 함"""
    head = "Version:0.9\r\nStartHTML:{:010d}\r\nEndHTML:{:010d}\r\nStartFragment:{:010d}\r\nEndFragment:{:010d}\r\n"
    pre = '<html><head><meta charset="utf-8"></head><body><!--StartFragment-->'
    post = "<!--EndFragment--></body></html>"
    start_html = len(head.format(0, 0, 0, 0).encode())
    start_frag = start_html + len(pre.encode())
    end_frag = start_frag + len(fragment.encode())
    end_html = end_frag + len(post.encode())
    return (head.format(start_html, end_html, start_frag, end_frag) + pre + fragment + post).encode()


def copy_to_clipboard(html: str):
    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.RegisterClipboardFormat("HTML Format"), _cf_html(html))
        # HTML 편집(소스) 모드에 붙여넣을 수 있도록 코드도 일반 텍스트로 넣음
        win32clipboard.SetClipboardData(win32clipboard.CF_UNICODETEXT, html)
    finally:
        win32clipboard.CloseClipboard()


def copy_text(text: str):
    """서식 없는 글자만 복사 (일정 등록처럼 txt 로 붙여넣는 곳)"""
    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_UNICODETEXT, text)
    finally:
        win32clipboard.CloseClipboard()


def save_preview(fragment: str, file_name: str, title: str):
    """브라우저 미리보기용 (hidoc_output/파일 이름). 하이웍스 작성 화면과 같은 폭의 흰 종이에 그림
    (양식의 문서 여백 위 18px·좌우 23px, 제목 표 931.5px 기준)"""
    page = (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{title}</title>'
            '<style>body{background:#e5e5e5;margin:0;padding:24px;}'
            '.paper{background:#fff;width:932px;margin:0 auto;padding:18px 23px;box-shadow:0 1px 4px #0003;}</style>'
            f'</head><body><div class="paper">\n{fragment}\n</div></body></html>')
    PREVIEW_DIR.mkdir(exist_ok=True)
    (PREVIEW_DIR / file_name).write_text(page, encoding="utf-8")
