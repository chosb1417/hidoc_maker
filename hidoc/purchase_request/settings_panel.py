"""설정 탭의 '구매 품의서' 칸: 견적서 폴더, 붙임 파일 폴더, 견적서 읽기 방식

설정 탭(settings_view.py)이 documents.py 의 settings_panel 로 받아 화면에 넣음.
"""

import tkinter as tk
from tkinter import ttk

from ..settings import get_setting, update_settings
from ..widgets import setting_path_row
from .quote_reader import READ_MODES, SHOWN_READ_MODES


class PurchaseSettings(ttk.Frame):
    def __init__(self, master, label_width):
        super().__init__(master)
        self.quote_dir_var = setting_path_row(self, 0, "quote_dir", "견적서 폴더 (입력)",
                                              "견적서 불러오기 창이 처음 열릴 폴더", label_width)
        self.attach_dir_var = setting_path_row(self, 2, "attach_dir", "붙임 파일 폴더 (입력)",
                                               "붙임 파일 선택 창이 처음 열릴 폴더", label_width)

        ttk.Label(self, text="견적서 읽기 방식", width=label_width).grid(row=4, column=0, sticky="w", pady=(6, 0))
        self.mode_var = tk.StringVar()
        mode = ttk.Combobox(self, textvariable=self.mode_var, values=SHOWN_READ_MODES, width=20, state="readonly")
        mode.grid(row=4, column=1, sticky="w", pady=(6, 0))
        mode.bind("<<ComboboxSelected>>", lambda _e: update_settings(read_mode=READ_MODES[self.mode_var.get()]))
        ttk.Label(self, text="로컬: 무료, 외부 전송 없음 / Claude Code: 각자 Claude 구독(Team) 사용 (아래 Claude Code 칸)",
                  foreground="gray").grid(row=5, column=1, columnspan=2, sticky="w")
        # Claude API 방식과 API 키 칸은 숨김 (settings.json 의 read_mode·anthropic_api_key 로 직접 넣을 수 있음)
        self.columnconfigure(1, weight=1)

    def on_show(self):
        """설정 탭이 보일 때마다 저장된 값을 다시 읽음"""
        self.quote_dir_var.set(get_setting("quote_dir"))
        self.attach_dir_var.set(get_setting("attach_dir"))
        self.mode_var.set({v: k for k, v in READ_MODES.items()}.get(get_setting("read_mode"), "로컬 (무료)"))
