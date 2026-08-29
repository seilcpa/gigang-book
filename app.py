import streamlit as st
import pandas as pd
from datetime import datetime
import re

# 사업자등록번호 자동 포맷팅 헬퍼 함수
def format_biz_no(biz_str):
    if not biz_str:
        return "-"
    digits = re.sub(r'[^0-9]', '', str(biz_str))
    if len(digits) == 10:
        return f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"
    return biz_str.strip() if biz_str.strip() else "-"

# 페이지 기본 설정
st.set_page_config(
    page_title="간편 장부 입력기",
    page_icon="📒",
    layout="wide"
)

# 1. 커스텀 CSS: 숫자 우측 정렬(회계 서식) 및 강조 버튼 스타일
st.markdown("""
<style>
/* 숫자 입력 필드 오른쪽 정렬 및 회계 스타일 */
input[type="number"], .stNumberInput input {
    text-align: right !important;
    font-weight: 700 !important;
    font-size: 1.15rem !important;
    color: #1E3A8A !important;
    letter-spacing: 0.5px !important;
}

/* 주요 전표 입력 버튼 스타일 (선명한 초록색 강조) */
div[data-testid="stDialog"] button[kind="primary"] {
    background-color: #16A34A !important;
    border-color: #16A34A !important;
    font-size: 1.1rem !important;
    font-weight: bold !important;
    padding: 0.6rem 1rem !important;
    box-shadow: 0 4px 6px -1px rgba(22, 163, 74, 0.3) !important;
}
div[data-testid="stDialog"] button[kind="primary"]:hover {
    background-color: #15803D !important;
    border-color: #15803D !important;
}

/* 실시간 금액 피드백 박스 */
.amount-badge {
    background-color: #EEF2FF;
    border: 1px solid #C7D2FE;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 0.95rem;
    color: #3730A3;
    font-weight: 600;
    margin-top: 4px;
    display: inline-block;
}
</style>
""", unsafe_allow_html=True)

# 2. 세션 상태 초기화
if 'records' not in st.session_state:
    st.session_state.records = []

if 'form_id' not in st.session_state:
    st.session_state.form_id = 0

fid = st.session_state.form_id  # 입력폼 세대 번호 (등록 완료 시 1씩 증가하여 입력폼 자동 초기화)

# 3. 전표 최종 확인 및 검증 모달 다이얼로그
@st.dialog("📋 전표 검증 및 장부 추가 확인", width="medium")
def verify_and_add_dialog(record_data):
    st.caption("입력하신 거래 내역과 세액이 정확한지 확인 후 하단 전표 추가 버튼을 눌러주세요.")
    
    # 거래 정보 요약 카드
    biz_html = f"<div style='margin: 4px 0; color: #334155;'>🏢 <b>사업자등록번호:</b> <span style='font-family: monospace; font-weight: 700; color: #1E3A8A;'>{record_data['사업자등록번호']}</span></div>" if record_data.get('사업자등록번호') and record_data['사업자등록번호'] != "-" else ""
    
    summary_card_html = f"""<div style="background-color: #F8FAFC; padding: 14px 18px; border-radius: 8px; border-left: 5px solid #2563EB; margin-bottom: 15px; border: 1px solid #E2E8F0;">
<div style="margin: 4px 0; color: #334155;">📅 <b>발생일자:</b> {record_data['발생일자']} ({record_data['거래유형']})</div>
<div style="margin: 4px 0; color: #334155;">📍 <b>결제처/거래처(어디서):</b> <b style="color: #0F172A; font-size: 1.05rem;">{record_data['결제처/거래처(어디서)']}</b></div>
{biz_html}
<div style="margin: 4px 0; color: #334155;">👥 <b>대상(누가/누구와/위해):</b> {record_data['대상_동반자(누가/누구와/위해)']}</div>
<div style="margin: 4px 0; color: #334155;">📝 <b>거래항목(무엇을):</b> <b style="color: #1E3A8A;">{record_data['거래항목(무엇을)']}</b></div>
<div style="margin: 4px 0; color: #334155;">💡 <b>목적/사유(왜):</b> {record_data['목적_사유(왜)']}</div>
<div style="margin: 4px 0; color: #334155;">🧾 <b>증빙종류(수령/발행):</b> <span style="color: #2563EB; font-weight: bold;">{record_data['증빙종류(수령/발행)']}</span></div>
</div>"""
    st.markdown(summary_card_html, unsafe_allow_html=True)
    
    # 금액 상세 내역 (천단위 구분기호 적용)
    supply_val = record_data['금액_공급가(원)']
    vat_val = record_data['금액_부가세(원)']
    total_val = record_data['총금액(원)']
    evidence = record_data['증빙종류(수령/발행)']
    
    st.markdown("#### 💰 금액 및 세액 검증")
    
    if evidence == "세금계산서":
        expected_vat = int(supply_val * 0.1)
        is_exact_10 = (vat_val == expected_vat) or (vat_val == round(supply_val * 0.1))
        
        badge_bg = "#DCFCE7" if is_exact_10 else "#FEF3C7"
        badge_fg = "#166534" if is_exact_10 else "#92400E"
        badge_text = "정상 (10%)" if is_exact_10 else f"단수차이 ({vat_val - expected_vat:+,}원)"
        
        # 글자 잘림 없는 반응형 영수증 카드 디자인
        tax_card_html = f"""<div style="background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 8px; padding: 14px 18px; margin: 10px 0;">
<div style="display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px dashed #E2E8F0;">
    <span style="color: #64748B; font-size: 1rem; font-weight: 500;">공급가액</span>
    <span style="font-weight: 700; font-size: 1.2rem; color: #1E293B;">{supply_val:,} 원</span>
</div>
<div style="display: flex; justify-content: space-between; align-items: center; padding: 8px 0; border-bottom: 1px dashed #E2E8F0;">
    <span style="color: #64748B; font-size: 1rem; font-weight: 500;">부가가치세</span>
    <div>
        <span style="font-size: 0.82rem; background-color: {badge_bg}; color: {badge_fg}; padding: 3px 7px; border-radius: 4px; margin-right: 6px; font-weight: 700;">{badge_text}</span>
        <span style="font-weight: 700; font-size: 1.2rem; color: #2563EB;">{vat_val:,} 원</span>
    </div>
</div>
<div style="display: flex; justify-content: space-between; align-items: center; padding: 12px 0 4px 0; margin-top: 4px;">
    <span style="font-weight: 700; color: #0F172A; font-size: 1.1rem;">총 합계금액</span>
    <span style="font-weight: 800; font-size: 1.35rem; color: #1E3A8A;">{total_val:,} 원</span>
</div>
</div>"""
        st.markdown(tax_card_html, unsafe_allow_html=True)
        
        if is_exact_10:
            st.success(f"✅ **[부가가치세 10% 정상]** 공급가액의 10%({expected_vat:,}원)와 정확히 일치합니다.")
        else:
            st.warning(
                f"⚠️ **[단수 차이 / 특수 세액 감지]**\n\n"
                f"- 입력된 부가세: **{vat_val:,}원** (10% 기준 예상: **{expected_vat:,}원**)\n"
                f"- 세액 차이: **{vat_val - expected_vat:+,}원**\n\n"
                f"세금계산서 실물과 맞다면 하단 버튼을 눌러 그대로 전표를 발행하세요."
            )
    else:
        other_card_html = f"""<div style="background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 8px; padding: 14px 18px; margin: 10px 0;">
<div style="display: flex; justify-content: space-between; align-items: center; padding: 8px 0;">
    <span style="font-weight: 700; color: #0F172A; font-size: 1.1rem;">총 결제금액</span>
    <span style="font-weight: 800; font-size: 1.35rem; color: #1E3A8A;">{total_val:,} 원</span>
</div>
</div>"""
        st.markdown(other_card_html, unsafe_allow_html=True)
        st.info(f"💳 **{evidence}** 증빙으로 총 **{total_val:,}원**이 전표에 반영됩니다.")
    
    st.divider()
    
    col_btn1, col_btn2 = st.columns([2, 1])
    with col_btn1:
        if st.button("🚀 최종 확인 - 전표 입력 및 장부 추가 (Enter)", type="primary", use_container_width=True, key="btn_confirm_add"):
            st.session_state.records.append(record_data)
            st.session_state.form_id += 1  # 입력창 자동 초기화
            place_name = record_data.get('결제처/거래처(어디서)', record_data.get('결제처(어디서)', ''))
            st.toast(f"✅ [{place_name}] {total_val:,}원 전표가 장부에 추가되었습니다!", icon="📒")
            st.rerun()
    with col_btn2:
        if st.button("✏️ 수정하기 (닫기)", use_container_width=True):
            st.rerun()

st.title("📒 간편 장부 입력기")
st.caption("육하원칙(언제·돈의 흐름·증빙·어디서·무엇을·왜·누구와·얼마에)에 맞게 입력하면 회계사무소용 데이터로 자동 변환됩니다.")

# 4. 육하원칙 UI 구성 (상단 기본 정보)
col_head1, col_head2 = st.columns([4, 1])
with col_head1:
    st.subheader("1️⃣ 거래 기본 정보 입력")
    st.caption("거래 일자, 돈의 흐름, 증빙 종류, 거래처, 거래 항목, 사유, 대상을 입력해 주세요.")
with col_head2:
    if st.button("🔄 입력창 비우기", help="현재 입력 중인 내용을 초기화합니다."):
        st.session_state.form_id += 1
        st.rerun()

col1, col2 = st.columns(2)

with col1:
    date = st.date_input("🗓️ 언제 했는가? (발생일자)", key=f"date_{fid}")
    
    # 돈의 흐름을 드롭박스(selectbox)로 제공하고 '비용미지급' 추가
    tx_options = ["현금지출", "현금수입", "외상구매", "비용미지급 (청구되었으나 미지급)", "외상판매"]
    transaction_type = st.selectbox("🔄 돈의 흐름은? (거래유형)", tx_options, index=0, key=f"tt_{fid}")
    
    # 돈의 흐름(수입/판매 vs 지출/구매/비용미지급)에 따라 '발행'과 '수령'을 동적으로 분기
    is_income = any(term in transaction_type for term in ["수입", "판매"])
    evidence_label = "🧾 어떤 증빙을 발행했는가? (증빙종류)" if is_income else "🧾 어떤 증빙을 수령했는가? (증빙종류)"
    
    evidence_options = ["세금계산서", "신용카드", "현금영수증", "계산서", "간이영수증"]
    evidence = st.selectbox(evidence_label, evidence_options, index=0, key=f"evidence_{fid}")
    
    place = st.text_input("📍 어디서? (결제처 또는 거래처는 어디인가)", placeholder="예: 애슐리퀸즈, (주)대한상사, 쿠팡, 삼정주유소", key=f"place_{fid}")
    
    # 세금계산서 또는 계산서 선택 시 사업자등록번호 입력창 조건부 노출
    if evidence in ["세금계산서", "계산서"]:
        biz_no = st.text_input(
            "🏢 거래처 사업자등록번호", 
            placeholder="예: 123-45-67890 (숫자 10자리 입력)", 
            help="세금계산서/계산서의 거래처 사업자등록번호 10자리를 입력해 주세요. (하이픈 생략 가능)",
            key=f"biz_no_{fid}"
        )
        if biz_no:
            digits_count = len(re.sub(r'[^0-9]', '', biz_no))
            if digits_count == 10:
                st.caption(f"✅ 사업자번호 서식 확인: `{format_biz_no(biz_no)}`")
            elif digits_count > 0:
                st.caption(f"ℹ️ 현재 {digits_count}자리 입력됨 (10자리 권장)")
    else:
        biz_no = ""

with col2:
    what_item = st.selectbox(
        "📝 무엇을 했는가? (거래 항목/내용)", 
        ["직원 식대/회식", "거래처 접대/미팅", "사무용품/소모품 구입", "상품 매입", "월세/임차료", "급여 지급", "교통/유류비", "수수료/이자", "기타"],
        key=f"what_{fid}"
    )
    why_reason = st.text_input("💡 왜 했는가? (지출 목적/사유)", placeholder="예: 프로젝트 마감 회식, 신규 계약 협의, 사무실 비품 보충", key=f"why_{fid}")
    target = st.text_input("👥 누가 / 누구와 또는 누구를 위해 했는가? (동반자/대상)", placeholder="예: 개발팀 직원들(복리후생), (주)한국상사 김부장(접대), 대표 본인", key=f"target_{fid}")

# 실선 구분선 삽입
st.divider()

# 5. 동적 금액 입력란 (세금계산서 분기 로직 및 우측 정렬)
st.subheader("2️⃣ 얼마에 했는가? (금액 입력 및 전표 검증)")

if evidence == "세금계산서":
    st.info("📋 **세금계산서 선택됨**: 세금계산서 실물에 적힌 공급가액과 부가가치세를 직접 입력하고 확인 버튼을 누르세요.")
    
    amt_col1, amt_col2 = st.columns(2)
    with amt_col1:
        supply_val_raw = st.number_input(
            "공급가액 (원)", 
            min_value=0, 
            step=1000, 
            value=None, 
            placeholder="숫자 입력 후 Enter (예: 100000)", 
            help="세금계산서의 공급가액을 입력하세요.",
            key=f"supply_tax_{fid}"
        )
        if supply_val_raw is not None and supply_val_raw > 0:
            st.markdown(f"<div class='amount-badge'>💵 공급가액: <b>{supply_val_raw:,} 원</b></div>", unsafe_allow_html=True)
            
    with amt_col2:
        default_vat_placeholder = f"예: {int(supply_val_raw * 0.1):,}" if supply_val_raw else "예: 10000"
        vat_val_raw = st.number_input(
            "부가가치세 (원)", 
            min_value=0, 
            step=100, 
            value=None, 
            placeholder=default_vat_placeholder, 
            help="세금계산서의 부가가치세를 직접 입력하세요.",
            key=f"vat_tax_{fid}"
        )
        if vat_val_raw is not None and vat_val_raw > 0:
            st.markdown(f"<div class='amount-badge'>🏷️ 부가가치세: <b>{vat_val_raw:,} 원</b></div>", unsafe_allow_html=True)
    
    supply_val = supply_val_raw if supply_val_raw is not None else 0
    vat_val = vat_val_raw if vat_val_raw is not None else 0
    total_val = supply_val + vat_val

    if supply_val > 0 or vat_val > 0:
        st.markdown(f"<div style='margin-top: 10px; font-size: 1.1rem; color: #1E3A8A; font-weight: 700;'>👉 현재 입력 합계 (공급가 + 부가세): <span style='font-size: 1.25rem; color: #2563EB;'>{total_val:,}</span> 원</div>", unsafe_allow_html=True)

else:
    st.info(f"💳 **{evidence} 선택됨**: 영수증에 표기된 최종 결제 총액을 입력해 주세요.")
    supply_val_raw = st.number_input(
        "총 결제금액 (공급가+부가세 포함)", 
        min_value=0, 
        step=1000, 
        value=None, 
        placeholder="숫자 입력 후 Enter (예: 50000)",
        key=f"supply_other_{fid}"
    )
    supply_val = supply_val_raw if supply_val_raw is not None else 0
    vat_val = 0
    total_val = supply_val
    if total_val > 0:
        st.markdown(f"<div class='amount-badge' style='font-size: 1.05rem; margin-top: 8px;'>👉 총 결제 금액: <b style='font-size: 1.2rem; color: #2563EB;'>{total_val:,} 원</b></div>", unsafe_allow_html=True)

# 6. 전표 확인 및 추가 트리거 버튼
st.markdown("<br>", unsafe_allow_html=True)
if st.button("🔍 전표 금액 확인 및 검증하기 (Enter)", type="primary", use_container_width=True, key=f"btn_verify_{fid}"):
    if not place:
        st.warning("⚠️ 결제처 또는 거래처를 먼저 입력해 주세요.")
    elif total_val <= 0:
        st.warning("⚠️ 금액을 0원 이상 입력해 주세요.")
    else:
        record_to_verify = {
            "발생일자": date.strftime("%Y-%m-%d"),
            "거래유형": transaction_type,
            "결제처/거래처(어디서)": place,
            "사업자등록번호": format_biz_no(biz_no),
            "대상_동반자(누가/누구와/위해)": target if target else "해당 없음(단독/일반)",
            "거래항목(무엇을)": what_item,
            "목적_사유(왜)": why_reason if why_reason else "일반 업무",
            "증빙종류(수령/발행)": evidence,
            "금액_공급가(원)": supply_val,
            "금액_부가세(원)": vat_val,
            "총금액(원)": total_val
        }
        # 모달 팝업 창 호출
        verify_and_add_dialog(record_to_verify)

st.divider()

# 7. Pandas 데이터프레임 시각화 및 CSV 내보내기
st.subheader("📋 입력된 데이터 목록 및 내보내기")
if st.session_state.records:
    df = pd.DataFrame(st.session_state.records)
    
    # 누적 통계 요약 카드 (천단위 구분기호 적용)
    total_sum = df["총금액(원)"].sum()
    total_supply = df["금액_공급가(원)"].sum()
    total_vat = df["금액_부가세(원)"].sum()
    total_count = len(df)
    
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    m_col1.metric("총 등록 건수", f"{total_count:,} 건")
    m_col2.metric("누적 공급가액", f"{total_supply:,} 원")
    m_col3.metric("누적 부가가치세", f"{total_vat:,} 원")
    m_col4.metric("총 누적 금액", f"{total_sum:,} 원")
    
    # 표 내 모든 금액 컬럼에 천단위 구분기호(콤마) 서식 적용
    st.dataframe(
        df,
        column_config={
            "발생일자": st.column_config.DateColumn("발생일자", format="YYYY-MM-DD"),
            "금액_공급가(원)": st.column_config.NumberColumn("공급가액(원)", format="%,d 원"),
            "금액_부가세(원)": st.column_config.NumberColumn("부가가치세(원)", format="%,d 원"),
            "총금액(원)": st.column_config.NumberColumn("총금액(원)", format="%,d 원"),
        },
        use_container_width=True
    )
    
    today_str = datetime.now().strftime('%Y%m%d')
    
    # 다운로드 및 초기화 버튼 영역
    col_dl1, col_dl2 = st.columns([3, 1])
    
    with col_dl1:
        # 한글 엑셀 및 세무 프로그램 완벽 호환 CP949 인코딩 CSV
        csv_cp949_bytes = df.to_csv(index=False).encode('cp949', errors='replace')
        st.download_button(
            label="📥 회계사무소 전송용 CSV 다운로드",
            data=csv_cp949_bytes,
            file_name=f"간편장부_{today_str}.csv",
            mime="text/csv",
            type="primary",
            use_container_width=True
        )
        
    with col_dl2:
        if st.button("🗑️ 장부 전체 초기화", use_container_width=True):
            st.session_state.records = []
            st.session_state.form_id += 1
            st.rerun()
else:
    st.info("아직 입력된 거래가 없습니다. 상단에서 거래를 입력하고 추가해 보세요.")
