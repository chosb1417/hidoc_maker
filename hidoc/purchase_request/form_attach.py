"""구매 품의서 작성 화면 - 붙임 목록 (form.py 의 PurchaseRequestForm 이 이어받음)

종류·이름·부수·파일을 입력해 목록에 추가하고, 목록의 줄을 고르면 고치거나 지움.
복사될 파일 이름 규칙은 storage.py.
"""

import datetime as dt
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

from .storage import attach_line, attach_types, copy_name
from ..settings import get_setting
from ..widgets import add_placeholder, stripe_rows, style_table


def set_edit_mode(add_btn, edit_btns, editing):
    """목록에서 줄을 고르면 [추가] 대신 [수정 저장][삭제][취소]를 보여 줌 (같은 줄이 두 번 추가되는 것 방지)"""
    for b in (add_btn, *edit_btns):
        b.pack_forget()
    for b in (edit_btns if editing else [add_btn]):
        b.pack(side="left", fill="x", expand=True, padx=(0, 2))


class AttachListMixin:
    def _build_attach(self):
        parent = ttk.LabelFrame(self.body, text=" 붙임  (마지막 줄에 '끝.' 자동 · 목록의 줄을 더블클릭하면 파일 연결) ",
                                padding=8)
        parent.pack(fill="x", padx=10, pady=(5, 10))
        self.attach_kind = tk.StringVar()  # 처음엔 비워 두고 칸 안에 '선택' 표시
        self.attach_name = tk.StringVar()
        self.attach_count = tk.StringVar(value="1")
        self.attach_src = tk.StringVar()
        self.attach_as_is = tk.BooleanVar(value=False)  # 쓴 이름을 그대로 파일 이름으로 ([종류]·날짜 없이)

        row = ttk.Frame(parent)
        row.pack(fill="x")
        ttk.Label(row, text="종류").pack(side="left")
        # 목록에 없는 종류도 직접 입력 가능
        self.attach_kind_box = ttk.Combobox(row, textvariable=self.attach_kind, values=attach_types(), width=13,
                                            style="Wide.TCombobox")  # 화살표 버튼을 넓게
        self.attach_kind_box.pack(side="left", padx=(4, 10))
        add_placeholder(self.attach_kind_box, "선택")
        ttk.Label(row, text="이름").pack(side="left")
        name = ttk.Entry(row, textvariable=self.attach_name, width=24)
        name.pack(side="left", padx=(4, 4), fill="x", expand=True)
        add_placeholder(name, "비우면 [종류]기업명_날짜")  # 복사될 파일 이름 규칙 (storage.copy_name)
        # 체크하면 복사될 파일 이름이 [종류]이름_날짜 대신 쓴 이름 그대로 (이름을 비우면 체크해도 [종류]기업명_날짜)
        ttk.Checkbutton(row, text="그대로 파일명", variable=self.attach_as_is).pack(side="left", padx=(0, 10))
        ttk.Label(row, text="부수").pack(side="left")
        # 입력칸 + [+][−] 버튼 (키보드 ↑↓도). 숫자 칸(Spinbox)은 화살표가 위아래로 쌓여 다른 칸보다 높아서 안 씀
        count = ttk.Entry(row, textvariable=self.attach_count, width=3, justify="center")
        count.pack(side="left", padx=(4, 2), fill="y")
        for text, step in (("+", 1), ("−", -1)):
            ttk.Button(row, text=text, width=2, style="Step.TButton",
                       command=lambda s=step: self._step_count(s)).pack(side="left", fill="y", padx=(0, 2))
        count.bind("<Up>", lambda _e: self._step_count(1))
        count.bind("<Down>", lambda _e: self._step_count(-1))
        ttk.Frame(row, width=8).pack(side="left")
        ttk.Label(row, text="파일").pack(side="left")
        ttk.Entry(row, textvariable=self.attach_src, state="readonly", width=12).pack(
            side="left", padx=(4, 2), fill="x", expand=True)
        ttk.Button(row, text="파일…", width=5, command=self.choose_attach_file).pack(side="left", padx=(0, 10))
        self.attach_btns = ttk.Frame(row, width=230)
        self.attach_btns.pack(side="left")
        self.attach_add_btn = ttk.Button(self.attach_btns, text="추가", command=self.add_attach)
        self.attach_edit_btns = [ttk.Button(self.attach_btns, text="수정 저장", command=self.update_attach),
                                 ttk.Button(self.attach_btns, text="삭제", command=self.delete_attach),
                                 ttk.Button(self.attach_btns, text="취소", command=self.cancel_attach)]
        set_edit_mode(self.attach_add_btn, self.attach_edit_btns, False)

        self.attach_tree = ttk.Treeview(parent, columns=("line", "src"), show="headings", height=4)
        self.attach_tree.heading("line", text="붙임 표기")
        self.attach_tree.heading("src", text="첨부 파일 (원본 → 복사될 이름)")
        self.attach_tree.column("line", width=260)
        self.attach_tree.column("src", width=600)
        self.attach_tree.pack(fill="both", expand=True, pady=(6, 0))
        style_table(self.attach_tree)
        self.attach_tree.bind("<<TreeviewSelect>>", self._on_attach_select)
        self.attach_tree.bind("<Double-1>", self.choose_attach_file)
        self.attaches: dict[str, dict] = {}  # tree iid -> {kind, name, count, src}. 처음에는 비어 있음
        self.vendor_var.trace_add("write", lambda *_: self._refresh_attach())

    def _attach_name(self, a):
        return a["name"] or self.vendor_var.get().strip()

    @staticmethod
    def _as_is(a):
        """'이름 그대로 파일명'은 이름을 썼을 때만 (비어 있으면 [종류]기업명_날짜)"""
        return bool(a.get("as_is") and a["name"])

    def _copy_name(self, a, date):
        return copy_name(a["kind"], self._attach_name(a), a["src"], date, self._as_is(a))

    def _attach_values(self, a):
        # 같은 종류가 여러 개면 '견적서_AMP 1부.'처럼 이름으로 구별, 하나면 '견적서 1부.'
        same_kind = sum(b["kind"] == a["kind"] for b in self.attaches.values())
        line = attach_line(a["kind"], a["count"], self._attach_name(a) if same_kind > 1 else "")
        if not a["src"]:
            return line, ""
        return line, f"{Path(a['src']).name}  →  {self._copy_name(a, f'{dt.date.today():%y%m%d}')}"

    def _insert_attach(self, a):
        iid = self.attach_tree.insert("", "end")
        self.attaches[iid] = a
        self._refresh_attach()  # 같은 종류가 늘면 다른 줄 표기도 바뀜

    def _refresh_attach(self):
        for iid, a in self.attaches.items():
            self.attach_tree.item(iid, values=self._attach_values(a))
        stripe_rows(self.attach_tree)

    def _read_attach(self):
        kind = self.attach_kind.get().strip()
        if not kind:
            messagebox.showwarning("입력 확인", "붙임 문서 종류를 선택하세요.")
            return None
        try:
            count = max(1, int(self.attach_count.get()))
        except ValueError:
            count = 1
        return {"kind": kind, "name": self.attach_name.get().strip(), "count": count, "src": self.attach_src.get(),
                "as_is": self.attach_as_is.get()}

    def _step_count(self, step):
        try:
            count = int(self.attach_count.get().strip() or 0)
        except ValueError:
            count = 0
        self.attach_count.set(str(max(1, count + step)))
        return "break"  # ↑↓ 키의 기본 동작은 막음

    def _clear_attach_entry(self):
        self.attach_kind.set("")  # 다음 붙임도 종류를 새로 고르게 ('선택' 표시)
        self.attach_name.set("")
        self.attach_count.set("1")
        self.attach_src.set("")
        self.attach_as_is.set(False)

    def choose_attach_file(self, _e=None):
        """목록에서 선택한 붙임이 있으면 바로 연결, 없으면 새로 추가할 항목용으로 입력칸에만 채움"""
        if _e is not None:  # 더블클릭: 클릭한 줄을 대상으로
            iid = self.attach_tree.identify_row(_e.y)
            if not iid:
                return
            self.attach_tree.selection_set(iid)
        sel = self.attach_tree.selection()
        a = self.attaches[sel[0]] if sel else None
        title = f"붙임 파일 선택 - [{a['kind']}]" if a else "붙임 파일 선택"
        path = filedialog.askopenfilename(title=title, initialdir=get_setting("attach_dir"), parent=self)
        if not path:
            return
        self.attach_src.set(path)
        if a:
            a["src"] = path
            self.attach_tree.item(sel[0], values=self._attach_values(a))

    def add_attach(self):
        a = self._read_attach()
        if a:
            self._insert_attach(a)
            self._clear_attach_entry()

    def update_attach(self):
        sel = self.attach_tree.selection()
        if not sel:
            return
        a = self._read_attach()
        if a:
            self.attaches[sel[0]] = a
            self._refresh_attach()
            self.cancel_attach()

    def cancel_attach(self):
        self.attach_tree.selection_remove(self.attach_tree.selection())
        self._clear_attach_entry()
        set_edit_mode(self.attach_add_btn, self.attach_edit_btns, False)

    def _reset_attach(self):
        """붙임 목록을 비우고 입력칸을 처음 상태로"""
        self.attach_tree.delete(*self.attach_tree.get_children())
        self.attaches.clear()
        self.attach_kind.set("")
        self.cancel_attach()

    def delete_attach(self):
        for iid in self.attach_tree.selection():
            self.attach_tree.delete(iid)
            self.attaches.pop(iid, None)
        self._refresh_attach()
        self.cancel_attach()

    def _on_attach_select(self, _e):
        sel = self.attach_tree.selection()
        set_edit_mode(self.attach_add_btn, self.attach_edit_btns, bool(sel))
        if sel:
            a = self.attaches[sel[0]]
            self.attach_kind.set(a["kind"])
            self.attach_name.set(a["name"])
            self.attach_count.set(str(a["count"]))
            self.attach_src.set(a["src"])
            self.attach_as_is.set(a.get("as_is", False))
        else:
            self._clear_attach_entry()
