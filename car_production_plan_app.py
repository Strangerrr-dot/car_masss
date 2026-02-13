import streamlit as st
import pandas as pd
from PIL import Image
import io
import base64
import os
from datetime import date

# --- 설정 및 초기화 ---
CSV_FILE = "car_production_plan.csv"

# 페이지 설정
st.set_page_config(page_title="Car Production Plan", layout="wide")

# Google Sheets 연결 설정 (streamlit-gsheets 사용)
# pip install streamlit-gsheets pandas st-gsheets-connection
try:
    from streamlit_gsheets import GSheetsConnection
    HAS_GSHEETS = True
except ImportError:
    HAS_GSHEETS = False

# [FIX] Helper function: Secrets를 안전하게 확인
def get_secrets(key):
    try:
        # st.secrets에 접근할 때 파일이 없으면 에러 발생 가능
        if key in st.secrets:
            return st.secrets[key]
    except FileNotFoundError:
        return None
    except Exception:
        return None
    return None

# 데이터 로드 함수 (Hybrid)
def load_data():
    df = None
    
    # 1. Google Sheets 연결 시도
    connections = get_secrets("connections")
    if HAS_GSHEETS and connections and "gsheets" in connections:
        try:
            conn = st.connection("gsheets", type=GSheetsConnection)
            # 10초 캐시 (TTL)
            df = conn.read(ttl=10)
            st.toast("☁️ 구글 시트에서 데이터를 불러왔습니다.", icon="☁️")
        except Exception as e:
            st.error(f"구글 시트 연결 실패: {e}")
            # 실패 시 CSV로 폴백

    # 2. 로컬 CSV (Fallback)
    if df is None and os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
    
    # 3. 초기 데이터 (없으면 생성)
    if df is None:
        df = pd.DataFrame(columns=["제조사", "차종", "사진"])
            
    return df

# 데이터 저장 함수 (Hybrid)
def save_data(df):
    # 1. Google Sheets 저장 시도
    connections = get_secrets("connections")
    if HAS_GSHEETS and connections and "gsheets" in connections:
        try:
            conn = st.connection("gsheets", type=GSheetsConnection)
            # update 메서드 사용 (worksheet 이름 주의)
            conn.update(data=df)
            st.toast("☁️ 구글 시트에 안전하게 저장되었습니다!", icon="✅")
            return
        except Exception as e:
            st.error(f"구글 시트 저장 실패: {e}")
    
    # 2. 로컬 CSV 저장 (Fallback)
    df.to_csv(CSV_FILE, index=False)
    st.toast("💾 (로컬) CSV 파일에 저장되었습니다.", icon="💾")

# 세션 상태 초기화
if 'data' not in st.session_state:
    st.session_state.data = load_data()

# --- UI 구성 ---

st.title("🚗 차종별 양산 계획표 (Cloud Ver.)")
st.caption("Google Antigravity 스타일: 웹에서도 사라지지 않는 데이터 (Google Sheets 연동)")

# [STYLE] 데이터 에디터 헤더 아이콘 숨기기 (깔끔하게)
st.markdown("""
    <style>
        /* 데이터프레임 헤더의 SVG 아이콘(Type Indicator/Sort Icon) 숨기기 */
        /* th 요소 내부의 svg를 display:none 처리 */
        [data-testid="stDataFrame"] th svg {
            display: none;
        }
        /* 다만, 텍스트가 너무 왼쪽으로 붙을 수 있으니 약간의 패딩 조정이 필요할 수 있음 */
        /* 하지만 Streamlit 기본 스타일이 Flex라 텍스트는 자동으로 정렬됨 */
    </style>
""", unsafe_allow_html=True)

# 연결 상태 표시
connections = get_secrets("connections")
if HAS_GSHEETS and connections and "gsheets" in connections:
    st.success("✅ Google Sheets 연동됨 (데이터가 클라우드에 영구 저장됩니다)")
else:
    st.warning("⚠️ 로컬 모드 (CSV) - 웹 배포 시 데이터가 사라질 수 있습니다.")
    with st.expander("☁️ 구글 시트 연동 방법 보기"):
        st.markdown("""
        1. `pip install streamlit-gsheets` 설치
        2. 구글 클라우드 콘솔에서 서비스 계정 생성 및 키 다운로드
        3. `.streamlit/secrets.toml` 파일 생성 후 아래 내용 추가:
        ```toml
        [connections.gsheets]
        spreadsheet = "당신의_구글시트_URL"
        service_account_info = { ...다운로드 받은 JSON 내용... }
        ```
        """)

# 1. 사이드바: 데이터 입력 및 설정
with st.sidebar:
    st.header("⚙️ 설정 (Settings)")
    with st.expander("📅 연도 범위 및 보기 설정", expanded=True):
        # 기본값은 "올해 기준"으로 시작
        current_year = date.today().year
        min_default = current_year
        max_default = current_year + 6
        
        # 데이터에서 연도 컬럼 추출 ("XXXX년" 형식)
        if not st.session_state.data.empty:
            year_cols = [c for c in st.session_state.data.columns if c.endswith("년") and c[:-1].isdigit()]
            if year_cols:
                years = [int(c[:-1]) for c in year_cols]
                if years:
                    # 시작 연도는 항상 올해를 기본으로 유지하고,
                    # 종료 연도는 기존 데이터의 미래 계획이 있으면 그 범위까지 자동 확장
                    max_default = max(max(years), max_default)

        # 사용자가 범위를 조절할 수 있도록 하되, 초기값은 "올해 기준"으로 설정
        # (단, st.number_input의 value는 min_value~max_value 사이여야 함)
        start_year = st.number_input("시작 연도", value=min_default, step=1)
        end_year = st.number_input("종료 연도", value=max_default, step=1)

    # 연도 범위 리스트 생성
    year_range = list(range(start_year, end_year + 1))
    year_columns = [f"{year}년" for year in year_range]

    # 데이터프레임에 없는 연도 컬럼 자동 추가
    for col in year_columns:
        if col not in st.session_state.data.columns:
            st.session_state.data[col] = 0

    st.divider()
    st.header("📝 신규 차량 등록")
    
    # st.form을 사용하여 입력 중 리로드 방지
    with st.form("add_car_form", clear_on_submit=True):
        maker = st.text_input("제조사 (Manufacturer)", placeholder="예: Hyundai")
        model = st.text_input("차종 (Model)", placeholder="예: Ioniq 6")
        uploaded_file = st.file_uploader("차량 사진", type=['png', 'jpg', 'jpeg'])
        
        st.subheader("📅 연도별 양산 계획 (대)")
        
        # [NEW] 동적으로 연도별 입력 필드 생성 (3열 그리드)
        input_years = {}
        cols = st.columns(3)
        for i, year in enumerate(year_range):
            with cols[i % 3]:
                input_years[f"{year}년"] = st.number_input(f"{year}년", min_value=0, step=100, key=f"input_{year}")

        submitted = st.form_submit_button("리스트에 추가 +")

        if submitted:
            if maker and model:
                # 이미지 처리 (Base64 인코딩)
                img_data = None
                if uploaded_file is not None:
                    # 이미지를 base64로 변환하여 데이터프레임에 저장
                    bytes_data = uploaded_file.getvalue()
                    base64_str = base64.b64encode(bytes_data).decode()
                    # Data URI 스키마 형식으로 저장
                    mime_type = uploaded_file.type if uploaded_file.type and uploaded_file.type.startswith("image/") else "image/png"
                    img_data = f"data:{mime_type};base64,{base64_str}"
                
                new_row = {
                    "제조사": maker,
                    "차종": model,
                    "사진": img_data, # Base64 문자열 저장
                }
                # [FIX] 순서 자동 할당 (맨 마지막 번호 + 1)
                # 데이터가 있고 '순서' 컬럼이 존재하면 max + 1, 아니면 1
                if not st.session_state.data.empty and "순서" in st.session_state.data.columns:
                    order_series = pd.to_numeric(st.session_state.data["순서"], errors="coerce")
                    max_order = order_series.max()
                    next_order = int(max_order) + 1 if pd.notna(max_order) else 1
                else:
                    next_order = 1
                new_row["순서"] = next_order

                # 연도별 데이터 병합
                new_row.update(input_years)
                
                # 데이터 추가 및 저장
                if st.session_state.data.empty:
                     st.session_state.data = pd.DataFrame([new_row])
                else:
                    st.session_state.data = pd.concat([st.session_state.data, pd.DataFrame([new_row])], ignore_index=True)
                
                save_data(st.session_state.data)
                st.success(f"✅ {model} 추가 완료!")
                st.rerun() # 데이터 갱신을 위해 리로드
            else:
                st.error("⚠️ 제조사와 차종을 입력해주세요.")

# 2. 메인 화면: 데이터 뷰
if not st.session_state.data.empty:
    tab1, tab2 = st.tabs(["📊 리스트 뷰 (엑셀 스타일)", "🖼️ 갤러리 뷰 (카드 스타일)"])

    # [탭 1] 리스트 뷰 (데이터 에디터)
    with tab1:
        st.info(f"💡 {start_year}~{end_year}년 계획을 관리합니다. 표 안의 숫자를 더블클릭하여 수정하세요.")
        
        # [NEW] 순서 컬럼 보장 (없으면 생성)
        if "순서" not in st.session_state.data.columns:
            st.session_state.data.insert(0, "순서", range(1, len(st.session_state.data) + 1))
        
        # 순서대로 정렬
        st.session_state.data = st.session_state.data.sort_values(by="순서").reset_index(drop=True)

        # [NEW] 동적 컬럼 설정
        column_config = {
            "순서": st.column_config.NumberColumn("순서", help="이 숫자를 변경하여 행 순서를 바꿀 수 있습니다.", format="%d"),
            "사진": st.column_config.ImageColumn(
                "차량 이미지", help="더블클릭하여 확대", width="medium" 
            ),
            # [NEW] 총합 컬럼 설정 (읽기 전용 등은 Streamlit에서 disabled=True로 제어 가능하나 ColumnConfig엔 없음)
            "총합": st.column_config.NumberColumn("총 생산량", help=f"{start_year}~{end_year}년 총 생산량 합계", format="%d 대")
        }
        # 연도 컬럼 포맷 설정
        for year in year_range:
            column_config[f"{year}년"] = st.column_config.NumberColumn(f"{year}년", format="%d 대")

        # [NEW] 총합 계산 (화면 표시용)
        # st.session_state.data에는 저장하지 않고, display_df에만 임시로 추가
        # (왜냐하면 총합은 연도별 데이터의 종속 변수이므로 DB에 굳이 저장할 필요 없음. 로드할 때마다 계산)
        # 단, 사용자가 데이터를 수정하면 이 총합도 바뀌어야 하니 
        # 매번 display_df를 만들 때마다 계산하도록 함.
        
        # 데이터프레임 복사 (원본 보호)
        # 먼저 기본 컬럼만 가져옴 (총합, 삭제 제외)
        # 1. 존재하는 연도 컬럼만 가져오기 (없는 연도는 0으로 채움)
        for col in year_columns:
            if col not in st.session_state.data.columns:
                st.session_state.data[col] = 0 # 없으면 0으로 초기화
        
        temp_cols = ["순서", "제조사", "차종", "사진"] + year_columns
        display_df = st.session_state.data[temp_cols].copy()
        
        # [NEW] 값이 없는 연도(None/0) 숨기기
        # "왜 2024년과 2025년에는 값이 None인데 왜 엑셀 스타일에 계속 뜨는 거야? 모든 열이 None라면 없에주라 그냥"
        # -> 해당 연도 컬럼의 합이 0이면 숨김 (display_columns에서 제외)
        visible_year_columns = []
        for col in year_columns:
            # None/NaN -> 0으로 변환 후 합계 계산
            if display_df[col].fillna(0).sum() > 0:
                visible_year_columns.append(col)
        
        # 총합 계산
        # year_columns에 해당하는 값들만 다 더함 (숨겨진 연도도 포함해야 총생산량은 정확함)
        display_df["총합"] = display_df[year_columns].sum(axis=1)

        # [NEW] 삭제(Delete) 기능 추가
        # "엑셀 스타일에서 삭제할 수 있는 기능" 요구:
        # 고정된 행(fixed) UI를 유지하면서 삭제를 하려면, 체크박스로 선택 후 삭제 버튼을 누르는 방식이 가장 깔끔함.
        if "삭제" not in display_df.columns:
            display_df.insert(0, "삭제", False) # 맨 앞에 삭제 컬럼 추가

        # 화면에 보여줄 컬럼 순서 정렬 (삭제 + 순서 + 기본 정보 ...)
        # 사용자가 원한 순서: 순서-제조사-차종-사진-총합-연도였으나, 삭제 기능을 위해 '삭제'를 맨 앞에 배치 권장
        # 하지만 "순서"가 제일 앞에 있길 원한다면, 삭제를 그 다음이나 맨 끝에? 
        # 보통 삭제 체크박스는 맨 앞이 직관적임. 사용자 경험을 위해 맨 앞 배치 시도.
        # [CHANGE] year_columns -> visible_year_columns (값이 있는 연도만 표시)
        display_columns = ["삭제", "순서", "제조사", "차종", "사진", "총합"] + visible_year_columns
        
        # 데이터프레임 복사 및 컬럼 재배치
        display_df = display_df[display_columns].copy() # 위에서 insert 했으므로 바로 사용 가능
        
        # 총합 재계산 (Display DF가 새로 생성되었으므로 다시 계산할 필요는 없지만, 안전하게)
        # display_df["총합"] = display_df[year_columns].sum(axis=1) # 이미 위에서 데이터가 들어있음

        # 컬럼 설정 업데이트 (삭제 컬럼 추가)
        column_config["삭제"] = st.column_config.CheckboxColumn("삭제", width="small", help="체크 후 아래 '선택한 행 삭제' 버튼을 누르세요.")

        edited_df = st.data_editor(
            display_df,
            column_config=column_config,
            hide_index=True,
            use_container_width=True,
            num_rows="fixed", # 행 추가/삭제 UI 제거 (깔끔하게)
            row_height=64,
            key="editor"
        )
        
        # [NEW] 삭제 버튼 및 로직
        col_btn, col_dummy = st.columns([1, 4])
        with col_btn:
            if st.button("🗑️ 선택한 행 삭제 (Delete)", type="primary"):
                # 삭제가 체크된 행 찾기
                if "삭제" in edited_df.columns:
                    # 삭제할 인덱스(순서가 아님, 현재 데이터프레임의 인덱스) 식별
                    # edited_df는 display_df 기반이므로 인덱스가 일치함.
                    indices_to_delete = edited_df[edited_df["삭제"]].index
                    
                    if not indices_to_delete.empty:
                        # 원본 데이터(st.session_state.data)에서 해당 인덱스 제거
                        # 주의: st.session_state.data도 탭 진입 시 sort_values -> reset_index 되었으므로 인덱스 동기화됨
                        st.session_state.data = st.session_state.data.drop(indices_to_delete).reset_index(drop=True)
                        save_data(st.session_state.data)
                        st.success(f"{len(indices_to_delete)}개 행을 삭제했습니다.")
                        st.rerun()
                    else:
                        st.warning("삭제할 행을 선택해주세요.")

        # 수정된 데이터 저장 로직
        # 총합, 삭제 컬럼 제거 후 비교
        drop_cols = []
        if "총합" in edited_df.columns: drop_cols.append("총합") # 총합은 저장 안 함
        if "삭제" in edited_df.columns: drop_cols.append("삭제") # 삭제 체크박스 컬럼도 저장 안 함
        
        if drop_cols:
            edited_df_clean = edited_df.drop(columns=drop_cols)
        else:
            edited_df_clean = edited_df

        # st.session_state.data의 컬럼 순서나 포함 여부가 다를 수 있으므로
        # edited_df_clean의 컬럼만 기준으로 비교 후, 원본에는 해당 컬럼만 덮어씀
        if not edited_df_clean.equals(st.session_state.data[edited_df_clean.columns]): 
            # (삭제 버튼을 누르지 않고 데이터만 수정한 경우)
            # 원본 데이터프레임 업데이트 (숨김 컬럼 보존)
            updated_data = st.session_state.data.copy()
            for col in edited_df_clean.columns:
                updated_data[col] = edited_df_clean[col]
            st.session_state.data = updated_data
            
            save_data(st.session_state.data)
            st.rerun() # 순서 변경 시 즉시 재정렬을 위해 리로드

    # [탭 2] 갤러리 뷰
    with tab2:
        cols = st.columns(3)
        for idx, row in st.session_state.data.iterrows():
            with cols[idx % 3]:
                with st.container(border=True):
                    # [FIX] 이미지 렌더링 오류 수정 (NaN/None/빈문자열 체크)
                    if pd.notna(row["사진"]) and row["사진"]:
                        try:
                            # [FIX] use_column_width deprecated -> use_container_width
                            st.image(row["사진"], use_container_width=True)
                        except Exception:
                             st.markdown("🚫 이미지 오류")
                    else:
                        st.markdown(
                            "<div style='height:150px; background:#f0f2f6; display:flex; align_items:center; justify-content:center;'>🚫 사진 없음</div>", 
                            unsafe_allow_html=True
                        )
                    
                    st.markdown(f"### {row['제조사']} {row['차종']}")
                    st.metric(f"{start_year}년 계획", f"{row.get(f'{start_year}년', 0):,} 대")
                    
                    # 간단한 게이지 바 (시작 연도 기준)
                    max_val = 10000 
                    val = row.get(f'{start_year}년', 0)
                    
                    # [FIX] NaN 값 처리 (데이터가 없거나 NaN일 경우 0으로 처리)
                    if pd.isna(val):
                        val = 0
                    
                    progress_val = min(val / max_val, 1.0)
                    # 음수일 경우 0으로 처리
                    if progress_val < 0:
                        progress_val = 0.0
                        
                    st.progress(progress_val)
                    
                    with st.expander("상세 계획 보기"):
                        # 모든 연도 표시
                        for year in year_range:
                             st.write(f"**{year}년:** {row.get(f'{year}년', 0):,} 대")

else:
    st.info("👈 왼쪽 사이드바에서 첫 번째 차량을 등록해보세요!")
