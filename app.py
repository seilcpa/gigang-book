import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime
import io

# 페이지 기본 설정
st.set_page_config(
    page_title="간편 장부 입력기",
    page_icon="📒",
    layout="wide"
)

# 0. SQLite 데이터베이스 설정 및 헬퍼 함수
DB_PATH = "ledger.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            transaction_type TEXT,
            place TEXT,
            target TEXT,
            reason TEXT,
            detail TEXT,
            evidence TEXT,
            supply_amount INTEGER,
            vat_amount INTEGER,
            total_amount INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def load_records_df():
    init_db()
    conn = get_db_connection()
    query = """
        SELECT 
            id AS "번호",
            date AS "발생일자",
            transaction_type AS "거래유형",
            place AS "결제처(어디서)",
            target AS "대상_동반자(누구와)",
            reason AS "목적_분류(왜)",
            detail AS "적요_상세(무엇을)",
            evidence AS "증빙종류(어떻게)",
            supply_amount AS "금액_공급가(원)",
            vat_amount AS "금액_부가세(원)",
            total_amount AS "총금액(원)",
            created_at AS "등록일시"
        FROM records
        ORDER BY date DESC, id DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def insert_record(data):
    init_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO records (
            date, transaction_type, place, target, reason, detail, evidence, supply_amount, vat_amount, total_amount
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data['발생일자'],
        data['거래유형'],
        data['결제처(어디서)'],
        data['대상_동반자(누구와)'],
        data['목적_분류(왜)'],
        data['적요_상세(무엇을)'],
        data['증빙종류(어떻게)'],
        int(data['금액_공급가(원)']),
        int(data['금액_부가세(원)']),
        int(data['총금액(원)'])
    ))
    conn.commit()
    conn.close()

def delete_record_by_id(record_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM records WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()

def clear_all_records_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM records")
    conn.commit()
    conn.close()

# DB 초기화 실행
init_db()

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
if 'form_id' not in st.session_state:
    st.session_state.form_id = 0

fid = st.session_state.form_id

# 3. 전표 최종 확인 및 검증 모달 다이얼로그
@st.dialog("📋 전표 검증 및 장부 추가 확인", width="medium")
def verify_and_add_dialog(record_data):
    st.caption("입력하신 거래 내역과 세액이 정확한지 확인 후 하단 전표 추가 버튼을 눌러주세요.")
    
    # 거래 정보 요약 카드
    st.markdown(f"""
    <div style="background-color: #F8FAFC; padding: 14px 18px; border-radius: 8px; border-left: 5px solid #2563EB; margin-bottom: 15px; border: 1px solid #E2E8F0;">
        <p style="margin: 4px 0; color: #334155;">📅 <b>발생일자:</b> {record_data['발생일자']} ({record_data['거래유형']})</p>
        <p style="margin: 4px 0; color: #334155;">📍 <b>결제처(어디서):</b> <b style="color: #0F172A; font-size: 1.05rem;">{record_data['결제처(어디서)']}</b></p>
        <p style="margin: 4px 0; color: #334155;">👥 <b>동반자/대상(누구와):</b> {record_data['대상_동반자(누구와)']}</p>
        <p style="margin: 4px 0; color: #334155;">💡 <b>목적 / 적요:</b> {record_data['목적_분류(왜)']} / {record_data['적요_상세(무엇을)'] if record_data['적요_상세(무엇을)'] else '-'}</p>
        <p style="margin: 4px 0; color: #334155;">🧾 <b>증빙종류:</b> <span style="color: #2563EB; font-weight: bold;">{record_data['증빙종류(어떻게)']}</span></p>
    </div>
    """, unsafe_allow_html=True)
    
    # 금액 상세 내역 (천단위 구분기호 적용)
    supply_val = record_data['금액_공급가(원)']
    vat_val = record_data['금액_부가세(원)']
    total_val = record_data['총금액(원)']
    evidence = record_data['증빙종류(어떻게)']
    
    st.markdown("#### 💰 금액 및 세액 검증")
    
    if evidence == "세금계산서":
        expected_vat = int(supply_val * 0.1)
        is_exact_10 = (vat_val == expected_vat) or (vat_val == round(supply_val * 0.1))
        
        badge_bg = "#DCFCE7" if is_exact_10 else "#FEF3C7"
        badge_fg = "#166534" if is_exact_10 else "#92400E"
        badge_text = "정상 (10%)" if is_exact_10 else f"단수차이 ({vat_val - expected_vat:+,}원)"
        
        st.markdown(f"""
        <div style="background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 8px; padding: 14px 18px; margin: 10px 0;">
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
        </div>
        """, unsafe_allow_html=True)
        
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
        st.markdown(f"""
        <div style="background-color: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 8px; padding: 14px 18px; margin: 10px 0;">
            <div style="display: flex; justify-content: space-between; align-items: center; padding: 8px 0;">
                <span style="font-weight: 700; color: #0F172A; font-size: 1.1rem;">총 결제금액</span>
                <span style="font-weight: 800; font-size: 1.35rem; color: #1E3A8A;">{total_val:,} 원</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.info(f"💳 **{evidence}** 증빙으로 총 **{total_val:,}원**이 전표에 반영됩니다.")
    
    st.divider()
    
    col_btn1, col_btn2 = st.columns([2, 1])
    with col_btn1:
        if st.button("🚀 최종 확인 - 전표 입력 및 장부 추가 (Enter)", type="primary", use_container_width=True, key="btn_confirm_add"):
            insert_record(record_data)
            st.session_state.form_id += 1  # 입력창 자동 초기화
            st.toast(f"✅ [{record_data['결제처(어디서)']}] {total_val:,}원 전표가 장부 DB에 저장되었습니다!", icon="📒")
            st.rerun()
    with col_btn2:
        if st.button("✏️ 수정하기 (닫기)", use_container_width=True):
            st.rerun()

st.title("📒 간편 장부 입력기")
st.caption("육하원칙(언제·어디서·누구와·왜·무엇을·얼마에) 질문에 답하면 회계사무소용 데이터로 자동 변환됩니다. (데이터는 실시간 영구 보존됩니다)")

# 4. 육하원칙 UI 구성 (상단 기본 정보)
col_head1, col_head2 = st.columns([4, 1])
with col_head1:
    st.subheader("1️⃣ 거래 기본 정보 입력")
    st.caption("거래 일자, 결제처, 동반자, 목적, 증빙 종류를 먼저 선택해 주세요.")
with col_head2:
    if st.button("🔄 입력창 비우기", help="현재 입력 중인 내용을 초기화합니다."):
        st.session_state.form_id += 1
        st.rerun()

col1, col2 = st.columns(2)

with col1:
    date = st.date_input("🗓️ 언제 했는가? (발생일자)", key=f"date_{fid}")
    transaction_type = st.radio("🔄 돈의 흐름은? (거래유형)", ["현금지출", "현금수입", "외상구매", "외상판매"], horizontal=True, key=f"tt_{fid}")
    place = st.text_input("📍 어디서 했는가? (결제처/가맹점)", placeholder="예: 애슐리퀸즈, 쿠팡, 삼정주유소", key=f"place_{fid}")
    target = st.text_input("👥 누구와/누구를 위해 했는가? (동반자/대상)", placeholder="예: 개발팀 직원들(복리후생), (주)한국상사 김부장(접대), 대표 본인", key=f"target_{fid}")

with col2:
    reason = st.selectbox(
        "💡 왜 했는가? (지출/수입 목적)", 
        ["직원 식대/회식", "거래처 접대/미팅", "사무용품/소모품", "상품매입", "월세/임차료", "급여", "교통/유류비", "이자/수수료", "기타"],
        key=f"reason_{fid}"
    )
    detail = st.text_input("📝 무엇을 했는가? (상세 적요)", placeholder="예: 야근 식대 결제, 3분기 프로젝트 협의 미팅", key=f"detail_{fid}")
    # 증빙종류의 기본값(디폴트)을 언제나 '세금계산서'로 설정
    evidence_options = ["세금계산서", "신용카드", "현금영수증", "계산서", "간이영수증"]
    evidence = st.selectbox("🧾 증빙 종류는? (필수 선택)", evidence_options, index=0, key=f"evidence_{fid}")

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
        st.warning("⚠️ 결제처(어디서)를 먼저 입력해 주세요.")
    elif total_val <= 0:
        st.warning("⚠️ 금액을 0원 이상 입력해 주세요.")
    else:
        record_to_verify = {
            "발생일자": date.strftime("%Y-%m-%d"),
            "거래유형": transaction_type,
            "결제처(어디서)": place,
            "대상_동반자(누구와)": target if target else "해당 없음(단독/일반)",
            "목적_분류(왜)": reason,
            "적요_상세(무엇을)": detail,
            "증빙종류(어떻게)": evidence,
            "금액_공급가(원)": supply_val,
            "금액_부가세(원)": vat_val,
            "총금액(원)": total_val
        }
        verify_and_add_dialog(record_to_verify)

st.divider()

# 7. Pandas 데이터프레임 시각화 및 내보내기 (DB 기반)
st.subheader("📋 입력된 장부 데이터 목록")

df = load_records_df()

if not df.empty:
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
    
    # 표시용 데이터프레임
    display_df = df.drop(columns=["번호", "등록일시"])
    
    # 표 내 모든 금액 컬럼에 천단위 구분기호(콤마) 서식 적용
    st.dataframe(
        display_df,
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
    col_dl1, col_dl2, col_dl3 = st.columns([2, 2, 1])
    
    with col_dl1:
        # 한글 엑셀 및 세무 프로그램 완벽 호환 CP949 인코딩 CSV
        csv_cp949_bytes = display_df.to_csv(index=False).encode('cp949', errors='replace')
        st.download_button(
            label="📥 회계사무소용 CSV 다운로드",
            data=csv_cp949_bytes,
            file_name=f"간편장부_{today_str}.csv",
            mime="text/csv",
            type="primary",
            use_container_width=True
        )
        
    with col_dl2:
        # 엑셀(.xlsx) 파일 생성
        excel_buffer = io.BytesIO()
        with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
            display_df.to_excel(writer, index=False, sheet_name="간편장부")
        excel_data = excel_buffer.getvalue()
        
        st.download_button(
            label="📊 엑셀(.xlsx) 파일 다운로드",
            data=excel_data,
            file_name=f"간편장부_{today_str}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
        
    with col_dl3:
        if st.button("🗑️ 장부 전체 초기화", use_container_width=True):
            clear_all_records_db()
            st.session_state.form_id += 1
            st.toast("🗑️ 장부 데이터가 모두 초기화되었습니다.")
            st.rerun()
else:
    st.info("아직 등록된 거래 내역이 없습니다. 상단에서 거래를 입력하고 확인 버튼을 눌러보세요.")
