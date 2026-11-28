"""첫 화면의 '설정' 탭: 공통 파일 경로, 문서별 설정 칸, Claude Code, 환경 점검

여기서 바꾼 값은 바로 settings.json 에 저장되고, 문서 작성 화면을 열 때 반영됨.
문서만의 설정(품의서의 견적서 폴더·읽기 방식 등)은 각 문서 폴더의 설정 칸(documents.py 의 settings_panel)이 맡음.
회사 이름·지급방식 기본값·붙임 종류 같은 값은 화면에 두지 않고 기본값을 씀(settings.py 의 DEFAULTS).
"""

import threading
from tkinter import ttk, messagebox

from . import claude_code
from .documents import DOCUMENTS
from .environment import CHECKS, run_checks
from .settings import get_setting
from .widgets import setting_path_row

LABEL_WIDTH = 22
OK_COLOR = "#15803d"  # 초록
WARN_COLOR = "#b45309"  # 주황


class SettingsView(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.env_rows = {}
        self.panels = []  # 문서별 설정 칸
        self.checking = False
        self._build_common()
        self._build_documents()
        self._build_claude_code()
        self._build_env()

    # ------------------------------------------------ 공통 파일 경로
    def _build_common(self):
        frm = ttk.LabelFrame(self, text=" 파일 경로 (공통) ", padding=10)
        frm.pack(fill="x", pady=(0, 8))
        self.save_dir_var = setting_path_row(
            frm, 0, "save_dir", "저장 경로 (출력)",
            "이 폴더 안에 hidoc_output\\문서 종류(품의서 등) 폴더를 만들어 문서와 붙임 파일을 저장", LABEL_WIDTH)
        frm.columnconfigure(1, weight=1)

    # ------------------------------------------------ 문서별 설정
    def _build_documents(self):
        for doc in DOCUMENTS:
            if doc.settings_panel is None:
                continue
            frm = ttk.LabelFrame(self, text=f" {doc.name} ", padding=10)
            frm.pack(fill="x", pady=(0, 8))
            panel = doc.settings_panel(frm, LABEL_WIDTH)
            panel.pack(fill="x")
            self.panels.append(panel)

    # ------------------------------------------------ Claude Code
    def _build_claude_code(self):
        frm = ttk.LabelFrame(self, text=" Claude Code ", padding=10)
        frm.pack(fill="x", pady=(0, 8))
        ttk.Label(frm, text="상태", width=LABEL_WIDTH).grid(row=0, column=0, sticky="w", pady=3)
        self.cc_lbl = ttk.Label(frm, text="확인 중…")
        self.cc_lbl.grid(row=0, column=1, sticky="w", pady=3)
        cc = ttk.Frame(frm)
        cc.grid(row=0, column=2, sticky="w", pady=3)
        ttk.Button(cc, text="설치", command=lambda: self._run_step(claude_code.start_install)).pack(side="left")
        ttk.Button(cc, text="로그인", command=lambda: self._run_step(claude_code.start_login)).pack(
            side="left", padx=(4, 0))
        frm.columnconfigure(1, weight=1)

    def _run_step(self, starter):
        """Claude Code 설치·로그인 창을 띄우고, 창이 닫히면 환경을 다시 점검"""
        try:
            proc = starter()
        except Exception as e:
            messagebox.showerror("Claude Code", f"창을 열지 못했습니다.\n{e}", parent=self)
            return
        self.cc_lbl.config(text="창이 닫히기를 기다리는 중…")

        def wait():
            if proc.poll() is None:
                self.after(500, wait)
            else:
                self.check_env()
        wait()

    # ------------------------------------------------ 환경 점검
    def _build_env(self):
        frm = ttk.LabelFrame(self, text=" 환경 점검 ", padding=10)
        frm.pack(fill="x")
        for i, (name, _) in enumerate(CHECKS):
            ttk.Label(frm, text=name, width=LABEL_WIDTH).grid(row=i, column=0, sticky="w", pady=2)
            mark = ttk.Label(frm, text="…", width=8)
            mark.grid(row=i, column=1, sticky="w", pady=2)
            detail = ttk.Label(frm, text="", wraplength=640, justify="left")
            detail.grid(row=i, column=2, sticky="w", pady=2)
            self.env_rows[name] = (mark, detail)
        self.env_btn = ttk.Button(frm, text="다시 점검", command=self.check_env)
        self.env_btn.grid(row=len(CHECKS), column=0, sticky="w", pady=(8, 0))
        frm.columnconfigure(2, weight=1)

    def check_env(self):
        """점검은 스레드에서 하고 결과만 화면에 표시 (Claude Code 확인이 1초 안팎 걸림)"""
        if self.checking:
            return
        self.checking = True
        self.env_btn.state(["disabled"])
        for mark, detail in self.env_rows.values():
            mark.config(text="…", foreground="gray")
            detail.config(text="점검 중", foreground="gray")
        result = {}
        thread = threading.Thread(target=lambda: result.update(rows=run_checks()), daemon=True)
        thread.start()

        def wait():
            if thread.is_alive():
                self.after(200, wait)
                return
            self.checking = False
            self.env_btn.state(["!disabled"])
            for name, ok, detail in result["rows"]:
                mark, text = self.env_rows[name]
                mark.config(text="정상" if ok else "확인 필요", foreground=OK_COLOR if ok else WARN_COLOR)
                text.config(text=detail, foreground="" if ok else WARN_COLOR)
                if name == "Claude Code":
                    self.cc_lbl.config(text=detail)
        wait()

    # ------------------------------------------------ 탭을 열 때
    def on_show(self):
        """설정 탭이 보일 때마다 저장된 값을 다시 읽고 환경을 점검"""
        self.save_dir_var.set(get_setting("save_dir"))
        for panel in self.panels:
            panel.on_show()
        self.check_env()
