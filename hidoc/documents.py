"""첫 화면의 '문서 만들기' 목록

새 문서를 추가하려면: 작성 화면 클래스(ttk.Frame, 생성자에 master 하나, refresh_from_settings()·reset() 메서드)를 만들고
아래 DOCUMENTS 에 한 줄 추가하면 첫 화면에 버튼이 생김.
문서만의 설정이 있으면 settings_panel 에 설정 칸 클래스를 주면 설정 탭에 그 문서 이름으로 칸이 생김.
"""

from dataclasses import dataclass

from .off_site_request.form import OffSiteRequestForm
from .purchase_request.form import PurchaseRequestForm
from .purchase_request.settings_panel import PurchaseSettings


@dataclass(frozen=True)
class DocumentType:
    key: str  # 내부 이름
    name: str  # 버튼 제목
    description: str  # 버튼 아래 한 줄 설명
    form_class: type  # 작성 화면
    settings_panel: type | None = None  # 설정 탭에 넣을 이 문서만의 설정 칸 (생성자 master, label_width / on_show()). 없으면 None


DOCUMENTS = [
    DocumentType("purchase_request", "구매 품의서",
                 "견적서를 읽어 한글(.hwp) 품의서를 만들고, 붙임 서류를 기업·날짜별 폴더에 정리합니다.",
                 PurchaseRequestForm, PurchaseSettings),
    DocumentType("off_site_request", "출장 · 외근 · 교육 신청서",
                 "일시·방문처·용무를 입력해 하이웍스에 붙여넣을 신청서를 복사합니다.",
                 OffSiteRequestForm),
]
