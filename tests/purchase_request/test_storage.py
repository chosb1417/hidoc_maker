"""품의서 저장 폴더·붙임 파일 복사 시험 (hidoc/purchase_request/storage.py). 실제 settings.json 대신 임시 파일을 씀"""

import tempfile
import unittest
from pathlib import Path

from hidoc.purchase_request import storage
from tests.test_settings import TempSettingsTest


class StorageUsesSettingsTest(TempSettingsTest):
    def test_copy_name(self):
        # 기업 공통 서류도 날짜를 붙임 (저장 위치만 날짜 폴더 밖)
        self.assertEqual(storage.copy_name("통장사본", "한빛테크(주)", "a.pdf", "261028"), "[통장사본]한빛테크(주)_261028.pdf")
        self.assertEqual(storage.copy_name("견적서", "한빛테크(주)", "a.pdf", "261028"), "[견적서]한빛테크(주)_261028.pdf")
        self.assertEqual(storage.copy_name("견적서", "H100 설계", "a.pdf", "261028", as_is=True), "H100_설계.pdf")

    def test_custom_attach_settings(self):
        self.write({"attach_types": ["견적서", "계약서"]})
        self.assertEqual(storage.attach_types(), ["견적서", "계약서"])

    def test_company_docs_outside_date_folder_and_kept_if_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            src = tmp / "통장.pdf"
            src.write_bytes(b"same")
            company, folder = tmp / "한빛", tmp / "한빛" / "261030"
            folder.mkdir(parents=True)
            (company / "[통장사본]한빛.pdf").write_bytes(b"same")  # 예전(날짜 없는 이름)에 저장한 같은 파일
            est = tmp / "견적.pdf"
            est.write_bytes(b"x")
            copied = storage.copy_attachments([("통장사본", "한빛", str(src), False), ("견적서", "한빛", str(est), False)],
                                              company, folder, "261030", set())
            self.assertEqual(copied, ["[통장사본]한빛.pdf (같은 파일이 있어 유지)", str(Path("261030") / "[견적서]한빛_261030.pdf")])
            src.write_bytes(b"new")  # 내용이 바뀌면 날짜를 붙여 기업 폴더에 새로 저장
            copied = storage.copy_attachments([("통장사본", "한빛", str(src), False)], company, folder, "261030", set())
            self.assertEqual(copied, ["[통장사본]한빛_261030.pdf"])

    def test_same_name_is_overwritten(self):
        """다시 저장하면(하이웍스용 복사·한글 생성을 또 누름) 같은 이름은 덮어쓰고 (2) 를 만들지 않음.
        한 번에 저장하는 붙임끼리 이름이 겹칠 때만 (2)"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            company, folder = tmp / "한빛", tmp / "한빛" / "261030"
            folder.mkdir(parents=True)
            a, b = tmp / "a.pdf", tmp / "b.pdf"
            a.write_bytes(b"old")
            b.write_bytes(b"second")
            both = [("견적서", "한빛", str(a), False), ("견적서", "한빛", str(b), False)]
            storage.copy_attachments(both, company, folder, "261030", set())
            a.write_bytes(b"new")
            copied = storage.copy_attachments(both, company, folder, "261030", set())
            self.assertEqual(copied, [str(Path("261030") / "[견적서]한빛_261030.pdf"),
                                      str(Path("261030") / "[견적서]한빛_261030(2).pdf")])
            self.assertEqual(sorted(p.name for p in folder.iterdir()), ["[견적서]한빛_261030(2).pdf", "[견적서]한빛_261030.pdf"])
            self.assertEqual((folder / "[견적서]한빛_261030.pdf").read_bytes(), b"new")  # 덮어씀
            # 저장 폴더 안의 파일을 그대로 붙임으로 골라도 오류 없이 유지
            again = storage.copy_attachments([("견적서", "한빛", str(folder / "[견적서]한빛_261030.pdf"), False)],
                                             company, folder, "261030", set())
            self.assertEqual(again, [str(Path("261030") / "[견적서]한빛_261030.pdf") + " (같은 파일이 있어 유지)"])


class CompanyFoldersTest(unittest.TestCase):
    def test_lists_company_folders_newest_first(self):
        import os, time
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "hidoc_output" / "품의서"
            for name in ("엠에스산업", "한빛테크(주)"):
                (root / name).mkdir(parents=True)
            (root / "preview.html").write_text("x", encoding="utf-8")  # 파일은 목록에서 뺌
            now = time.time()
            os.utime(root / "엠에스산업", (now, now))
            os.utime(root / "한빛테크(주)", (now - 100, now - 100))
            self.assertEqual(storage.company_folders(tmp, "품의서"), ["엠에스산업", "한빛테크(주)"])

    def test_missing_folder_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(storage.company_folders(tmp, "품의서"), [])


if __name__ == "__main__":
    unittest.main()
