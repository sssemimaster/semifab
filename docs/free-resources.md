# 무료로 구할 수 있는 자료 목록

논문 말고도 쓸 수 있는 공개 자료를 종류별로 모았다. 모두 구글 검색이나 GitHub·PyPI 로 돈 없이 받을 수 있다.
"넣음" 칸은 이 저장소에 실제로 옮긴 것, "할 일" 칸은 아직 뽑지 않은 것이다.

규칙은 그대로다. 원문 PDF·데이터시트 파일은 커밋하지 않고, 숫자만 출처·위치와 함께 옮긴다.
검색 결과 발췌나 WebFetch 요약으로만 본 값은 `checked: false` 로 둔다.

## 1. 전자 데이터 파일 (숫자를 옮겨 적는 실수가 없는 자료)

| 자료 | 어디서 | 쓸모 | 상태 |
|---|---|---|---|
| Sandia 실레인 메커니즘 (Ho·Coltrin·Breiland 1994), CHEMKIN 형식 | GitHub `ansys/pychemkin` → `examples/data/SICH4_CVD/` (MIT) | 기상 반응 12개(Troe 낙하), 표면 반응 8개, 자리 밀도 | **넣음**: SiH4·Si2H6 분해, 표면 흡착·탈착, SDEN (`*_sandia`). Girshick 표의 `521E + 29` 인쇄를 5.214E29 로 확인 |
| NASA 7계수 열역학 (McBride 1993, TM-4513) | `pip install cantera` → `cantera/data/nasa_gas.yaml` | SiH4·H2·N2 등 Cp, H, S | **넣음**: SiH4 (`nasa7_sih4_mcbride`). JANAF 와 0.1% 안에서 일치 |
| NIST-JANAF 표 | janaf.nist.gov (H-093 = SiH4, Si-001 = 실리콘) | NASA 계수 교차 확인, Si 비열 | **넣음**: SiH4 298 K Cp·ΔfH·S0 (chemicals 패키지 파일로 확인), Si 비열 298–1600 K (발췌) |
| `chemicals` 1.5.2 (Caleb Bell, MIT) | `pip download chemicals` → 휠 안 .tsv | VDI 점도·열전도 다항식, Poling LJ 표, JANAF, Yaws 임계 물성 | **넣음**: SiH4·H2·N2·He 점도·열전도 다항식, LJ 상수, 임계 물성. 실레인 행 CAS 오기 발견 |
| refractiveindex.info 데이터베이스 | GitHub `polyanskiy/refractiveindex.info-database` (CC0) | Si 고온 n·k(Šik 1998, 25–850 °C), Si 적외선 n(Li 1980, 293–750 K), 석영 n·k(Kitamura 2007), 석영 Sellmeier(Malitson 1965) | **넣음**: 데이터셋 4개. 웨이퍼·석영관 복사율 계산의 입력 |
| Sandia 메커니즘 → Cantera YAML | `tools/mechanisms/build_sandia_silane.py` 가 위 CHEMKIN 파일을 변환 | 기상 12 + 표면 8 반응을 Cantera 로 바로 돌림 | **넣음**: `data/mechanisms/sandia_silane_ho1994.yaml`. 형식만 고침(숫자 그대로), 손 계산 Troe 식과 1e-6 안에서 일치 |
| Burcat 열역학 DB (2023) | respecth.elte.hu/burcat.php, Burcat & Goos 2018 규소 논문(elib.dlr.de) | SiH2, Si2H6, H2SiSiH2, H3SiSiH 등 중간체 | 할 일: Sandia 파일 안의 열역학과 대조 |
| Svehla NASA TR R-132 | NASA NTRS | Lennard-Jones 상수(확산·점도) | Poling 표(chemicals)와 Park 2000 값이 서로 같아 사실상 확인됨. 원문 재확인은 남음 |
| 초기 Cantera `silane.yaml` | GitHub 여러 곳 | 없음 | **쓰지 않음**: 파일 스스로 출처 불명이라고 적는다 |

| refractiveindex.info (셋째 묶음) | 같은 저장소 | Si n·k 20–450 °C (Vuye 1993, 가시광), 비정질 Si n·k (Pierce 1972), 실온 Si 기준 n·k (Green 2008) | **넣음**: 데이터셋 3개. 약한 흡수 구간(k<0.1) 은 표끼리 10배 넘게 갈림 → Green 2008 사용 |
| MKS 유량계 기체 보정표 | mks.com (대학 클린룸 사본) | SiH4 0.60 등 9개 기체 | **넣음**. 특허 US4897360 값과 같음. 표의 비열은 0 °C 가 아니라 25 °C 값 |
| Air Liquide 기체 백과 | encyclopedia.airliquide.com | 실레인 0 °C 점도·열전도, 폭발 하한 1.4%, 임계점 | **넣음**. VDI 점도와 0.1% 안 |

## 1-1. NIST 무료 기준 데이터 (JPCRD 재인쇄)

| 자료 | 넣은 값 | 상태 |
|---|---|---|
| Ho, Powell, Liley 1972 원소 열전도 | Si 열전도 300–1600 K (±5–10%) | **넣음** (요약 판독, 미확인) |
| Swenson 1983 Si 열팽창 | 293–1000 K 선팽창·ΔL/L | **넣음**. 두 열을 적분으로 서로 확인 |
| Desai 1986 Si 열역학 | 298 K 비열, 불확도 ±3% | **넣음** 일부. 표는 스캔이 깨짐 |
| JANAF H-093 SiH4 | 298–1200 K Cp·S·H | **넣음**. NASA 식과 Cp 0.5% 안 |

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
| US5561087 / US5702531 | 종형 LPCVD 승온·냉각 중 웨이퍼 중심-가장자리 온도차(냉각 때 가장자리 30 °C 낮게) | **넣음** (미확인). 그림 4 디지타이징은 할 일 |
| US6410351 | 4영역 종형로 두께 모델 | 할 일 |
| US7575431 | 300 mm 종형로 보트 약 50–100장, 석영 보트·보온통·회전대 | **넣음** (규모) |
| US11450542 계열 | 종형 보트 간격 약 6–10 mm, 50–125장 | **넣음** (규모) |
| US9105591 | 통상 히터 배치: 측벽 5구역, 또는 측벽 3 + 상·하부 | **넣음** (규모) |
| ASM SONORA 제품 페이지 | 300 mm 종형 배치 최대 150장 | **넣음** (규모) |

특허 값은 '예시'로 적힌 것이 많다. 장비 규모·운전 순서 확인용으로만 쓴다.

## 4. 장비 부품 제조사 자료

| 자료 | 쓸모 | 상태 |
|---|---|---|
| Kanthal APM 데이터시트 | 확산로 히터 재질: 저항률, 저항률 온도 계수표, 비열, 열전도, 복사율 0.70 | **넣음** (표 3개 + 복사율) |
| Goodfellow 석영관 | 석영관 실온 열전도 | **넣음** |
| Heraeus 석영 데이터시트(광학 등급 2007, OM 100) | 열전도 20–950 °C, 평균 비열, 평균 열팽창, 변형·서냉·연화점, 최고 사용 온도, 불투명 석영 물성 표 | **넣음** |
| Momentive 석영 물성 | 20 °C 비열·열전도, 푸아송비, 설계 인장 강도 | **넣음** |
| Kanthal Fibrothal 브로셔 | 확산로 히터 모듈 단열 섬유 열전도 400–1500 °C, 밀도, 최고 온도 | **넣음** |
| MKS 유량계 기체 보정 계수표 | N2 교정 → SiH4 환산 | 할 일 (NIST 는 단순 계수가 부족할 수 있다고 경고) |
| Edwards iH 펌프, Brooks GF100 유량계 | 배기 속도, 유량계 응답 | 있음 (기존) |

## 4-1. 무료 보고서·논문 초록 (열·표면 물성)

| 자료 | 들어 있는 것 | 상태 |
|---|---|---|
| Carwile & Hoge 1966 (DTIC AD0636276, 무료 PDF) | 석영 유리 열전도 선정값 80–660 K, 불확도 ±7–15% | **넣음** (OCR 이 깨진 660 K 이상은 뺌) |
| Wray & Connolly 1959 초록 | 석영 유리 열전도 실온·1000–2100 K | **넣음** (범위) |
| Agarwal 1971 초록 | Si 전방사율 0.42–0.78 (880–1550 K, 도핑 의존) | **넣음** (범위) |
| Krulevitch 1990, Hangas 1991 (MRS 초록) | 폴리 막: 약 600–605 °C 비정질 증착 후 결정화·인장 응력, 620 °C 이상 주상정·압축 응력 | **넣음** (막 구조 모델 검증용) |
| Sinniah 1989 (ONR 보고서 무료), Höfer 1992, Greenlief 1994 초록 | Si(100) 수소 탈착 활성화 에너지·지수 앞 인자 | **넣음**. 900 K 에서 세 값이 30배 넘게 갈림 → UQ 대상 |
| Desai 1986 JPCRD (NIST 무료 PDF) | Si 비열 추천값 1–3600 K | 등록만 함. 표 옮기기는 할 일 |
| EMIS Datareview Si 비열 (미리보기) | 300–1200 K 비열 | **넣음** (JANAF 와 3% 안) |
| Ansys Chemkin 공개 도움말 LPCVD 예제 | 150장 수평로 계산 예제: 형상·조건·결과 | **넣음** (규모 확인용, 실측 아님). 형상이 Badgwell 1993 과 같음 |

## 5. 계산 도구 (엔진 검증·비교용)

| 도구 | 라이선스 | 쓸모 |
|---|---|---|
| Cantera (Python) | BSD | Sandia 메커니즘을 돌려 기상 반응·표면 반응 해를 독립적으로 구함 → 엔진 1단계 게이트의 교차 확인 |
| Howell 형태계수 카탈로그 (thermalradiation.net) | 무료 웹 | 평행 동축 원판 식을 `src/semifab/radiation.py` 에 넣음. 몬테카를로 적분과 대조. 150 mm·4.79 mm 간격에서 웨이퍼 한 면이 이웃 웨이퍼를 보는 비율 0.938 |
| View3D (NIST Walton, 공개; NREL GitHub 판) | 공개/LGPL | 보트 기둥·노즐이 가리는 3차원 형태계수 교차 확인 |
| MolFlow+ (CERN) | GPL | 분자 흐름 전용. 공정 압력에서는 안 맞고 펌프다운 후반·누설 점검 배기 라인에만 |
| `chemicals` / `thermo` (Caleb Bell) | MIT | 기체 혼합물 물성 계산 교차 확인 |
| SPARTA (Sandia DSMC) | GPL | 저압(희박) 영역에서 연속체 가정이 맞는지 확인 |
| RMG (규소 확장) | MIT | 메커니즘 자동 생성. 참고용 |
| WebPlotDigitizer | AGPL | 논문 그래프 디지타이징 (이미 쓰는 방식과 같음) |

## 6. 앞으로 찾을 것 (사용자 검색어)

자동으로 받을 수 없는 자료. 구글 학술 검색이나 학교 도서관에서 아래 검색어로 찾으면 된다.

| 우선 | 검색어 | 왜 필요한가 |
|---|---|---|
| 1 | `Rinaldi Carrà "LPCVD vertical furnace optimization" polysilicon J. Phys. IV 1999` | 종형 폴리 퍼니스 실측 성장 속도 — 종형 결과의 [문헌 외삽] 꼬리표를 떼는 데 가장 직접적인 자료 |
| ~~2~~ | 받음(2026-12) — `vertical 300 mm LPCVD furnace` Schoof 2002 | 300 mm 종형로 유동·열 모델과 실측 비교 |
| 3 | `莊詠淞 多晶圓 LPCVD 晶圓溫度 膜厚 預測模型` 또는 `multiwafer LPCVD furnace wafer temperature film thickness prediction model Chang Gung` | 다영역 퍼니스 웨이퍼 온도·두께 예측 학위논문(무료 공개 가능성) |
| ~~4~~ | 받음(2026-12) — `Timans 1993 "emissivity of silicon at elevated temperatures" J. Appl. Phys. 74 6353` | 웨이퍼 복사율의 온도·도핑 의존 — 열 모델 핵심 |
| ~~5~~ | 받음(2026-12) — `Sato 1967 "Spectral emissivity of silicon" Jpn. J. Appl. Phys.` | 같은 목적, 오래된 기본 측정 |
| ~~6~~ | 받음(2026-12) — `Shanks Maycock Sidles Danielson 1963 thermal conductivity silicon Phys. Rev. 130 1743` (Ames 보고서는 UNT 디지털 도서관 무료) | 고온 Si 열전도 |
| 7 | `Buss Ho Breiland Coltrin reactive sticking coefficient silane SAND-87` (OSTI) | 실레인 반응 부착 계수 실측 |

