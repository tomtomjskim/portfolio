# 웹사이트 반영 기준

## 저장소 역할

| 저장소 | 역할 |
|---|---|
| `tomtomjskim/portfolio` | 공개 사례와 근거의 원문 |
| `tomtomjskim/tomtomjskim` | GitHub 프로필 진입점 |
| `tomtomjskim/tomtomjskim.github.io` | 화면 구성과 정적 웹사이트 |

GitHub Pages는 이 저장소의 내용을 읽어 보여주는 화면 계층입니다. 변경 내역과 되돌리기는 각 저장소의 Git 이력과 PR로 관리합니다. 반영 원본은 `portfolio/main`입니다.

## 내용 관리 위치

| 내용 | 관리 위치 |
|---|---|
| 사례 순서·제목·요약·메타·근거 ID | `portfolio-manifest.json`의 `cases` |
| 전체 사례 원문 | `cases/*.md` |
| 백엔드·AI 활용 관점별 선택 | `PORTFOLIO.md`, `PORTFOLIO-AX.md` |
| 사이트 소개·역할·경력 소개·공개 개발 자료 목록 | `portfolio-manifest.json`의 `site` |
| 공개 근거 상태와 확인 범위 | `EVIDENCE.md` |
| 공개·비공개 기준 | `docs/PUBLIC-BOUNDARY.md` |
| 화면 구성·스타일·경로 | GitHub Pages 저장소 |

웹사이트는 사례 목록에 `cases[].title`, `cases[].summary`, `cases[].meta`를 사용합니다. `cases[].summary`는 끝 마침표가 없는 문자열 2~3개이며 홈에서 목록으로 표시합니다. 상세 페이지는 사례 원문의 `문제`, `제약`, `역할`, `판단`, `수행`, `확인`, `근거` 절을 순서대로 표시하고 각 절 본문을 목록으로 표시합니다. 상세 페이지의 근거 링크는 원문의 `근거` 절을 따릅니다. 공개 메타는 `분류`, `범위`, `참여`, `사용자`만 허용하며 `분류`는 필수입니다. 내부 판단 정보는 비공개 검수 기록에서 관리합니다. [사례 작성 기준](CASE-CONTRACT.md)

`site.intro`와 `site.about`은 끝 마침표가 없는 문자열 배열입니다. 홈의 기본 소개 영역은 `site.role`과 `site.intro`를 사용하고, 소개 페이지는 `site.about`을 목록으로 표시합니다. `site.public_work`는 화면에 표시할 공개 개발 자료의 `title`, `repository`, `summary`를 제공합니다. 각 `evidence_ref`는 `EVIDENCE.md`의 `공개 개발 자료` 절에 있는 앵커를 가리킵니다.

## 제공 경로

| 경로 | 내용 |
|---|---|
| `/` | 첫 화면 |
| `/about/` | 소개 |
| `/cases/practical-ai-automation/` | 언어팩 번역 초안과 파일 변환을 나누기 |
| `/cases/commerce-change-impact/` | 커머스·물류 상태 변경 경로를 따라가기 |
| `/cases/mes-requirement-modeling/` | MES 작업 순서를 입력·상태 조건으로 정리하기 |
| `/resume.pdf` | 공개용 이력서 |

회사·서비스·고객명을 뺀 공개용 이력서를 소유자 검토 후 `/resume.pdf`로 제공(2026-12-02 승인)합니다.

## 빌드 흐름

1. 사이트 저장소와 `portfolio/main` 내용을 받습니다.
2. manifest와 Markdown을 검증합니다.
3. 정적 페이지를 생성합니다.
4. GitHub Pages에 배포합니다.

## 필수 점검

- 데스크톱·모바일 화면
- 키보드 이동과 포커스 표시
- 제목 구조
- 글자 대비
- 가로 넘침 없음
- 404 화면
- 파비콘·공유 미리보기·사이트맵·robots
- 링크 확인
- 정적 빌드
- 공개 범위 검사

## 금지 사항

- 웹사이트에서 새로운 경력 사실·주장 생성
- 사례 원문의 독립 복사본이나 별도의 commit SHA 고정 파일 유지
- 공개 연구·개발 자료를 이전 회사의 운영 업무로 재서술
- 비공개 저장소·경로·고객 데이터·credential 노출
- 검증되지 않은 운영 수치·외부 채택·SLA 추가
