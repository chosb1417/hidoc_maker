"""4번 지급방식 항목: 입력하지 않으면 빠지는지 (한글 문서와 하이웍스용 HTML이 같은 규칙)"""

import unittest

from hidoc.purchase_request.html_doc import _column_widths, build_html
from hidoc.purchase_request.money import in_unit, payment_lines, title_with_vendor

DOC = {"target": "주차 카메라", "title": "주차 카메라 구매의 건", "vendor": "한빛테크(주)", "vat_note": False,
       "attach": ["[견적서]한빛테크(주) 1부."]}
ITEMS = [{"name": "카메라", "qty": 1, "price": 1000, "vat": "별도", "note": ""}]


class PaymentLinesTest(unittest.TestCase):
    def test_both_empty_removes_item(self):
        self.assertEqual(payment_lines("", []), [])

    def test_payment_and_details(self):
        self.assertEqual(payment_lines("선금 50%", ["발주 시 지급", "- 이미 붙은 줄"]),
                         ["4. 지급방식 : 선금 50%", "- 발주 시 지급", "- 이미 붙은 줄"])

    def test_details_only_keeps_heading(self):
        self.assertEqual(payment_lines("", ["계약 시 전액"]), ["4. 지급방식", "- 계약 시 전액"])

    def test_shop_only_is_item_4(self):
        self.assertEqual(payment_lines("", [], "https://cart.coupang.com/x"), ["4. 구매처 : https://cart.coupang.com/x"])

    def test_shop_after_payment_is_item_5(self):
        self.assertEqual(payment_lines("카드", [], "https://a.b"), ["4. 지급방식 : 카드", "5. 구매처 : https://a.b"])


class HtmlPaymentTest(unittest.TestCase):
    def test_html_without_payment(self):
        html = build_html({**DOC, "payment": "", "payment_detail": []}, ITEMS)
        self.assertNotIn("지급방식", html)
        self.assertIn("붙", html)

    def test_html_with_payment(self):
        html = build_html({**DOC, "payment": "후불", "payment_detail": []}, ITEMS)
        self.assertIn("4. 지급방식 : 후불", html)

    def test_html_with_shop(self):
        html = build_html({**DOC, "payment": "", "payment_detail": [], "shop": "https://cart.coupang.com/cartView.pang?a=1&b=2"}, ITEMS)
        self.assertIn("4. 구매처 : https://cart.coupang.com/cartView.pang?a=1&amp;b=2", html)
        self.assertNotIn("지급방식", html)

    def test_template_filled(self):
        """하이웍스 양식 조각의 빈칸이 모두 채워짐"""
        html = build_html({**DOC, "payment": "", "payment_detail": []}, ITEMS * 3)
        self.assertNotIn("{{", html)
        self.assertEqual(html.count("카메라</span>"), 3)

    def test_unit(self):
        """표 위 '단위 : 개, 원'의 수량 단위. 없으면 '개'"""
        self.assertIn(": 개, 원<", build_html({**DOC, "payment": "", "payment_detail": []}, ITEMS))
        self.assertIn(": 식, 원<", build_html({**DOC, "payment": "", "payment_detail": [], "unit": "식"}, ITEMS))

    def test_money_unit(self):
        """천원이면 표 숫자는 천원 단위(반올림), 견적금액 문장은 원 그대로"""
        items = [{"name": "카메라", "qty": 1, "price": 1_234_567, "vat": "없음", "note": ""}]
        html = build_html({**DOC, "payment": "", "payment_detail": [], "money_unit": "천원"}, items)
        self.assertIn(": 개, 천원<", html)
        self.assertIn(">1,235<", html)
        self.assertNotIn("1,234,567<", html)
        self.assertIn("금1,234,567원", html)
        self.assertEqual(in_unit(1_234_499, "천원"), 1_234)
        self.assertEqual(in_unit(2_500_000, "백만원"), 3)
        self.assertEqual(in_unit(45_000, "원"), 45_000)

    def test_column_widths(self):
        """비고가 짧으면 양식 폭 그대로, 길면 품목 칸에서 덜어 와 넓힘 (두 칸 합은 그대로)"""
        self.assertEqual(_column_widths(ITEMS), (391, 39))
        name, note = _column_widths([{**ITEMS[0], "note": "택배비 포함"}])
        self.assertGreater(note, 39)
        self.assertEqual(name + note, 430)
        name, note = _column_widths([{**ITEMS[0], "name": "가" * 80, "note": "나" * 80}])
        self.assertGreaterEqual(name, 160)
        self.assertEqual(name + note, 430)


class TitleWithVendorTest(unittest.TestCase):
    """제목 끝에 업체명 자동 (회사 지침 2026-11-16~)"""
    def test_appends_vendor(self):
        self.assertEqual(title_with_vendor("제작 세트 구매의 건", "(주)엠에스산업"),
                         "제작 세트 구매의 건 ((주)엠에스산업)")

    def test_keeps_title_with_vendor(self):  # 직접 넣었으면 두 번 붙이지 않음 (공백·대소문자 무시)
        self.assertEqual(title_with_vendor("모듈 구매의 건 (Coupang)", "coupang"), "모듈 구매의 건 (Coupang)")
        self.assertEqual(title_with_vendor("세트 구매의 건 (주)엠에스 산업", "(주)엠에스산업"),
                         "세트 구매의 건 (주)엠에스 산업")


if __name__ == "__main__":
    unittest.main()
