"""출장·외근·교육 신청서 하이웍스용 HTML 시험"""

import datetime as dt
import unittest
from pathlib import Path

from hidoc.dates import parse_date, parse_time
from hidoc.off_site_request.html_doc import build_html, kind_word, when_text

REFERENCE = Path(__file__).parent.parent / "hidoc" / "off_site_request" / "templates" / "레퍼런스.html"

# 레퍼런스(원본)에 적혀 있는 값
SAMPLE = {
    "title": "출장 신청 (무등종합사회복지관)",
    "dept": "경영지원부", "position": "과장", "name": "김민지", "companions": "김국세, 최지은, 홍지유",
    "kind": "출장", "etc": "",
    "start": when_text(dt.date(2026, 10, 15), "14:00"), "end": when_text(dt.date(2026, 10, 15), "16:00"),
    "visits": ["무등종합사회복지관"], "purposes": ["헬스케어 센터 장비 시연 및 운영 내용 논의"],
    "date": dt.date(2026, 10, 15),
}


class ReferenceTest(unittest.TestCase):
    def test_same_as_reference_with_its_values(self):
        """원본 값을 넣으면 원본과 똑같아야 함 (바뀌는 곳 말고는 양식을 건드리지 않았다는 확인).
        일시 칸만 원본이 글자를 여러 span 으로 나눠 둔 것을 하나로 합쳤음"""
        ref = REFERENCE.read_text(encoding="utf-8")
        for a, b in (("<span>2026.10</span><span>.15</span><span>&nbsp;14</span><span>:00</span>",
                      "<span>2026.10.15&nbsp;14:00</span>"),
                     ("<span>2026.10</span><span>.15</span><span>&nbsp;16</span><span>:00</span>",
                      "<span>2026.10.15&nbsp;16:00</span>")):
            self.assertEqual(ref.count(a), 1)
            ref = ref.replace(a, b)
        self.assertEqual(build_html(SAMPLE), ref)


class FillTest(unittest.TestCase):
    def test_kind_marks_and_sentence(self):
        html = build_html({**SAMPLE, "kind": "교육"})
        self.assertIn("□출장", html)
        self.assertIn("☑교육", html)
        self.assertIn("위와 같이 교육을 신청합니다.", html)

    def test_etc_text(self):
        html = build_html({**SAMPLE, "kind": "기타", "etc": "세미나"})
        self.assertIn("☑기타[세미나]", html)
        self.assertIn("위와 같이 세미나를 신청합니다.", html)
        # 기타가 아니면 기타 내용은 넣지 않음
        self.assertIn("□기타[&nbsp; &nbsp; &nbsp; &nbsp; &nbsp;]", build_html({**SAMPLE, "etc": "세미나"}))

    def test_several_lines(self):
        html = build_html({**SAMPLE, "visits": ["A복지관", "- B센터"], "purposes": ["시연", "논의"]})
        self.assertIn("- A복지관</span>", html)
        self.assertIn("- B센터</span>", html)  # 이미 '-'를 적었으면 겹치지 않음
        self.assertNotIn("- - B센터", html)
        self.assertIn("- 논의</span>", html)
        self.assertNotIn("\r", html)  # 줄바꿈 문자가 섞이지 않음

    def test_escape(self):
        html = build_html({**SAMPLE, "title": "R&D 교육", "companions": "<홍길동>"})
        self.assertIn("R&amp;D&nbsp;교육", html)
        self.assertIn("&lt;홍길동&gt;", html)

    def test_date_without_zero(self):
        html = build_html({**SAMPLE, "date": dt.date(2026, 3, 5)})
        self.assertIn(">2026<", html)
        self.assertIn("년&nbsp;3<", html)
        self.assertIn("월&nbsp;5<", html)


class ParseTest(unittest.TestCase):
    def test_parse_date(self):
        for text in ("2026.10.15", "2026-10-15", "2026/10/15", "20261015", "2026. 10. 15."):
            self.assertEqual(parse_date(text), dt.date(2026, 10, 15), text)
        for text in ("", "2026.13.01", "10.15", "abc"):
            self.assertIsNone(parse_date(text), text)

    def test_parse_time(self):
        self.assertEqual(parse_time(""), "")
        self.assertEqual(parse_time("14:00"), "14:00")
        self.assertEqual(parse_time("14"), "14:00")
        self.assertEqual(parse_time("1400"), "14:00")
        self.assertEqual(parse_time("9:5"), "09:05")
        self.assertIsNone(parse_time("25:00"))
        self.assertIsNone(parse_time("14:70"))

    def test_when_and_kind_word(self):
        self.assertEqual(when_text(dt.date(2026, 1, 2), ""), "2026.01.02")
        self.assertEqual(kind_word("기타", ""), "기타")
        self.assertEqual(kind_word("외근", "무시됨"), "외근")


if __name__ == "__main__":
    unittest.main()
