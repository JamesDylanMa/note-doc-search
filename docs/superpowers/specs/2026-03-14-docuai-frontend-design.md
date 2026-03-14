# DocuAI 프론트엔드 설계 스펙

## 1. 개요

### 1.1 목적
11,000명+ 건설회사 전 구성원(현장근로자, 감독자, 스태프, 본사 직원, 재경, 경영지원, 인사 등)이 AI를 활용하여 문서 검색, 분석, 비교, 이상탐지를 수행하는 통합 AI 플랫폼의 프론트엔드.

### 1.2 핵심 비전
- **1차 목표**: 대화형 AI + 문서 검색/분석을 즉시 테스트 가능한 수준으로 구현
- **궁극적 목표**: 전 구성원이 AI를 활용하고, Agent를 만들고, Agentic AI를 구현하는 통합 솔루션

### 1.3 벤치마크
- NotebookLM: 문서 소스 기반 맥락 대화
- ChatGPT: 범용 대화 인터페이스 + 도구 연동
- 두 모델을 결합: **대화 중심(ChatGPT) → 문서 맥락 모드(NotebookLM) 전환**

## 2. 기술 스택

### 2.1 프론트엔드
| 구분 | 기술 | 용도 |
|------|------|------|
| 프레임워크 | Vue 3 (Composition API) | SPA 프레임워크 |
| 빌드 | Vite | 번들링/HMR |
| 상태관리 | Pinia | 전역 상태 (대화, 문서, UI) |
| 라우팅 | Vue Router 4 | 모드 전환 (대화/워크스페이스/대시보드) |
| UI 스타일 | CSS Variables + 자체 디자인 시스템 | 라이트 클린 테마 |
| 그래프 | D3.js (force-directed) | 문서 관계 그래프 시각화 |
| 차트 | Chart.js + vue-chartjs | 대시보드 통계 차트 |
| 마크다운 | marked + highlight.js | AI 응답 렌더링 |
| HTTP | axios | API 통신 |
| 아이콘 | Lucide Icons | 경량 SVG 아이콘 |

### 2.2 백엔드 (Python 확장)
| 구분 | 기술 | 용도 |
|------|------|------|
| API 서버 | FastAPI (기존) | REST + SSE 스트리밍 |
| AI 대화 (1순위) | Ollama (로컬/사내) | 스트리밍 응답. 비용 없음. llama3, gemma2, qwen2 등 |
| AI 대화 (2순위) | Claude API (Anthropic SDK) | 클라우드 폴백. Ollama 연결 실패 또는 고품질 필요 시 |
| LLM 라우터 | llm/router.py (신규) | Ollama 우선 → Claude 폴백. settings.yaml로 전략 설정 |
| 검색 | ES + Milvus + Neo4j (기존) | 하이브리드 검색 |
| 세션 | 인메모리 dict (MVP) | 대화 이력 관리. 단일 프로세스 기준. 추후 Redis로 교체 가능 |
| 정적 파일 | FastAPI StaticFiles | Vue 빌드 결과 서빙 |

## 3. 아키텍처

### 3.1 전체 구조
```
┌─────────────────────────────────────────────────┐
│                  Vue 3 SPA                       │
│  ┌──────────┬───────────────┬──────────────────┐ │
│  │ Sidebar  │  Main View    │  Detail Panel    │ │
│  │          │               │  (슬라이드)       │ │
│  │ - 대화목록│ - ChatView    │  - 문서상세      │ │
│  │ - 모드탭  │ - Workspace   │  - 그래프        │ │
│  │          │ - Dashboard   │                  │ │
│  └──────────┴───────────────┴──────────────────┘ │
└───────────────────┬─────────────────────────────┘
                    │ HTTP / SSE
┌───────────────────▼─────────────────────────────┐
│              FastAPI Backend                      │
│  ┌──────────┬───────────┬─────────────────────┐  │
│  │ /chat    │ /search   │ /workspace          │  │
│  │ (신규)   │ (기존)     │ (신규)              │  │
│  │ streaming│ hybrid    │ context Q&A         │  │
│  └────┬─────┴─────┬─────┴──────────┬──────────┘  │
│       │           │                │              │
│  ┌────▼──────┐ ┌──▼──────┐ ┌──────▼─────────┐  │
│  │LLM Router │ │ES+Milvus│ │    Neo4j       │  │
│  │Ollama(1st)│ │ (검색)  │ │   (그래프)     │  │
│  │Claude(2nd)│ └─────────┘ └────────────────┘  │
│  └───────────┘                                  │
└──────────────────────────────────────────────────┘
```

### 3.2 신규 API 엔드포인트

#### `POST /api/chat` (스트리밍)
대화형 AI 응답. 문서 검색 결과를 맥락으로 포함. `conversation_id`가 null이면 새 대화를 자동 생성하고 ID를 반환.
```
Request:
  { "message": str, "conversation_id": str | null }

Response (SSE stream):
  data: {"type": "conversation_id", "id": str}     # 신규 대화 시
  data: {"type": "text", "content": str}
  data: {"type": "search_results", "results": [{"doc_id": str, "title": str, "doc_type": str, "confidence": float, "snippet": str, "highlight": str}]}
  data: {"type": "related_docs", "docs": [{"doc_id": str, "title": str, "doc_type": str, "similarity": float}]}
  data: {"type": "done"}
```

#### `GET /api/conversations`
대화 목록 조회.
```
Response:
  [{ "id": str, "title": str, "updated_at": str, "message_count": int }]
```

#### `GET /api/conversations/{id}/messages`
특정 대화의 메시지 이력.
```
Response:
  [{ "role": "user" | "assistant", "content": str, "search_results": list | null, "sources": list | null, "created_at": str }]
```

#### `DELETE /api/conversations/{id}`
대화 삭제.
```
Response:
  { "deleted": true }
```

#### `GET /api/workspaces`
워크스페이스 목록 조회.
```
Response:
  [{ "workspace_id": str, "name": str, "document_count": int, "updated_at": str }]
```

#### `POST /api/workspace`
워크스페이스 생성. 소스 문서를 지정하고 맥락 대화 시작.
```
Request:
  { "name": str, "document_ids": [str] }

Response:
  { "workspace_id": str, "documents": [{"doc_id": str, "title": str, "doc_type": str, "page_count": int}], "summary": str }
```

#### `PATCH /api/workspace/{id}`
워크스페이스 소스 문서 추가/제거.
```
Request:
  { "add_document_ids": [str], "remove_document_ids": [str] }

Response:
  { "workspace_id": str, "documents": [{"doc_id": str, "title": str, "doc_type": str, "page_count": int}] }
```

#### `DELETE /api/workspace/{id}`
워크스페이스 삭제.
```
Response:
  { "deleted": true }
```

#### `POST /api/workspace/{id}/query`
워크스페이스 맥락 내 질의. 지정된 문서만 참조.
```
Request:
  { "message": str }

Response (SSE stream):
  data: {"type": "text", "content": str, "sources": [{"doc_id": str, "page": int, "snippet": str}]}
  data: {"type": "done"}
```

#### `GET /api/graph/{doc_id}`
특정 문서의 관련 문서 그래프 데이터.
```
Response:
  { "nodes": [{"id": str, "name": str, "doc_type": str, "confidence": float}],
    "edges": [{"source": str, "target": str, "similarity": float}] }
```

#### `GET /api/dashboard/stats`
대시보드 통계.
```
Response:
  { "total_docs": int, "classified": int, "unclassified": int,
    "ai_usage": {"daily_count": int, "daily_limit": int},
    "type_distribution": {"계약서": int, "시방서": int, ...},
    "recent_activities": [{"type": str, "message": str, "timestamp": str}],
    "alerts": [{"severity": "danger" | "warning" | "info", "title": str, "message": str}] }
```

## 4. UI 설계

### 4.1 레이아웃 구조

```
┌──────────────────────────────────────────────┐
│ 전체 뷰포트 (100vw × 100vh)                   │
│                                              │
│ ┌────────┬────────────────────┬─────────┐    │
│ │Sidebar │    Main Content    │ Detail  │    │
│ │ 260px  │    flex: 1         │ Panel   │    │
│ │        │                    │ 400px   │    │
│ │ fixed  │    scrollable      │ slide   │    │
│ │        │                    │ toggle  │    │
│ └────────┴────────────────────┴─────────┘    │
└──────────────────────────────────────────────┘
```

- **사이드바 (260px, 고정)**: 로고, 새 대화 버튼, 대화 이력(날짜별 그룹), 하단 모드 전환 탭
- **메인 콘텐츠 (flex: 1)**: 선택된 모드에 따라 ChatView / WorkspaceView / DashboardView 렌더링
- **디테일 패널 (400px, 슬라이드)**: 문서 상세, 그래프 시각화. 필요 시 열고 닫기. 전체화면 토글.

### 4.2 비주얼 디자인 — 라이트 클린

```css
:root {
  /* Colors */
  --bg-primary: #ffffff;
  --bg-secondary: #f9fafb;
  --bg-tertiary: #f3f4f6;
  --border: #e5e7eb;
  --text-primary: #111827;
  --text-secondary: #374151;
  --text-muted: #6b7280;
  --text-placeholder: #9ca3af;
  --accent: #3b82f6;
  --accent-light: #eff6ff;
  --accent-border: #bfdbfe;
  --success: #16a34a;
  --warning: #f59e0b;
  --danger: #dc2626;

  /* Spacing */
  --sidebar-width: 260px;
  --panel-width: 400px;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 12px;

  /* Typography */
  --font-family: 'Noto Sans KR', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-size-xs: 10px;
  --font-size-sm: 12px;
  --font-size-base: 14px;
  --font-size-lg: 16px;
}
```

### 4.3 모드별 상세

#### 4.3.1 대화 모드 (ChatView)
- 사용자 메시지: 오른쪽 정렬, 파란 배경, 흰 글씨
- AI 응답: 왼쪽 정렬, 아바타 + 회색 배경, 마크다운 렌더링
- 검색 결과: AI 응답 내 인라인 카드 (문서유형 뱃지, 신뢰도, 하이라이트, 액션 버튼)
- 입력창: 하단 고정, 파일 첨부 버튼, 전송 버튼
- 액션 버튼: "워크스페이스에서 비교", "관계 그래프 보기" → 해당 모드로 전환

#### 4.3.2 워크스페이스 모드 (WorkspaceView)
- 사이드바: 소스 문서 목록 (핀/드래그 추가, 최대 10개, 제거 가능)
- 상단 배너: "워크스페이스 모드 — N개 문서 맥락에서 대화 중" + "일반 대화로 전환" 링크
- 빠른 작업 프리셋: 요약, 비교, 체크리스트, 이상치 탐지, 표 추출 (원클릭)
- 대화 영역: 대화 모드와 동일하나, 모든 답변에 출처(문서명 + 페이지) 포함
- 모순/불일치 탐지: 빨간 강조 박스로 시각적 표시
- 문서 추가: 검색 결과에서 "워크스페이스에 추가" 클릭, 또는 문서 ID 검색으로 추가 (이미 인덱싱된 문서만. 파일 업로드는 2차 범위)

#### 4.3.3 대시보드 모드 (DashboardView)
- KPI 카드 4개: 전체 문서, 분류완료, 미분류, AI 사용량 (1행)
- 문서유형별 분포: Bar chart (Chart.js)
- 최근 활동 피드: 업로드, 자동분류, LLM 분석, 알림 발송 이력
- 주의사항 카드: 준공서류 누락, 품질 이상치, 분류 재검토 (3열)
- 프로젝트 필터: 상단 드롭다운으로 프로젝트별 필터링

#### 4.3.4 디테일 패널 (SlidePanel)
- 문서 상세: 메타데이터 (유형, 분류 신뢰도, 추출 속성, 생성일)
- 그래프 시각화: D3.js force-directed, 문서유형별 색상, 노드 클릭 → 문서 상세
- 전체화면 토글: 패널을 전체 메인 영역으로 확장
- 닫기: 오른쪽 상단 X 버튼

## 5. Vue 컴포넌트 구조

```
src/
├── App.vue                     # 최상위: sidebar + router-view + detail panel
├── router/
│   └── index.js                # /chat, /workspace/:id, /dashboard
├── stores/
│   ├── chat.js                 # 대화 목록, 메시지, 현재 대화 ID
│   ├── workspace.js            # 워크스페이스, 소스 문서, 맥락
│   ├── dashboard.js            # 통계, 활동, 알림
│   └── ui.js                   # 사이드바 토글, 패널 열림/닫힘, 모드
├── components/
│   ├── layout/
│   │   ├── AppSidebar.vue      # 사이드바 (대화목록 + 모드탭)
│   │   ├── DetailPanel.vue     # 오른쪽 슬라이드 패널
│   │   └── ModeTab.vue         # 하단 모드 전환 탭
│   ├── chat/
│   │   ├── ChatView.vue        # 대화 모드 메인 뷰
│   │   ├── MessageList.vue     # 메시지 목록 (스크롤)
│   │   ├── MessageBubble.vue   # 개별 메시지 (사용자/AI)
│   │   ├── SearchResultCard.vue # 검색 결과 인라인 카드
│   │   ├── ChatInput.vue       # 입력창 (첨부 + 전송)
│   │   └── ActionButtons.vue   # 워크스페이스 전환, 그래프 보기 등
│   ├── workspace/
│   │   ├── WorkspaceView.vue   # 워크스페이스 모드 메인 뷰
│   │   ├── SourceDocList.vue   # 소스 문서 목록 (사이드바 내)
│   │   ├── QuickActions.vue    # 빠른 작업 프리셋 버튼
│   │   ├── ContextBanner.vue   # 상단 모드 표시 배너
│   │   └── SourceCard.vue      # 개별 소스 문서 카드
│   ├── dashboard/
│   │   ├── DashboardView.vue   # 대시보드 모드 메인 뷰
│   │   ├── KpiCards.vue        # 상단 KPI 카드 4개
│   │   ├── TypeChart.vue       # 문서유형 분포 차트
│   │   ├── ActivityFeed.vue    # 최근 활동 피드
│   │   └── AlertCards.vue      # 주의사항 알림 카드
│   ├── graph/
│   │   ├── GraphView.vue       # 그래프 시각화 (D3.js)
│   │   └── GraphLegend.vue     # 범례
│   └── common/
│       ├── MarkdownRenderer.vue # 마크다운 렌더링
│       ├── DocTypeBadge.vue    # 문서유형 뱃지
│       ├── ConfidenceBar.vue   # 신뢰도 표시
│       └── LoadingSpinner.vue  # 로딩 인디케이터
└── api/
    └── client.js               # axios 인스턴스 + API 함수들
```

## 6. 데이터 흐름

### 6.1 대화 검색 플로우
```
사용자 입력 → POST /api/chat (SSE)
  → 백엔드: LLM Router → Ollama(1순위) / Claude(폴백) 호출
    → ES+Milvus 하이브리드 검색
    → Neo4j 그래프 확장
    → 결과를 LLM에 전달
  → SSE 스트림:
    1. text chunk들 (타이핑 효과)
    2. search_results (카드로 렌더링)
    3. related_docs (관련문서 링크)
    4. done
```

### 6.2 워크스페이스 플로우
```
문서 선택/핀 → POST /api/workspace (생성)
  → 백엔드: 문서 청크 로드 + 요약 생성
질의 → POST /api/workspace/{id}/query (SSE)
  → 백엔드: 선택된 문서 청크만 검색
    → LLM Router에 맥락 + 질의 전달
  → SSE 스트림 (출처 포함)
```

### 6.3 그래프 플로우
```
"관계 그래프 보기" 클릭 → GET /api/graph/{doc_id}
  → 백엔드: Neo4j SIMILAR_TO 1-hop 쿼리
  → Response: nodes + edges
  → D3.js force-directed 렌더링
  → 노드 클릭 → 문서 상세 패널 열기
```

## 7. 에러 처리

| 상황 | 처리 |
|------|------|
| API 타임아웃 (>10초) | "응답이 지연되고 있습니다" 메시지 + 재시도 버튼 |
| 검색 결과 없음 | "관련 문서를 찾지 못했습니다. 다른 키워드로 시도해보세요" |
| Ollama 연결 실패 | Claude API로 자동 폴백 + "로컬 AI 연결 불가, 클라우드로 전환" 토스트 |
| LLM 일일한도 초과 (Claude) | "AI 사용량이 일일 한도에 도달했습니다" 경고 배너 |
| 네트워크 오류 | 토스트 알림 + 자동 재연결 시도 |
| SSE 연결 끊김 | 자동 재연결 (최대 3회) |

## 8. 성능 요구사항

| 지표 | 목표 |
|------|------|
| 첫 화면 로드 (FCP) | < 1.5초 |
| 검색 결과 표시 | < 3초 (백엔드 포함) |
| AI 첫 토큰 표시 | < 1초 (SSE 스트리밍) |
| 그래프 렌더링 (100노드) | < 500ms |
| 대시보드 로드 | < 2초 |

## 9. MVP 범위 (1차)

### 포함
1. AI 대화 인터페이스 (채팅 UI, SSE 스트리밍, 대화 이력)
2. 문서 검색 결과 카드 (유형 뱃지, 신뢰도, 하이라이트, 액션)
3. 문서 워크스페이스 (소스 문서 선택, 맥락 대화, 빠른 작업, 출처 표시)
4. 관련 문서 그래프 (D3.js force-directed, 노드 클릭 상세)
5. 대시보드 (KPI, 유형 분포, 활동 피드, 알림)

### MVP 테스트 환경
- 인증 없이 오픈 액세스 (사내 VPN/네트워크 내부 접근 전제)
- 단일 사용자 세션 (대화/워크스페이스는 서버 메모리에 저장, 재시작 시 초기화)
- 샘플 데이터로 동작 확인 후 실제 데이터 연결

### 제외 (2차)
- 문서 업로드 & 자동분류 결과 확인/수정 UI
- Agent 빌더 (생성/편집/실행)
- 체크리스트 기반 자동 점검 + 알림 연동
- 사용자 인증/권한 관리 (SSO/LDAP 연동)
- 다크 모드
- 모바일 반응형
- Redis 세션 스토어 (다중 프로세스/HA)

## 10. 디렉토리 구조 (프로젝트 내)

```
doc-search/
├── frontend/                    # Vue 3 프론트엔드 (신규)
│   ├── src/
│   │   ├── App.vue
│   │   ├── main.js
│   │   ├── router/
│   │   ├── stores/
│   │   ├── components/
│   │   ├── api/
│   │   └── assets/
│   ├── public/
│   ├── index.html
│   ├── vite.config.js
│   └── package.json
├── api/                         # FastAPI (기존 + 확장)
│   └── main.py                  # 기존 + /chat, /workspace, /graph, /dashboard 추가
├── pipeline/                    # 기존 유지
├── search/                      # 기존 유지
├── graph/                       # 기존 유지
├── llm/                         # 기존 유지
└── config/                      # 기존 유지
```
