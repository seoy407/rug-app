# 🌿 RuG – 화장품 알레르기 예방 가이드 (웹 배포용)

KT 클라우드 [생성형 AI] 4기 6팀 프로젝트의 **챗봇 화면(Streamlit)** 저장소입니다.
증상과 성분표 사진을 입력하면 원인 성분을 분석하고, 주의 성분이 없는 상품을 추천합니다.

- 서비스 주소 : https://rug-app-ljjqeo88mqmbserhyjb7ku.streamlit.app/
- AI 서버 : Google Colab (GPU) – 별도 노트북에서 실행

## 구조
사용자 → Streamlit Cloud (이 저장소) → ngrok → Colab 서버 (FastAPI + LangGraph 멀티 에이전트)

- 이 저장소에는 **화면 코드만** 있습니다.
- 모델(Qwen2.5-14B), OCR(PaddleOCR), 벡터 DB(ChromaDB)는 Colab 서버에서 실행됩니다.
- 화면은 `/chat` API로 서버에 질문을 보내고 결과를 받아 보여 줍니다.

## 파일 구성
| 파일 | 설명 |
|---|---|
| `app.py` | 챗봇 화면, Colab 서버 호출 |
| `requirements.txt` | 화면 실행에 필요한 패키지 |
| `.streamlit/config.toml` | 화면 테마 (RuG 초록색) |
| `upload/assets/ui/` | 로고, 챗봇 아이콘 |
| `upload/assets/products/` | 추천 상품 이미지 |

## 배포 설정
Streamlit Cloud의 **Secrets**에 아래 값을 등록합니다. (실제 값은 저장소에 올리지 않음)
```toml
RUG_API_URL = "Colab 서버 ngrok 주소"
RUG_API_KEY = "서버 접속 키"
```

## 주의
AI 서버는 Colab GPU에서 실행되므로, **Colab 서버가 켜져 있을 때만** 답변이 나옵니다.
