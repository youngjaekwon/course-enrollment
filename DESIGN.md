---
version: alpha
name: course-enrollment
description: 교육 소개와 신청, 신청 관리 화면이 함께 쓰는 디자인 시스템입니다.
colors:
  primary: "#D22171"
  primary-hover: "#B31C60"
  on-primary: "#FFFFFF"
  accent: "#2F6DB5"
  accent-strong: "#245A97"
  accent-surface: "#EAF3FC"
  accent-border: "#BCD6F2"
  on-accent: "#FFFFFF"
  link: "#3774B1"
  focus: "#2F6DB5"
  heading: "#000000"
  body: "#333333"
  muted: "#666666"
  subtle: "#767676"
  surface: "#FFFFFF"
  surface-muted: "#F5F5F5"
  surface-subtle: "#F8F8F8"
  surface-strong: "#EEEEEE"
  surface-warm: "#F6F6EA"
  surface-selected: "#F3F8FD"
  surface-expanded: "#FFF8FB"
  border-subtle: "#EEEEEE"
  border: "#E1E1E1"
  border-box: "#D1D1D1"
  border-control: "#9E9E9E"
  border-input: "#8C8C8C"
  border-warm: "#E1E1D0"
  rule: "#333333"
  inverse: "#2B2B2B"
  on-inverse: "#FFFFFF"
  on-inverse-error: "#FF8A80"
  error: "#D32F2F"
  error-strong: "#B71C1C"
  on-error: "#FFFFFF"
typography:
  brand:
    fontFamily: &sans "-apple-system, 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', sans-serif"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: -0.5px
  display:
    fontFamily: *sans
    fontSize: 20px
    fontWeight: 700
    lineHeight: 1.3
  headline-lg:
    fontFamily: *sans
    fontSize: 22px
    fontWeight: 700
    lineHeight: 1.35
  headline-md:
    fontFamily: *sans
    fontSize: 20px
    fontWeight: 700
    lineHeight: 1.4
  title-lg:
    fontFamily: *sans
    fontSize: 18px
    fontWeight: 700
    lineHeight: 1.4
  title-md:
    fontFamily: *sans
    fontSize: 16px
    fontWeight: 700
    lineHeight: 1.4
  title-item:
    fontFamily: *sans
    fontSize: 16px
    fontWeight: 700
    lineHeight: 1.4
  label:
    fontFamily: *sans
    fontSize: 15px
    fontWeight: 700
    lineHeight: 1.4
  body-lg:
    fontFamily: *sans
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.7
  body-md:
    fontFamily: *sans
    fontSize: 15px
    fontWeight: 400
    lineHeight: 1.5
  body-sm:
    fontFamily: *sans
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.5
  caption:
    fontFamily: *sans
    fontSize: 13px
    fontWeight: 400
    lineHeight: 1.5
  helper:
    fontFamily: *sans
    fontSize: 13px
    fontWeight: 400
    lineHeight: 1.5
  badge:
    fontFamily: *sans
    fontSize: 12px
    fontWeight: 700
    lineHeight: 1.2
  input:
    fontFamily: *sans
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.4
  button-lg:
    fontFamily: *sans
    fontSize: 17px
    fontWeight: 700
    lineHeight: 1.2
  button-md:
    fontFamily: *sans
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.2
  button-sm:
    fontFamily: *sans
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.2
  toast:
    fontFamily: *sans
    fontSize: 15px
    fontWeight: 400
    lineHeight: 1.45
  error-code:
    fontFamily: *sans
    fontSize: 52px
    fontWeight: 700
    lineHeight: 1
  md:
    brand:
      fontFamily: *sans
      fontSize: 23px
      fontWeight: 700
      lineHeight: 1.2
      letterSpacing: -0.5px
    display:
      fontFamily: *sans
      fontSize: 24px
      fontWeight: 500
      lineHeight: 1.5
    headline-lg:
      fontFamily: *sans
      fontSize: 22px
      fontWeight: 700
      lineHeight: 1.4
    headline-md:
      fontFamily: *sans
      fontSize: 22px
      fontWeight: 700
      lineHeight: 1.4
    title-lg:
      fontFamily: *sans
      fontSize: 19px
      fontWeight: 400
      lineHeight: 1.4
    title-item:
      fontFamily: *sans
      fontSize: 17px
      fontWeight: 500
      lineHeight: 1.4
    label:
      fontFamily: *sans
      fontSize: 13px
      fontWeight: 700
      lineHeight: 1.4
    body-lg:
      fontFamily: *sans
      fontSize: 15px
      fontWeight: 400
      lineHeight: 1.7
    body-md:
      fontFamily: *sans
      fontSize: 12px
      fontWeight: 400
      lineHeight: 1.5
    body-sm:
      fontFamily: *sans
      fontSize: 13px
      fontWeight: 400
      lineHeight: 1.6
    caption:
      fontFamily: *sans
      fontSize: 11px
      fontWeight: 400
      lineHeight: 1.5
    helper:
      fontFamily: *sans
      fontSize: 12px
      fontWeight: 400
      lineHeight: 1.5
    badge:
      fontFamily: *sans
      fontSize: 11px
      fontWeight: 700
      lineHeight: 1.2
    input:
      fontFamily: *sans
      fontSize: 15px
      fontWeight: 400
      lineHeight: 1.4
    button-lg:
      fontFamily: *sans
      fontSize: 16px
      fontWeight: 700
      lineHeight: 1.2
    button-md:
      fontFamily: *sans
      fontSize: 15px
      fontWeight: 700
      lineHeight: 1.2
    button-sm:
      fontFamily: *sans
      fontSize: 12px
      fontWeight: 400
      lineHeight: 1.2
    toast:
      fontFamily: *sans
      fontSize: 14px
      fontWeight: 400
      lineHeight: 1.5
    error-code:
      fontFamily: *sans
      fontSize: 64px
      fontWeight: 700
      lineHeight: 1
      letterSpacing: -1px
  lg:
    brand:
      fontFamily: *sans
      fontSize: 26px
      fontWeight: 700
      lineHeight: 1.2
      letterSpacing: -0.5px
    display:
      fontFamily: *sans
      fontSize: 26px
      fontWeight: 500
      lineHeight: 1.4
    headline-lg:
      fontFamily: *sans
      fontSize: 24px
      fontWeight: 700
      lineHeight: 1.4
    headline-md:
      fontFamily: *sans
      fontSize: 22px
      fontWeight: 700
      lineHeight: 1.4
    title-lg:
      fontFamily: *sans
      fontSize: 21px
      fontWeight: 400
      lineHeight: 1.4
    title-item:
      fontFamily: *sans
      fontSize: 17px
      fontWeight: 500
      lineHeight: 1.4
    label:
      fontFamily: *sans
      fontSize: 13px
      fontWeight: 700
      lineHeight: 1.4
    body-lg:
      fontFamily: *sans
      fontSize: 15px
      fontWeight: 400
      lineHeight: 1.7
    body-md:
      fontFamily: *sans
      fontSize: 12px
      fontWeight: 400
      lineHeight: 1.5
    body-sm:
      fontFamily: *sans
      fontSize: 13px
      fontWeight: 400
      lineHeight: 1.6
    caption:
      fontFamily: *sans
      fontSize: 11px
      fontWeight: 400
      lineHeight: 1.5
    helper:
      fontFamily: *sans
      fontSize: 12px
      fontWeight: 400
      lineHeight: 1.5
    badge:
      fontFamily: *sans
      fontSize: 11px
      fontWeight: 700
      lineHeight: 1.2
    input:
      fontFamily: *sans
      fontSize: 14px
      fontWeight: 400
      lineHeight: 1.4
    button-lg:
      fontFamily: *sans
      fontSize: 16px
      fontWeight: 700
      lineHeight: 1.2
    button-md:
      fontFamily: *sans
      fontSize: 15px
      fontWeight: 700
      lineHeight: 1.2
    button-sm:
      fontFamily: *sans
      fontSize: 12px
      fontWeight: 400
      lineHeight: 1.2
    toast:
      fontFamily: *sans
      fontSize: 14px
      fontWeight: 400
      lineHeight: 1.5
    error-code:
      fontFamily: *sans
      fontSize: 64px
      fontWeight: 700
      lineHeight: 1
      letterSpacing: -1px
rounded:
  none: 0px
  xs: 3px
  sm: 4px
  md: 6px
  lg: 8px
  full: 9999px
spacing:
  "0-5": 2px
  "1": 4px
  "1-5": 6px
  "2": 8px
  "2-5": 10px
  "3": 12px
  "3-5": 14px
  "4": 16px
  "5": 20px
  "6": 24px
  "7": 28px
  "8": 32px
  "9": 36px
  "10": 40px
  "12": 48px
  "14": 56px
  "16": 64px
  "18": 72px
  "24": 96px
  container: 1060px
  container-manage: 1200px
  sidebar: 180px
  touch-target: 44px
  page-margin: 16px
  gutter: 16px
  header-height: 52px
  field-height: 48px
  control-height: 36px
  button-height: 52px
  bottom-bar-height: 76px
  md:
    page-margin: 24px
    gutter: 24px
    header-height: 76px
    field-height: 40px
    control-height: 32px
    button-height: 55px
  lg:
    page-margin: 32px
    gutter: 32px
    header-height: 88px
    field-height: 36px
    control-height: 28px
    button-height: 55px
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.button-lg}"
    rounded: "{rounded.md}"
    height: 52px
    padding: 24px
  button-primary-wide:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.button-lg}"
    rounded: "{rounded.none}"
    height: 55px
    padding: 40px
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
  button-primary-disabled:
    backgroundColor: "{colors.surface-strong}"
    textColor: "{colors.muted}"
  button-primary-compact:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.button-sm}"
    rounded: "{rounded.sm}"
    height: 36px
    padding: 12px
  button-outline:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    typography: "{typography.button-md}"
    rounded: "{rounded.md}"
    height: 52px
    padding: 24px
  button-outline-compact:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.button-sm}"
    rounded: "{rounded.sm}"
    height: 36px
    padding: 12px
  button-accent:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    typography: "{typography.button-sm}"
    rounded: "{rounded.none}"
    height: 28px
    padding: 12px
  button-accent-large:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    typography: "{typography.button-lg}"
    rounded: "{rounded.md}"
    height: 52px
    padding: 24px
  button-neutral:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.button-md}"
    rounded: "{rounded.md}"
    height: 52px
    padding: 24px
  button-neutral-wide:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.button-md}"
    rounded: "{rounded.none}"
    height: 55px
    padding: 32px
  button-neutral-compact:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.button-sm}"
    rounded: "{rounded.none}"
    height: 28px
    padding: 10px
  button-danger:
    backgroundColor: "{colors.error}"
    textColor: "{colors.on-error}"
    typography: "{typography.button-sm}"
    rounded: "{rounded.none}"
    height: 28px
    padding: 12px
  button-danger-outline:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.error}"
    typography: "{typography.button-sm}"
    rounded: "{rounded.none}"
    height: 28px
    padding: 12px
  segment-selected:
    backgroundColor: "{colors.rule}"
    textColor: "{colors.on-inverse}"
    typography: "{typography.button-sm}"
    rounded: "{rounded.none}"
    height: 28px
    padding: 10px
  chip:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.full}"
    height: 36px
    padding: 14px
  chip-selected:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.full}"
    height: 36px
    padding: 14px
  chip-selected-strong:
    backgroundColor: "{colors.rule}"
    textColor: "{colors.on-inverse}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.full}"
    height: 36px
    padding: 14px
  tab:
    textColor: "{colors.body}"
    typography: "{typography.body-sm}"
  tab-current:
    textColor: "{colors.heading}"
  link:
    textColor: "{colors.link}"
  search-field:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.input}"
    rounded: "{rounded.full}"
    height: 46px
    padding: 16px
  search-field-mobile:
    backgroundColor: "{colors.surface-muted}"
    textColor: "{colors.body}"
    typography: "{typography.input}"
    rounded: "{rounded.full}"
    height: 44px
    padding: 16px
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.input}"
    rounded: "{rounded.sm}"
    height: 48px
    padding: 12px
  input-wide:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.input}"
    rounded: "{rounded.none}"
    height: 36px
    padding: 10px
  input-compact:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.body-md}"
    rounded: "{rounded.none}"
    height: 28px
    padding: 6px
  toolbar-select:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.body-md}"
    rounded: "{rounded.none}"
    height: 26px
  input-placeholder:
    textColor: "{colors.subtle}"
  input-readonly:
    backgroundColor: "{colors.surface-muted}"
    textColor: "{colors.body}"
  input-disabled:
    backgroundColor: "{colors.surface-muted}"
    textColor: "{colors.muted}"
  field-label:
    textColor: "{colors.heading}"
    typography: "{typography.label}"
  field-helper:
    textColor: "{colors.muted}"
    typography: "{typography.helper}"
  field-error:
    textColor: "{colors.error}"
    typography: "{typography.helper}"
  checkbox:
    size: 20px
  checkbox-wide:
    size: 14px
  checkbox-emphasis:
    size: 22px
  checkbox-emphasis-wide:
    size: 18px
  tag:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.muted}"
    typography: "{typography.caption}"
    rounded: "{rounded.none}"
    height: 20px
    padding: 6px
  badge-urgent:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    typography: "{typography.badge}"
    rounded: "{rounded.none}"
    height: 20px
    padding: 6px
  status-select:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.badge}"
    rounded: "{rounded.xs}"
    height: 26px
    padding: 8px
  status-select-closed:
    textColor: "{colors.subtle}"
  list-row:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    padding: 24px
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    rounded: "{rounded.md}"
    padding: 12px
  info-table-label:
    backgroundColor: "{colors.surface-subtle}"
    textColor: "{colors.body}"
    typography: "{typography.label}"
    padding: 14px
  info-table-value:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.body-sm}"
    padding: 14px
  table-header:
    backgroundColor: "{colors.surface-muted}"
    textColor: "{colors.muted}"
    typography: "{typography.label}"
    height: 36px
    padding: 8px
  table-cell:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.body-md}"
    height: 44px
    padding: 8px
  table-row-selected:
    backgroundColor: "{colors.surface-selected}"
  table-row-expanded:
    backgroundColor: "{colors.surface-expanded}"
  selection-bar:
    backgroundColor: "{colors.accent-surface}"
    textColor: "{colors.body}"
    typography: "{typography.body-md}"
    height: 44px
    padding: 12px
  selection-bar-empty:
    backgroundColor: "{colors.surface-subtle}"
    textColor: "{colors.muted}"
    typography: "{typography.body-md}"
    height: 44px
    padding: 12px
  filter-panel:
    backgroundColor: "{colors.surface-muted}"
    textColor: "{colors.body}"
    typography: "{typography.body-md}"
    padding: 16px
  summary-box:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.heading}"
    typography: "{typography.headline-md}"
    height: 72px
  side-nav-title:
    backgroundColor: "{colors.rule}"
    textColor: "{colors.on-inverse}"
    typography: "{typography.title-md}"
    padding: 16px
  side-nav:
    backgroundColor: "{colors.surface-warm}"
    textColor: "{colors.body}"
    typography: "{typography.body-md}"
    padding: 16px
  side-nav-current:
    textColor: "{colors.primary}"
  toast:
    backgroundColor: "{colors.inverse}"
    textColor: "{colors.on-inverse}"
    typography: "{typography.toast}"
    rounded: "{rounded.lg}"
    padding: 14px
  toast-wide:
    backgroundColor: "{colors.inverse}"
    textColor: "{colors.on-inverse}"
    typography: "{typography.toast}"
    rounded: "{rounded.md}"
    padding: 14px
    width: 460px
  toast-error-icon:
    textColor: "{colors.on-inverse-error}"
  pagination-item:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.body}"
    typography: "{typography.body-md}"
    size: 28px
  pagination-current:
    textColor: "{colors.primary}"
  skeleton:
    backgroundColor: "{colors.surface-strong}"
  skeleton-muted:
    backgroundColor: "{colors.surface-muted}"
  header:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.heading}"
    typography: "{typography.brand}"
    height: 52px
  header-wide:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.heading}"
    typography: "{typography.brand}"
    height: 88px
  bottom-bar:
    backgroundColor: "{colors.surface}"
    height: 76px
    padding: 12px
---

# DESIGN.md

## Overview

온라인 서점처럼 정보가 많은 상거래 화면의 구성을 따릅니다. 흰 바탕에 검은 제목을 두고, 굵은 검은 구획선과 옅은 회색 선으로 영역을 나누며, 지금 할 일은 분홍 행동색으로 강조합니다.

- 색은 두 가지만 강조합니다. 분홍(`{colors.primary}`)은 신청 같은 행동이고, 파랑(`{colors.accent}`)은 선택한 조건과 관리 동작입니다.
- 데스크톱은 글자가 작고 촘촘합니다(본문 12px). 한 화면에 많은 교육과 신청을 보여 주기 위해서입니다. 모바일은 글자와 누르는 영역을 키웁니다(본문 15px, 버튼 52px).
- 데스크톱은 모서리가 각지고, 모바일은 버튼과 상자 모서리를 6px로 둥글게 합니다.
- 상태는 색 대신 글자로 구분합니다. 무지개색 배지를 쓰지 않습니다.
- 높낮이는 그림자 대신 선과 면 색으로 나타냅니다.
- 라이트 모드만 있습니다.

## Colors

색은 역할 이름(토큰)으로 쓰고, 코드에 hex 값을 직접 쓰지 않습니다. 토큰은 CSS 사용자 정의 속성(`--color-primary`)으로 옮겨 씁니다.

- **Primary** `{colors.primary}`: 행동색입니다.
  - 주요 버튼 배경, 현재 탭과 현재 페이지 번호, 검색창 테두리, "마감 임박" 배지, 건수와 D-day 강조, 신청자 화면의 체크박스에 씁니다.
  - hover와 누름 상태는 `{colors.primary-hover}`입니다.
- **Accent** `{colors.accent}`: 선택과 관리 동작의 색입니다.
  - 선택한 필터 칩, 모바일의 현재 분야 칩, 관리 화면의 실행 버튼과 행 선택 체크박스, 왼쪽 메뉴 묶음 제목 앞의 작은 사각형 표시에 씁니다.
  - 버튼 테두리는 `{colors.accent-strong}`, 선택 막대의 배경은 `{colors.accent-surface}`, 선택 막대 안의 구분선은 `{colors.accent-border}`입니다.
- **Link** `{colors.link}`, **Focus** `{colors.focus}`: 글 안의 링크와 키보드 포커스 표시선입니다.
- **Text**
  - `{colors.heading}`: 제목과 강조한 값. 검정입니다.
  - `{colors.body}`: 본문
  - `{colors.muted}`: 보조 설명, 메타 정보, 표 머리
  - `{colors.subtle}`: placeholder, 조건별 건수, 비활성 글자, 아이콘
- **Surface**
  - `{colors.surface}`: 페이지 바탕
  - `{colors.surface-muted}`: 조건 영역, 표 머리, 읽기 전용과 비활성 입력칸, 뼈대의 보조 막대, 모바일 검색창, 모바일의 영역 사이 띠(10px)
  - `{colors.surface-subtle}`: 정보 표의 항목 이름 칸, 보조 영역의 제목 줄, 펼친 행의 세부 내용, 선택한 행이 없을 때의 선택 막대
  - `{colors.surface-strong}`: 비활성 버튼, 뼈대의 주요 막대
  - `{colors.surface-warm}`: 관리 화면의 왼쪽 메뉴와 태블릿 메뉴 탭 줄
  - `{colors.surface-selected}`: 표에서 선택한 행
  - `{colors.surface-expanded}`: 표에서 펼친 행
- **Border**
  - `{colors.rule}`: 표, 목록, 정보 표 위의 2px 구획선과 관리 화면 머리글 아래 2px 선
  - `{colors.border}`: 구획 사이 선, 표의 행 구분, 머리글 아래 1px 선
  - `{colors.border-subtle}`: 목록 행 사이 선, 모바일 머리글 아래 선
  - `{colors.border-box}`: 상자, 태그, 칩, 모바일 보조 버튼, 도구 줄 선택 상자의 테두리
  - `{colors.border-control}`: 태블릿 이상 보조 버튼과 상태 선택 버튼의 테두리
  - `{colors.border-input}`: 입력칸과 폼·조건 영역 선택 상자의 테두리
  - `{colors.border-warm}`: 관리 화면 왼쪽 메뉴의 테두리
- **Inverse** `{colors.inverse}`: 토스트 배경입니다. 토스트의 오류 아이콘은 `{colors.on-inverse-error}`입니다.
- **Error** `{colors.error}`: 오류 문구, 오류 입력칸 테두리, 필수 표시, 삭제 확인 버튼입니다. 삭제 확인 버튼의 테두리는 `{colors.error-strong}`입니다.

성공과 안내는 따로 색을 두지 않습니다. 아이콘과 글자로 알립니다.

**대비 기준**(WCAG 2.2 AA)

- 글자와 배경은 4.5:1 이상입니다.
  - 흰 바탕의 `{colors.primary}` 글자: 5.0:1
  - `{colors.surface-warm}` 바탕의 `{colors.primary}` 글자: 4.6:1
  - `{colors.accent}`: 5.3:1
  - `{colors.link}`: 4.9:1
  - `{colors.subtle}`: 흰 바탕에서 4.5:1. 회색 바탕(`{colors.surface-muted}`, `{colors.surface-subtle}`) 위에서는 4.5:1보다 낮으므로, 그 위의 글자는 `{colors.muted}`로 씁니다.
- 입력칸 테두리와 포커스 표시선은 바탕과 3:1 이상입니다(`{colors.border-input}` 3.4:1).
- `{colors.border-box}`와 `{colors.border-control}`은 3:1보다 옅습니다. 그래서 글자가 있어 테두리 없이도 알아볼 수 있는 버튼, 칩, 태그, 도구 줄 선택 상자에만 씁니다.

## Typography

글꼴은 기기에 들어 있는 시스템 글꼴입니다. macOS와 iOS는 Apple SD Gothic Neo, Windows는 Malgun Gothic, 그 밖에는 Noto Sans KR입니다. 웹 글꼴 파일을 받지 않습니다.

토큰의 기본값은 모바일이고, `md`(태블릿)와 `lg`(데스크톱) 그룹이 넓은 화면에서 값을 바꿉니다.

| 토큰 | 모바일 | 태블릿 `md` | 데스크톱 `lg` | 쓰는 곳 |
|---|---|---|---|---|
| `brand` | 20px 700 | 23px 700 | 26px 700 | 로고의 글자 "아카데미" |
| `display` | 20px 700 | 24px 500 | 26px 500 | 교육 소개의 교육명 |
| `headline-lg` | 22px 700 | 22px 700 | 24px 700 | 신청서, 접수 완료, 오류 화면처럼 한 가지 일을 하는 화면의 제목 |
| `headline-md` | 20px 700 | 22px 700 | 22px 700 | 교육 목록과 관리 화면의 제목, 관리 화면의 건수 숫자 |
| `title-lg` | 18px 700 | 19px 400 | 21px 400 | 교육 소개의 섹션 제목 |
| `title-md` | 16px 700 | 16px 700 | 16px 700 | 폼의 묶음 제목, 필터 묶음 제목, 왼쪽 메뉴 제목 |
| `title-item` | 16px 700 | 17px 500 | 17px 500 | 목록 행의 교육명 |
| `label` | 15px 700 | 13px 700 | 13px 700 | 입력칸 레이블, 조건 이름, 표 머리, 정보 표의 항목 이름 |
| `body-lg` | 16px | 15px | 15px | 교육 설명 같은 긴 본문 |
| `body-md` | 15px | 12px | 12px | 일반 본문, 표 셀, 관리 화면의 입력칸 |
| `body-sm` | 14px | 13px | 13px | 요약, 건수, 칩, 탭, 정보 표의 값, 오류 문구 |
| `caption` | 13px | 11px | 11px | 메타 정보, 태그 |
| `helper` | 13px | 12px | 12px | 입력칸 도움말과 오류 문구(오류는 굵게), 버튼 아래 안내 |
| `badge` | 12px 700 | 11px 700 | 11px 700 | "마감 임박" 배지, 상태 선택 버튼 |
| `input` | 16px | 15px | 14px | 신청서 입력칸 |
| `button-lg` | 17px 700 | 16px 700 | 16px 700 | 주요 버튼 |
| `button-md` | 16px 400 | 15px 700 | 15px 700 | 큰 보조 버튼 |
| `button-sm` | 14px 400 | 12px 400 | 12px 400 | 작은 버튼 |
| `toast` | 15px | 14px | 14px | 토스트 문구 |
| `error-code` | 52px 700 | 64px 700 | 64px 700 | 오류 화면의 오류 코드 |

- 구현은 `rem`(16px = 1rem)으로 합니다. 브라우저 글자 크기 설정을 따르기 위해서입니다.
- 모바일 입력칸 글자는 16px입니다. 이보다 작으면 iOS Safari가 입력칸을 누를 때 화면을 확대합니다.
- 로고 글자는 글자 사이를 -0.5px, 태블릿 이상의 오류 코드는 -1px 좁힙니다.
- 긴 본문 한 줄은 최대 `65ch`입니다. 목록의 요약은 두 줄에서 자릅니다.

## Layout

**간격**: 16px까지는 2px, 그 위는 4px 단위 단계를 씁니다. 토큰 이름은 4px의 배수이고, 반 단계는 `-5`를 붙입니다(`{spacing.4}` = 16px, `{spacing.1-5}` = 6px). 단계 사이의 값은 쓰지 않습니다.

**기준점**: CSS는 모바일을 기본으로 쓰고 `min-width` 미디어 쿼리로 넓혀 갑니다.

| 그룹 | 폭 | 미디어 쿼리 | 바깥 여백 | 머리글 | 신청서 입력칸 | 작은 컨트롤 | 주요 버튼 |
|---|---|---|---|---|---|---|---|
| 모바일(기본) | 0~767px | 기본 | 16px | 52px | 48px | 36px | 52px |
| `md` 태블릿 | 768~1023px | `(min-width: 768px)` | 24px | 76px | 40px | 32px | 55px |
| `lg` 데스크톱 | 1024px 이상 | `(min-width: 1024px)` | 32px | 88px | 36px | 28px | 55px |

**내용 폭**

- 신청자 화면은 최대 `{spacing.container}`(1060px), 관리 화면은 최대 `{spacing.container-manage}`(1200px)이고, 가운데에 둡니다.

**폭에 따른 배치 변화**

- **목록:** 모든 폭에서 한 줄에 하나씩 쌓는 행 목록(`list-row`)입니다.
- **조건:**
  - 데스크톱은 왼쪽 `{spacing.sidebar}`(180px) 열에 둡니다.
  - 태블릿은 목록 위 한 줄에 둡니다.
  - 모바일은 "필터" 버튼으로 여는 전체 화면 필터 시트에 둡니다.
- **두 영역 배치:** 본문과 요약을 데스크톱에서만 나란히 두고, 그 아래 폭에서는 요약을 위에 쌓습니다.
- **표:** 데스크톱은 모든 열, 태블릿은 중요한 열만 보여 줍니다. 모바일은 행마다 선으로 나눈 줄로 쌓습니다.
- **관리 화면 메뉴:** 데스크톱은 왼쪽 `{spacing.sidebar}` 열, 태블릿은 머리글 아래 메뉴 탭 줄, 모바일은 머리글의 메뉴 버튼으로 여는 시트입니다.
- **다음 페이지:** 데스크톱과 태블릿은 페이지 번호로 넘깁니다. 모바일 목록은 "더 보기"로 아래에 이어 붙이고, 모바일 관리 화면은 "이전"과 "다음"으로 넘깁니다.
- **모바일의 큰 영역 사이:** 10px `{colors.surface-muted}` 띠로 나눕니다.

**크기와 확대**

- 모바일에서 누를 수 있는 요소는 가로세로 `{spacing.touch-target}`(44px) 이상입니다. 예외는 셋이고, 모두 WCAG 2.2 AA의 최소 크기(24px)보다 큽니다.
  - 화면 폭을 나눠 쓰는 붙은 버튼 묶음(빠른 기간 선택)은 높이 40px입니다.
  - 칩은 36px, 가로로 밀어 넘기는 분야 탭은 34px입니다.
  - 표 행 안의 컨트롤(상태 선택 버튼, 전화 링크, 펼치기 버튼)은 `{spacing.control-height}`(36px)입니다.
- 태블릿 이상에서는 마우스로 누르는 것을 기준으로 24px 이상입니다(WCAG 2.5.8). 작은 체크박스는 레이블 전체를 누를 수 있게 해서 영역을 넓힙니다.
- 320px 폭에서도 페이지 전체에 가로 스크롤이 생기지 않아야 합니다. 브라우저를 200%로 키워도 내용이 잘리거나 겹치지 않아야 합니다.

**이미지**

- 콘텐츠 이미지는 16:9로 자릅니다(`aspect-ratio: 16 / 9`, `object-fit: cover`). `width`와 `height` 속성을 적어 자리를 미리 잡습니다.
- 이미지가 없으면 같은 비율의 `{colors.surface-muted}` 상자를 둡니다.
- 첫 화면 밖의 이미지는 `loading="lazy"`입니다.

## Elevation & Depth

- 목록, 표, 정보 표는 위에 2px `{colors.rule}` 선을 긋고, 행 사이는 1px 선으로 나눕니다.
- 상자는 1px `{colors.border-box}` 테두리나 `{colors.surface-muted}` 배경으로 구분합니다.
- 그림자는 내용 위에 떠 있는 토스트에만 씁니다: `0 4px 16px rgba(0, 0, 0, 0.2)`.

## Shapes

- `{rounded.none}`: 데스크톱과 태블릿의 버튼, 입력칸, 상자, 태그, 배지
- `{rounded.xs}` 3px: 태블릿 이상의 상태 선택 버튼
- `{rounded.sm}` 4px: 모바일 입력칸과 상태 선택 버튼, 목록 행의 작은 버튼
- `{rounded.md}` 6px: 모바일 버튼과 상자, 데스크톱 토스트
- `{rounded.lg}` 8px: 모바일 토스트
- `{rounded.full}`: 검색창, 칩

## Motion & Micro-interaction

움직임은 짧고 조용하게 둡니다. 장식용 애니메이션은 없습니다.

- 색과 테두리 변화는 `{motion.state-change}`(100ms)입니다.
- 화면에 나타나는 요소는 8px 위로 올라오며 나타나고(`{motion.surface-enter}`), 투명해지며 사라집니다(`{motion.surface-exit}`).
- 펼치기와 접기는 애니메이션 없이 바로 합니다.
- 기다리는 동안에는 회전하는 원(스피너)을 버튼이나 행 안에 작게 보여 줍니다.
- `transform`과 `opacity`만 움직입니다. `prefers-reduced-motion: reduce`이면 모든 전환을 끄고, 스피너는 멈춘 모양으로 둡니다.

## Voice & Content Strategy

- **서비스 이름:** "아카데미"입니다. 브라우저 탭 제목은 `페이지 이름 | 아카데미`이고, 메일의 보내는 사람 이름도 "아카데미"입니다.
- **말투:** 합니다체로 짧고 정확하게 씁니다. 느낌표와 광고 문구는 쓰지 않습니다. 고객에게 하는 행동은 "보내 드립니다", "연락드립니다"처럼 높여 씁니다.
- **용어:** 아래 용어를 씁니다. "강의", "수강 신청", "희망일"처럼 다른 말로 바꾸지 않습니다.
  - 교육, 신청, 신청서
  - 연락 가능 날짜
  - 개인정보 수집 및 이용 동의
- **버튼:** 결과를 말하는 동사로 씁니다("신청하기", "신청서 제출", "메모 저장"). "확인", "OK"만 쓰지 않습니다.
- **오류:** 무엇이 잘못됐고 어떻게 고치면 되는지 씁니다("지난 날짜는 선택할 수 없습니다."). 서버가 반환한 필드 오류 문구는 그대로 보여 줍니다.
- **빈 화면:** 왜 비었는지 한 문장으로 쓰고, 다음 행동을 하나 둡니다("조건에 맞는 교육이 없습니다.", "전체 교육 보기").
- **나열:** 여러 값을 한 줄에 나열할 때는 세로선(`|`)을 앞뒤 띄어 씁니다("입문 | 4주 | 6개 과정"). 가운뎃점(`·`)은 쓰지 않습니다.
- **날짜**
  - 신청자에게 보이는 날짜는 `2026년 12월 3일(목)`입니다. 같은 해임이 분명한 좁은 자리에서는 `12월 3일(목)`입니다.
  - 관리 화면은 `2026-12-03`, `2026-12-03 14:05`입니다.
  - 시간대는 Asia/Seoul입니다.
- **숫자:** 건수는 "총 26건"처럼 쓰고, 숫자만 `{colors.primary}`로 강조합니다.

## Components

토큰의 `padding`은 `height`가 있는 컴포넌트에서는 좌우 여백이고, 없는 컴포넌트에서는 네 방향 모두입니다. 위아래와 좌우가 다르면 본문에 적습니다. 이름이 `-wide`로 끝나는 변형은 태블릿 이상에서 씁니다.

아이콘은 인라인 SVG(`currentColor`, 선 굵기 2px 안팎)입니다. 뜻을 글자로도 적었으면 `aria-hidden="true"`를 붙이고, 아이콘만 있으면 `aria-label`을 붙입니다. 화살표, 꺾쇠, 새 창 표시처럼 기호를 글자(`↗`, `▾`, `>`)로 넣지 않습니다.

모든 조작 요소에는 `:focus-visible` 표시선을 둡니다. 2px `{colors.focus}` 선과 2px 간격입니다.

### Button

| 변형 | 쓰는 곳 |
|---|---|
| `button-primary` / `button-primary-wide` | 화면이나 영역에서 가장 중요한 행동 하나 |
| `button-primary-compact` | 목록 행 끝의 "신청하기". 글자 굵기 500 |
| `button-outline` | 주요 버튼 옆의 두 번째 행동("커리큘럼 보기", "전체 교육 보기"). 1px `{colors.primary}` 테두리, 굵은 글자 |
| `button-outline-compact` | 목록 행 끝의 "자세히 보기". 1px `{colors.primary}` 테두리, 글자 굵기 500 |
| `button-neutral` / `button-neutral-wide` | 주요 버튼 옆의 덜 중요한 행동. 1px `{colors.border-control}` 테두리(모바일은 `{colors.border-box}`) |
| `button-neutral-compact` | 표와 조건 영역의 작은 버튼, 내보내기 버튼. 1px `{colors.border-control}` 테두리 |
| `button-accent` | 관리 화면의 실행 버튼("변경", "메모 저장"). 1px `{colors.accent-strong}` 테두리, 굵은 글자 |
| `button-accent-large` | 관리 화면 쪽에서 가장 중요한 큰 행동 |
| `button-danger` | 삭제처럼 되돌릴 수 없는 행동의 마지막 확인. 굵은 글자 |
| `button-danger-outline` | 되돌릴 수 없는 행동의 첫 단계("선택 삭제"). 1px `{colors.error}` 테두리, 굵은 글자 |
| `segment-selected` | 붙어 있는 버튼 묶음(빠른 기간 선택)에서 누른 버튼. `aria-pressed="true"`, 굵은 글자. 묶음의 높이는 태블릿 이상 `{spacing.control-height}`, 모바일 40px이고, 누르지 않은 버튼은 1px `{colors.border-box}` 테두리입니다 |

**상태**

- hover와 누름: 주요 버튼은 `{colors.primary-hover}`, 나머지는 `{colors.surface-muted}` 배경입니다.
- 비활성: `button-primary-disabled`입니다. `disabled` 속성을 쓰고, 누를 수 없는 이유와 남은 시간을 버튼 아래에 적습니다.
- 처리 중: 버튼 안에 스피너와 "보내는 중"을 보여 주고, `disabled`와 `aria-busy="true"`로 두 번 누르지 못하게 합니다.

되돌릴 수 없는 행동은 대화상자 대신 그 자리에서 확인합니다. 버튼 자리가 "이 신청을 삭제할까요?" 문구와 `button-danger` "삭제 확인", "취소"로 바뀝니다.

### Link

`{colors.link}` 글자입니다. 글 안의 링크에는 밑줄을 둡니다. 메뉴, 탭, 정렬처럼 링크임이 분명한 자리에는 밑줄을 두지 않습니다. 새 탭으로 여는 링크는 끝에 새 창 아이콘(`aria-label="새 창에서 열림"`)을 붙입니다. 이동은 링크, 동작은 버튼입니다.

### Tab and sort

- 분야 탭: `tab`이고, 현재 탭은 `tab-current` 굵은 글자에 아래 2px `{colors.primary}` 선을 두고 `aria-current="page"`를 붙입니다. 탭 사이는 태블릿 24px, 데스크톱 28px입니다. 모바일에서는 탭 대신 높이 34px의 `chip`을 가로로 밀어 넘기고, 현재 분야는 `chip-selected`입니다.
- 목차 탭과 메뉴 탭 줄: 현재 탭 아래 3px `{colors.primary}` 선입니다. 목차 탭은 높이 48px(데스크톱 50px)이고, 칸을 같은 폭으로 나누고 위에 2px `{colors.rule}` 선을 긋습니다.
- 정렬: 글자 링크를 세로선으로 나눠 나열하고, 현재 정렬만 `{colors.heading}` 굵은 글자입니다. 모바일과 표 위 도구 줄은 선택 상자(`toolbar-select`)를 씁니다.

### Search field

- `search-field`: 2px `{colors.primary}` 테두리의 둥근 검색창입니다. 앞에 분야 선택 상자, 끝에 `{colors.primary}` 돋보기 버튼을 둡니다. 태블릿은 높이 44px입니다.
- 검색창 안의 요소 사이는 10px(모바일 8px)이고, 돋보기 버튼은 36px(모바일 40px)입니다.
- `search-field-mobile`: 모바일은 테두리 없이 `{colors.surface-muted}` 바탕입니다.
- 검색어는 입력을 멈추면 보냅니다.

### Text field

`input`, `select`, `textarea`, `input[type=date]`에 같은 규칙을 씁니다. 날짜 선택은 브라우저 기본 날짜 입력을 씁니다.

- **크기**
  - 폼은 `input`(모바일), `input-wide`(태블릿 이상)입니다.
  - 태블릿 이상 조건 영역의 입력칸과 선택 상자는 `input-compact`이고, 높이는 `{spacing.control-height}`입니다. 모바일 시트 안에서는 `input`입니다.
  - 목록과 표 위 도구 줄의 정렬, 페이지 크기 선택 상자는 `toolbar-select`입니다. 1px `{colors.border-box}` 테두리이고, 높이는 목록 위 26px, 표 위 태블릿 30px, 데스크톱 `{spacing.control-height}`(28px)입니다. 모바일에서는 테두리 없이 높이 `{spacing.touch-target}`, `body-sm` 글자입니다.
- **구성:** 레이블은 입력칸 위에 두고 8px(태블릿 이상 6px) 띄웁니다. 태블릿 이상에서는 정보 표처럼 위에 2px `{colors.rule}` 선을 긋고, 줄마다 왼쪽 레이블 칸(`info-table-label` 바탕)과 오른쪽 입력칸을 두는 표 형식으로도 씁니다. 입력칸 아래에 도움말(`field-helper`)이나 오류 문구(`field-error`, 굵게, 앞에 경고 아이콘)를 둡니다.
- **테두리:** 1px `{colors.border-input}`입니다. `textarea`는 `rows`로 처음 높이를 정하고 세로로만 늘립니다.
- **필수:** 레이블 뒤에 `*`(`{colors.error}`, `aria-hidden="true"`)를 붙이고 입력칸에 `required`를 겁니다. 폼 위에 "* 표시는 필수 입력 항목입니다."를 둡니다.
- **상태**

| 상태 | 표시 |
|---|---|
| 기본 | 흰 바탕, `{colors.border-input}` 테두리 |
| 포커스 | 포커스 표시선 |
| 선택한 조건이 있는 선택 상자 | 2px `{colors.focus}` 테두리와 굵은 글자 |
| 오류 | 2px `{colors.error}` 테두리, 아래에 경고 아이콘과 오류 문구. `aria-invalid="true"` |
| 읽기 전용 | `input-readonly` 배경(우편번호 찾기로 채운 주소) |
| 비활성 | `input-disabled` 배경, `{colors.border-box}` 테두리 |

- **연결:** 모든 입력칸에 보이는 `<label for>`가 있습니다. placeholder는 예시만 적고 레이블 대신 쓰지 않습니다. 도움말과 오류 문구는 `aria-describedby`로 잇습니다.
- **잘못된 입력:** 입력칸을 벗어날 때 검사합니다. 제출에 실패하면 첫 번째 오류 입력칸으로 포커스를 옮깁니다.

### Checkbox, radio and chip

- **체크박스와 라디오:** 브라우저 기본 컨트롤에 `accent-color`를 지정합니다.
  - 신청자 화면은 `{colors.primary}`, 관리 화면의 행 선택은 `{colors.accent}`입니다.
  - 크기는 모바일 20px(`checkbox`), 태블릿 이상 14px(`checkbox-wide`)입니다. 필수 동의 체크박스와 스위치처럼 혼자 눈에 띄어야 하는 컨트롤은 강조 크기로 모바일 22px(`checkbox-emphasis`), 태블릿 20px, 데스크톱 18px(`checkbox-emphasis-wide`)입니다.
  - 레이블 전체를 누를 수 있습니다. 조건 옆에는 건수를 `{colors.subtle}`로 붙입니다("프로그래밍 (8)").
  - 태블릿 이상에서 조건 한 줄은 높이 26px이고, 체크박스와 글자 사이는 6px입니다.
- **칩:** 모바일 필터와 분야 고르기는 `chip`입니다. 1px `{colors.border-box}` 테두리이고, 선택하면 `chip-selected`에 `aria-pressed="true"`입니다. 상태별 건수 칩은 선택하면 `chip-selected-strong`입니다.
- **켜고 끄는 조건:** "마감 임박만 보기"처럼 하나만 켜고 끄는 조건은 모바일에서 스위치(`role="switch"`)입니다.

### Tag and badge

- `tag`: 분야, 진행 방식처럼 분류를 보여 줍니다. 1px `{colors.border-box}` 테두리입니다.
- `badge-urgent`: "마감 임박" 하나뿐입니다. 1px `{colors.primary}` 테두리입니다.
- 모바일에서는 두 컴포넌트 모두 높이 22px, 좌우 여백 6px입니다.

### List row

썸네일과 내용을 한 줄에 놓는 목록의 행입니다.

- 행 사이는 1px `{colors.border-subtle}` 선입니다. 위아래 여백은 데스크톱 24px, 태블릿 20px, 모바일 16px입니다.
- 썸네일(16:9)은 행 앞에 두고, 폭은 데스크톱 200px, 태블릿 160px, 모바일 120px입니다.
- 태블릿 이상은 행 끝에 버튼 묶음을 둡니다. 모바일은 버튼 없이 행 전체가 링크입니다.
- 제목과 썸네일이 같은 곳으로 이동하면 썸네일 링크에는 `tabindex="-1"`과 `aria-hidden="true"`를 붙여 한 번만 읽히게 합니다.

### Card

모바일에서 묶음을 보여 주는 상자입니다. 1px `{colors.border-box}` 테두리, `{rounded.md}`, 안쪽 12px입니다. 정보 표를 감쌀 때는 안쪽 여백을 위아래 14px, 좌우 16px로 둡니다. 태블릿 이상은 같은 내용을 모서리 없는 상자나 정보 표로 보여 줍니다.

### Info table

교육 정보, 신청 내용 요약처럼 항목 이름과 값의 짝입니다. `<dl>`로 만들고 위에 2px `{colors.rule}` 선, 줄마다 1px `{colors.border}` 선을 둡니다. 항목 이름 칸은 `info-table-label`, 값 칸은 `info-table-value`입니다. 모바일에서는 바탕색 없이 두 열로 둡니다.

선 없이 두 열로 둘 때 줄 사이는 10px(모바일 8px)입니다.

### Table

- 위에 2px `{colors.rule}` 선을 긋습니다. 머리 행은 `table-header`, 셀은 `table-cell`이고, 행 사이는 1px `{colors.border}` 선입니다.
- 정렬한 열의 머리에는 방향 아이콘과 `aria-sort`를 붙입니다.
- 숫자와 날짜는 `font-variant-numeric: tabular-nums`로 자리를 맞춥니다.
- 행의 세부 내용은 행 끝의 펼치기 버튼(`aria-expanded`)으로 바로 아래에 엽니다. 펼친 행은 `table-row-expanded`, 세부 내용 영역은 `{colors.surface-subtle}`입니다. 선택한 행은 `table-row-selected`입니다.
- 표 위에는 선택 막대 자리를 늘 둡니다. 선택한 행이 없으면 `selection-bar-empty`(1px `{colors.border}` 테두리)에 선택한 행이 없다는 문구와 할 수 있는 일을 적고, 행을 선택하면 `selection-bar`(1px `{colors.accent}` 테두리)로 바뀌어 선택한 건수와 일괄 동작을 보여 줍니다.
- 행 안의 상태는 `status-select` 버튼입니다. 현재 상태 이름과 아래 꺾쇠 아이콘을 보여 주고, 누르면 상태 목록이 열립니다. 끝난 상태(취소)는 `status-select-closed`입니다. 상태마다 색을 다르게 하지 않습니다. 높이는 데스크톱 26px, 태블릿 28px, 모바일 36px이고, 글자는 굵게 태블릿 이상 12px, 모바일 14px입니다. 모서리는 태블릿 이상 `{rounded.xs}`, 모바일 `{rounded.sm}`입니다.
- 모바일에서는 머리 행 없이 행마다 1px `{colors.border-subtle}` 선으로 나눈 줄로 쌓습니다(위아래 여백 14px). 첫 줄에 행을 대표하는 값(`title-md`)과 오른쪽 끝에 상태 선택 버튼을 두고, 나머지 값은 그 아래에 쌓습니다. 보조 값은 `caption`, `{colors.muted}`입니다.

### Filter panel and summary

- `filter-panel`: 관리 화면 조건 영역입니다. 1px `{colors.border-box}` 테두리이고, 안쪽 여백은 위아래 16px, 좌우 20px(태블릿 14px, 16px)입니다. 조건 이름 앞에 "•"을 붙입니다. 조건을 바꾸면 바로 반영하므로 적용 버튼이 없습니다.
- `summary-box`: 상태별 건수 상자입니다. 상자를 한 줄로 붙여 바깥은 1px `{colors.border-box}` 테두리, 상자 사이는 1px `{colors.border}` 선으로 나눕니다. 높이는 데스크톱 72px, 태블릿 60px이고, 모바일은 상자 대신 가로로 밀어 넘기는 `chip`입니다. 누르면 그 상태로 거르고, 선택한 상자는 안쪽 2px `{colors.primary}` 선과 `aria-current="true"`입니다.

### Side navigation

관리 화면 왼쪽 메뉴입니다. 위에 `side-nav-title` 제목 줄, 아래에 `side-nav` 목록을 두고 1px `{colors.border-warm}` 테두리로 감쌉니다. 묶음 제목 앞에 작은 사각형 표시(5px, `{colors.accent}`)를 둡니다. 목록 영역은 안쪽 16px, 묶음 사이 20px, 묶음 제목 아래 6px, 메뉴 사이 4px이고, 메뉴는 묶음 제목 글자에 맞춰 11px 들여 씁니다. 현재 메뉴는 `side-nav-current` 굵은 글자와 `aria-current="page"`입니다. 태블릿에서는 머리글 아래 44px 메뉴 탭 줄(`{colors.surface-warm}` 바탕)로 펼치고, 모바일에서는 머리글의 메뉴 버튼으로 여는 시트에 둡니다.

### Loading

- 목록과 표를 다시 불러오는 동안 그 자리를 뼈대 막대(높이 14px)로 바꾸고 `aria-busy="true"`를 겁니다. 썸네일과 제목처럼 눈에 띄는 자리는 `skeleton`, 나머지는 `skeleton-muted`입니다. 조건, 탭, 선택한 상자는 누르는 즉시 바뀝니다.
- 결과 줄의 `role="status"` 영역에 스피너와 "불러오는 중"을 6px 띄워 보여 줍니다. 화면 낭독기가 읽도록 이 영역은 늘 두고, 숨기거나 새로 만들지 않고 안의 내용만 바꿉니다.
- 결과에 따라 달라지는 버튼(내보내기, "더 보기")은 잠급니다. 정렬과 페이지 크기는 잠그지 않고, 바꾸면 이전 요청을 취소하고 다시 불러옵니다.
- 불러오지 못하면 결과 줄의 건수와 페이지 이동을 숨기고, 목록 자리에 문구와 "다시 불러오기" 버튼을 보여 줍니다.
- 행 하나를 저장하는 동안에는 그 행에만 스피너를 보여 주고, 저장되면 체크 아이콘으로 바꿉니다.

### Toast

동작의 결과와 서버 오류를 알리는 짧은 알림입니다.

- **모양**
  - 모바일은 `toast`이고, 화면 아래에 좌우 16px 여백을 둔 전체 폭입니다.
  - 태블릿 이상은 `toast-wide`이고, 화면 아래에서 40px 띄워 가운데에 둡니다.
  - 왼쪽에 상태 아이콘(오류는 `toast-error-icon`), 오른쪽에 닫기 버튼(`aria-label="알림 닫기"`, 태블릿 이상 36px)을 두고, 요소 사이는 10px입니다.
  - 버튼이나 링크를 하나 넣을 수 있습니다("시트 열기"). 새 탭으로 여는 링크에는 새 창 아이콘을 붙입니다.
  - 시트가 열려 있으면 시트 위에 보입니다.
- **표시**
  - 한 번에 하나만 보입니다. 새 알림이 오면 이전 것을 바꿉니다. 진행 중 알림("내보내는 중")은 끝나면 결과 알림으로 바뀝니다.
  - 성공과 안내는 4초 뒤 닫히고, 마우스나 포커스가 올라가 있는 동안은 닫히지 않습니다. 오류는 저절로 닫히지 않습니다.
- **접근성:** 화면 낭독기가 읽도록 알림 영역을 페이지를 열 때 빈 상태로 미리 둡니다. 성공과 안내는 `role="status"`, 오류는 `role="alert"`입니다.
- **입력값 오류:** 토스트만으로 알리지 않습니다. 입력칸 아래 오류 문구를 남기고, 토스트는 "입력 내용을 확인해 주세요."처럼 요약만 합니다.

### Pagination

- "이전", 번호, "다음"으로 이루어집니다. "이전"과 "다음"은 1px `{colors.border-box}` 테두리 상자이고 좌우 여백은 10px입니다.
- 현재 페이지는 `pagination-current` 굵은 글자이고 `aria-current="page"`를 붙입니다. 번호 링크의 이름은 보이는 숫자 그대로 두고, `aria-label`로 바꾸지 않습니다. 음성 입력 사용자가 보이는 글자를 말해서 누를 수 있어야 하기 때문입니다.
- 갈 곳이 없는 "이전", "다음"은 `{colors.subtle}` 글자와 `aria-disabled="true"`입니다.
- 모바일 목록은 "더 보기" 버튼입니다. 불러오는 동안 버튼에 스피너를 보여 주고, 마지막 페이지면 버튼을 숨깁니다.

### Header

- 모든 페이지 위쪽에 두고, 왼쪽의 로고를 첫 화면으로 연결합니다.
- 로고는 심볼과 글자 "아카데미"로 이루어집니다.
  - 심볼: `{colors.primary}` 둥근 정사각형(모서리 반경은 한 변의 22%) 안에 흰 펼친 책입니다. 크기는 글자 크기의 1.15배이고, 글자와 0.3em 띄웁니다.
  - 글자: `brand`, `{colors.heading}`입니다.
  - 심볼은 `aria-hidden="true"`이고, 링크 이름은 글자 "아카데미"가 됩니다.
  - 심볼만 따로 쓰거나 색과 비율을 바꾸지 않습니다.
- **기본:** 모바일은 `header`(52px), 태블릿 이상은 `header-wide`(데스크톱 88px, 태블릿 76px)입니다. 아래에 1px 선(모바일 `{colors.border-subtle}`, 태블릿 이상 `{colors.border}`)을 긋습니다.
  - 태블릿 이상은 로고 옆에 검색창을 둡니다. 로고와 검색창 사이는 태블릿 28px, 데스크톱 48px이고, 데스크톱 검색창은 최대 560px입니다. 데스크톱은 그 아래 44px 줄에 탭을 둡니다.
  - 모바일 하위 화면은 왼쪽에 뒤로 가기 버튼과 화면 제목을 둡니다.
- **관리:** 높이 64px(태블릿 60px, 모바일 52px)이고, 아래에 2px `{colors.rule}` 선을 긋습니다.
  - 로고 옆에 "관리자" 표시(`{colors.rule}` 테두리와 `badge` 글자의 `tag`)를 두고, 오른쪽에 사용자 정보를 14px(태블릿 12px) 사이로 둡니다.
  - 모바일은 사용자 정보 대신 메뉴 버튼을 둡니다.

### Bottom bar

모바일 화면이나 시트 아래에 고정한 행동 영역입니다. 위에 1px `{colors.border}` 선을 두고, 내용이 바 뒤에 가려지지 않도록 본문 아래에 바 높이만큼 여백을 둡니다.

## Do's and Don'ts

- Do: 페이지마다 `<h1>`은 하나이고, 제목 단계를 건너뛰지 않습니다. `<header>`와 `<main>`을 씁니다.
- Do: 서버와 주고받는 동안 그 자리에서 상태를 보여 줍니다(뼈대, 스피너, 잠근 버튼). 페이지를 다시 불러오지 않습니다.
- Don't: 한 영역(폼, 목록 행, 패널)에 분홍 채움 버튼을 둘 이상 두지 않습니다. 무엇이 주요 행동인지 흐려집니다.
- Don't: 분홍과 파랑 말고 다른 강조색을 더하지 않습니다. 상태를 색으로 구분하지 않습니다.
- Don't: 포커스 표시를 없애지 않습니다. 키보드 사용자가 위치를 잃습니다.
- Don't: 포커스가 있던 요소를 지우거나 숨긴 채 두지 않습니다. 행을 지우면 옆 행으로, 목록을 다시 불러오면 첫 행으로 포커스를 옮깁니다. 화면 가장자리에 붙은 버튼은 포커스 표시선을 안쪽으로 그려 잘리지 않게 합니다.
- Don't: 같은 글자의 링크를 목록에 여럿 두고 구분 없이 두지 않습니다. "자세히 보기"처럼 반복되는 링크는 보이는 글자 뒤에 무엇에 대한 링크인지 `visually-hidden` 글자로 붙입니다.
- Don't: 색만으로 상태나 오류를 나타내지 않습니다. 글자나 아이콘을 함께 씁니다.
- Don't: 모바일에서 13px보다 작은 글자, 44px보다 작은 터치 영역(위의 예외 제외), 16px보다 작은 입력 글자를 쓰지 않습니다. 데스크톱에서는 11px보다 작은 글자를 쓰지 않습니다.
- Don't: 상자와 카드에 그림자, 그라데이션, 반투명 유리 효과를 쓰지 않습니다.
