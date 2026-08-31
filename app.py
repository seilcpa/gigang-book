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

# 2-2. '무엇을 했는가?' 거래 항목 추가/삭제 관리 모달 다이얼로그
@st.dialog("⚙️ '무엇을 했는가?' 거래 항목 설정 및 관리", width="medium")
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
