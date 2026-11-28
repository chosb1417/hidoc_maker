"""구매 품의서 작성 화면 (메인 창 app.py 안에 들어가는 화면 조각)

구매 내용을 입력받아 한글(.hwp) 품의서 생성, 하이웍스용 복사, 견적서 불러오기를 함.
이 파일은 화면 틀·기본 정보·생성/복사, 나머지는 나눠 둔 파일에서 이어받음:
견적내역 표 = form_items.py, 붙임 목록 = form_attach.py, 견적서 불러오기 = form_quote.py.
저장 폴더 구조는 storage.py 참고.
입력 부분은 창이 작으면 스크롤되고, 맨 아래 버튼 줄(저장 위치·하이웍스용 복사·한글 생성)은 항상 보임.
저장 경로와 견적서 읽기 방식은 설정 탭에서만 바꾸고 여기서는 보여 주기만 함.
"""

import os
import datetime as dt
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

from . import OUTPUT_FOLDER
from .form_attach import AttachListMixin
from .form_items import UNITS, ItemsTableMixin
from .money import title_with_vendor
from .form_quote import QuoteLoadMixin
from .quote_reader import READ_MODES
from .storage import attach_types, company_folders, copy_attachments, safe_filename, unique_path
from ..settings import DEFAULT_SAVE_DIR, get_setting, output_dir
from ..widgets import FIELD_BORDER, FIELD_FOCUS, add_placeholder, add_suggestions


# ---------------------------------------------------------------- GUI
class PurchaseRequestForm(ItemsTableMixin, AttachListMixin, QuoteLoadMixin, ttk.Frame):

    def __init__(self, master):
        super().__init__(master)
        self.target_var = tk.StringVar()
        self.title_var = tk.StringVar()
        self.vendor_var = tk.StringVar()
        self.payment_var = tk.StringVar()  # 비워 두면 품의서에서 4번 지급방식 항목을 뺌
        self.shop_var = tk.StringVar()  # 온라인 구매(쿠팡 등) 주소. 비워 두면 구매처 항목을 뺌
        self.vat_note_var = tk.BooleanVar(value=False)  # 견적금액 뒤 'VAT포함' 표기
        self.unit_var = tk.StringVar(value=UNITS[0])  # 견적내역 표 위 '(단위 : 개, 원)'의 수량 단위. 목록에 없으면 직접 입력
        self.money_unit_var = tk.StringVar(value="원")  # 표 안 금액 단위(원·천원·백만원). 견적금액 문장은 항상 원

        self._build_actions()  # 맨 아래 버튼 줄을 먼저 붙여야 창이 작아도 가려지지 않음
        self._build_scroller()
        self._build_info()
        self._build_items()
        self._build_attach()
        self.refresh_from_settings()

    def refresh_from_settings(self):
        """설정 탭에서 바꾼 값(저장 경로, 읽기 방식, 붙임 종류)을 반영. 메인 창이 이 화면을 보여 줄 때마다 부름"""
        mode_label = {v: k for k, v in READ_MODES.items()}.get(get_setting("read_mode"), "로컬 (무료)")
        self.read_mode_lbl.config(text=f"읽기 방식: {mode_label}  (설정 탭에서 변경)")
        self.save_lbl.config(text=f"{output_dir(self._save_dir(), OUTPUT_FOLDER)}\\기업명\\날짜 폴더에 저장")
        self.attach_kind_box.config(values=attach_types())
        self._refresh_vendors()

    @staticmethod
    def _save_dir():
        return get_setting("save_dir").strip() or DEFAULT_SAVE_DIR

    def _refresh_vendors(self):
        """견적처 드롭다운 목록 = 저장 경로\\hidoc_output\\품의서 안의 기업 폴더"""
        self.vendor_box.config(values=company_folders(self._save_dir(), OUTPUT_FOLDER))

    # ------------------------------------------------ 화면 틀
    def _build_actions(self):
        bar = ttk.Frame(self, padding=(10, 8, 10, 10))
        bar.pack(side="bottom", fill="x")
        ttk.Separator(self).pack(side="bottom", fill="x")
        ttk.Button(bar, text="한글 생성", style="Primary.TButton", command=self.generate).pack(side="right")
        ttk.Button(bar, text="하이웍스용 복사", style="Primary.TButton",
                   command=self.copy_for_web).pack(side="right", padx=8)
        ttk.Button(bar, text="저장 폴더 열기", command=self.open_folder).pack(side="left")
        self.save_lbl = ttk.Label(bar, foreground="gray")
        self.save_lbl.pack(side="left", padx=8)

    def _build_scroller(self):
        """입력 부분을 담는 스크롤 영역. 창이 충분히 크면 창 높이에 맞춰 늘어나고(견적내역 표가 커짐), 작으면 스크롤"""
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, yscrollincrement=20)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = ttk.Frame(self.canvas)
        self.body_win = self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.canvas.bind("<Configure>", self._fit_body)
        self.bind_all("<MouseWheel>", self._on_wheel, add="+")

    def _fit_body(self, _e=None):
        ch = self.canvas.winfo_height()
        need = self.body.winfo_reqheight()
        self.canvas.itemconfig(self.body_win, width=self.canvas.winfo_width(), height=max(need, ch))
        self.canvas.config(scrollregion=(0, 0, 0, max(need, ch)))
        if need > ch and not self.scrollbar.winfo_ismapped():
            self.scrollbar.pack(side="right", fill="y", before=self.canvas)
        elif need <= ch and self.scrollbar.winfo_ismapped():
            self.scrollbar.pack_forget()
            self.canvas.yview_moveto(0)

    def _on_wheel(self, e):
        """마우스 휠로 입력 부분 스크롤. 표·여러 줄 칸 위에서는 그 칸이 스스로 스크롤하므로 건드리지 않음"""
        if not self.winfo_ismapped() or not self.scrollbar.winfo_ismapped():
            return
        w = self.winfo_containing(e.x_root, e.y_root)
        if w is None or not str(w).startswith(str(self.canvas)) or isinstance(w, (ttk.Treeview, tk.Text, tk.Listbox)):
            return
        self.canvas.yview_scroll(-3 if e.delta > 0 else 3, "units")

    # ------------------------------------------------ 기본 정보
    def _build_info(self):
        frm = ttk.LabelFrame(self.body, text=" 기본 정보 ", padding=8)
        frm.pack(fill="x", padx=10, pady=(10, 5))
        # 한 줄에 두 칸씩 (왼쪽 라벨·칸 = 0·1열, 오른쪽 = 2·3열). 칸을 만드는 순서가 Tab 이동 순서
        fields = [
            (0, 0, "제목", self.title_var, "필수. 끝에 (견적처) 자동  예) 제작 세트 구매의 건"),
            (0, 2, "견적처", self.vendor_var, "기업명 (▼ 기존 기업 선택 또는 새로 입력)"),
            (1, 0, "구매대상", self.target_var, "예) G.Eye-Parking H100 Multi 설계 및 3대 제작 선금"),
            (1, 2, "구매처", self.shop_var, "온라인 구매 주소(URL)  (비우면 항목 뺌)"),
            (2, 0, "지급방식", self.payment_var, f"예) {get_setting('payment_example')}  (비우면 항목 뺌)"),
        ]
        for row, col, label, var, hint in fields:
            # 오른쪽 라벨은 왼쪽 칸과 띄우고, 라벨 글자가 짧아 폭도 좁게
            ttk.Label(frm, text=label, width=7 if col else 9).grid(row=row, column=col, sticky="w", pady=3,
                                                                    padx=(20 if col else 0, 0))
            if var is self.vendor_var:
                # 직접 입력도 되는 드롭다운. 목록은 hidoc_output\품의서 안의 기업 폴더 (열 때마다 새로 읽음)
                entry = self.vendor_box = ttk.Combobox(frm, textvariable=var, postcommand=self._refresh_vendors,
                                                       style="Wide.TCombobox")  # 화살표 버튼을 넓게
                # 입력하는 동안에도 같은 글자가 들어간 기존 기업을 칸 아래에 보여 줌
                add_suggestions(entry, var, lambda: company_folders(self._save_dir(), OUTPUT_FOLDER))
            else:
                entry = ttk.Entry(frm, textvariable=var)
            span = 3 if var is self.payment_var else 1  # 지급방식: 오른쪽 짝이 없어 줄 끝까지
            entry.grid(row=row, column=col + 1, columnspan=span, sticky="ew", pady=3)
            add_placeholder(entry, hint)
        frm.columnconfigure(1, weight=3)  # 구매대상·제목이 더 길어서 왼쪽 칸을 넓게
        frm.columnconfigure(3, weight=2)

        ttk.Label(frm, text="지급 상세", width=9).grid(row=3, column=0, sticky="nw", pady=(6, 3))  # 칸 첫 줄 높이에 맞춤
        # 여러 줄 칸은 ttk 가 아니라서 테두리를 강조선(highlight)으로 한 줄 칸과 같게 그림
        self.detail_txt = tk.Text(frm, height=2, font=("맑은 고딕", 10), relief="flat", borderwidth=2,
                                  highlightthickness=1, highlightbackground=FIELD_BORDER,
                                  highlightcolor=FIELD_FOCUS)
        self.detail_txt.grid(row=3, column=1, columnspan=3, sticky="ew", pady=3)  # 예시 글자 없음 (여러 줄 칸은 겹쳐 그려야 해서)

    # ------------------------------------------------ 생성
    @staticmethod
    def _lines(text_widget):
        return [ln.strip() for ln in text_widget.get("1.0", "end").splitlines() if ln.strip()]

    def _collect(self):
        """입력 확인 후 (doc, items, attaches). 빠진 값이 있으면 None"""
        target = self.target_var.get().strip()
        vendor = self.vendor_var.get().strip()
        title = self.title_var.get().strip()
        items = self._item_list()
        if not title:  # 제목은 직접 입력(필수). 업체명은 끝에 자동으로 붙임 (title_with_vendor)
            messagebox.showwarning("입력 확인", "제목을 입력하세요.  예) 제작 세트 구매의 건\n(끝에 견적처 이름은 자동으로 붙습니다)")
            return None
        if not target:
            messagebox.showwarning("입력 확인", "구매대상을 입력하세요.")
            return None
        if not vendor:
            messagebox.showwarning("입력 확인", "견적처(기업명)를 입력하세요.")
            return None
        if not items:
            messagebox.showwarning("입력 확인", "견적내역을 1개 이상 추가하세요.")
            return None
        attaches = [self.attaches[iid] for iid in self.attach_tree.get_children()]
        doc = {
            "target": target,
            "title": title_with_vendor(title, vendor),  # 회사 지침: 제목 끝에 업체명
            "vendor": vendor,
            "payment": self.payment_var.get().strip(),
            "vat_note": self.vat_note_var.get(),
            "unit": self.unit_var.get().strip() or UNITS[0],
            "money_unit": self.money_unit_var.get(),
            "payment_detail": self._lines(self.detail_txt),
            "shop": self.shop_var.get().strip(),
            "attach": [self._attach_values(a)[0] for a in attaches],
        }
        return doc, items, attaches

    def copy_for_web(self):
        """하이웍스 등 웹 편집기에 붙여넣을 수 있게 정렬을 유지한 HTML로 복사.
        붙임 파일도 한글 생성 때와 같은 폴더에 저장 (붙임 파일이 없으면 폴더를 만들지 않음)"""
        collected = self._collect()
        if not collected:
            return
        doc, items, attaches = collected
        copied, company_dir = [], None
        if any(a["src"] for a in attaches):
            saved = self._save_folder(doc["vendor"], attaches)
            if not saved:
                return
            company_dir, folder, date = saved
            try:
                copied = self._copy_attaches(attaches, company_dir, folder, date, set())
            except OSError as e:  # 덮어쓸 파일이 열려 있음 등
                messagebox.showerror("저장 실패", f"붙임 파일을 저장하지 못했습니다.\n{getattr(e, 'filename', None) or e}")
                return
        try:
            from .html_doc import copy_html
            copy_html(doc, items)
        except Exception as e:  # 다른 프로그램이 클립보드를 쓰는 중 등
            messagebox.showerror("복사 실패", f"클립보드에 복사하지 못했습니다.\n{e}")
            return
        msg = ("품의서 내용을 복사했습니다.\n하이웍스 작성 화면에 Ctrl+V로 붙여넣으세요.\n"
               "서식이 틀어지면 편집기의 HTML(소스) 모드에 붙여넣으세요.")
        if copied:
            msg += f"\n\n붙임 파일 저장 ({company_dir.name} 폴더 기준):\n" + "\n".join(copied)
        messagebox.showinfo("복사 완료", msg)

    def _save_folder(self, vendor, attaches):
        """붙임 원본이 모두 있는지 확인하고 저장 폴더(hidoc_output\\품의서\\기업명\\날짜)를 만듦.
        (기업 폴더, 날짜 폴더, 날짜) 를 돌려주고, 문제가 있으면 알리고 None"""
        missing = [a["src"] for a in attaches if a["src"] and not Path(a["src"]).is_file()]
        if missing:
            messagebox.showerror("붙임 파일 없음", "다음 파일을 찾을 수 없습니다.\n" + "\n".join(missing))
            return None
        date = f"{dt.date.today():%y%m%d}"
        company_dir = output_dir(self._save_dir(), OUTPUT_FOLDER) / safe_filename(vendor)  # 저장 경로 안의 hidoc_output\품의서\기업명
        folder = company_dir / date
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            messagebox.showerror("저장 실패", f"폴더를 만들 수 없습니다.\n{folder}\n{e}")
            return None
        return company_dir, folder, date

    def _copy_attaches(self, attaches, company_dir, folder, date, taken):
        """붙임 파일을 이름을 바꿔 저장 폴더에 복사 (같은 이름이 있으면 덮어씀, storage.copy_attachments)"""
        return copy_attachments([(a["kind"], self._attach_name(a), a["src"], self._as_is(a)) for a in attaches],
                                company_dir, folder, date, taken)

    def generate(self):
        collected = self._collect()
        if not collected:
            return
        doc, items, attaches = collected
        saved = self._save_folder(doc["vendor"], attaches)
        if not saved:
            return
        company_dir, folder, date = saved
        taken = set()
        path = unique_path(folder / f"[품의서]{safe_filename(doc['vendor'])}_{date}.hwp", taken)

        self.winfo_toplevel().config(cursor="watch")
        self.update()
        try:
            from .hwp_doc import build_hwp
            if not build_hwp(doc, items, path):
                messagebox.showerror("저장 실패", f"한글 파일을 저장하지 못했습니다.\n{path}")
                return
            copied = self._copy_attaches(attaches, company_dir, folder, date, taken)
        except PermissionError as e:
            messagebox.showerror("저장 실패", f"파일이 열려 있어 저장할 수 없습니다.\n{e.filename}")
            return
        except Exception as e:  # 한글 미설치, 자동화 오류 등
            messagebox.showerror("한글 오류", "한글 문서를 만들 수 없습니다.\n"
                                 f"한컴오피스 한글이 설치되어 있는지 확인하세요.\n\n{e}")
            return
        finally:
            self.winfo_toplevel().config(cursor="")

        msg = f"생성되었습니다.\n{path}"
        if copied:
            msg += f"\n\n붙임 파일 ({company_dir.name} 폴더 기준):\n" + "\n".join(copied)
        if messagebox.askyesno("완료", msg + "\n\n폴더를 여시겠습니까?"):
            os.startfile(folder)

    def open_folder(self):
        folder = output_dir(self._save_dir(), OUTPUT_FOLDER)
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(folder)

    def reset(self):
        if not messagebox.askyesno("새로 작성", "입력한 내용을 모두 지울까요?"):
            return
        for var in (self.target_var, self.title_var, self.vendor_var, self.payment_var, self.shop_var):
            var.set("")
        self.vat_note_var.set(False)
        self.unit_var.set(UNITS[0])
        self.money_unit_var.set("원")
        self._clear_items()
        self.detail_txt.delete("1.0", "end")
        self._reset_attach()
        self._set_note("")

