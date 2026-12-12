# 찾아야 할 원문 목록

어떤 값을 어느 논문 어디에서 가져왔는지는 [citations.md](citations.md)에 자동으로 정리됩니다. 이 문서는 **아직 받아야 할 원문**과 **받는 방법**만 다룹니다.
출처마다 받는 방법은 `data/sources.yaml` 의 `how_to_get` 에도 적혀 있습니다.

받은 PDF는 저장소에 올리지 마세요. `.gitignore` 가 막으며, 로컬 `literature/` 폴더에 두면 됩니다.

## 받는 경로 (2026-12 확인)

- **IEEE Xplore — 건국대에서 바로 받아짐.** 업로드한 Badgwell 1993 PDF 에 'Authorized licensed use limited to: Konkuk Univ.' 표기가 있습니다. 학교 계정으로 로그인한 상태에서 ieeexplore.ieee.org 에 들어가 제목을 검색하면 됩니다.
- **RISS 해외학술논문 — 검색은 되지만 원문 다운로드가 안 됨** (사용자 확인). 이 경로는 쓰지 않습니다.
- **ScienceDirect·IOPscience(ECS)·AIP·ACS** — 학교 구독 여부를 아직 확인하지 않았습니다. 도서관 전자저널 목록에서 저널 이름을 검색해 **제공 기간**에 출판 연도가 들어가는지 한 번만 보면 됩니다.
- **완전 무료** — 아래 A 표. 이 작업 공간은 대부분의 사이트에서 파일을 직접 받지 못해, 받아서 올려 주셔야 쪽 번호까지 대조할 수 있습니다.

**주의:** 학교 구독으로 받은 출판사 PDF는 라이선스 조건상 생성형 AI에 올리는 것이 금지될 수 있습니다. 금지라면 PDF 대신 **표의 숫자와 쪽·표·그림 번호**를 적어 주셔도 같은 방식으로 `checked: true` 로 넣습니다.

## A. 무료

| 우선 | 자료 | 받는 곳 | 뽑을 것 |
|---|---|---|---|
| 1 | Svehla 1962, NASA TR R-132 | ntrs.nasa.gov 에서 `19630012982` (PDF 직접) | SiH₄·H₂·N₂ 레너드-존스 상수와 고온 점성·열전도 표. 박경순 등 표 3 의 SiH₄ 값(207.6 K) 대조 |
| 2 | Weerts, de Croon, Marin 1997, JES 144(9) 3213 — 산업 반응기 불균일 | research.tue.nl 에서 제목 검색 (공개 PDF, 다운로드 기록 313회) | 200 mm·150장 산업 반응기 계산 조건과 웨이퍼 안 분포 |
| 3 | Praturi, Lutwack, Hsu 1977, JPL Publication 77-38 | ntrs.nasa.gov `19770025321` (PDF 직접) | 1977년 이전 실레인 CVD 속도식 정리 (참고용) |
| 4 | Buss 등, OSTI 6014713 (Sandia 발표 원고) | osti.gov/biblio/6014713 'Full Text' | SiH₄·Si₂H₆ 반응 부착 계수 실측 — 지금 2차 인용으로 쓰는 5e-5 의 원 자료 |
| 5 | Seo 등 2026, JSTS 26(3) 203 — 300 mm 종형 퍼니스 | jsts.org | 장입 중 웨이퍼 온도차, 보트 속도 (요약으로만 읽어 미대조) |
| 6 | Coronell 1993 MIT 박사논문 | MIT DSpace `1721.1/12493` | 다중 웨이퍼 희박 흐름·복사 해석 설정 |

## B. IEEE Xplore (건국대에서 바로 받아짐)

| 우선 | 논문 | 검색어 | 뽑을 것 |
|---|---|---|---|
| 1 | Sachs, Prueger, Guerrieri 1992, IEEE TSM 5(1) 3-13 | `An equipment model for polysilicon LPCVD` | MIT 수평 튜브 웨이퍼별 증착 속도 실측(설계 실험 9회 + 남긴 실험), 주입구 조건 |
| 2 | Badgwell 등 1991, American Control Conference 2858 | `Development of an Improved Fundamental Model for the Multiwafer LPCVD Reactor` | 두 산업 반응기 실측과 모델 비교, 표면 반응 상수 |

## C. 저널 구독 확인이 필요한 것 (도서관 전자저널 목록에서 저널 이름 검색)

| 우선 | 논문 | 저널 / 플랫폼 | 검색어 / 식별자 | 뽑을 것 |
|---|---|---|---|---|
| 1 | Badgwell 등 1992, JES 139(2) 524 | J. Electrochem. Soc. / IOPscience | `Experimental Verification of a Fundamental Model for Multiwafer Low-Pressure Chemical Vapor Deposition of Polysilicon` | **표면 반응식 k₃ 의 지수 확인 (박경순 등 표 4 스캔이 흐림)**, 산업 퍼니스 축·반경 두께 실측 |
| 2 | Ho, Coltrin, Breiland 1994, J. Phys. Chem. 98 10138 | ACS | 저자명 + 권호 | **SiH₄ 분해 저압 극한 A 확인 (Girshick 표에 '521E + 29' 로 인쇄)** |
| 3 | ~~Weerts 등, 완전 혼합 반응기 속도론~~ | — | — | **받음(2026-12)**: 같은 값이 Weerts 1995 박사논문 표 4.4·5.4·5.6·6.3 에 있어 학위논문에서 옮김 |
| 4 | ~~Timans 1993, J. Appl. Phys. 74(10) 6353~~ | — | — | **받음(2026-12)**: `optics.yaml`, `si_optics.py` |
| 5 | Roenigk & Jensen 1985, JES 132(2) 448 | IOPscience | `10.1149/1.2113863` | 표면 반응식 원 상수 (박경순 등 표 4 의 원 출처) |
| 6 | Jensen & Graves 1983, JES 130(9) 1950 | IOPscience | `Modeling and Analysis of Low Pressure CVD Reactors` | 1단계 재현 대상 모델 |
| 7 | Badgwell 등 1994, JES 141(1) 161 | IOPscience | `10.1149/1.2054678` | 웨이퍼 온도 모델 상수 (방사율 등) |
| 8 | Houf, Grcar, Breiland 1993, Mater. Sci. Eng. B17 163 | ScienceDirect | `10.1016/0921-5107(93)90100-2` | 수평 퍼니스 실측과 맞는 표면 메커니즘 |
| 9 | Coltrin·Kee 등 1984/1986/1989 JES | IOPscience | 저자명 + 권호 | 실레인 표준 화학 모델 |
| 10 | Buss 등 1988, J. Appl. Phys. 63(8) 2808 | AIP | `Reactive sticking coefficients for silane and disilane on polycrystalline silicon` | 반응 부착 계수 1차 실측 |

JES 는 IOPscience 로 서비스됩니다. 'Journal of the Electrochemical Society' 제공 연도를 한 번 확인하면 1·3·5·6·7·9번을 한꺼번에 판단할 수 있습니다.

## D. 국내 학위논문

RISS 다운로드가 안 되므로, 각 대학 도서관 원문 서비스(서울대 S-Space, KAIST 도서관)에서 직접 찾습니다.

| 논문 | 소속 | 뽑을 것 |
|---|---|---|
| 박경순, 실리콘계 박막제조 공정에서 열 및 물질전달과 입자역학에 관한 연구 (1997, 박사) | 서울대 기계공학 | KSME 2000 논문의 바탕. 방사율 설정과 계산 상세 |
| 허종태, Multiwafer LPCVD에 대한 박막 증착 모델링 (석사) | 서울대 기계공학 | 다중 웨이퍼 증착 모델과 비교 실측 |
| Si 및 BST 박막 제조를 위한 화학 증착 공정에서 반응물의 분해 특성에 관한 연구 (1996, 박사) | 서울대 화학공학 | SiH₄ 분해 국내 자료 |

## 원문 대조를 마친 것

| 출처 | 들어간 곳 |
|---|---|
| Gieske 1977, LBL-6901 | `kinetics.yaml`, `reference_reactors.yaml`, `datasets/gieske1977_fig7.yaml` |
| Lin 1990, ERL M90/44 | `datasets/lin1990_table5_1.yaml`, `kinetics.yaml` (lin1990_*) |
| Shimizu, ECS 203 #2042 | `datasets/shimizu_ecs203_fig1.yaml`, `kinetics.yaml` |
| SAND89-2090 | `kinetics.yaml` (sand89 식 1~4) |
| SAND94-0033 | 출처만 (수치 없음) |
| Badgwell 등 1993, IEEE TSM 6(1) 65 | `datasets/badgwell1993_table3·fig12·fig13.yaml`, `reference_reactors.yaml` (badgwell1993_*), `kinetics.yaml` (열전도) |
| Weerts 등 1996, Chem. Eng. Sci. 51(10) 2109 | `datasets/weerts1996_fig2.yaml`, `reference_reactors.yaml` (weerts1996_*) |
| Girshick 등 2000, JES 147(6) 2303 | `kinetics.yaml` (sih4_decomp_*_ho, si2h6_*_ho) |
| 박경순·최만수·조형주 2000, KSME B 24(1) 9 | `kinetics.yaml` (sih4_surface_*, LJ 상수), `reference_reactors.yaml` (park2000_*) |
| Ravindra 등 1998, IEEE TSM 11(1) 30 | `materials.yaml` (분광 방사율 0.7, Sato 1967 2차 인용) |
| Characterization of Materials 2판 1권 | 목차뿐이라 수치 없음 |
| Weerts 1995 박사논문 (TU/e) | `kinetics.yaml` (weerts1995_* : 표 4.4·5.4·5.6·6.3) |
| Timans 1993, J. Appl. Phys. 74 6353 | `optics.yaml` (식 6–11·13·14·24·25, 방사율 결과), `src/semifab/si_optics.py` |
| Sato 1967, Jpn. J. Appl. Phys. 6 339 (스캔본) | `datasets/si_fc_absorption_sato1967.yaml` (그림 9), `optics.yaml` (sato1967) |
| Shanks 등 1963, Phys. Rev. 130 1743 | `datasets/si_k_shanks1963.yaml`, `datasets/si_cp_shanks1963.yaml` |
| Ho·Powell·Liley 1972, Swenson 1983 (NIST 재인쇄) | 기존 `si_k_ho1972`·`si_thermal_expansion_swenson1983` 를 원문 대조로 확인(checked) |
| Schoof 등 2002 (ASME PVP2002-1541, J. Phys. IV 12 Pr4-51) | `vertical_furnace_scale.yaml` (a412_*) |
| 박영진 등 1991, 한국재료학회지 1(2) 77 (스캔본) | `datasets/park1991_fig3.yaml`, `vertical_furnace_scale.yaml` (park1991_*) |
| 이승호 2015, 성균관대 석사논문 | `datasets/lee2015_mockup_*.yaml`, `vertical_furnace_scale.yaml` (lee2015_*) |
| 강승환 등 2016, 한국가시화정보학회지 14(2) 25 | `vertical_furnace_scale.yaml` (kang2016_*; 계산 논문이라 가정값 하나) |

남은 무료 자료: Lin 1990 그림 6.2~6.4 (런별 웨이퍼 위치별 속도, 디지타이징 가능).

## 조사하면서 바로잡은 것

- Liao, Crowley, Kamins (MRS 1989)의 약 1.5 eV는 퍼니스가 아니라 **냉벽 급속 열처리 장치(RTP)** 값입니다. 교차 확인용으로 낮췄습니다.
- ERL-90-122 (Galewski)는 다결정이 아니라 **실리콘 에피택시** 논문입니다. 검증 데이터 후보에서 뺐습니다.
- Shimizu MRS 2002는 전구체 부착 확률을 실측에 맞춰 최적화했습니다. 그 값을 가져다 쓰면 같은 실측으로 검증할 수 없으므로, 이 논문은 검증 전용으로 둡니다.
- SAND89-2090 의 LPCVD 625 °C 반응 부착 계수 5e-5 는 Buss 등 1988 (J. Appl. Phys.)에서 가져온 2차 인용입니다. `original_source` 로 연결했습니다.
- Roenigk & Jensen 1985 의 제목이 인용하는 논문마다 다르게 적혀 있어 원문 확인이 필요합니다.
- Girshick 등의 공개 재인쇄본 파일 이름은 `..._1999.pdf` 지만 실제 출판은 **2000년 JES 147(6)**, 저자 5명입니다. 출처를 `girshick_jes_2000` 으로 고쳤습니다.
- Badgwell 1993 표 III 의 148번 TC3 은 **695.9 °C 로 인쇄**되어 있습니다(같은 행 나머지 596~599 °C). 오식으로 보이지만 원문대로 두고 비교에서 뺍니다.
- 박경순 등 표 4 의 Badgwell k₃ 지수는 스캔에서 10⁵ 와 10³ 이 구별되지 않습니다. Weerts 실측과 견주면 10⁵ 쪽만 말이 되지만(10³ 이면 20배 넘게 빗나감), 원문 대조 전까지 `checked: false` 로 둡니다.
- Weerts 1996 본문은 모니터 웨이퍼가 많아야 7장이라고 적지만, 그림 2 에는 조건마다 점이 8개 있습니다. 그림 그대로 옮겼습니다.
- **박영진 등 1991 그림 3** 에 적힌 겉보기 활성화 에너지(16.34·19.05 kcal/mol)는 같은 그림의 점과 직선 기울기로 다시 계산한 값(약 32·38 kcal/mol)의 약 절반입니다. 다시 계산한 값은 원문이 "종형이라 다르다"며 비교한 수평로 문헌값(32–39.9)과 같은 범위입니다. 표기값은 엔진에 쓰지 않습니다.
- Shanks 1963 과 Ho 1972 추천값은 1000 K 이하에서 Shanks 가 1–9% 낮고 1100 K 이상에서 4–22% 높습니다. 고온 실리콘 열전도 불확도 폭으로 둡니다.
- Timans 식 24(λ² 외삽)는 원문대로 λ>5 µm 용입니다. Sato 3·4 µm 점과는 0.5–0.8배로 맞지 않고, 같은 논문의 식 25(Vandenabeele & Maex, 1.5–5 µm)가 0.7–1.3배로 더 가깝습니다.
- Timans 식 11 의 Eg(300 K) 는 1.109 eV 로 흔히 쓰는 1.12 eV 와 0.011 eV 다릅니다. 흡수 모형 안에서만 씁니다.
- Weerts 표 5.4 의 다이실레인 행 B2·B3 지수는 스캔에서 흐립니다. 본문의 '100 Pa 에서 5–15%' 조건을 만족하는 읽기(10³·10²)로 두되 `checked: false` 입니다.
