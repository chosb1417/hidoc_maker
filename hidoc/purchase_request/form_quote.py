"""구매 품의서 작성 화면 - 견적서 불러오기 (form.py 의 PurchaseRequestForm 이 이어받음)

견적서를 골라 따로 읽고(quote_reader.py), 읽은 품목으로 견적내역 표를 채우고 견적서 붙임에 연결.
Claude Code 가 설치·로그인되어 있지 않으면 그 창을 띄우고 끝나면 다시 읽음.
"""

import os
import datetime as dt
import threading
from tkinter import messagebox, filedialog
from pathlib import Path

from ..settings import get_setting
from ..widgets import ask_api_key, ask_choice

QUOTE_FILETYPES = [("견적서", "*.pdf *.png *.jpg *.jpeg *.bmp *.tif *.tiff"), ("모든 파일", "*.*")]


class QuoteLoadMixin:
    def load_quote(self):
        # 지워질 견적내역이 있으면 파일을 고르기 전에 미리 알림 (읽은 뒤에는 묻지 않고 바로 채움)
        if self.items and not messagebox.askokcancel(
                "견적서 불러오기", f"견적서를 불러오면 지금 견적내역(품목 {len(self.items)}개)은 지워지고\n"
                "견적서 내용으로 바뀝니다. 계속할까요?", icon="warning", parent=self):
            return
        mode = get_setting("read_mode")
        api_key = get_setting("anthropic_api_key")
        if mode == "claude" and not (api_key or os.environ.get("ANTHROPIC_API_KEY")):
            messagebox.showinfo("API 키 필요", "Claude API 방식은 API 키가 필요합니다.\n"
                                "(이 방식은 화면에서 숨겨져 있고 settings.json 으로만 켤 수 있습니다.)", parent=self)
            if not ask_api_key(self):
                return
            api_key = get_setting("anthropic_api_key")
        self._choose_quote(mode, api_key)

    def _choose_quote(self, mode, api_key, title="견적서 선택"):
        """견적서 파일을 골라 읽기 시작. 유효일이 지나 다시 고를 때도 씀"""
        path = filedialog.askopenfilename(title=title, filetypes=QUOTE_FILETYPES,
                                          initialdir=get_setting("quote_dir"), parent=self)
        if path:
            self._start_quote(path, mode, api_key)

    def _busy(self, text):
        """견적서 읽기·로그인 대기 중 표시. text 가 비면 원래대로"""
        self.quote_btn.state(["disabled"] if text else ["!disabled"])
        self.winfo_toplevel().config(cursor="watch" if text else "")
        if text:
            self.quote_progress.pack(side="left", before=self.quote_note, padx=(0, 8), pady=2)
            self.quote_progress.start(12)
            self._set_note(text, "gray")
        else:
            self.quote_progress.stop()
            self.quote_progress.pack_forget()
            self._set_note("")

    def _start_quote(self, path, mode, api_key):
        # 읽는 동안 창이 멈추지 않도록 따로 실행하고 끝날 때까지 확인
        result = {}

        def work():
            try:
                from .quote_reader import read_quote
                result["data"] = read_quote(path, mode, api_key)
            except Exception as e:  # QuoteReadError 는 안내문, 그 밖은 예상 못 한 오류
                result["error"] = e

        self._busy("견적서 읽는 중…")
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        self._wait_quote(thread, (path, mode, api_key), result)

    def _wait_quote(self, thread, job, result):
        if thread.is_alive():
            self.after(200, self._wait_quote, thread, job, result)
            return
        self._busy("")
        if "error" in result:
            e = result["error"]
            if type(e).__name__ == "ClaudeCodeNotInstalled":
                self._offer_step(job, "Claude Code 설치", f"{e}\n\n지금 설치할까요? (관리자 권한 필요 없음, 1~2분)\n"
                                 "Claude Pro·Max 같은 유료 구독이 있어야 쓸 수 있습니다. 무료 플랜은 안 됩니다.\n"
                                 "설치 창이 끝나면 Enter 키를 누르세요. 이어서 로그인 단계로 넘어갑니다.",
                                 "start_install", "설치 기다리는 중…")
                return
            if type(e).__name__ == "ClaudeCodeLoginRequired":
                self._offer_step(job, "Claude Code 로그인", f"{e}\n\n지금 로그인 창을 열까요?\n"
                                 "브라우저에서 Claude 계정으로 로그인한 뒤, 검은 창에서 아무 키나 누르면\n"
                                 "견적서를 자동으로 다시 읽습니다.",
                                 "start_login", "로그인 기다리는 중…")
                return
            if any(c.__name__ == "QuoteReadError" for c in type(e).__mro__):
                msg = str(e)
            elif isinstance(e, ImportError):
                msg = f"견적서 읽기에 필요한 패키지가 없습니다. 실행.bat으로 다시 실행해 주세요.\n{e}"
            else:
                msg = f"견적서를 읽지 못했습니다.\n{type(e).__name__}: {e}"
            messagebox.showerror("견적서 읽기 실패", msg, parent=self)
            return
        valid = result["data"]["valid_until"]
        if valid and dt.date.fromisoformat(valid) < dt.date.today():  # 유효일 당일까지는 유효
            answer = ask_choice(self, "견적서 유효일 지남",
                                f"{Path(job[0]).name}\n견적 유효일({valid})이 지났습니다.\n\n"
                                "다른 견적서를 고르거나, 이 견적서로 그냥 진행할 수 있습니다.",
                                ["다시 선택", "그냥 진행", "취소"])
            if answer == "다시 선택":
                self._choose_quote(job[1], job[2], "견적서 다시 선택")
                return
            if answer != "그냥 진행":  # 취소·창 닫음: 지금 입력은 그대로
                return
        self._apply_quote(job[0], result["data"])

    def _offer_step(self, job, title, question, starter, busy_text):
        """Claude Code 설치·로그인 창을 띄우고, 창이 닫히면 같은 견적서를 다시 읽음.
        다시 읽을 때 아직 준비가 안 됐으면(설치 실패, 로그인 안 함) 다시 물어봄"""
        if not messagebox.askyesno(title, question, parent=self):
            return
        try:
            from .. import claude_code
            proc = getattr(claude_code, starter)()
        except Exception as e:
            messagebox.showerror(title, f"창을 열지 못했습니다.\n{e}", parent=self)
            return
        self._busy(busy_text)
        self._wait_step(proc, job)

    def _wait_step(self, proc, job):
        if proc.poll() is None:
            self.after(500, self._wait_step, proc, job)
            return
        self._busy("")
        self._start_quote(*job)

    def _apply_quote(self, path, data):
        """읽은 내용을 묻지 않고 바로 채움 (기존 견적내역은 지움 - 버튼 옆에 미리 안내). 확인할 점은 아래 줄에 표시"""
        items = data["items"]
        if not items:  # 채울 것이 없으면 지금 입력은 그대로 둠
            hint = "Claude Code 방식으로 다시 읽거나 " if get_setting("read_mode") == "local" else ""
            self._set_note(" / ".join([f"견적서에서 품목을 찾지 못했습니다. {hint}직접 입력해 주세요. "
                                                    "(지금 견적내역은 그대로입니다)"] + data["warnings"]))
            return

        if data["vendor"]:
            self.vendor_var.set(data["vendor"])
        if data["target"] and not self.target_var.get().strip():
            self.target_var.set(data["target"])
        self.vat_note_var.set(data.get("vat_note", False))  # 견적서의 'VAT포함' 표기를 견적금액 뒤 표기에 반영
        self._clear_items()
        for it in items:
            self._insert_item(it)
        self._refresh()
        # 읽은 파일을 견적서 붙임으로 연결 (비어 있는 견적서 칸이 없으면 새로 추가)
        if not any(a["src"] == path for a in self.attaches.values()):
            slot = next((iid for iid in self.attach_tree.get_children()
                         if self.attaches[iid]["kind"] == "견적서" and not self.attaches[iid]["src"]), None)
            if slot:
                self.attaches[slot]["src"] = path
                self.attach_tree.item(slot, values=self._attach_values(self.attaches[slot]))
            else:
                self._insert_attach({"kind": "견적서", "name": "", "count": 1, "src": path})

        note = f"{Path(path).name} 불러옴: 견적처 {data['vendor'] or '(찾지 못함 - 직접 입력)'}, 품목 {len(items)}개"
        if data.get("vat_note"):
            note += ", VAT포함 표기"
        if data["valid_until"]:
            note += f", 유효일 {data['valid_until']}"
            if dt.date.fromisoformat(data["valid_until"]) < dt.date.today():
                note += " (지남)"
        if data["warnings"]:
            note += "\n확인할 점: " + " / ".join(data["warnings"])
        self._set_note(note)
