# 무료로 구할 수 있는 자료 목록

논문 말고도 쓸 수 있는 공개 자료를 종류별로 모았다. 모두 구글 검색이나 GitHub·PyPI 로 돈 없이 받을 수 있다.
"넣음" 칸은 이 저장소에 실제로 옮긴 것, "할 일" 칸은 아직 뽑지 않은 것이다.

규칙은 그대로다. 원문 PDF·데이터시트 파일은 커밋하지 않고, 숫자만 출처·위치와 함께 옮긴다.
검색 결과 발췌나 WebFetch 요약으로만 본 값은 `checked: false` 로 둔다.

## 1. 전자 데이터 파일 (숫자를 옮겨 적는 실수가 없는 자료)

| 자료 | 어디서 | 쓸모 | 상태 |
|---|---|---|---|
| Sandia 실레인 메커니즘 (Ho·Coltrin·Breiland 1994), CHEMKIN 형식 | GitHub `ansys/pychemkin` → `examples/data/SICH4_CVD/` (MIT) | 기상 반응 13개(Troe 낙하), 표면 반응 8개, 자리 밀도 | **넣음**: SiH4·Si2H6 분해, 표면 흡착·탈착, SDEN (`*_sandia`). Girshick 표의 `521E + 29` 인쇄를 5.214E29 로 확인 |
| NASA 7계수 열역학 (McBride 1993, TM-4513) | `pip install cantera` → `cantera/data/nasa_gas.yaml` | SiH4·H2·N2 등 Cp, H, S | **넣음**: SiH4 (`nasa7_sih4_mcbride`). JANAF 와 0.1% 안에서 일치 |
| NIST-JANAF 표 | janaf.nist.gov (H-093 = SiH4) | NASA 계수 교차 확인 | **넣음**: 298 K Cp, ΔfH (발췌, 미확인) |
| Burcat 열역학 DB (2023) | respecth.elte.hu/burcat.php, Burcat & Goos 2018 규소 논문(elib.dlr.de) | SiH2, Si2H6, H2SiSiH2, H3SiSiH 등 중간체 | 할 일: Sandia 파일 안의 열역학과 대조 |
| Svehla NASA TR R-132 | NASA NTRS | Lennard-Jones 상수(확산·점도) | 할 일: SiH4 값 원문 재확인(OCR 깨짐) |
| 초기 Cantera `silane.yaml` | GitHub 여러 곳 | 없음 | **쓰지 않음**: 파일 스스로 출처 불명이라고 적는다 |

## 2. 대학 클린룸 장비 문서 (실제 운전 조건)

| 장비 | 어디서 | 들어 있는 것 | 상태 |
|---|---|---|---|
| MIT tube6B-thickpoly (Thermco 수평) | mtlsites.mit.edu SOP | 625 °C, 200 mTorr, 150 sccm, 100 Å/min, 웨이퍼 안 <1%; load 쪽 주입·source 쪽 배기, 온도 기울기 | 있음 (기존) |
| MIT tubeB4-Poly (MRL 718 수평) | 장비 페이지 + SOP | 100 Å/min @ 250 mTorr, 560–630 °C | **넣음** |
| MIT.nano Expertech CTR200 | web.mit.edu/mitnano-sops (PDF) | 폴리·도핑 폴리·질화막 LPCVD 운전 절차 | 할 일 |
| Berkeley Tystar10, Tystar15 | nanolab.berkeley.edu 공정 사양(구글 시트) | 표준 레시피, 측정 슬롯 L/C/S, 불균일도 정의 (MAX−MIN)/(MAX+MIN) | **넣음** |
| Berkeley 장비 매뉴얼 5장 (Tystar 18대) | nanolab.berkeley.edu/public/capabilities/thermal.shtml | 운전 순서, 인터록, 경보 | 할 일: 운전 시퀀스 모델 |
| Georgia Tech Tystar Poly 4 | cleanroom.gatech.edu | 580–620 °C, 250–350 mTorr, 6–9 nm/min, <3% | 있음 (기존) |
| NIST Tystar mini Tytan 4600 사용자 매뉴얼 | nist.gov | 레시피 단계, 사용 제한 | 할 일 |
| TAMU Tystar 3600 공정·운전 사양 | aggiefab.tamu.edu | 레시피 편집, 적재 절차 | 할 일 |
| Utah CTR LPCVD SOP, Notre Dame, Minnesota, Waterloo, Alberta, Stanford | 각 대학 사이트 | 장비 구성, 가스 목록, 운전 절차 | 할 일: 운전 절차 비교표 |

## 3. 특허 (장비 구조·운전 순서가 자세히 적힘)

| 특허 | 내용 | 상태 |
|---|---|---|
| US4897360 | 수평 퍼니스 단계별 운전: 누설 점검 < 10 mTorr/min, SiH4 유량계 보정 0.6 | **넣음** (미확인) |
| US6498082 | 종형 반응기, 625 °C, 50.5 Pa, 100 Å/min | **넣음** (미확인) |
| US6407368 | 종형 저압로 평탄 온도 구간 유지 | 할 일 |
| US6737613 (Hitachi Kokusai) | 종형 장비 하부 보조 히터 | 할 일 |
| US6403927, EP1182692 (TEL) | 다영역 히터 + 영역별 냉각 기체 | 할 일 |
| US5616264 (TEL) | 히터 강제 냉각 순서(500 °C 까지 팬) | 할 일 |
| US5256566 | 종형 LPCVD 70장 로트, 560 °C, 300 mTorr | 할 일 |

특허 값은 '예시'로 적힌 것이 많다. 장비 규모·운전 순서 확인용으로만 쓴다.

## 4. 장비 부품 제조사 자료

| 자료 | 쓸모 | 상태 |
|---|---|---|
| Kanthal APM 데이터시트 | 확산로 히터 재질: 저항률, 저항률 온도 계수표, 비열, 최고 온도 | **넣음** 일부 |
| Goodfellow 석영관, Heraeus HSQ 300/400 등 반도체 석영 데이터시트 | 석영관 열전도·비열·열팽창, 처짐 온도 | **넣음** 실온 열전도 |
| MKS 유량계 기체 보정 계수표 | N2 교정 → SiH4 환산 | 할 일 (NIST 는 단순 계수가 부족할 수 있다고 경고) |
| Edwards iH 펌프, Brooks GF100 유량계 | 배기 속도, 유량계 응답 | 있음 (기존) |

## 5. 계산 도구 (엔진 검증·비교용)

| 도구 | 라이선스 | 쓸모 |
|---|---|---|
| Cantera (Python) | BSD | Sandia 메커니즘을 돌려 기상 반응·표면 반응 해를 독립적으로 구함 → 엔진 1단계 게이트의 교차 확인 |
| Howell 형태계수 카탈로그 (thermalradiation.net) | 무료 웹 | 평행 동축 원판, 원판-원통 등 해석식 → 웨이퍼 적층 복사 계산의 해석해 검증 |
| SPARTA (Sandia DSMC) | GPL | 저압(희박) 영역에서 연속체 가정이 맞는지 확인 |
| RMG (규소 확장) | MIT | 메커니즘 자동 생성. 참고용 |
| WebPlotDigitizer | AGPL | 논문 그래프 디지타이징 (이미 쓰는 방식과 같음) |

## 6. 앞으로 찾을 것

- 고온(600 °C 부근) 석영 열전도와 적외선 투과 — Heraeus 데이터시트 표
- 실리콘 온도별 광학 상수(refractiveindex.info, GitHub 공개 DB) — 웨이퍼 복사율 모델
- 종형 퍼니스 영역별 온도 기울기 실측(특허·학위논문)
