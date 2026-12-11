# 찾아야 할 원문 목록

어떤 값을 어느 논문 어디에서 가져왔는지는 [citations.md](citations.md)에 자동으로 정리됩니다. 이 문서는 **아직 받아야 할 원문**과 **받는 방법**만 다룹니다.
출처마다 받는 방법은 `data/sources.yaml` 의 `how_to_get` 에도 적혀 있습니다.

받은 PDF는 저장소에 올리지 마세요. `.gitignore` 가 막으며, 로컬 `literature/` 폴더에 두면 됩니다.

## 건국대에서 유료 논문 받는 순서

1. **도서관 전자저널 목록에서 저널 이름 검색**: 건국대 도서관 홈페이지에 로그인한 뒤 전자저널에서 저널 이름을 찾습니다. **제공 기간**에 출판 연도가 들어가는지 봅니다. 오래된 논문(1980~90년대)은 백파일 구매 여부에 따라 갈립니다.
2. **RISS 해외학술논문**: 학교 계정으로 RISS에 로그인해 제목을 검색하고 '원문보기'를 누릅니다. 학교가 구독하면 출판사 PDF로 바로 넘어갑니다.
3. **구독이 안 되면 원문복사**: 아래 셋 중 하나로 신청합니다. 유료(건당 수천 원 수준)이고 며칠 걸리지만 거의 모든 논문을 받을 수 있습니다.
   - RISS 해외 원문복사(문헌복사)
   - 건국대 도서관 상호대차·원문복사 신청
   - KISTI ScienceON 원문복사
4. **해외 박사학위논문**: RISS의 '해외학위논문'(KERIS 공동 구매분)에서 검색하면 회원 기관 학생은 무료로 받을 수 있는 경우가 있습니다.

**주의:** 학교 구독으로 받은 출판사 PDF는 라이선스 조건상 **생성형 AI에 올리는 것이 금지**될 수 있습니다. 예를 들어 부산대 도서관 공정이용 지침은 이를 금지 행위로 명시합니다. 건국대 지침을 먼저 확인하세요. 금지라면 PDF를 올리는 대신 직접 읽고 **표의 숫자와 쪽·표·그림 번호**를 적어 주세요. 그 값을 `checked: true` 로 넣겠습니다.

## A. 무료 — 받아서 올려 주면 쪽 번호까지 대조 가능

이 작업 공간은 대부분의 사이트에서 파일을 직접 내려받지 못합니다. 그래서 아래 자료는 요약 도구로 초록·본문 일부만 읽었습니다.

| 우선 | 자료 | 받는 곳 | 뽑을 것 |
|---|---|---|---|
| 1 | Weerts, de Croon, Marin 1997, JES 144(9) 3213 — 산업 반응기 불균일 분석 | research.tue.nl 논문 페이지의 PDF (다운로드 기록 있음) | 25 Pa·900 K 산업 반응기 조건, 독립 측정 반응식, 웨이퍼 안·축 방향 분포 |
| 2 | 박경순·최만수·조형주 2000, 대한기계학회논문집 B 24(1) 9 | 코리아사이언스 `JAKO200027542983826` PDF 버튼 | 150장 복사 열전달 설정(방사율·형상), 두 표면 반응 모델의 상수, 비교한 실측 |
| 3 | Girshick 등 1999, JES (공저자 재인쇄본) | eng.buffalo.edu/~swihart/Reprints/ | 실레인 기상 반응 속도 상수 표 I (Ho 등 권장값) |
| 4 | Buss 등, OSTI 6014713 (Sandia 발표 원고) | osti.gov/biblio/6014713 'Full Text' | SiH4·Si2H6 반응 부착 계수 실측 — 지금 2차 인용으로 쓰는 5e-5 의 원 자료 |
| 5 | Seo 등 2026, JSTS 26(3) 203 — 300 mm 종형 퍼니스 | jsts.org (무료) | 장입 중 웨이퍼 온도차, 보트 속도 (지금은 요약으로만 읽어 미대조) |
| 6 | Coronell 1993 MIT 박사논문 | MIT DSpace `1721.1/12493` | 다중 웨이퍼 희박 흐름·복사 해석 설정 |
| 7 | Ravindra 1998, IEEE TSM 11(1) 30 | ResearchGate 저자 공개본 | 온도별 실리콘 방사율 |

## B. 유료 — 건국대에서 받을 가능성이 높은 순

| 우선 | 논문 | 플랫폼 | 검색어 / 식별자 | 뽑을 것 |
|---|---|---|---|---|
| 1 | Badgwell 등 1993, IEEE TSM 6(1) 65 | IEEE Xplore (국내 대학 대부분 1988년~ 원문) | `10.1109/66.210659` | 150장 적재 중 축·반경 웨이퍼 온도 실측 |
| 2 | Badgwell 등 1991, American Control Conference 2858 | IEEE Xplore | `Development of an Improved Fundamental Model for the Multiwafer LPCVD Reactor` | 두 산업 반응기 실측과 모델 비교 |
| 3 | Weerts 등 1996, Chem. Eng. Sci. 51(10) 2109 | ScienceDirect (1995년 이후는 구독 범위일 가능성 높음) | `10.1016/0009-2509(96)00068-1` | 반응기 모델 검증 실측 |
| 4 | Weerts 등, 완전 혼합 반응기 속도론 (JES 추정) | 제목 확인 필요 | `Weerts de Croon Marin kinetics low-pressure chemical vapor deposition polycrystalline silicon silane` | **H₂ 억제 항 파라미터 — 1단계에 가장 필요** |
| 5 | Badgwell 등 1992, JES 139(2) 524 | IOPscience (ECS) | `Experimental Verification of a Fundamental Model for Multiwafer Low-Pressure Chemical Vapor Deposition of Polysilicon` | 산업 퍼니스 축·반경 두께 실측 |
| 6 | Badgwell 등 1994, JES 141(1) 161 | IOPscience (ECS) | `10.1149/1.2054678` | 웨이퍼 온도 모델 파라미터 |
| 7 | Jensen & Graves 1983, JES 130(9) 1950 | IOPscience (ECS) | `Modeling and Analysis of Low Pressure CVD Reactors` | 1단계 재현 대상 모델 그래프와 상수 |
| 8 | Roenigk & Jensen 1985, JES 132(2) 448 | IOPscience (ECS) | `10.1149/1.2113863` | 다성분 LPCVD 모델 |
| 9 | Coltrin, Kee, Miller 1984 JES 131 425 / 1986 JES 133 1206, Coltrin, Kee, Evans 1989 JES 136 819 | IOPscience (ECS) | 저자명 + 권호 | 실레인 표준 화학 모델 (화학종 16, 반응 27) |
| 10 | Badgwell 등 1992, AIChE J. | Wiley | `10.1002/aic.690380613` | 두 반응기 두께 분포, 반응기 치수 |
| 11 | Buss 등 1988, J. Appl. Phys. 63(8) 2808 | AIP | `Reactive sticking coefficients for silane and disilane on polycrystalline silicon` | 반응 부착 계수 1차 실측 |
| 12 | Ho 등 1994, J. Phys. Chem. 98 10138 | ACS | 저자명 + 권호 | 실레인 분해 반응 속도 |
| 13 | Houf, Grcar, Breiland 1993, Mater. Sci. Eng. B17 163 | ScienceDirect (1993년은 백파일 여부에 달림) | `10.1016/0921-5107(93)90100-2` | 수평 퍼니스 실측과 맞는 표면 메커니즘 |
| 14 | Badgwell 1992 텍사스대 박사논문 | RISS 해외학위논문 또는 ProQuest | `Badgwell` | 위 1·2·5·6·10번 실측이 표로 다 들어 있을 가능성 |

ECS 학술지(JES)는 IOPscience로 서비스됩니다. 건국대 전자저널 목록에서 'Journal of the Electrochemical Society' 제공 연도를 한 번만 확인하면 5~9번을 한꺼번에 판단할 수 있습니다.

## C. RISS 국내 학위논문 (한국어, 원문 무료인 경우 많음)

| 논문 | 소속 | 뽑을 것 |
|---|---|---|
| 박경순, 실리콘계 박막제조 공정에서 열 및 물질전달과 입자역학에 관한 연구 (1997, 박사) | 서울대 기계공학, 지도 최만수 | A-2 논문의 바탕. 다중 웨이퍼 LPCVD 복사·물질 전달 상세 |
| 허종태, Multiwafer LPCVD에 대한 박막 증착 모델링 (석사) | 서울대 기계공학, 지도 최만수 | 다중 웨이퍼 증착 모델과 비교 실측 |
| Si 및 BST 박막 제조를 위한 화학 증착 공정에서 반응물의 분해 특성에 관한 연구 (1996, 박사) | 서울대 화학공학, 지도 문상흡 | 질량분석기·FTIR 로 본 SiH₄ 분해 — 기상 반응 속도 국내 자료 |
| 사일렌 가스를 사용하여 저압화학증착법으로 증착한 다결정 실리콘의 성장에 관한 연구 | KAIST | 약 600 °C 성장 속도 실측 |

RISS 검색창에 제목을 그대로 넣고 '학위논문'으로 좁히면 됩니다.

## 원문 대조를 마친 것

| 출처 | 들어간 곳 |
|---|---|
| Gieske 1977, LBL-6901 | `kinetics.yaml`, `reference_reactors.yaml`, `datasets/gieske1977_fig7.yaml` |
| Lin 1990, ERL M90/44 | `datasets/lin1990_table5_1.yaml`, `kinetics.yaml` (lin1990_*) |
| Shimizu, ECS 203 #2042 | `datasets/shimizu_ecs203_fig1.yaml`, `kinetics.yaml` |
| SAND89-2090 | `kinetics.yaml` (sand89 식 1~4) |
| SAND94-0033 | 출처만 (수치 없음) |

남은 무료 자료: Lin 1990 그림 6.2~6.4 (1·21·2회 런의 웨이퍼 위치별 속도, 디지타이징하면 축 방향 분포 검증 가능).

## 조사하면서 바로잡은 것

- Liao, Crowley, Kamins (MRS 1989)의 약 1.5 eV는 퍼니스가 아니라 **냉벽 급속 열처리 장치(RTP)** 값입니다. 교차 확인용으로 낮췄습니다.
- ERL-90-122 (Galewski)는 다결정이 아니라 **실리콘 에피택시** 논문입니다. 검증 데이터 후보에서 뺐습니다.
- Shimizu MRS 2002는 전구체 부착 확률을 실측에 맞춰 최적화했습니다. 그 값을 가져다 쓰면 같은 실측으로 검증할 수 없으므로, 이 논문은 검증 전용으로 둡니다.
- SAND89-2090 의 LPCVD 625 °C 반응 부착 계수 5e-5 는 Buss 등 1988 (J. Appl. Phys.)에서 가져온 2차 인용입니다. `original_source` 로 연결했습니다.
- Roenigk & Jensen 1985 의 제목이 인용하는 논문마다 다르게 적혀 있어 원문 확인이 필요합니다.
