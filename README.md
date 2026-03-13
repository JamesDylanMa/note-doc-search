# Document Classification & Graph-based Keyword Search System

> 2PB 규모 비정형 문서를 키워드 기반으로 분류하고, ES+Milvus+Neo4j 하이브리드 검색으로 3초 이내 결과를 반환하는 시스템

## 프로젝트 위치

```
D:\claude\doc-search\
```

---

## 시스템 개요

### 핵심 기능

| 기능 | 설명 |
|------|------|
| **문서 분류** | 키워드 사전 룰 기반 분류 (LLM 폴백) → 계약서, 시방서, 보고서 등 수백 가지 유형 |
| **속성 추출** | 정규표현식 기반 속성 추출 (프로젝트명, 금액, 날짜 등) + LLM 폴백 |
| **하이브리드 검색** | ES(키워드) + Milvus(벡터) 병렬 검색 → RRF 스코어 병합 |
| **그래프 확장** | Neo4j 유사 문서 1-hop 탐색으로 관련 문서 추가 반환 |
| **근거 반환** | 문서 단위 청크 + 하이라이트로 검색 근거 제시 |

### 아키텍처

```
문서 인입 → 텍스트 추출 → 키워드 분류 (룰 → LLM 폴백)
                              ↓
                    청킹 + 속성 추출
                              ↓
              ┌── ES 인덱싱 (키워드 + 청크)
              ├── Milvus 임베딩 (벡터)
              └── Neo4j 노드 생성 (문서)

검색 쿼리 → 쿼리 분석 → ES + Milvus 병렬 검색
                              ↓
                    RRF 스코어 병합
                              ↓
                    Neo4j 1-hop 그래프 확장
                              ↓
                    청크 + 근거 + 관련 문서 반환
```

### 기술 스택

| 구성요소 | 기술 |
|---------|------|
| 언어 | Python 3.7+ |
| 검색엔진 | Elasticsearch 8.15 (nori 한국어 분석기) |
| 벡터 DB | Milvus 2.4 (IVF_SQ8 인덱스) |
| 그래프 DB | Neo4j 5.24 Community |
| 임베딩 | multilingual-e5-large (1024d) 또는 KoSimCSE (768d) |
| LLM 폴백 | Claude API (일일 호출 상한 제어) |
| API | FastAPI |

---

## 프로젝트 구조

```
doc-search/
│
├── config/                          # 설정 파일 (YAML)
│   ├── settings.yaml                #   DB 접속, 임베딩 모델, LLM 상한, 검색 파라미터
│   ├── keyword_rules.yaml           #   유형별 키워드 사전 (must_have/boost/exclude/threshold)
│   └── attribute_rules.yaml         #   유형별 속성 추출 정규식 패턴
│
├── pipeline/                        # 문서 처리 파이프라인
│   ├── extractor.py                 #   파일 유형별 텍스트 추출 (PDF,Word,Excel,PPT,이미지,ZIP,CAD)
│   ├── chunker.py                   #   512자 청킹 (128자 오버랩)
│   ├── classifier.py                #   키워드 사전 매칭 분류 엔진
│   ├── attribute_extractor.py       #   정규식 기반 속성 추출
│   └── indexer.py                   #   ES/Milvus/Neo4j 벌크 인덱싱 (재시도 로직 포함)
│
├── search/                          # 검색 레이어
│   ├── query_analyzer.py            #   쿼리 파싱 → 필터 감지 → 전략 결정
│   ├── searcher.py                  #   ES + Milvus 병렬 검색 (asyncio.gather)
│   ├── merger.py                    #   RRF (Reciprocal Rank Fusion) 스코어 병합
│   └── graph_expander.py            #   Neo4j 1-hop 유사 문서 확장
│
├── graph/                           # 그래프 구축
│   ├── similarity.py                #   Jaccard 유사도 계산
│   └── builder.py                   #   doc_type별 유사도 계산 → Neo4j 엣지 배치 생성
│
├── llm/                             # LLM 폴백
│   └── fallback.py                  #   Claude API 호출 (분류 + 속성추출), 일일 상한 관리
│
├── api/                             # API 서버
│   └── main.py                      #   FastAPI 엔드포인트 (/health, /status, /search, /ingest)
│
├── scripts/                         # 운영 스크립트
│   ├── init_infra.py                #   ES nori 매핑, Milvus IVF_SQ8 컬렉션, Neo4j 인덱스 초기화
│   ├── batch_ingest.py              #   multiprocessing 배치 인제스트 (디렉토리 → 병렬 처리)
│   ├── build_graph.py               #   유사도 그래프 배치 빌드 (야간 배치용)
│   └── e2e_test.py                  #   E2E 검증 스크립트
│
├── tests/                           # 단위 테스트 (51개, 전체 통과)
│   ├── test_extractor.py            #   텍스트 추출 테스트 (6개)
│   ├── test_chunker.py              #   청킹 테스트 (4개)
│   ├── test_classifier.py           #   분류기 테스트 (5개)
│   ├── test_attribute_extractor.py  #   속성 추출 테스트 (5개)
│   ├── test_fallback.py             #   LLM 폴백 테스트 (6개)
│   ├── test_indexer.py              #   인덱서 테스트 (4개)
│   ├── test_query_analyzer.py       #   쿼리 분석기 테스트 (4개)
│   ├── test_merger.py               #   RRF 병합 테스트 (3개)
│   ├── test_searcher.py             #   ES 쿼리 빌드 테스트 (3개)
│   ├── test_graph_expander.py       #   그래프 확장 테스트 (2개)
│   ├── test_similarity.py           #   유사도 계산 테스트 (5개)
│   ├── test_builder.py              #   그래프 빌더 테스트 (1개)
│   └── test_api.py                  #   API 엔드포인트 테스트 (3개)
│
├── sample_data/docs/                # 샘플 데이터
│   └── sample_report.txt            #   샘플 보고서 문서
│
├── docker-compose.yaml              # ES, Milvus (etcd+minio), Neo4j
├── requirements.txt                 # Python 의존성
├── conftest.py                      # pytest 설정 (sys.path)
└── .gitignore
```

---

## 주요 컴포넌트 상세

### 1. 문서 분류 흐름 (`pipeline/classifier.py`)

```
문서 텍스트 입력
    ↓
키워드 사전 매칭 (keyword_rules.yaml)
    ├── must_have: 1개 이상 필수 → 기본 점수 (60%)
    ├── boost: 있으면 가산 (40%)
    ├── exclude: 있으면 감점 (-20%/개)
    └── threshold: 최소 신뢰도 (기본 0.7)
    ↓
신뢰도 >= threshold → "rule" 분류 확정
신뢰도 < threshold → LLM 폴백 호출 (Claude API)
    ↓
LLM 결과 → pending_keywords.yaml에 기록 (관리자 검수용)
```

### 2. 검색 전략 (`search/query_analyzer.py`)

| 쿼리 유형 | 판별 기준 | 전략 |
|----------|----------|------|
| 필터 포함 | 알려진 doc_type/project 포함 | `KEYWORD_FIRST` — ES 우선 |
| 자연어 질문 | "찾아줘","관련","알려줘" 등 포함 | `VECTOR_FIRST` — Milvus 우선 |
| 일반 키워드 | 위 모두 아님 | `HYBRID` — ES + Milvus 동시 |

### 3. 검색 응답 형식

```json
{
  "query": "A프로젝트 납기 관련 계약서",
  "total_hits": 127,
  "took_ms": 850,
  "results": [
    {
      "doc_id": "DOC001",
      "chunk_id": "DOC001_3",
      "score": 0.94,
      "text": "...납기일은 2024년 12월 31일로 하며...",
      "page_num": 5,
      "highlight": "...<em>납기</em>일은 2024년 12월 31일로..."
    }
  ],
  "related_documents": [
    {
      "doc_id": "DOC045",
      "file_name": "A프로젝트_납기변경_합의서.pdf",
      "doc_type": "계약서",
      "similarity": 0.82,
      "via": "DOC001"
    }
  ]
}
```

### 4. 성능 목표 (3초 이내)

| 구간 | 목표 | 방법 |
|------|------|------|
| 쿼리 분석 | < 50ms | 정규식 + 형태소 분석 (로컬) |
| ES + Milvus 병렬 | < 500ms | `asyncio.gather` 동시 호출 |
| RRF 병합 | < 50ms | 인메모리 연산 |
| Neo4j 확장 | < 200ms | doc_id 인덱스, 1-hop 제한 |
| 청크 fetch | < 300ms | ES multi-get |
| **총합** | **< 1,100ms** | 3초 대비 충분한 여유 |

### 5. LLM 폴백 비용 제어 (`llm/fallback.py`)

- 일일 LLM 호출 상한: `settings.yaml`에서 설정 (기본 10,000건/일)
- 호출 비율 30% 초과 시 경고 로그
- 상한 초과 시 `unclassified`로 처리 → 다음 배치에서 재시도
- LLM 결과는 `pending_keywords.yaml`에 기록 → 관리자 검수 후 키워드 사전에 반영

---

## 실행 방법

### 1. 인프라 기동

```bash
cd D:\claude\doc-search
docker-compose up -d
```

### 2. 인프라 초기화 (최초 1회)

```bash
python scripts/init_infra.py
```
- ES: doc_index + chunk_index(nori 분석기) 매핑 생성
- Milvus: doc_chunks 컬렉션 + IVF_SQ8 인덱스 생성
- Neo4j: doc_id, doc_type 인덱스 생성

### 3. API 서버 실행

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

### 4. 문서 인제스트

```bash
# 단건 (API)
curl -X POST http://localhost:8000/ingest -F "file=@document.pdf"

# 배치 (스크립트)
python scripts/batch_ingest.py /path/to/documents --workers 16
```

### 5. 검색

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "A프로젝트 납기 관련 계약서", "top_k": 20}'
```

### 6. 유사도 그래프 빌드 (야간 배치)

```bash
python scripts/build_graph.py
```

### 7. 테스트

```bash
python -m pytest tests/ -v          # 단위 테스트 (51개)
python scripts/e2e_test.py          # E2E 통합 테스트
```

---

## 실 데이터 적용

샘플 → 실 데이터 전환 시 아래 파일만 교체:

| 파일 | 내용 |
|------|------|
| `config/keyword_rules.yaml` | 실제 문서 유형별 키워드 사전 |
| `config/attribute_rules.yaml` | 실제 유형별 속성 추출 정규식 |
| `config/settings.yaml` | DB 접속 정보, 임베딩 모델 선택 등 |

코드 수정 없이 설정 파일 교체만으로 동작합니다.

---

## 관련 문서

| 문서 | 경로 |
|------|------|
| 설계 스펙 | `docs/superpowers/specs/2026-03-12-doc-classification-graph-search-design.md` |
| 구현 계획 | `docs/superpowers/plans/2026-03-12-doc-classification-graph-search.md` |

---

## Git 이력

| 커밋 | 내용 |
|------|------|
| `f4aad36` | 프로젝트 초기화 + 설정 파일 |
| `2f5cb4a` | 텍스트 추출기 (txt, pdf, word, excel, ppt, zip, cad) |
| `06dc930` | .gitignore 추가 |
| `c2d2854` | 청커, 키워드 분류기, 속성 추출기 + 테스트 |
| `7a4fa19` | LLM 폴백, 인덱서, docker-compose |
| `2d01a19` | 검색 레이어 (쿼리분석, RRF 병합, 하이브리드 검색, 그래프 확장) |
| `5b45ad3` | 유사도 계산 + 그래프 빌더 |
| `6c72d13` | FastAPI 엔드포인트 (search, ingest, health, status) |
| `3eeaa46` | 인프라 초기화, 배치 인제스트, 그래프 빌더, E2E 스크립트 |
