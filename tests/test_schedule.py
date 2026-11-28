"""신청서 뒤에 등록하는 일정 글자(txt) 시험"""

import datetime as dt
import unittest
from pathlib import Path

from hidoc.off_site_request.schedule import attendees, build_schedule, when_line

REFERENCE = Path(__file__).parent.parent / "hidoc" / "off_site_request" / "templates" / "레퍼런스_일정.txt"
DAY = dt.date(2026, 10, 15)

# 레퍼런스(원본)에 적혀 있는 값
SAMPLE = {
    "name": "김신립", "position": "부장", "companions": "안운암 선임, 오현진 연구원",
    "start_date": DAY, "start_time": "14:00", "end_date": DAY, "end_time": "15:00",
    "visits": ["회의실"], "purposes": ["AI 정수장 솔루션 개발 용역 정기 온라인 회의"],
    "external": ["EPS-EnE - 김종근 상무 등 2명"],
}


class ScheduleTest(unittest.TestCase):
    def test_same_as_reference_with_its_values(self):
        ref = REFERENCE.read_text(encoding="utf-8", newline="")
        self.assertEqual(build_schedule(SAMPLE), ref)

    def test_no_external_drops_section(self):
        text = build_schedule({**SAMPLE, "external": []})
        self.assertNotIn("외부참석자", text)
        self.assertTrue(text.endswith("오현진 연구원"))

    def test_several_lines(self):
        text = build_schedule({**SAMPLE, "visits": ["A센터", "- B센터"], "purposes": ["시연", "- 논의"]})
        self.assertIn("장소 :\r\nA센터\r\nB센터\r\n", text)  # 장소는 '-' 없이
        self.assertIn("목적 :\r\n- 시연\r\n- 논의\r\n", text)  # 목적은 '- ' 하나씩
        self.assertNotIn("\n\n\n", text.replace("\r", ""))
        self.assertNotIn("\r\r", text)

    def test_when_line(self):
        self.assertEqual(when_line(DAY, "14:00", DAY, "15:00"), "2026-10-15, 14:00 ~ 15:00")
        self.assertEqual(when_line(DAY, "14:00", dt.date(2026, 10, 16), "16:00"),
                         "2026-10-15, 14:00 ~ 2026-10-16, 16:00")

    def test_attendees(self):
        self.assertEqual(attendees("김민지", "과장", ""), ["김민지 과장"])
        self.assertEqual(attendees("김민지", "", " 김국세 대리 ,최지은、홍지유 "), ["김민지", "김국세 대리", "최지은", "홍지유"])


if __name__ == "__main__":
    unittest.main()
