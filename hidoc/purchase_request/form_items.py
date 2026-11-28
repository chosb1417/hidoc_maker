"""구매 품의서 작성 화면 - 견적내역 표 (form.py 의 PurchaseRequestForm 이 이어받음)

표 칸을 누르면 그 자리에 입력칸이 뜨고, 세액구분은 메뉴로 고름. 표 아래에 단위와 합계.
화면 틀(self.body, self._fit_body)은 form.py, 견적서 불러오기(self.load_quote)는 form_quote.py.
"""

import tkinter as tk
from tkinter import ttk

from .money import MONEY_UNITS, VAT_MODES, split_amount
from ..widgets import TABLE_FONT, stripe_rows, style_table

NOTICE_COLOR = "#b45309"  # 주황: 안내·확인할 점
EDIT_COLS = ["name", "qty", "price", "vat", "note"]  # 견적내역 표에서 입력하는 열 (나머지는 계산값)
NEW_ROW = "new"  # 견적내역 표 맨 아래 '새 품목' 줄
NEW_ROW_TEXT = ("＋ 여기를 눌러 새 품목 입력",)
UNITS = ["개", "식", "대", "EA", "세트", "박스", "권", "건"]  # 수량 단위 목록 (첫 값이 기본값)
VAT_HELP = {"별도": "별도  (단가 + 10%)", "포함": "포함  (단가에 부가세 포함)", "없음": "없음  (면세)"}  # 세액구분 메뉴 글자


class ItemsTableMixin:
    TREE_COLS = ["name", "qty", "price", "vat", "supply", "tax", "total", "note"]

    def _set_note(self, text, color=NOTICE_COLOR):
        self.quote_note.config(text=text, foreground=color)
        if text:
            self.note_row.pack(fill="x", pady=(0, 6), before=self.tree_frm)
        else:
            self.note_row.pack_forget()
        self.after_idle(self._fit_body)  # 줄이 생기고 없어지면 스크롤 높이도 바뀜

    # ------------------------------------------------ 견적내역
    def _build_items(self):
        # 세액구분 설명(별도 = 단가+10% 등)은 세액구분 메뉴 글자에 들어 있음 (VAT_HELP)
        frm = ttk.LabelFrame(self.body, padding=8, text=" 견적내역  (칸을 누르면 바로 입력) ")
        frm.pack(fill="both", expand=True, padx=10, pady=5)

        # 표 위 도구 줄: 왼쪽은 견적서 불러오기(읽은 품목으로 이 표를 채움), 오른쪽은 표 편집
        tools = ttk.Frame(frm)
        tools.pack(fill="x", pady=(0, 6))
        self.quote_btn = ttk.Button(tools, text="견적서 불러오기…", command=self.load_quote)
        self.quote_btn.pack(side="left")
        self.read_mode_lbl = ttk.Label(tools, foreground="gray")
        self.read_mode_lbl.pack(side="left", padx=10)
        ttk.Button(tools, text="선택한 줄 삭제", command=self.delete_item).pack(side="right")
        # Menubutton 은 Windows 테마에서 테두리 없이 보여서, 옆 버튼과 같은 모양의 버튼 아래로 메뉴를 띄움
        vat_all = ttk.Button(tools, text="세액구분 일괄 변경 ▾")
        vat_all.config(command=lambda: self._vat_all_menu(self).tk_popup(
            vat_all.winfo_rootx(), vat_all.winfo_rooty() + vat_all.winfo_height()))
        vat_all.pack(side="right", padx=(0, 6))
        # 그 아래 줄: 읽는 동안은 진행 막대 + 상태(_busy), 끝나면 불러온 결과·확인할 점. 내용이 있을 때만 보임
        self.note_row = ttk.Frame(frm)
        self.quote_progress = ttk.Progressbar(self.note_row, mode="indeterminate", length=120)
        self.quote_note = ttk.Label(self.note_row, foreground=NOTICE_COLOR, justify="left", wraplength=860)
        self.quote_note.pack(side="left")

        heads = ["품목", "수량", "단가", "세액구분", "공급가액", "세액", "합계", "비고"]
        widths = [250, 55, 105, 85, 110, 95, 115, 110]
        tree_frm = self.tree_frm = ttk.Frame(frm)
        tree_frm.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tree_frm, columns=self.TREE_COLS, show="headings", height=7)
        for c, h, w in zip(self.TREE_COLS, heads, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, minwidth=40, anchor={"name": "w", "note": "w", "vat": "center"}.get(c, "e"))
        self.tree.tag_configure("new", foreground="gray")
        style_table(self.tree)
        sb = ttk.Scrollbar(tree_frm, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<Button-1>", self._on_tree_click, add="+")
        self.tree.bind("<Delete>", lambda _e: self.delete_item())
        # 표 크기가 바뀌거나 표를 스크롤하면 떠 있는 입력칸 자리가 어긋나므로 입력을 마침
        self.tree.bind("<Configure>", lambda _e: self._end_edit(), add="+")  # add: style_table 의 칸선 맞춤도 유지
        self.tree.bind("<MouseWheel>", lambda _e: self._end_edit(), add="+")
        self.items: dict[str, dict] = {}  # tree iid -> item (맨 아래 '새 품목' 줄은 빠짐)
        self.editor = None  # 지금 떠 있는 입력칸
        self.edit_cell = None  # (줄, 열)
        self.tree.insert("", "end", iid=NEW_ROW, values=NEW_ROW_TEXT, tags=("new",))

        self.tree.heading("vat", command=self._vat_all_popup)  # 제목 칸 '세액구분'을 눌러도 일괄 변경 메뉴

        # 표 아래: 왼쪽 견적금액 표기, 오른쪽 합계
        sum_row = ttk.Frame(frm)
        sum_row.pack(fill="x", pady=(8, 0))
        ttk.Checkbutton(sum_row, text="견적금액에 'VAT포함' 표기", variable=self.vat_note_var).pack(side="left")
        ttk.Label(sum_row, text="단위").pack(side="left", padx=(24, 6))
        ttk.Combobox(sum_row, textvariable=self.unit_var, values=UNITS, width=5).pack(side="left")
        ttk.Label(sum_row, text=",").pack(side="left", padx=2)
        # 금액 단위는 표 숫자를 나누는 값이 정해져 있어야 하므로 목록에서만 고름
        ttk.Combobox(sum_row, textvariable=self.money_unit_var, values=list(MONEY_UNITS), width=6,
                     state="readonly").pack(side="left")
        unit_preview = ttk.Label(sum_row, foreground="gray")
        unit_preview.pack(side="left", padx=(8, 0))

        def show_unit(*_):
            unit_preview.config(text=f"→ 표 위에 (단위 : {self.unit_var.get().strip() or UNITS[0]}, "
                                     f"{self.money_unit_var.get()})")
        self.unit_var.trace_add("write", show_unit)
        self.money_unit_var.trace_add("write", show_unit)
        show_unit()
        self.total_lbl = ttk.Label(sum_row, font=("맑은 고딕", 11, "bold"))
        self.total_lbl.pack(side="right", padx=(0, 4))
        self._refresh()
        self._set_note("")

    # ------------------------------------------------ 품목 조작 (표 칸을 누르면 그 자리에 입력칸이 뜸)
    def _row_values(self, d):
        supply, tax = split_amount(d["qty"], d["price"], d["vat"])
        # 세액구분 뒤 ▾ : 눌러서 고르는 칸이라는 표시 (표에만 보이고 값에는 안 들어감)
        return (d["name"], f"{d['qty']:,}", f"{d['price']:,}", f"{d['vat']}  ▾", f"{supply:,}", f"{tax:,}",
                f"{supply + tax:,}", d["note"])

    def _insert_item(self, d):
        iid = self.tree.insert("", "end", values=self._row_values(d))
        self.items[iid] = d
        self.tree.move(NEW_ROW, "", "end")  # '새 품목' 줄은 항상 맨 아래
        stripe_rows(self.tree)
        return iid

    def _on_tree_click(self, e):
        if self.tree.identify_region(e.x, e.y) != "cell":  # 제목 줄·열 경계(너비 끌기)는 그대로
            self._end_edit()
            return
        row = self.tree.identify_row(e.y)
        col = self.TREE_COLS[int(self.tree.identify_column(e.x)[1:]) - 1]
        if row == NEW_ROW:
            col = "name"  # 새 품목은 품목 이름부터
        if col in EDIT_COLS:
            self.after_idle(self._begin_edit, row, col)  # 줄 선택(기본 동작)이 끝난 뒤에 띄움
        else:
            self._end_edit()  # 공급가액·세액·합계는 계산값이라 입력 안 함

    def _begin_edit(self, row, col, keyboard=False):
        self._end_edit()
        if not self.tree.exists(row):
            return
        self.tree.see(row)
        self.update_idletasks()
        box = self.tree.bbox(row, col)
        if not box:
            return
        x, y, w, h = box
        if col == "vat":  # 세 가지 중 고르기: 칸 바로 아래에 메뉴
            menu = tk.Menu(self, tearoff=0)
            for m in VAT_MODES:
                menu.add_command(label=VAT_HELP[m], command=lambda m=m: self._vat_chosen(row, m, keyboard))
            menu.tk_popup(self.tree.winfo_rootx() + x, self.tree.winfo_rooty() + y + h)
            return
        d = self.items.get(row)
        value = "" if d is None else d[col]
        ed = ttk.Entry(self.tree, justify="right" if col in ("qty", "price") else "left", font=TABLE_FONT)
        ed.insert(0, f"{value:,}" if isinstance(value, int) else value)
        ed.select_range(0, "end")
        ed.place(x=x, y=y, width=w, height=h)
        ed.focus_set()
        ed.bind("<Return>", lambda _e: self._edit_next(1))
        ed.bind("<Tab>", lambda _e: self._edit_next(1))
        ed.bind("<Shift-Tab>", lambda _e: self._edit_next(-1))
        ed.bind("<Escape>", lambda _e: self._end_edit(commit=False))
        ed.bind("<FocusOut>", lambda _e: self._end_edit() if self.editor is ed else None)
        if col == "qty":
            ed.bind("<Up>", lambda _e: self._step_qty(ed, 1))
            ed.bind("<Down>", lambda _e: self._step_qty(ed, -1))
        self.editor, self.edit_cell = ed, (row, col)

    @staticmethod
    def _step_qty(ed, step):
        try:
            qty = int(ed.get().replace(",", "").strip() or 0)
        except ValueError:
            qty = 0
        ed.delete(0, "end")
        ed.insert(0, f"{max(1, qty + step):,}")
        return "break"  # ↑↓ 키의 기본 동작은 막음

    def _end_edit(self, commit=True):
        """떠 있는 입력칸을 닫고 값을 반영. 반영된 줄(새 품목이면 새로 생긴 줄)을 돌려줌"""
        ed = self.editor
        if ed is None:
            return None
        self.editor = None
        row, col = self.edit_cell
        text = ed.get()
        ed.destroy()
        return self._set_cell(row, col, text) if commit else row

    def _set_cell(self, row, col, text):
        text = text.strip()
        if row == NEW_ROW:
            if not text:
                return None
            return self._insert_item({"name": text, "qty": 1, "price": 0, "vat": "별도", "note": ""})
        d = self.items[row]
        if col in ("qty", "price"):
            try:
                n = int(text.replace(",", ""))
                if n < (1 if col == "qty" else 0):
                    raise ValueError
            except ValueError:
                self.bell()  # 숫자가 아니면 원래 값 그대로
                return row
            d[col] = n
        elif col == "name" and not text:
            self.bell()  # 품목 이름은 비울 수 없음 (줄을 없애려면 삭제)
            return row
        else:
            d[col] = text
        self._refresh()
        return row

    def _vat_chosen(self, row, mode, keyboard):
        if row in self.items:
            self.items[row]["vat"] = mode
            self._refresh()
            if keyboard:  # Tab·Enter 로 왔으면 다음 칸(비고)으로 이어서
                self._begin_edit(row, "note", keyboard=True)

    def _vat_all_menu(self, master):
        menu = tk.Menu(master, tearoff=0)
        for m in VAT_MODES:
            menu.add_command(label=f"모두 {VAT_HELP[m]}", command=lambda m=m: self._set_vat_all(m))
        return menu

    def _vat_all_popup(self):
        self._vat_all_menu(self).tk_popup(self.winfo_pointerx(), self.winfo_pointery())

    def _set_vat_all(self, mode):
        """모든 품목의 세액구분을 한 번에 바꿈"""
        self._end_edit()
        for d in self.items.values():
            d["vat"] = mode
        self._refresh()

    def _edit_next(self, step):
        """Tab·Enter: 다음 칸, Shift+Tab: 이전 칸. 줄 끝에서는 다음 줄 품목으로 (마지막이면 새 품목 줄)"""
        col = self.edit_cell[1]
        row = self._end_edit()
        if row is None:  # 새 품목 줄을 비운 채로 넘어감
            return "break"
        rows = list(self.tree.get_children())
        i = EDIT_COLS.index(col) + step
        if 0 <= i < len(EDIT_COLS):
            self._begin_edit(row, EDIT_COLS[i], keyboard=True)
        else:
            j = rows.index(row) + (1 if i > 0 else -1)
            if 0 <= j < len(rows):
                self._begin_edit(rows[j], EDIT_COLS[0] if i > 0 else EDIT_COLS[-1], keyboard=True)
        return "break"

    def delete_item(self):
        self._end_edit(commit=False)
        for iid in self.tree.selection():
            if iid != NEW_ROW:
                self.tree.delete(iid)
                self.items.pop(iid, None)
        self._refresh()

    def _clear_items(self):
        self._end_edit(commit=False)
        for iid in list(self.items):
            self.tree.delete(iid)
        self.items.clear()
        self._refresh()

    def _item_list(self):
        return [self.items[iid] for iid in self.tree.get_children() if iid != NEW_ROW]

    def _refresh(self):
        for iid, d in self.items.items():
            self.tree.item(iid, values=self._row_values(d))
        stripe_rows(self.tree)
        amounts = [split_amount(i["qty"], i["price"], i["vat"]) for i in self._item_list()]
        supply = sum(s for s, _ in amounts)
        tax = sum(t for _, t in amounts)
        self.total_lbl.config(text=f"공급가액 {supply:,}  +  세액 {tax:,}  =  총계 ₩{supply + tax:,}")
