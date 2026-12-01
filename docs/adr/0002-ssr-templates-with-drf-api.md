# 0002. 화면은 SSR 템플릿, 데이터 교환은 DRF API

- 상태: 승인, 조회 로직의 위치는 대체됨 ([0013](0013-model-queries-and-serializers.md))
- 날짜: 2026-11-29

## 맥락

서비스는 교육 소개 랜딩, 신청 폼, 신청 관리 화면으로 이루어집니다. 데이터는 DRF API로 주고받고, 화면 일부는 Ajax로 갱신합니다. 랜딩 페이지는 검색 노출과 첫 로딩 속도가 중요합니다. 프론트엔드 스택은 HTML, CSS, Vanilla JS입니다.

## 결정

- 페이지는 Django 템플릿으로 서버에서 렌더링합니다.
- 신청 제출, 관리자 목록 갱신처럼 페이지 일부만 바뀌는 동작은 `fetch`로 DRF API를 호출합니다.
- 빌드 도구(번들러, 트랜스파일러)는 쓰지 않습니다.
- API 문서는 drf-spectacular로 OpenAPI 스키마와 Swagger UI를 자동 생성합니다.

## 검토한 대안

- **SPA(React 등) + API 전용 백엔드**: 랜딩의 SEO와 첫 로딩에 불리하고 빌드 체인이 생깁니다. 화면 세 개에 비해 무겁습니다.
- **htmx**: 부분 갱신은 간단하지만 서버가 HTML 조각을 돌려주게 되어, API를 먼저 만드는 순서([0008](0008-api-first-development-order.md))와 맞지 않습니다. 화면도 같은 JSON API를 씁니다.

## 결과

- 같은 데이터를 템플릿과 API 두 경로로 내보내므로, 조회 로직은 서비스 계층에 두고 두 경로가 함께 씁니다([0003](0003-app-structure-and-data-model.md)).
- 화면 작업은 API가 끝난 뒤에 합니다([0008](0008-api-first-development-order.md)).
