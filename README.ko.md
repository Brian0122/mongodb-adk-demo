# MongoDB ADK Demo: Bungeoppang Agent

[繁體中文](README.md) · [English](README.en.md)

> “지난주 퇴근길에 먹은 슈크림 붕어빵, 어디였더라?”

사람에게는 쉬운 질문이지만, 대화가 끝나면 모든 것을 잊는 에이전트에게는 어려운 질문입니다.

이 핸즈온에서는 Google ADK와 Gemini로 붕어빵 방문 기록과 맛 평가, 취향을 기억하는 에이전트를 직접 만들며 Agent Memory 설계 방법을 익힙니다. 에이전트의 기억은 단기와 장기라는 생애주기, 일화·의미·절차라는 내용 유형에 따라 저장하는 곳과 꺼내는 방법이 달라집니다. Google ADK의 MongoDB 통합을 기반으로, 기억마다 알맞은 저장 구조와 검색 방법(정확 조회, 하이브리드 검색, 지리 검색, 집계)을 하나씩 연결해 봅니다.

시드의 가게·방문·대기 시간은 모두 가상 데이터입니다.

**대만 발표용 변형:** 같은 메모리 구현에 타이베이 시드와 발표 대본을 적용한 [영어 홍도우빙 데모](docs/demo-taiwan.md).

## 준비물

- Python 3.11–3.15, [`uv`](https://docs.astral.sh/uv/)
- Gemini API 키
- Search·Vector Search·Voyage AI 자동 임베딩을 지원하는 MongoDB Atlas 8.0 이상
- 결제 계정과 Geocoding API가 활성화된 Google Maps API 키

키 발급·권한·인덱스·과금 안내는 [환경 설정](docs/ko/setup.md) 참고.

## 빠른 시작

```bash
uv sync --extra dev
cp .env.example .env
```

`.env`에 `GEMINI_API_KEY`, `MONGODB_URI`, `GOOGLE_MAPS_API_KEY` 설정 후 서울 시드 입력:

```bash
uv run python -m bungeo_agent.seed_data --venue seoul
```

`stalls_vector_index`·`stalls_search_index`의 READY 상태와 시드 문서의 검색 반영 확인 후 실행:

```bash
uv run adk web \
  --session_service_uri=bungeo-mongodb://sessions \
  dev/adk_web
```

[ADK Web](http://127.0.0.1:8000/dev-ui/)에서 `boongeo_web` 선택.

## 터미널과 테스트

```bash
# 터미널: --session-id 생략 시 새 세션, exit 입력 시 종료
uv run python -m bungeo_agent.runner --session-id <SESSION_ID>

# 테스트
uv run pytest
```

주 UI는 ADK Web. [Streamlit 세션 복원 화면](docs/ko/development.md#선택-streamlit-세션-복원)은 코어 패키지 밖의 선택적 보조 도구이며 별도 extra로 설치.

## 문서

- [환경 설정](docs/ko/setup.md): Google·Atlas 설정, 데이터 취급 주의사항
- [메모리 유형](docs/ko/memory.md): 컬렉션·예시 문서·저장 및 복원
- [도구 일람](docs/ko/tools.md): 입력·대상 컬렉션·검색 방식
- [데모 흐름](docs/ko/demo.md): 서울·인천 시드, 채팅 대사, DB 확인 항목
- [개발 안내](docs/ko/development.md): 소스 구조·실행 경로·테스트

행사 전환은 같은 DB·인덱스를 재사용하는 [초기화 절차](docs/ko/demo.md#초기화와-행사-전환) 참고. `--reset`은 세션·이벤트를 포함한 데모 데이터 삭제 옵션.
