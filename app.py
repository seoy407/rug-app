# =====================================================================
# app.py : 챗봇 화면 (Streamlit)
#   왼쪽(사이드바) : 증상 고르기 · 성분표 사진 올리기
#   가운데         : 채팅 → 입력한 문장을 슈퍼바이저에게 전달 → 에이전트 결과를 말풍선으로
# =====================================================================
import base64
import html
from pathlib import Path
from contextlib import contextmanager
import io
import requests
import pandas as pd
import streamlit as st
from PIL import Image

st.set_page_config(page_title="RuG - 화장품 알레르기 예방 챗봇", page_icon="🌿", layout="centered")


##### --- 0. [배포용] Colab 서버 연결 --- #####
# 모델 · OCR · 벡터 DB는 Colab 서버(server.py)에서 돌고, 이 화면은 요청만 보낸다.
API_URL = st.secrets["RUG_API_URL"]      # Streamlit Cloud > Secrets 에 입력
API_KEY = st.secrets["RUG_API_KEY"]

# 원래 common.py에 있던 증상 목록 (모델을 불러오지 않으려고 화면 쪽에 복사)
allergies_list = [
    "가려움 및 따가움",
    "붉은기 및 열감 (홍반 및 홍조)",
    "붓기 및 두드러기 (부종 및 팽진)",
    "트러블 및 피부 손상 (구진 및 수포)",
    "각질 및 건조함 (보습 손상)",
    "색소 침착 (변색)",
    "안구 및 호흡기 자극"
]

def to_df(x):                             # 서버가 리스트로 보낸 표 → 다시 DataFrame
    if isinstance(x, dict) and "__df__" in x:
        return pd.DataFrame(x["__df__"])
    return x

def run_rug(user_input, memory):          # 이름은 그대로, 안에서는 서버를 부름
    memory = dict(memory)
    image = memory.pop("image", None)     # 사진은 글자(base64)로 바꿔서 따로 보냄
    image_b64 = None
    if image is not None:
        buf = io.BytesIO()
        image.save(buf, format="JPEG")
        image_b64 = base64.b64encode(buf.getvalue()).decode()

    payload = {"message": user_input, "memory": memory}
    if image_b64:                          # 사진이 있을 때만 보내기
        payload["image_b64"] = image_b64

    try:
        r = requests.post(f"{API_URL}/chat",
                          json=payload,
                          headers={"X-API-Key": API_KEY, "ngrok-skip-browser-warning": "1"},
                          timeout=300)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        return {"trace": [], "outputs": [{"kind": "text", "content":
                f"⚠️ 지금 AI 서버에 연결할 수 없어요. 잠시 후 다시 시도해 주세요.\n\n`{API_URL}` / `{e}`"}]}

    outputs = [{k: to_df(v) for k, v in out.items()} for out in data.get("outputs", [])]
    return {**data.get("memory", {}), "trace": data.get("trace", []), "outputs": outputs}


##### --- 1. 화면 꾸미기 (이미지 · 색 · 글꼴) --- #####
UI_DIR = Path(__file__).parent / "upload" / "assets" / "ui"            # [배포용] 저장소 안 폴더

@st.cache_data
def load_ui_image(name):                  # 이미지를 HTML에 넣을 수 있는 글자(base64)로
    path = UI_DIR / name
    if path.exists():
        return base64.b64encode(path.read_bytes()).decode()
    return None                           # 이미지가 없어도 앱은 그대로 동작

LOGO_B64 = load_ui_image("rug_logo.png")
BOT_B64 = load_ui_image("rug_bot.png")
BOT_AVATAR = str(UI_DIR / "rug_bot.png") if BOT_B64 else "🤖"

# 상품 이미지 가져오는 함수
PRODUCT_IMG_DIR = Path(__file__).parent / "upload" / "assets" / "products"   # [배포용] 저장소 안 폴더

@st.cache_data
def load_product_image(name):            # 파일 이름 → HTML에 넣을 수 있는 글자(base64)
    if not name:                         # 이미지를 못 찾은 상품은 "" 로 저장돼 있음
        return None
    path = PRODUCT_IMG_DIR / name
    if path.exists():
        return base64.b64encode(path.read_bytes()).decode()
    return None

st.markdown("""<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
.stApp :where(p, h1, h2, h3, h4, label, button, li, td, th, input, textarea, .rug-loading-card) {
    font-family: 'Pretendard', -apple-system, 'Malgun Gothic', sans-serif;
}
.stApp { background: linear-gradient(180deg, #EEF6F0 0px, #FBFAF6 360px); word-break: keep-all; }
.block-container { max-width: 820px; padding-top: 4.5rem; padding-bottom: 7rem; }
header[data-testid="stHeader"] { background: transparent; }

/* 제목 */
.rug-title { display: flex; align-items: center; gap: 12px; margin-bottom: 4px; }
.rug-title img { width: 46px; height: 46px; border-radius: 12px; }
.rug-title h1 { margin: 0; padding: 0; font-size: 1.9rem; color: #2F6F4F; }
.rug-tagline { color: #6B7A71; margin: 0 0 18px; }

/* 말풍선 */
[data-testid="stChatMessage"] { border-radius: 18px; padding: 12px 14px; }
.rug-trace { font-size: .78rem; color: #8A978F; margin-bottom: 6px; }

/* 카드 · 칩 */
.rug-card { background: #FFFFFF; border: 1px solid #E4ECE6; border-radius: 16px; padding: 14px 18px; margin: 6px 0; }
.rug-card-title { font-weight: 700; color: #1F2A24; margin-bottom: 8px; }
.rug-answer { border-left: 5px solid #2F6F4F; }
.rug-answer-body { line-height: 1.75; color: #33423A; }
.rug-label { display: inline-block; color: #2F6F4F; margin-top: 6px; }
.rug-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.rug-chip { background: #EEF6F1; color: #2F6F4F; border-radius: 999px; padding: 4px 11px; font-size: .86rem; }
.rug-chip.warn { background: #FDEEE9; color: #A4472F; font-weight: 600; }
.rug-note { background: #FFF7EC; border: 1px solid #F6E2C7; color: #7A5A2E; border-radius: 12px; padding: 10px 14px; font-size: .9rem; margin: 6px 0; }

/* 추천 표 */
.rug-table-wrap { overflow-x: auto; margin: 6px 0; }
.rug-table { width: 100%; border-collapse: separate; border-spacing: 0; background: #FFFFFF; border: 1px solid #E4ECE6; border-radius: 16px; overflow: hidden; }
.rug-table th { background: #2F6F4F; color: #FFFFFF; font-size: .85rem; padding: 10px 12px; text-align: left; }
.rug-table td { padding: 12px; border-top: 1px solid #EEF2EF; vertical-align: top; font-size: .9rem; color: #33423A; }
.rug-rank { display: inline-flex; width: 26px; height: 26px; border-radius: 50%; align-items: center; justify-content: center; background: #EEF6F1; color: #2F6F4F; font-weight: 700; }
.rug-brand { font-size: .78rem; color: #6B7A71; }
.rug-name { font-weight: 700; color: #1F2A24; margin: 2px 0 6px; }
.rug-meta { display: flex; flex-wrap: wrap; gap: 8px; font-size: .8rem; color: #6B7A71; }
.rug-meta .star { color: #E0912F; font-weight: 700; }
.rug-reason { min-width: 200px; line-height: 1.6; }
.rug-thumb { width: 72px; height: 72px; object-fit: cover; border-radius: 10px; border: 1px solid #E4ECE6; }
.rug-noimg { width: 72px; height: 72px; border-radius: 10px; background: #F3F5F3; color: #8A978F; font-size: .7rem; display: flex; align-items: center; justify-content: center; text-align: center; }

/* 작업 중 안내 팝업 */
.rug-loading { position: fixed; inset: 0; z-index: 100000; background: rgba(15,23,20,.58); backdrop-filter: blur(2px);
    display: flex; align-items: center; justify-content: center; padding: 16px; }
.rug-loading-card { background: #FFFFFF; border-radius: 24px; padding: 28px 30px 24px; max-width: 460px; text-align: center; box-shadow: 0 20px 50px rgba(0,0,0,.25); }
.rug-loading-card img, .rug-loading-emoji { width: 84px; height: 84px; font-size: 64px; display: inline-block; animation: rug-bob 1.6s ease-in-out infinite; }
.rug-loading-title { margin-top: 14px; font-size: 1.05rem; font-weight: 800; color: #1F2A24; word-break: keep-all; text-wrap: balance; }
.rug-loading-sub { margin-top: 6px; font-size: .88rem; color: #6B7A71; word-break: keep-all; }
@keyframes rug-bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
</style>""", unsafe_allow_html=True)


##### --- 2. 화면용 작은 함수들 --- #####
def chips(items, kind=""):                # 리스트 → 둥근 태그
    if not items:
        return '<span class="rug-chip">없음</span>'
    return "".join(f'<span class="rug-chip {kind}">{html.escape(str(x))}</span>' for x in items)

def fmt_number(value, suffix=""):         # 12000 → 12,000원
    try:
        return f"{int(float(value)):,}{suffix}"
    except (TypeError, ValueError):
        return html.escape(str(value))

@contextmanager
def rug_loading(text, sub=""):            # 작업 중 팝업 (with 블록이 끝나면 사라짐)
    icon = f'<img src="data:image/png;base64,{BOT_B64}">' if BOT_B64 else '<span class="rug-loading-emoji">🤖</span>'
    box = st.empty()
    box.markdown('<div class="rug-loading"><div class="rug-loading-card">'
                 f'{icon}<div class="rug-loading-title">{text}</div>'
                 f'<div class="rug-loading-sub">{sub}</div></div></div>', unsafe_allow_html=True)
    try:
        yield
    finally:
        box.empty()

def show_output(out):                     # 에이전트 결과 하나를 종류에 맞게 그리기
    kind = out["kind"]
    if kind == "text":
        st.markdown(out["content"])

    elif kind == "ingredients":           # OCR 결과
        st.markdown(f'<div class="rug-card"><div class="rug-card-title">🧴 {out["content"]}</div>'
                    f'<div class="rug-chips">{chips(out["items"])}</div></div>', unsafe_allow_html=True)

    elif kind == "analysis":              # RAG 원인 분석 결과
        body = html.escape(out["content"]).replace("\n", "<br>")
        for label in ["원인 성분:", "이유:", "주의할 점:"]:
            body = body.replace(label, f'<b class="rug-label">{label}</b>')
        st.markdown('<div class="rug-card rug-answer"><div class="rug-card-title">🧪 AI 성분 분석</div>'
                    f'<div class="rug-answer-body">{body}</div></div>', unsafe_allow_html=True)

    elif kind == "table":                 # 추천 결과
        st.markdown(out["content"])
        if out.get("excluded"):
            st.markdown(f'<div class="rug-chips">🚫 제외한 주의 성분 &nbsp;{chips(out["excluded"], "warn")}</div>',
                        unsafe_allow_html=True)
        if out.get("note"):
            st.markdown(f'<div class="rug-note">💡 {out["note"]}</div>', unsafe_allow_html=True)
        rows = []
        for rank, (_, row) in enumerate(out["df"].iterrows(), start=1):
            img_b64 = load_product_image(str(row.get("이미지", "") or ""))
            if img_b64:
                img_cell = f'<img class="rug-thumb" src="data:image/webp;base64,{img_b64}">'
            else:
                img_cell = '<div class="rug-noimg">이미지<br>없음</div>'
            rows.append(
                '<tr>'
                f'<td><span class="rug-rank">{rank}</span></td>'
                f'<td>{img_cell}</td>'
                f'<td><div class="rug-brand">{html.escape(str(row["브랜드명"]))}</div>'
                f'<div class="rug-name">{html.escape(str(row["상품명"]))}</div>'
                '<div class="rug-meta">'
                f'<span>💰 {fmt_number(row["가격"], "원")}</span>'
                f'<span class="star">★ {html.escape(str(row["별점"]))}</span>'
                f'<span>💬 리뷰 {fmt_number(row["리뷰건수"])}개</span>'
                '</div></td>'
                f'<td class="rug-reason">{html.escape(str(row["추천 이유"]))}</td>'
                '</tr>')
        st.markdown('<div class="rug-table-wrap"><table class="rug-table">'
                    '<thead><tr><th>순위</th><th>이미지</th><th>상품</th><th>추천 이유</th></tr></thead>'
                    '<tbody>' + "".join(rows) + '</tbody></table></div>', unsafe_allow_html=True)

def show_message(msg):                    # 채팅 한 줄 그리기
    if msg["role"] == "user":
        with st.chat_message("user"):
            st.markdown(msg["content"])
        return
    with st.chat_message("assistant", avatar=BOT_AVATAR):
        if msg.get("trace"):              # 어떤 에이전트가 일했는지 (슈퍼바이저는 한 번만 표시)
            names = [t for t in msg["trace"] if t != "🧭 슈퍼바이저"]
            st.markdown(f'<div class="rug-trace">🧭 슈퍼바이저 → {" → ".join(names)}</div>', unsafe_allow_html=True)
        if msg.get("content"):
            st.markdown(msg["content"])
        for out in msg.get("outputs", []):
            show_output(out)


##### --- 3. 대화 기억 (session_state) --- #####
DEFAULTS = {"chat": [], "symptoms": [], "image": None,
            "ingredients": None, "ocr_details": [], "analysis": None, "risky_ings": []}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

def reset_analysis():                     # 증상이나 사진이 바뀌면 이전 분석 결과는 지우기
    st.session_state.ingredients = None
    st.session_state.ocr_details = []
    st.session_state.analysis = None
    st.session_state.risky_ings = []

def on_new_image():
    file = st.session_state.uploader
    st.session_state.image = Image.open(file).convert("RGB") if file is not None else None
    reset_analysis()


##### --- 4. 왼쪽 : 증상 · 사진 입력 --- #####
with st.sidebar:
    st.markdown("### 🌿 RuG")
    st.multiselect("① 화장품을 쓰고 겪은 증상", allergies_list, key="symptoms", on_change=reset_analysis,
                   placeholder="증상을 골라 주세요")
    st.file_uploader("② 성분표 사진", type=["png", "jpg", "jpeg"], key="uploader", on_change=on_new_image)
    if st.session_state.image is not None:
        st.image(st.session_state.image, caption="올린 성분표", use_container_width=True)
    st.caption("③ 가운데 채팅창에 원하는 것을 입력하세요.")
    st.divider()
    if st.button("대화 새로 시작 🔄", use_container_width=True):
        st.session_state.chat = []
        reset_analysis()
        st.rerun()


##### --- 5. 가운데 : 채팅 --- #####
logo = f'<img src="data:image/png;base64,{LOGO_B64}">' if LOGO_B64 else '<span style="font-size:40px">🌿</span>'
st.markdown(f'<div class="rug-title">{logo}<h1>RuG 성분 상담</h1></div>'
            '<p class="rug-tagline">증상과 성분표를 알려 주시면, 원인 성분을 찾고 피해야 할 성분이 없는 상품을 추천해 드려요.</p>',
            unsafe_allow_html=True)

if not st.session_state.chat:             # 첫 인사
    show_message({"role": "assistant", "content":
                  "안녕하세요! RuG 성분 상담 도우미예요. 🌿\n\n"
                  "- **성분 분석** : \"이 성분표 분석해줘\"\n"
                  "- **상품 추천** : \"스킨케어 추천해줘\", \"선케어 별점순으로 추천해줘\"\n"
                  "- **성분 질문** : \"리날룰이 뭐야?\"\n\n"
                  "분석과 추천은 왼쪽에서 **증상**과 **성분표 사진**을 먼저 넣어 주세요."})

for msg in st.session_state.chat:         # 지난 대화 다시 그리기
    show_message(msg)

user_input = st.chat_input("예) 이 성분표 분석해줘 / 스킨케어 추천해줘 / 리날룰이 뭐야?")
if user_input:
    st.session_state.chat.append({"role": "user", "content": user_input})
    show_message({"role": "user", "content": user_input})

    memory = {key: st.session_state[key] for key in
              ["symptoms", "image", "ingredients", "ocr_details", "analysis", "risky_ings"]}
    with rug_loading("RuG 에이전트들이 일하는 중이에요...",
                     "슈퍼바이저가 요청을 읽고 필요한 에이전트에게 일을 나눠 주고 있어요"):
        result = run_rug(user_input, memory)

    # 에이전트가 만든 결과를 다음 대화에서도 쓸 수 있게 기억
    for key in ["ingredients", "ocr_details", "analysis", "risky_ings"]:
        if result.get(key) is not None:
            st.session_state[key] = result[key]

    st.session_state.chat.append({"role": "assistant", "trace": result.get("trace", []),
                                  "outputs": result.get("outputs", [])})
    st.rerun()

