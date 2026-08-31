import streamlit as st
import pandas as pd
from datetime import datetime
import re
import os

# 클라이언트 로컬 저장소 기본 경로
LOCAL_DOC_DIR = r"C:\document\jsconsulting"
ITEMS_CONFIG_FILE = os.path.join(LOCAL_DOC_DIR, "거래항목설정.csv")

# 기본 거래 항목 목록
DEFAULT_ITEMS = [
    "직원 식대/회식",
    "거래처 접대/미팅",
    "사무용품/소모품 구입",
    "상품 매입",
    "월세/임차료",
    "급여 지급",
    "교통/유류비",
    "수수료/이자",
    "기타"
]

# 별도 테이블(CSV)에서 거래 항목 불러오기
def load_custom_items():
    if os.path.exists(ITEMS_CONFIG_FILE):
        try:
            df_items = pd.read_csv(ITEMS_CONFIG_FILE, encoding='cp949')
            if '거래항목' in df_items.columns:
                loaded = [str(x).strip() for x in df_items['거래항목'].dropna().tolist() if str(x).strip()]
                if loaded:
                    return loaded
        except Exception:
            pass
    return DEFAULT_ITEMS.copy()

# 별도 테이블(CSV)에 거래 항목 저장하기
def save_custom_items(items_list):
    try:
        os.makedirs(LOCAL_DOC_DIR, exist_ok=True)
        df_items = pd.DataFrame({'거래항목': items_list})
        df_items.to_csv(ITEMS_CONFIG_FILE, index=False, encoding='cp949', errors='replace')
        return True
    except Exception:
        return False

# 사업자등록번호 자동 포맷팅 헬퍼 함수
def format_biz_no(biz_str):
    if not biz_str:
        return "-"
    digits = re.sub(r'[^0-9]', '', str(biz_str))
    if len(digits) == 10:
        return f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"
    return biz_str.strip() if biz_str.strip() else "-"

# C:\document\jsconsulting 폴더 내 저장된 회계 파일 목록 조회 (설정 파일 제외)
def get_local_saved_files():
    if not os.path.exists(LOCAL_DOC_DIR):
        return []
    try:
        files = [
            f for f in os.listdir(LOCAL_DOC_DIR) 
            if f.lower().endswith('.csv') and f != "거래항목설정.csv"
        ]
        files.sort(key=lambda f: os.path.getmtime(os.path.join(LOCAL_DOC_DIR, f)), reverse=True)
        return files
    except Exception:
        return []

# C:\document 폴더에 CSV 파일 저장
def save_to_local_doc(df_data, custom_filename=None):
    try:
        os.makedirs(LOCAL_DOC_DIR, exist_ok=True)
        if not custom_filename or not custom_filename.strip():
            custom_filename = f"회계자료_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        elif not custom_filename.lower().endswith('.csv'):
            custom_filename = custom_filename.strip() + ".csv"
        
        file_path = os.path.join(LOCAL_DOC_DIR, custom_filename)
        df_data.to_csv(file_path, index=False, encoding='cp949', errors='replace')
        return True, file_path
    except Exception as e:
        return False, str(e)

# CSV 파일로부터 레코드 데이터 복원 (기간 필터 및 수정/이어서 작성 지원)
def load_csv_to_records(filepath_or_buffer, start_date=None, end_date=None):
    try:
        try:
            df_in = pd.read_csv(filepath_or_buffer, encoding='cp949')
        except Exception:
            if hasattr(filepath_or_buffer, 'seek'):
                filepath_or_buffer.seek(0)
            df_in = pd.read_csv(filepath_or_buffer, encoding='utf-8-sig')
            
        if '일련번호' in df_in.columns:
            df_in = df_in.drop(columns=['일련번호'])
            
        # NaN 값 처리
        df_in = df_in.fillna('-')
        
        # 발생일자 기준 기간 필터링 처리
        if (start_date is not None or end_date is not None) and '발생일자' in df_in.columns:
            def parse_dt(d_str):
                try:
                    return datetime.strptime(str(d_str).strip()[:10], "%Y-%m-%d").date()
                except Exception:
                    return None
                    
            date_series = df_in['발생일자'].apply(parse_dt)
            mask = pd.Series(True, index=df_in.index)
            if start_date is not None:
                mask &= (date_series >= start_date)
            if end_date is not None:
                mask &= (date_series <= end_date)
            df_in = df_in[mask]
            
        records = df_in.to_dict('records')
        
        # 숫자형 필드 타입 보정
        for r in records:
            r['금액_공급가(원)'] = int(float(r.get('금액_공급가(원)', 0)))
            r['금액_부가세(원)'] = int(float(r.get('금액_부가세(원)', 0)))
            r['총금액(원)'] = int(float(r.get('총금액(원)', 0)))
            
        return True, records
    except Exception as e:
        return False, str(e)

# 페이지 기본 설정
st.set_page_config(
    page_title="회계자료 입력기",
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

if 'custom_items' not in st.session_state:
    st.session_state.custom_items = load_custom_items()

fid = st.session_state.form_id  # 입력폼 세대 번호 (등록 완료 시 1씩 증가하여 입력폼 자동 초기화)

# st.dialog 호환 안전 데코레이터 (구버전/신버전 환경 완벽 대응)
if hasattr(st, "dialog"):
    app_dialog = st.dialog
elif hasattr(st, "experimental_dialog"):
    app_dialog = st.experimental_dialog
else:
    def app_dialog(title, width="medium"):
        def decorator(func):
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)
            return wrapper
        return decorator

# 2-2. '무엇을 했는가?' 거래 항목 추가/삭제 관리 모달 다이얼로그
@app_dialog("⚙️ '무엇을 했는가?' 거래 항목 설정 및 관리", width="medium")
def manage_items_dialog():
    st.caption("자주 사용하는 거래 항목을 추가하거나 삭제할 수 있습니다. 변경된 내용은 별도 테이블(`C:\\document\\jsconsulting\\거래항목설정.csv`)에 자동 저장되어 유지됩니다.")
    
    current_items = st.session_state.custom_items
    
    # 1. 현재 등록된 항목 테이블 표시
    st.markdown(f"##### 📋 현재 등록된 거래 항목 목록 (총 {len(current_items)}개)")
    df_preview = pd.DataFrame({
        "번호": range(1, len(current_items) + 1),
        "거래 항목명": current_items
    })
    st.dataframe(df_preview, hide_index=True, use_container_width=True)
    
    st.divider()
    
    # 2. 새 항목 추가
    st.markdown("##### ➕ 새 거래 항목 추가")
    c_add1, c_add2 = st.columns([3, 1])
    with c_add1:
        new_item_name = st.text_input("추가할 항목명 입력", placeholder="예: 차량유지비, 광고선전비, 여비교통비", key="input_new_item_name")
    with c_add2:
        st.write("")
        st.write("")
        if st.button("➕ 항목 추가", type="primary", use_container_width=True, key="btn_add_item"):
            item_clean = new_item_name.strip()
            if not item_clean:
                st.warning("⚠️ 항목명을 입력해 주세요.")
            elif item_clean in current_items:
                st.warning("⚠️ 이미 등록되어 있는 항목입니다.")
            else:
                st.session_state.custom_items.append(item_clean)
                save_custom_items(st.session_state.custom_items)
                st.toast(f"✅ '{item_clean}' 항목이 추가되었습니다!", icon="➕")
                st.rerun()
                
    st.divider()
    
    # 3. 항목 삭제
    st.markdown("##### 🗑️ 기존 거래 항목 삭제")
    c_del1, c_del2 = st.columns([3, 1])
    with c_del1:
        delete_target = st.selectbox("삭제할 항목 선택", current_items, key="select_delete_item")
    with c_del2:
        st.write("")
        st.write("")
        if st.button("🗑️ 항목 삭제", use_container_width=True, key="btn_del_item"):
            if len(current_items) <= 1:
                st.warning("⚠️ 최소 1개 이상의 항목은 유지되어야 합니다.")
            else:
                st.session_state.custom_items.remove(delete_target)
                save_custom_items(st.session_state.custom_items)
                st.toast(f"✅ '{delete_target}' 항목이 삭제되었습니다.", icon="🗑️")
                st.rerun()
                
    st.divider()
    
    col_reset, col_close = st.columns([1, 1])
    with col_reset:
        if st.button("🔄 기본 추천 항목으로 초기화", use_container_width=True, key="btn_reset_items"):
            st.session_state.custom_items = DEFAULT_ITEMS.copy()
            save_custom_items(st.session_state.custom_items)
            st.toast("✅ 기본 추천 거래 항목으로 초기화되었습니다!", icon="🔄")
            st.rerun()
    with col_close:
        if st.button("닫기", use_container_width=True, key="btn_close_manage_items"):
            st.rerun()

# 3. 전표 최종 확인 및 검증 모달 다이얼로그
@app_dialog("📋 전표 검증 및 장부 추가 확인", width="medium")
def verify_and_add_dialog(record_data):
    st.caption("입력하신 거래 내역과 세액이 정확한지 확인 후 하단 전표 추가 버튼을 눌러주세요.")
    
    supply_val = record_data['금액_공급가(원)']
    vat_val = record_data['금액_부가세(원)']
    total_val = record_data['총금액(원)']
    evidence = record_data['증빙종류(수령/발행)']
    
    # 1. 세금계산서 전용 양식 (국세청 표준 적색 테두리 양식)
    if evidence == "세금계산서":
        is_sales = any(term in record_data['거래유형'] for term in ["수입", "판매"])
        receipt_claim = "청구" if ("미지급" in record_data['거래유형'] or "외상" in record_data['거래유형']) else "영수"
        copy_type = "공급자 보관용 (매출)" if is_sales else "공급받는자 보관용 (매입)"
        
        expected_vat = int(supply_val * 0.1)
        is_exact_10 = (vat_val == expected_vat) or (vat_val == round(supply_val * 0.1))
        badge_bg = "#DCFCE7" if is_exact_10 else "#FEF3C7"
        badge_fg = "#166534" if is_exact_10 else "#92400E"
        badge_text = "10% 정상" if is_exact_10 else f"단수차이 ({vat_val - expected_vat:+,}원)"
        
        tax_invoice_html = f"""<div style="background-color: #FFFDFD; border: 2px solid #DC2626; border-radius: 8px; padding: 18px; margin: 10px 0; font-family: 'Pretendard', sans-serif;">
<div style="text-align: center; border-bottom: 2px solid #DC2626; padding-bottom: 10px; margin-bottom: 14px;">
    <span style="font-size: 1.35rem; font-weight: 800; color: #DC2626; letter-spacing: 4px;">[ 전 자 세 금 계 산 서 ]</span>
    <div style="font-size: 0.85rem; color: #64748B; margin-top: 4px;">({copy_type})</div>
</div>

<table style="width: 100%; border-collapse: collapse; margin-bottom: 12px; font-size: 0.92rem; border: 1px solid #FCA5A5;">
    <tr style="background-color: #FEF2F2; text-align: center;">
        <th style="border: 1px solid #FCA5A5; padding: 8px; width: 28%; color: #991B1B;">작성일자</th>
        <th style="border: 1px solid #FCA5A5; padding: 8px; width: 42%; color: #991B1B;">공급가액</th>
        <th style="border: 1px solid #FCA5A5; padding: 8px; width: 30%; color: #991B1B;">세액</th>
    </tr>
    <tr style="text-align: center; background-color: #FFFFFF; font-weight: bold;">
        <td style="border: 1px solid #FCA5A5; padding: 10px; color: #1E293B;">{record_data['발생일자']}</td>
        <td style="border: 1px solid #FCA5A5; padding: 10px; font-size: 1.15rem; color: #1E293B; text-align: right;">{supply_val:,} 원</td>
        <td style="border: 1px solid #FCA5A5; padding: 10px; font-size: 1.15rem; color: #DC2626; text-align: right;">
            <span style="font-size: 0.76rem; background-color: {badge_bg}; color: {badge_fg}; padding: 2px 5px; border-radius: 4px; vertical-align: middle; margin-right: 3px;">{badge_text}</span>
            {vat_val:,} 원
        </td>
    </tr>
</table>

<div style="background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 12px 14px; margin-bottom: 12px; font-size: 0.92rem;">
    <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
        <span style="color: #64748B;">🏢 <b>거래처:</b> <b style="color: #0F172A; font-size: 1rem;">{record_data['결제처/거래처(어디서)']}</b></span>
        <span style="color: #64748B;">등록번호: <b style="font-family: monospace; color: #1E3A8A; font-size: 1rem;">{record_data['사업자등록번호']}</b></span>
    </div>
    <div style="display: flex; justify-content: space-between; color: #334155; padding-top: 6px; border-top: 1px dashed #E2E8F0;">
        <span>📝 <b>거래항목:</b> {record_data['거래항목(무엇을)']}</span>
        <span>💡 <b>사유:</b> {record_data['목적_사유(왜)']}</span>
    </div>
    <div style="color: #64748B; font-size: 0.85rem; margin-top: 4px;">👥 <b>대상:</b> {record_data['대상_동반자(누가/누구와/위해)']}</div>
</div>

<div style="display: flex; justify-content: space-between; align-items: center; background-color: #FEF2F2; border: 1px solid #FCA5A5; border-radius: 6px; padding: 12px 16px;">
    <div>
        <span style="font-weight: 700; color: #991B1B; font-size: 1.05rem;">총 합계금액: </span>
        <span style="font-weight: 800; font-size: 1.35rem; color: #DC2626;">{total_val:,} 원</span>
    </div>
    <div style="font-weight: 700; color: #991B1B; font-size: 0.95rem; border: 1px solid #DC2626; padding: 4px 10px; border-radius: 4px; background: #FFFFFF;">
        이 금액을 [ {receipt_claim} ] 함
    </div>
</div>
</div>"""
        st.markdown(tax_invoice_html, unsafe_allow_html=True)
        
        if is_exact_10:
            st.success(f"✅ **[부가가치세 10% 정상]** 공급가액의 10%({expected_vat:,}원)와 정확히 일치합니다.")
        else:
            st.warning(
                f"⚠️ **[단수 차이 / 특수 세액 감지]**\n\n"
                f"- 입력된 부가세: **{vat_val:,}원** (10% 기준 예상: **{expected_vat:,}원**)\n"
                f"- 세액 차이: **{vat_val - expected_vat:+,}원**\n\n"
                f"세금계산서 실물과 맞다면 하단 버튼을 눌러 그대로 전표를 발행하세요."
            )
            
    # 2. 계산서 전용 양식 (국세청 표준 면세계산서 청록색 테두리 양식)
    elif evidence == "계산서":
        is_sales = any(term in record_data['거래유형'] for term in ["수입", "판매"])
        receipt_claim = "청구" if ("미지급" in record_data['거래유형'] or "외상" in record_data['거래유형']) else "영수"
        copy_type = "공급자 보관용 (면세매출)" if is_sales else "공급받는자 보관용 (면세매입)"
        
        invoice_html = f"""<div style="background-color: #F0FDF4; border: 2px solid #0D9488; border-radius: 8px; padding: 18px; margin: 10px 0; font-family: 'Pretendard', sans-serif;">
<div style="text-align: center; border-bottom: 2px solid #0D9488; padding-bottom: 10px; margin-bottom: 14px;">
    <span style="font-size: 1.35rem; font-weight: 800; color: #0D9488; letter-spacing: 4px;">[ 전 자 계 산 서 ]</span>
    <div style="font-size: 0.85rem; color: #0F766E; margin-top: 4px;">({copy_type} - 부가가치세 면세)</div>
</div>

<table style="width: 100%; border-collapse: collapse; margin-bottom: 12px; font-size: 0.92rem; border: 1px solid #99F6E4;">
    <tr style="background-color: #CCFBF1; text-align: center;">
        <th style="border: 1px solid #99F6E4; padding: 8px; width: 28%; color: #115E59;">작성일자</th>
        <th style="border: 1px solid #99F6E4; padding: 8px; width: 42%; color: #115E59;">공급가액</th>
        <th style="border: 1px solid #99F6E4; padding: 8px; width: 30%; color: #115E59;">세액 (면세)</th>
    </tr>
    <tr style="text-align: center; background-color: #FFFFFF; font-weight: bold;">
        <td style="border: 1px solid #99F6E4; padding: 10px; color: #1E293B;">{record_data['발생일자']}</td>
        <td style="border: 1px solid #99F6E4; padding: 10px; font-size: 1.15rem; color: #0F766E; text-align: right;">{supply_val:,} 원</td>
        <td style="border: 1px solid #99F6E4; padding: 10px; font-size: 1rem; color: #64748B; text-align: center;">면세 (0원)</td>
    </tr>
</table>

<div style="background-color: #FFFFFF; border: 1px solid #99F6E4; border-radius: 6px; padding: 12px 14px; margin-bottom: 12px; font-size: 0.92rem;">
    <div style="display: flex; justify-content: space-between; margin-bottom: 6px;">
        <span style="color: #64748B;">🏢 <b>거래처:</b> <b style="color: #0F172A; font-size: 1rem;">{record_data['결제처/거래처(어디서)']}</b></span>
        <span style="color: #64748B;">등록번호: <b style="font-family: monospace; color: #0D9488; font-size: 1rem;">{record_data['사업자등록번호']}</b></span>
    </div>
    <div style="display: flex; justify-content: space-between; color: #334155; padding-top: 6px; border-top: 1px dashed #CCFBF1;">
        <span>📝 <b>거래항목:</b> {record_data['거래항목(무엇을)']}</span>
        <span>💡 <b>사유:</b> {record_data['목적_사유(왜)']}</span>
    </div>
    <div style="color: #64748B; font-size: 0.85rem; margin-top: 4px;">👥 <b>대상:</b> {record_data['대상_동반자(누가/누구와/위해)']}</div>
</div>

<div style="display: flex; justify-content: space-between; align-items: center; background-color: #CCFBF1; border: 1px solid #99F6E4; border-radius: 6px; padding: 12px 16px;">
    <div>
        <span style="font-weight: 700; color: #115E59; font-size: 1.05rem;">총 청구/결제금액: </span>
        <span style="font-weight: 800; font-size: 1.35rem; color: #0D9488;">{total_val:,} 원</span>
    </div>
    <div style="font-weight: 700; color: #115E59; font-size: 0.95rem; border: 1px solid #0D9488; padding: 4px 10px; border-radius: 4px; background: #FFFFFF;">
        이 금액을 [ {receipt_claim} ] 함
    </div>
</div>
</div>"""
        st.markdown(invoice_html, unsafe_allow_html=True)
        st.info("🌿 **계산서(면세)** 증빙으로 부가가치세 없이 전액 공급가액으로 장부에 반영됩니다.")

    # 3. 기타 일반 영수증 양식 (신용카드, 현금영수증, 간이영수증 등)
    else:
        summary_card_html = f"""<div style="background-color: #F8FAFC; padding: 14px 18px; border-radius: 8px; border-left: 5px solid #2563EB; margin-bottom: 12px; border: 1px solid #E2E8F0;">
<div style="margin: 4px 0; color: #334155;">📅 <b>발생일자:</b> {record_data['발생일자']} ({record_data['거래유형']})</div>
<div style="margin: 4px 0; color: #334155;">📍 <b>결제처/거래처(어디서):</b> <b style="color: #0F172A; font-size: 1.05rem;">{record_data['결제처/거래처(어디서)']}</b></div>
<div style="margin: 4px 0; color: #334155;">👥 <b>대상(누가/누구와/위해):</b> {record_data['대상_동반자(누가/누구와/위해)']}</div>
<div style="margin: 4px 0; color: #334155;">📝 <b>거래항목(무엇을):</b> <b style="color: #1E3A8A;">{record_data['거래항목(무엇을)']}</b></div>
<div style="margin: 4px 0; color: #334155;">💡 <b>목적/사유(왜):</b> {record_data['목적_사유(왜)']}</div>
<div style="margin: 4px 0; color: #334155;">🧾 <b>증빙종류:</b> <span style="color: #2563EB; font-weight: bold;">{record_data['증빙종류(수령/발행)']}</span></div>
</div>"""
        st.markdown(summary_card_html, unsafe_allow_html=True)
        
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

# 3-2. 전표 개별 상세 수정 모달 다이얼로그
@app_dialog("✏️ 전표 상세 내용 수정", width="medium")
def edit_record_dialog(target_idx):
    if target_idx < 0 or target_idx >= len(st.session_state.records):
        st.error("선택한 전표를 찾을 수 없습니다.")
        return
        
    rec = st.session_state.records[target_idx]
    st.caption(f"📌 **{target_idx + 1}번 전표**의 정보를 수정한 후 하단 저장 버튼을 눌러주세요.")
    
    # 1. 날짜 파싱
    try:
        current_date = datetime.strptime(str(rec.get('발생일자', '')), "%Y-%m-%d").date()
    except Exception:
        current_date = datetime.now().date()
        
    e_col1, e_col2 = st.columns(2)
    with e_col1:
        new_date = st.date_input("🗓️ 발생일자", value=current_date, key=f"edit_date_{target_idx}")
        
        tx_options = ["현금지출", "현금수입", "외상구매", "비용미지급 (청구되었으나 미지급)", "외상판매"]
        cur_tx = rec.get('거래유형', '현금지출')
        tx_idx = tx_options.index(cur_tx) if cur_tx in tx_options else 0
        new_tx = st.selectbox("🔄 돈의 흐름", tx_options, index=tx_idx, key=f"edit_tx_{target_idx}")
        
        is_income = any(term in new_tx for term in ["수입", "판매"])
        ev_label = "🧾 증빙종류 (발행)" if is_income else "🧾 증빙종류 (수령)"
        ev_options = ["세금계산서", "신용카드", "현금영수증", "계산서", "간이영수증"]
        cur_ev = rec.get('증빙종류(수령/발행)', '세금계산서')
        ev_idx = ev_options.index(cur_ev) if cur_ev in ev_options else 0
        new_ev = st.selectbox(ev_label, ev_options, index=ev_idx, key=f"edit_ev_{target_idx}")
        
        new_place = st.text_input("📍 결제처/거래처", value=rec.get('결제처/거래처(어디서)', rec.get('결제처(어디서)', '')), key=f"edit_place_{target_idx}")
        
        if new_ev in ["세금계산서", "계산서"]:
            cur_biz = rec.get('사업자등록번호', '-')
            if cur_biz == '-':
                cur_biz = ''
            new_biz = st.text_input("🏢 거래처 사업자등록번호", value=cur_biz, key=f"edit_biz_{target_idx}")
        else:
            new_biz = "-"

    with e_col2:
        what_options = st.session_state.custom_items.copy()
        cur_what = rec.get('거래항목(무엇을)', '기타')
        if cur_what not in what_options:
            what_options.insert(0, cur_what)
        what_idx = what_options.index(cur_what)
        new_what = st.selectbox("📝 거래항목", what_options, index=what_idx, key=f"edit_what_{target_idx}")
        
        new_why = st.text_input("💡 목적/사유", value=rec.get('목적_사유(왜)', ''), key=f"edit_why_{target_idx}")
        new_target = st.text_input("👥 대상/동반자", value=rec.get('대상_동반자(누가/누구와/위해)', ''), key=f"edit_target_{target_idx}")

    st.markdown("---")
    st.markdown("##### 💵 금액 수정")
    
    cur_supply = int(rec.get('금액_공급가(원)', 0))
    cur_vat = int(rec.get('금액_부가세(원)', 0))
    cur_total = int(rec.get('총금액(원)', 0))
    
    if new_ev == "세금계산서":
        amt_col1, amt_col2 = st.columns(2)
        with amt_col1:
            edit_supply = st.number_input("공급가액 (원)", min_value=0, step=1000, value=cur_supply, key=f"edit_sup_{target_idx}")
        with amt_col2:
            edit_vat = st.number_input("부가가치세 (원)", min_value=0, step=100, value=cur_vat, key=f"edit_vat_{target_idx}")
        edit_total = edit_supply + edit_vat
        st.markdown(f"👉 **수정 합계금액:** `{edit_total:,} 원`")
    else:
        edit_total = st.number_input("총 결제금액 (원)", min_value=0, step=1000, value=cur_total if cur_total > 0 else cur_supply, key=f"edit_tot_{target_idx}")
        edit_supply = edit_total
        edit_vat = 0
        
    st.markdown("---")
    col_save_btn, col_cancel_btn = st.columns([2, 1])
    with col_save_btn:
        if st.button("💾 수정사항 장부에 저장 및 업데이트", type="primary", use_container_width=True, key=f"btn_save_edit_{target_idx}"):
            updated_record = {
                "발생일자": new_date.strftime("%Y-%m-%d"),
                "거래유형": new_tx,
                "결제처/거래처(어디서)": new_place,
                "사업자등록번호": format_biz_no(new_biz),
                "대상_동반자(누가/누구와/위해)": new_target if new_target else "해당 없음(단독/일반)",
                "거래항목(무엇을)": new_what,
                "목적_사유(왜)": new_why if new_why else "일반 업무",
                "증빙종류(수령/발행)": new_ev,
                "금액_공급가(원)": edit_supply,
                "금액_부가세(원)": edit_vat,
                "총금액(원)": edit_total
            }
            st.session_state.records[target_idx] = updated_record
            st.toast(f"✅ {target_idx + 1}번 전표가 성공적으로 수정되었습니다!", icon="✏️")
            st.rerun()
            
    with col_cancel_btn:
        if st.button("닫기", use_container_width=True, key=f"btn_cancel_edit_{target_idx}"):
            st.rerun()

st.title("📒 회계자료 입력기")
st.caption("질문(언제·돈의 흐름·증빙·어디서·무엇을·왜·누구와·얼마에)에 맞게 입력하면 회계사무소용 데이터로 자동 변환됩니다.")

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
    col_w1, col_w2 = st.columns([3, 1])
    with col_w1:
        what_item = st.selectbox(
            "📝 무엇을 했는가? (거래 항목/내용)", 
            st.session_state.custom_items,
            key=f"what_{fid}"
        )
    with col_w2:
        st.write("")
        st.write("")
        if st.button("⚙️ 항목 관리", help="거래 항목을 추가/삭제하거나 별도 테이블을 관리합니다.", key=f"btn_manage_item_{fid}"):
            manage_items_dialog()
            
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
            st.markdown(f"<div class='amount-
