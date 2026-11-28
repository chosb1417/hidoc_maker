"""출장·외근·교육 신청서 작성 화면 (메인 창 app.py 안에 들어가는 화면 조각)

입력값으로 하이웍스용 복사(HTML)를 함. 한글(.hwp) 문서와 파일 저장은 아직 없음
(저장할 때는 저장 경로\\hidoc_output\\출장외근교육신청서\\날짜 폴더 - OUTPUT_FOLDER).
"""

import datetime as dt
import tkinter as tk
from tkinter import ttk, messagebox

from .html_doc import KINDS, when_text
from ..dates import DATE_FORMAT, parse_date, parse_time
from ..widgets import FIELD_BORDER, FIELD_FOCUS, add_placeholder, date_field


class OffSiteRequestForm(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.title_var = tk.StringVar()
        self.dept_var = tk.StringVar()
        self.position_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.companions_var = tk.StringVar()  # 비워 두면 칸이 빈 채로 들어감
        self.kind_var = tk.StringVar(value=KINDS[0])
        self.etc_var = tk.StringVar()  # 구분이 기타일 때 '기타[ ]' 안 글자
        self.start_date_var = tk.StringVar()
        self.start_time_var = tk.StringVar()
        self.end_date_var = tk.StringVar()  # 비워 두면 시작 날짜와 같은 날
        self.end_time_var = tk.StringVar()
        self.date_var = tk.StringVar()  # 신청일

        self._build_actions()
        self._build_info()
        self._build_schedule()
        self._set_today()

    def refresh_from_settings(self):
        """메인 창이 이 화면을 보여 줄 때마다 부름. 지금은 설정에서 가져오는 값이 없음"""

    def _set_today(self):
        today = dt.date.today().strftime(DATE_FORMAT)
        self.start_date_var.set(today)
        self.date_var.set(today)

    # ------------------------------------------------ 화면 틀
    def _build_actions(self):
        bar = ttk.Frame(self, padding=(10, 8, 10, 10))
        bar.pack(side="bottom", fill="x")
        ttk.Separator(self).pack(side="bottom", fill="x")
        ttk.Button(bar, text="하이웍스용 복사", style="Primary.TButton", command=self.copy_for_web).pack(side="right")
        ttk.Button(bar, text="일정 복사", style="Primary.TButton",
                   command=self.copy_schedule).pack(side="right", padx=8)

    def _entry(self, frm, var, hint, **grid):
        entry = ttk.Entry(frm, textvariable=var)
        entry.grid(sticky="ew", pady=3, **grid)
        add_placeholder(entry, hint)
        return entry

    def _text(self, frm, **grid):
        # 여러 줄 칸은 ttk 가 아니라서 테두리를 강조선(highlight)으로 한 줄 칸과 같게 그림
        txt = tk.Text(frm, height=3, font=("맑은 고딕", 10), relief="flat", borderwidth=2,
                      highlightthickness=1, highlightbackground=FIELD_BORDER, highlightcolor=FIELD_FOCUS)
        txt.grid(sticky="ew", pady=3, **grid)
        return txt

    # ------------------------------------------------ 기본 정보
    def _build_info(self):
        frm = ttk.LabelFrame(self, text=" 기본 정보 ", padding=8)
        frm.pack(fill="x", padx=10, pady=(10, 5))
        # 한 줄에 두 칸씩 (왼쪽 라벨·칸 = 0·1열, 오른쪽 = 2·3열). 칸을 만드는 순서가 Tab 이동 순서
        ttk.Label(frm, text="제목", width=9).grid(row=0, column=0, sticky="w", pady=3)
        self._entry(frm, self.title_var, "예) 출장 신청 (무등종합사회복지관)", row=0, column=1, columnspan=3)
        fields = [
            (1, 0, "부서(팀)", self.dept_var, "예) 경영지원부"),
            (1, 2, "직위", self.position_var, "예) 과장"),
            (2, 0, "성명", self.name_var, "신청자 이름 (아래 '신 청 자'에도 들어감)"),
            (2, 2, "동행자", self.companions_var, "예) 김국세 대리, 최지은 연구원  (없으면 비움)"),
        ]
        for row, col, label, var, hint in fields:
            ttk.Label(frm, text=label, width=7 if col else 9).grid(row=row, column=col, sticky="w", pady=3,
                                                                    padx=(20 if col else 0, 0))
            self._entry(frm, var, hint, row=row, column=col + 1)
        frm.columnconfigure(1, weight=1)
        frm.columnconfigure(3, weight=1)

        ttk.Label(frm, text="구분", width=9).grid(row=3, column=0, sticky="w", pady=3)
        kinds = ttk.Frame(frm)
        kinds.grid(row=3, column=1, columnspan=3, sticky="ew", pady=3)
        for kind in KINDS:
            ttk.Radiobutton(kinds, text=kind, value=kind, variable=self.kind_var,
                            command=self._kind_changed).pack(side="left", padx=(0, 14))
        self.etc_entry = ttk.Entry(kinds, textvariable=self.etc_var)
        self.etc_entry.pack(side="left", fill="x", expand=True)
        add_placeholder(self.etc_entry, "기타를 고르면 '기타[ ]' 안에 들어갈 내용")
        self._kind_changed()

    def _kind_changed(self):
        """기타 내용 칸은 구분이 기타일 때만 입력"""
        if self.kind_var.get() == "기타":
            self.etc_entry.state(["!disabled"])
        else:
            self.etc_entry.state(["disabled"])

    # ------------------------------------------------ 일시·방문처·용무
    def _build_schedule(self):
        frm = ttk.LabelFrame(self, text=" 일시 · 방문처 · 용무 ", padding=8)
        frm.pack(fill="x", padx=10, pady=5)
        when = ttk.Frame(frm)
        when.grid(row=0, column=1, sticky="w", pady=3)
        ttk.Label(frm, text="일시", width=9).grid(row=0, column=0, sticky="w", pady=3)
        # 날짜는 칸을 누르면 뜨는 달력으로 고르거나 직접 입력, 시간은 꼭 직접 입력
        for date_var, date_hint, time_var, time_hint in [(self.start_date_var, "2026.10.15", self.start_time_var, "14:00"),
                                                         (self.end_date_var, "비우면 같은 날", self.end_time_var, "16:00")]:
            if date_var is self.end_date_var:
                ttk.Label(when, text="~").pack(side="left", padx=8)
            date_field(when, date_var, date_hint, width=14).pack(side="left", padx=(0, 4))
            entry = ttk.Entry(when, textvariable=time_var, width=7)
            entry.pack(side="left")
            add_placeholder(entry, time_hint)

        ttk.Label(frm, text="방문처", width=9).grid(row=1, column=0, sticky="nw", pady=(6, 3))  # 칸 첫 줄 높이에 맞춤
        self.visit_txt = self._text(frm, row=1, column=1)
        ttk.Label(frm, text="용무", width=9).grid(row=2, column=0, sticky="nw", pady=(6, 3))
        self.purpose_txt = self._text(frm, row=2, column=1)
        ttk.Label(frm, text="방문처·용무는 한 줄에 하나씩 적으면 줄마다 '- '가 붙습니다.",
                  foreground="gray").grid(row=3, column=1, sticky="w")
        ttk.Label(frm, text="외부참석자", width=9).grid(row=4, column=0, sticky="nw", pady=(6, 3))
        self.external_txt = self._text(frm, row=4, column=1)
        self.external_txt.config(height=2)
        ttk.Label(frm, text="외부참석자는 일정에만 들어갑니다 (예: EPS-EnE - 김종근 상무 등 2명). 비우면 항목을 뺍니다.",
                  foreground="gray").grid(row=5, column=1, sticky="w")

        ttk.Label(frm, text="신청일", width=9).grid(row=6, column=0, sticky="w", pady=(8, 3))
        date_field(frm, self.date_var, "2026.10.15", width=14).grid(row=6, column=1, sticky="w", pady=(8, 3))
        frm.columnconfigure(1, weight=1)

    # ------------------------------------------------ 복사
    @staticmethod
    def _lines(text_widget):
        return [ln.strip() for ln in text_widget.get("1.0", "end").splitlines() if ln.strip()]

    def _collect(self):
        """입력 확인 후 build_html 에 넘길 doc. 빠지거나 잘못된 값이 있으면 None"""
        def warn(msg):
            messagebox.showwarning("입력 확인", msg)

        title, name = self.title_var.get().strip(), self.name_var.get().strip()
        visits, purposes = self._lines(self.visit_txt), self._lines(self.purpose_txt)
        if not title:
            return warn("제목을 입력하세요.")
        if not name:
            return warn("성명을 입력하세요.")
        start = parse_date(self.start_date_var.get())
        if start is None:
            return warn("시작 날짜를 2026.10.15 처럼 입력하세요.")
        end_text = self.end_date_var.get().strip()
        end = parse_date(end_text) if end_text else start
        if end is None:
            return warn("끝 날짜를 2026.10.15 처럼 입력하거나 비워 두세요.")
        start_time, end_time = parse_time(self.start_time_var.get()), parse_time(self.end_time_var.get())
        if not start_time:  # 비었거나('') 알아볼 수 없음(None)
            return warn("시작 시간을 14:00 처럼 입력하세요.")
        if not end_time:
            return warn("끝 시간을 16:00 처럼 입력하세요.")
        if (end, end_time) <= (start, start_time):
            return warn("끝 일시가 시작 일시보다 뒤여야 합니다.")
        if not visits:
            return warn("방문처를 입력하세요.")
        if not purposes:
            return warn("용무를 입력하세요.")
        date = parse_date(self.date_var.get())
        if date is None:
            return warn("신청일을 2026.10.15 처럼 입력하세요.")
        if self.kind_var.get() == "기타" and not self.etc_var.get().strip():
            if not messagebox.askyesno("입력 확인", "기타 내용이 비어 있습니다. '위와 같이 기타를 신청합니다.'로 넣을까요?"):
                return None
        return {
            "title": title,
            "dept": self.dept_var.get().strip(),
            "position": self.position_var.get().strip(),
            "name": name,
            "companions": self.companions_var.get().strip(),
            "kind": self.kind_var.get(),
            "etc": self.etc_var.get().strip(),
            "start": when_text(start, start_time),
            "end": when_text(end, end_time),
            "start_date": start, "start_time": start_time,  # 일정 글자용 (schedule.when_line)
            "end_date": end, "end_time": end_time,
            "visits": visits,
            "purposes": purposes,
            "external": self._lines(self.external_txt),  # 일정에만 들어감
            "date": date,
        }

    def copy_for_web(self):
        """하이웍스 등 웹 편집기에 붙여넣을 수 있게 양식 그대로의 HTML로 복사"""
        doc = self._collect()
        if not doc:
            return
        try:
            from .html_doc import copy_html
            copy_html(doc)
        except Exception as e:  # 다른 프로그램이 클립보드를 쓰는 중 등
            messagebox.showerror("복사 실패", f"클립보드에 복사하지 못했습니다.\n{e}")
            return
        messagebox.showinfo("복사 완료", "신청서 내용을 복사했습니다.\n하이웍스 작성 화면에 Ctrl+V로 붙여넣으세요.\n"
                            "서식이 틀어지면 편집기의 HTML(소스) 모드에 붙여넣으세요.")

    def copy_schedule(self):
        """일정 등록 화면에 붙여넣을 글자(txt)로 복사. 입력 확인은 하이웍스용 복사와 같음"""
        doc = self._collect()
        if not doc:
            return
        try:
            from .schedule import copy_schedule
            copy_schedule(doc)
        except Exception as e:  # 다른 프로그램이 클립보드를 쓰는 중 등
            messagebox.showerror("복사 실패", f"클립보드에 복사하지 못했습니다.\n{e}")
            return
        messagebox.showinfo("복사 완료", "일정 내용을 복사했습니다.\n일정 등록 화면에 Ctrl+V로 붙여넣으세요.")

    def reset(self):
        if not messagebox.askyesno("새로 작성", "입력한 내용을 모두 지울까요?"):
            return
        for var in (self.title_var, self.dept_var, self.position_var, self.name_var, self.companions_var,
                    self.etc_var, self.start_time_var, self.end_date_var, self.end_time_var):
            var.set("")
        self.kind_var.set(KINDS[0])
        self._kind_changed()
        for txt in (self.visit_txt, self.purpose_txt, self.external_txt):
            txt.delete("1.0", "end")
        self._set_today()
