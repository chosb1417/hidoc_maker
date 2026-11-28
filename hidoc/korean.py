"""여러 문서가 함께 쓰는 한국어 문장 도우미"""


def eul_reul(word: str) -> str:
    """마지막 글자 받침에 맞는 목적격 조사"""
    last = word.rstrip()[-1:] or " "
    if "가" <= last <= "힣":
        return "을" if (ord(last) - 0xAC00) % 28 else "를"
    if last.isdigit():
        return "을" if last in "013678" else "를"
    return "을(를)"
