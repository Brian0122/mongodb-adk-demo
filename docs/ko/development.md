# 개발 안내

[English](../development.md)

## 소스 구조

작은 단일 패키지 구성. 실행 진입점, 대화 처리, 도메인 도구, 외부 연동을 모듈로 구분.

| 경로 | 역할 |
|---|---|
| [`src/bungeo_agent/agent.py`](../../src/bungeo_agent/agent.py) | 에이전트 지시문, 도구 등록, 검색 제한 콜백 |
| [`tools.py`](../../src/bungeo_agent/tools.py) | 방문·취향·현재 조건·가게·지리 검색 도구 |
| [`stall_memory.py`](../../src/bungeo_agent/stall_memory.py) | 가게 식별, 좌표 조회 준비, 방문·제보 subset과 검색 문장 갱신 |
| [`geocoding.py`](../../src/bungeo_agent/geocoding.py) | Google Maps 요청과 결과·오류 검증 |
| [`themes.py`](../../src/bungeo_agent/themes.py) | 시작 시 테마, 속재료 명칭, 지원 취향, 지도 조회 언어·지역 |
| [`database.py`](../../src/bungeo_agent/database.py) | MongoDB 클라이언트·DB 접근, 데모 앱·사용자 ID |
| [`runtime.py`](../../src/bungeo_agent/runtime.py) | 에이전트·SessionService·Runner 구성 |
| [`conversation.py`](../../src/bungeo_agent/conversation.py) | 세션 생성·복원, 대화 메시지 복원, 턴 실행 |
| [`mongodb_session_serialization.py`](../../src/bungeo_agent/mongodb_session_serialization.py) | ADK state의 한글 JSON 직렬화 조정 |
| [`runner.py`](../../src/bungeo_agent/runner.py) | 터미널 진입점 |
| [`seed_data.py`](../../src/bungeo_agent/seed_data.py), [`data/`](../../src/bungeo_agent/data) | 행사별 시드 입력·초기화, 검색·도메인 인덱스 관리 |
| [`dev/adk_web/`](../../dev/adk_web) | ADK Web 앱과 MongoDB 세션 서비스 등록 |
| [`tests/`](../../tests) | 도구·세션·좌표 조회·시드·직렬화 테스트 |

## 실행 경로

- ADK 에이전트 이름: `boongeo_agent`
- ADK Web 앱·세션 범위: `boongeo_web`
- Streamlit·터미널의 신규 세션 범위: `boongeo_app` / `demo-user`
- Python 패키지명: `bungeo_agent`
- 공통 DB: `MONGODB_DATABASE`

주 실행 화면은 ADK Web. `services.py`의 `bungeo-mongodb` 팩토리로 SessionService 생성. 터미널은 `create_runtime` 사용. 두 경로 모두 같은 에이전트와 MongoDB 설정 사용.

터미널과 선택적 Streamlit의 세션 ID 복원 시 DB에서 원래 앱·사용자 범위 확인 후 해당 Runner로 대화 재개. 과거 `bungeo_web`·`bungeo_agent` 이름의 세션도 원래 범위 유지. 여러 범위에서 같은 ID 발견 시 모호성 오류, 지정한 ID가 없으면 오류 표시.

## 데모 테마

프로세스 시작 전 `DEMO_THEME`로 `bungeoppang`(기본값: 한국어, 서울·인천) 또는 `hongdoubing`(영어, 타이베이) 선택. 시드의 기본 장소는 테마의 첫 번째 장소이며, 호환되지 않는 장소를 명시하면 DB 접근 전 오류.

메모리 스키마·도구·인덱스·내부 앱과 에이전트 이름은 공통. 홍도우빙의 속재료는 커스터드·팥·타로이며 머리·꼬리 취향은 미지원. 데이터 전환은 [대만 데모 문서](../demo-taiwan.md) 참고. 전환 시 프로세스 재시작과 전용 데모 데이터 초기화 필요. 세션별 테마 선택이나 테마 간 데이터 격리는 미지원.

## 선택: Streamlit 세션 복원

ADK Web 외부에서 세션 ID로 대화를 복원·계속하는 보조 화면. 별도 에이전트·저장 로직 없이 코어의 런타임·대화 함수를 호출하는 구성.

- [`dev/streamlit/app.py`](../../dev/streamlit/app.py): 화면·입력·진행 상태 표시
- [`dev/streamlit/async_loop.py`](../../dev/streamlit/async_loop.py): Streamlit 재실행 간 유지할 비동기 이벤트 루프
- 기본 설치와 배포 패키지에서 제외. `streamlit` extra로 의존성 선택 설치
- 세션 조회에는 ADK Web과 동일한 `.env`·`MONGODB_DATABASE` 사용

프로젝트 루트에서 실행:

```bash
uv run --extra streamlit streamlit run dev/streamlit/app.py
```

## 유지할 구현 제약

- 장기 기억의 단일 일반 검색 도구 대신 질문별 도구 사용. [저장 모델](memory.md)과 [도구 경계](tools.md) 참고
- `record_visit`의 방문·가게 트랜잭션 유지, 외부 위치 조회는 트랜잭션 밖에서 실행
- 방문과 미방문 제보의 가게 갱신·검색 문장 로직 공유
- 사용자 입력이 MongoDB 갱신 파이프라인의 표현식으로 해석되지 않도록 `$literal` 사용
- 실제 Toolset 도구명의 `mongodb_` 접두사를 포함해 검색 제한 적용
- `MongoDbSessionService`의 비공개 `_dumps_state` 조정은 ADK 버전 의존 코드. 버전 변경 시 직렬화 테스트와 실제 세션 복원 확인
- 보조 Streamlit 화면은 재실행 때마다 `asyncio.run`을 생성하지 않고 전용 이벤트 루프 재사용
- 도메인 사용자는 현재 `demo-user` 고정. 다중 사용자 서비스용 인증·권한 격리 미구현

## 검증

```bash
uv run pytest
uv run python -m bungeo_agent.runner --help
uv run python -m bungeo_agent.seed_data --help
```

단위 테스트는 외부 API·DB를 대체하는 방식. 실제 Gemini·Google Maps·Atlas의 응답은 [데모 흐름](demo.md)의 채팅과 컬렉션 조회로 별도 검증.

## 참고

- [ADK MongoDB 통합 소스·문서](https://github.com/google/adk-python/tree/v2.15.0/src/google/adk/integrations/mongodb)
- [MongoDB 통합 소개](https://www.mongodb.com/company/blog/product-release-announcements/introducing-mongodb-google-adk-integration-durable-memory-agent-state)

## 문서 언어

- 번체 중국어(대만) 문서: 루트 `README.md`
- 영어 문서: `README.en.md`와 `docs/*.md`
- 한국어 문서: `README.ko.md`와 같은 파일명의 `docs/ko/*.md`
- 대만 데모 등 시나리오별 문서는 영어 단독 작성 가능. 언어 디렉토리는 테마가 아닌 번역 구분용
- 유지 기준: 양쪽 문서의 명령어·스키마·도구명·제한값·삭제 경고 일치, 각 페이지의 언어 전환 링크 유지
- 예시 데이터: 실제 데이터와의 대응을 위해 가게명·주소·필드명·코드 값은 번역하지 않는 원칙
