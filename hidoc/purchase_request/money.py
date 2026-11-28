"""금액 계산과 문장 도우미 - 입력창, 한글 문서, 하이웍스용 복사, 견적서 읽기에서 함께 씀"""

VAT_RATE = 0.1
# 품목별 세액 처리: 별도 = 단가에 10% 추가 / 포함 = 단가에 부가세 포함 / 없음 = 면세
VAT_MODES = ["별도", "포함", "없음"]
# 견적내역 표 금액 단위 -> 나누는 수. 표 숫자만 이 단위로 적고 견적금액 문장은 항상 원
MONEY_UNITS = {"원": 1, "천원": 1_000, "백만원": 1_000_000}


def in_unit(won: int, unit: str) -> int:
    """원 금액을 표 금액 단위로 (반올림). 1,234,567원 -> 천원 1,235"""
    div = MONEY_UNITS.get(unit, 1)
    return (won + div // 2) // div


def split_amount(qty: int, price: int, mode: str) -> tuple[int, int]:
    """한 품목의 (공급가액, 세액)"""
    amount = qty * price
    if mode == "별도":
        return amount, round(amount * VAT_RATE)
    if mode == "포함":
        supply = round(amount / (1 + VAT_RATE))
        return supply, amount - supply
    return amount, 0


def won_to_korean(amount: int) -> str:
    """4125000 -> '사백일십이만오천'"""
    if amount == 0:
        return "영"
    digits = "영일이삼사오육칠팔구"
    small = ["", "십", "백", "천"]
    big = ["", "만", "억", "조", "경"]
    result = []
    group = 0
    while amount > 0:
        chunk = amount % 10000
        amount //= 10000
        if chunk:
            text = ""
            for i in range(3, -1, -1):
                d = (chunk // 10 ** i) % 10
                if d:
                    text += digits[d] + small[i]
            result.insert(0, text + big[group])
        group += 1
    return "".join(result)


def payment_lines(payment: str, details: list[str], shop: str = "") -> list[str]:
    """품의서 4번부터의 항목 줄들(지급방식, 구매처). 모두 비면 [] (항목을 넣지 않음).
    지급방식과 상세가 모두 비면 지급방식 항목을 빼고, 상세만 있으면 '4. 지급방식' 제목 아래 상세만 넣음.
    상세 줄 앞에는 '- '를 붙임. 구매처(URL)는 지급방식 다음 번호로 넣음 (지급방식이 없으면 4번)"""
    lines = []
    if payment or details:
        lines.append(f"4. 지급방식 : {payment}" if payment else "4. 지급방식")
        lines += [ln if ln.startswith("-") else f"- {ln}" for ln in details]
    if shop:
        lines.append(f"{5 if lines else 4}. 구매처 : {shop}")
    return lines


def attach_lines(attach: list[str]) -> list[str]:
    """붙임 줄 앞 번호. 둘 이상이면 '1. 견적서 1부.', '2. ...' (2026-11-29 새 양식), 하나면 번호 없이"""
    if len(attach) < 2:
        return list(attach)
    return [f"{i}. {ln}" for i, ln in enumerate(attach, 1)]


def title_with_vendor(title: str, vendor: str) -> str:
    """제목 끝에 '(업체명)'을 붙임 (회사 지침 2026-11-16~). 제목에 업체명이 이미 있으면 그대로
    (공백 무시, 영문 대소문자 무시). 예) '제작 세트 구매의 건' + '(주)엠에스산업' → '제작 세트 구매의 건 ((주)엠에스산업)'"""
    if not vendor:
        return title
    def squash(s):
        return "".join(s.split()).lower()
    if squash(vendor) in squash(title):
        return title
    return f"{title} ({vendor})"
