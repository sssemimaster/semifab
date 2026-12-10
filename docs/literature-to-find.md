# 찾아야 할 원문 목록

서지 정보는 2026-12-11에 출판사·도서관·저장소 페이지로 확인했습니다 (`data/sources.yaml`의 `citation_checked`).
검색어를 그대로 복사해서 Google Scholar나 학교 도서관 검색창에 넣으면 됩니다.

받은 PDF는 저장소에 올리지 말고(`.gitignore`가 막습니다), 로컬 `literature/` 폴더에 두세요.

## 1순위: 검증 데이터 (유료, 학교 도서관)

| # | 검색어 | 뽑을 것 |
|---|---|---|
| 1 | `Experimental Verification of a Fundamental Model for Multiwafer Low-Pressure Chemical Vapor Deposition of Polysilicon` (J. Electrochem. Soc. 139(2) 524, 1992) | 산업용 퍼니스 축·반경 두께 실측, 운전 조건 표 |
| 2 | `10.1002/aic.690380613` (Badgwell, Modeling and Scale-up of Multiwafer LPCVD Reactors, AIChE J. 1992) | 두 반응기의 두께 분포, 반응기 치수 |
| 3 | `In Situ Measurement of Wafer Temperatures in a Low-Pressure Chemical Vapor Deposition Furnace` (IEEE Trans. Semicond. Manuf. 6(1) 65, 1993) | 150장 장입 시 축·반경 웨이퍼 온도 |
| 4 | `Phenomenological and Elementary Reaction Analysis of Poly-crystalline Silicon CVD Process` (Shimizu, MRS 2002) | 6인치 상용 반응기 축·웨이퍼 안 분포 |
| 5 | `10.1016/0921-5107(93)90100-2` (Houf, Grcar, Breiland 1993) | 상용 다중 웨이퍼 반응기 성장 속도 |
| 6 | `Weerts de Croon Marin low-pressure chemical vapor deposition polycrystalline silicon nonuniform growth industrial-scale reactor` | 25 Pa, 900 K 산업 반응기 불균일 분석 |

Badgwell 1992년 텍사스대(오스틴) 박사논문에 1~3번 내용이 모두 들어 있을 가능성이 큽니다. `Badgwell dissertation University of Texas Austin 1992 LPCVD`로 ProQuest나 UT 저장소를 같이 찾아보세요.

## 2순위: 반응 속도 파라미터

| # | 검색어 | 뽑을 것 |
|---|---|---|
| 7 | `Jensen Graves Modeling and Analysis of Low Pressure CVD Reactors` (J. Electrochem. Soc. 130(9) 1950, 1983) — 유료 | 속도 상수·앞 인자, 모델 결과 그래프 (1단계 재현 대상) |
| 8 | `Brown Kamins An Analysis of LPCVD System Parameters for Polysilicon` (Solid State Technology 22(7) 51, 1979) — 유료, 구하기 어려울 수 있음 | 퍼니스 운전 변수와 증착 속도 |
| 9 | `10.1149/1.2054678` (Badgwell, Modeling the Wafer Temperature Profile) — 유료 | 웨이퍼 온도 모델 파라미터 |
| 10 | `osti 6154972` — 접근 방법 미확인 | H₂ 억제 속도식 파라미터 |

## 3순위: 무료로 바로 받을 수 있는 것

| # | 받는 곳 | 뽑을 것 |
|---|---|---|
| 11 | Gieske, McMullen, Donaghey 1977, LBL-6901: https://escholarship.org/uc/item/3mc2f1sx | 활성화 에너지 원문 쪽 번호, 튜브 치수, 실측 그래프 |
| 12 | Lin 1990, ERL M90/44: https://www2.eecs.berkeley.edu/Pubs/TechRpts/1990/ERL-90-44.pdf | 24회 실험 조건과 결과 표 (검증) |
| 13 | Shimizu, ECS 203 abstract 2042: https://www.electrochem.org/dl/ma/203/pdfs/2042.pdf | 550 °C, 100 Pa 축 방향 분포 그림 |
| 14 | SAND94-0033: https://www.osti.gov/biblio/10146724 | 표면 반응 파라미터 |
| 15 | SAND89-2090: https://www.osti.gov/biblio/5370171 | 표면 반응 식 검증 데이터 (퍼니스 아님) |
| 16 | Ravindra 1998, IEEE TSM 11(1) 30: 검색어 `Temperature-dependent emissivity of silicon-related materials and structures` (ResearchGate 저자 공개본) | 온도별 방사율 |

## 조사하면서 바로잡은 것

- Liao, Crowley, Kamins (MRS 1989)의 약 1.5 eV는 퍼니스가 아니라 **냉벽 급속 열처리 장치(RTP)** 값입니다. 교차 확인용으로 낮췄습니다.
- ERL-90-122 (Galewski)는 다결정이 아니라 **실리콘 에피택시** 논문입니다. 검증 데이터 후보에서 뺐습니다.
- Shimizu MRS 2002는 전구체 부착 확률을 실측에 맞춰 최적화했습니다. 그 값을 가져다 쓰면 같은 실측으로 검증할 수 없으므로, 이 논문은 검증 전용으로 둡니다.
