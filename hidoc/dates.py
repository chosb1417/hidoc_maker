"""날짜·시간 입력 읽기 - 직접 입력한 글자와 달력에서 고른 날짜를 같은 방식으로 읽음"""

import datetime as dt
import re

DATE_FORMAT = "%Y.%m.%d"  # 날짜 칸에 보이는 모양 (달력에서 고르면 이 모양으로 들어감)


def parse_date(text: str):
    """'2026.10.15', '2026-10-15', '2026/10/15', '20261015' -> date. 알아볼 수 없으면 None"""
    nums = re.findall(r"\d+", text)
    if len(nums) == 1 and len(nums[0]) == 8:
        nums = [nums[0][:4], nums[0][4:6], nums[0][6:]]
    if len(nums) != 3:
        return None
    try:
        return dt.date(*map(int, nums))
    except ValueError:
        return None


def parse_time(text: str):
    """'14:00', '14', '1400', '9:5' -> '14:00' 꼴. 비어 있으면 '', 알아볼 수 없으면 None"""
    text = text.strip()
    if not text:
        return ""
    nums = re.findall(r"\d+", text)
    if len(nums) == 1 and len(nums[0]) in (3, 4):
        nums = [nums[0][:-2], nums[0][-2:]]
    if not 1 <= len(nums) <= 2:
        return None
    hour, minute = int(nums[0]), int(nums[1]) if len(nums) == 2 else 0
    if hour > 24 or minute > 59:
        return None
    return f"{hour:02d}:{minute:02d}"
