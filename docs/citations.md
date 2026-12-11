# 인용 기록

> 이 파일은 `python -m semifab.citations > docs/citations.md` 로 만든다. 손으로 고치지 말고 `data/` 를 고친 뒤 다시 만든다.

어느 출처에서 어떤 값을 가져왔고, 원문 어디에 있으며, 어디에 쓰는지 정리한 표입니다.

- 출처 49개 중 값을 가져온 출처 11개
- 파라미터 56개, 실측 표 3개 (원문 대조 완료 40개)
- 2차 인용 1개 (다른 문헌이 인용한 값을 가져온 것. 원 출처를 따로 적음)

쓰임새: `model_input` 엔진 입력, `validation` 검증, `scale_check` 규모 확인, `spec` 장치 사양, `literature_fit` 문헌 맞춤값(비교용), `reference` 참고(수치 없음)

## 값을 가져온 출처

### `berkeley_erl_90_44`

Lin (1990). Modeling and Characterization of Semiconductor Manufacturing Equipment: An Application to LPCVD Reactors. UC Berkeley ERL. `UCB/ERL M90/44`

- 접근: 무료
- 받는 방법: 무료: UC Berkeley EECS 기술보고서 (받아서 원문 대조 완료)
- 주소: https://www2.eecs.berkeley.edu/Pubs/TechRpts/1990/ERL-90-44.pdf
- 장치: production LPCVD furnace, undoped polysilicon

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `lin1990_boat_length` | boat_length | 30 | cm | 장치 사양 | ERL M90/44 인쇄 p.58 (PDF p68) | 예 |
| `lin1990_effective_deposition_area` | effective_deposition_area | 4777.8 | cm^2 | 문헌 맞춤값(비교용) | ERL M90/44 인쇄 p.58 (PDF p68) | 예 |
| `lin1990_final_activation_energy` | apparent_activation_energy | 30.18 | kcal/mol | 문헌 맞춤값(비교용) | ERL M90/44 식 (5.6) 아래, 인쇄 p.58 (PDF p68) | 예 |
| `lin1990_final_depletion_lambda` | depletion_parameter | 23.98 | 1/sccm | 문헌 맞춤값(비교용) | ERL M90/44 식 (5.6) 아래, 인쇄 p.58 (PDF p68) | 예 |
| `lin1990_final_ln_r0_intercept` | linearized_rate_model_intercept | 20.65 | ln(angstrom/min) | 문헌 맞춤값(비교용) | ERL M90/44 식 (5.5), 인쇄 p.58 (PDF p68) | 예 |
| `lin1990_final_prefactor` | arrhenius_prefactor | 9.29e+08 | angstrom/(min*mTorr^alpha) | 문헌 맞춤값(비교용) | ERL M90/44 식 (5.6) 아래, 인쇄 p.58 (PDF p68) | 예 |
| `lin1990_final_pressure_order` | apparent_pressure_order | 0.29 | 1 | 문헌 맞춤값(비교용) | ERL M90/44 식 (5.5)·(5.6) 아래, 인쇄 p.58 (PDF p68) | 예 |
| `lin1990_first_stage_ln_r0_intercept` | linearized_rate_model_intercept | 21.51 | ln(angstrom/min) | 문헌 맞춤값(비교용) | ERL M90/44 식 (5.3), 인쇄 p.53 (PDF p63) | 예 |
| `lin1990_gas_solid_conversion` | gas_solid_conversion_factor | 1.85e-05 | cm/angstrom | 문헌 맞춤값(비교용) | ERL M90/44 인쇄 p.58 (PDF p68) | 예 |
| `lin1990_prediction_error_1sigma` | model_prediction_error_1sigma | 0.027 | ln(angstrom/min) | 문헌 맞춤값(비교용) | ERL M90/44 인쇄 p.53 (PDF p63) | 예 |
| `lin1990_replication_error_1sigma` | replication_error_1sigma | 0.055 | ln(angstrom/min) | 검증 | ERL M90/44 인쇄 p.53 (PDF p63) | 예 |
| `lin1990_table5_1` | 실측 표 (24행) | run, pressure, temperature, sih4_flow, deposition_time, r0, ln_r0, rate_uniformity, stress, stress_uniformity | 열별 | 검증 | ERL M90/44 표 5.1, 인쇄 p.54 (PDF p64) | 예 |
| `lin1990_wafer_pitch` | wafer_spacing | 1.2 | cm | 장치 사양 | ERL M90/44 식 (5.6) 아래, 인쇄 p.58 (PDF p68) | 예 |

### `brooks_gf100_datasheet`

저자 미상 (연도 미상). (제목 확인 필요). Brooks Instrument. — 서지 미확인

- 접근: 무료
- 받는 방법: 제조사 웹 사양서

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `brooks_gf100_accuracy` | flow_accuracy | 0.15 | percent_of_setpoint | 장치 사양 | — | 아니오 |
| `brooks_gf100_response_time` | settling_time | 0.3–1 | s | 장치 사양 | — | 아니오 |

### `chemkin_surface_example`

저자 미상 (연도 미상). (제목 확인 필요). Ansys Chemkin. — 서지 미확인

- 접근: 무료
- 받는 방법: Ansys Chemkin 설치본 예제 폴더 (라이선스 필요)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_bulk_density` | mass_density | 2.33 | g/cm^3 | 엔진 입력 | — | 아니오 |
| `si_surface_site_density_chemkin` | surface_site_density | 1.66e-09 | mol/cm^2 | 엔진 입력 | — | 아니오 |

### `edwards_ih_datasheet`

저자 미상 (연도 미상). (제목 확인 필요). Edwards. — 서지 미확인

- 접근: 무료
- 받는 방법: 제조사 웹 사양서

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `edwards_ih160_speed` | pumping_speed | 165 | m^3/h | 장치 사양 | — | 아니오 |
| `edwards_ih160_ultimate_pressure` | ultimate_pressure | 0.0075 | Torr | 장치 사양 | — | 아니오 |
| `edwards_ih_series_speed_range` | pumping_speed | 80–1800 | m^3/h | 장치 사양 | — | 아니오 |

### `gatech_poly_recipe`

저자 미상 (연도 미상). (제목 확인 필요). Georgia Tech. — 서지 미확인

- 접근: 무료
- 받는 방법: Georgia Tech 클린룸 웹 페이지

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `gatech_poly_deposition_rate` | deposition_rate | 6–9 | nm/min | 규모 확인 | — | 아니오 |

### `gieske_1977`

Gieske, McMullen, Donaghey (1977). Low Pressure Chemical Vapor Deposition of Polysilicon. Lawrence Berkeley Laboratory. `LBL-6901`

- 접근: 무료
- 받는 방법: 무료: eScholarship (받아서 원문 대조 완료)
- 주소: https://escholarship.org/uc/item/3mc2f1sx
- 장치: hot-wall LPCVD tube (수평, 3인치 웨이퍼 150장)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `gieske1977_boat_length` | boat_length | 61 | cm | 장치 사양 | LBL-6901 p.-4- (PDF p7) | 예 |
| `gieske1977_fig7` | 실측 표 (12행) | temperature, p_sih4, wafer_number, deposition_rate | 열별 | 검증 | LBL-6901 그림 7, p.-12- (PDF p15); 본문 p.-6- (PDF p9) | 예 |
| `gieske1977_temperature_gradient_example` | axial_temperature_gradient | 0.328 | degC/cm | 장치 사양 | LBL-6901 p.-6- (PDF p9) | 예 |
| `gieske1977_tube_inner_diameter` | tube_inner_diameter | 101 | mm | 장치 사양 | LBL-6901 p.-4- (PDF p7), 실험 장치 | 예 |
| `gieske1977_tube_length` | tube_length | 183 | cm | 장치 사양 | LBL-6901 p.-4- (PDF p7), 실험 장치 | 예 |
| `gieske1977_wafer_capacity` | wafer_count | 150 | 1 | 장치 사양 | LBL-6901 p.-4- (PDF p7) | 예 |
| `gieske1977_wafer_diameter` | wafer_diameter | 7.62 | cm | 장치 사양 | LBL-6901 p.-4- (PDF p7); p.-6- (PDF p9) | 예 |
| `gieske1977_wafer_spacing_nominal` | wafer_spacing | 0.25 | cm | 장치 사양 | LBL-6901 p.-4- (PDF p7) | 예 |
| `gieske1977_within_wafer_rate_variation` | within_wafer_rate_variation_mean | 0.42 | percent | 검증 | LBL-6901 p.-6- (PDF p9) | 예 |
| `sih4_poly_ea_gieske1977` | apparent_activation_energy | 133000 | J/mol | 엔진 입력 | LBL-6901 초록 p.-1- (PDF p4); 결론 p.-7- (PDF p10); 식 (4) 지수 133.4 p.-6- (PDF p9) | 예 |
| `sih4_poly_ea_gieske1977_fig3_text` | apparent_activation_energy | 155000 | J/mol | 문헌 맞춤값(비교용) | LBL-6901 p.-5- (PDF p8), 그림 3 아래 본문 | 예 |
| `sih4_poly_rate_ea_gieske1977_eq4` | apparent_activation_energy | 133.4 | kJ/mol | 엔진 입력 | LBL-6901 식 (4) p.-6- (PDF p9) | 예 |
| `sih4_poly_rate_prefactor_gieske1977` | first_order_rate_prefactor | 4.3e+07 | nm/(s*Torr) | 엔진 입력 | LBL-6901 식 (4) p.-6- (PDF p9) | 예 |

### `liao_crowley_kamins_1989`

Liao, Crowley, Kamins (1989). Chemical Vapor Deposition of Polycrystalline Silicon in a Rapid Thermal Processor. MRS Proceedings.

- 접근: 유료
- 받는 방법: Cambridge Core MRS Online Proceedings 유료. 국내 대학 구독이 드물어 RISS·KISTI ScienceON 원문복사가 현실적
- 장치: cold-wall rapid thermal processor (furnace 아님)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `sih4_poly_ea_liao_kamins` | apparent_activation_energy | 1.5 | eV | 엔진 입력 | — | 아니오 |

### `mit_mtl_poly_recipe`

저자 미상 (연도 미상). (제목 확인 필요). MIT Microsystems Technology Laboratories. — 서지 미확인

- 접근: 무료
- 받는 방법: MIT MTL 웹 페이지

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `mit_mtl_poly_deposition_rate` | deposition_rate | 100 | angstrom/min | 규모 확인 | — | 아니오 |
| `mit_mtl_poly_nonuniformity` | thickness_nonuniformity_upper_bound | 1 | percent | 규모 확인 | — | 아니오 |

### `sandia_sand89_2090`

Breiland, Coltrin (1989). Si Deposition Rates in a Two-Dimensional CVD Reactor and Comparisons With Model Calculations. Sandia National Laboratories. `SAND89-2090; OSTI 5370171`

- 접근: 무료
- 받는 방법: 무료: OSTI (받아서 원문 대조 완료)
- 주소: https://www.osti.gov/biblio/5370171
- 장치: 2D-flow tubular CVD reactor, silane in helium (furnace 아님)
- 이 출처가 가리키는 출처: `buss_jap_1988`, `coltrin_kee_miller_1984`, `coltrin_kee_miller_1986`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si2h6_rsc_prefactor_sand89_eq2` | reactive_sticking_coefficient_prefactor | 0.537 | 1 | 문헌 맞춤값(비교용) | SAND89-2090 식 (2), 인쇄 p.14 | 예 |
| `si2h6_rsc_prefactor_sand89_eq4` | reactive_sticking_coefficient_prefactor | 2.72e+06 | 1 | 문헌 맞춤값(비교용) | SAND89-2090 식 (4), 인쇄 p.15 | 예 |
| `sih4_rsc_625c_lpcvd_buss_via_sand89` | reactive_sticking_coefficient | 5e-05 | 1 | 문헌 맞춤값(비교용) | SAND89-2090 인쇄 p.15 (PDF p14) (원 출처 `buss_jap_1988`) | 예 |
| `sih4_rsc_activation_temperature_sand89_eq1` | reactive_sticking_coefficient_activation_temperature | 9400 | K | 문헌 맞춤값(비교용) | SAND89-2090 식 (1), 인쇄 p.13 | 예 |
| `sih4_rsc_activation_temperature_sand89_eq3` | reactive_sticking_coefficient_activation_temperature | 20131 | K | 문헌 맞춤값(비교용) | SAND89-2090 식 (3), 인쇄 p.15 | 예 |
| `sih4_rsc_prefactor_sand89_eq1` | reactive_sticking_coefficient_prefactor | 0.0537 | 1 | 문헌 맞춤값(비교용) | SAND89-2090 식 (1), 인쇄 p.13 | 예 |
| `sih4_rsc_prefactor_sand89_eq3` | reactive_sticking_coefficient_prefactor | 272000 | 1 | 문헌 맞춤값(비교용) | SAND89-2090 식 (3), 인쇄 p.15 (PDF p14) | 예 |

### `seo_jsts_2026`

Seo, Lee, Baik, Lee (2026). Particle Reduction through Temperature Control in Furnace Equipment for LPCVD Process. Journal of Semiconductor Technology and Science 26(3), 203-211. `doi:10.5573/JSTS.2026.26.3.203`

- 접근: 무료
- 받는 방법: 무료: JSTS 웹 원문
- 주소: https://jsts.org/jsts/XmlViewer/f454930
- 장치: vertical LPCVD furnace, 12-inch (300 mm), poly-Si, 생산 장비

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `seo2026_boat_load_speed_applied` | boat_load_speed | 100 | mm/min | 규모 확인 | — | 아니오 |
| `seo2026_boat_load_speed_reference` | boat_load_speed | 1000 | mm/min | 규모 확인 | — | 아니오 |
| `seo2026_boat_top_cooler_than_center` | axial_temperature_difference_boat_top_to_center | 30–40 | K | 규모 확인 | — | 아니오 |
| `seo2026_edge_center_dT_bottom_wait0` | wafer_edge_to_center_temperature_difference | 12.8 | K | 규모 확인 | — | 아니오 |
| `seo2026_edge_center_dT_bottom_wait30` | wafer_edge_to_center_temperature_difference | 9.78 | K | 규모 확인 | — | 아니오 |
| `seo2026_edge_center_dT_center_wait0` | wafer_edge_to_center_temperature_difference | 13.72 | K | 규모 확인 | — | 아니오 |
| `seo2026_edge_center_dT_top_wait0` | wafer_edge_to_center_temperature_difference | 15.55 | K | 규모 확인 | — | 아니오 |
| `seo2026_edge_center_dT_top_wait30` | wafer_edge_to_center_temperature_difference | 11.08 | K | 규모 확인 | — | 아니오 |

### `shimizu_ecs_203_2042`

Shimizu, Ogino, Sugiyama, Shimogaki (연도 미상). Predictive Model Extraction from Commercial Scale Poly-Silicon LPCVD Reactor. ECS Meeting Abstracts, 203rd meeting, abstract 2042.

- 접근: 무료
- 받는 방법: 무료: electrochem.org 학회 초록 (받아서 원문 대조 완료)
- 주소: https://www.electrochem.org/dl/ma/203/pdfs/2042.pdf
- 장치: commercial vertical (longitudinal) LPCVD reactor, gas fed from bottom, 6-inch wafers
- 이 출처가 가리키는 출처: `ho_1994_jpc`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `shimizu_ecs203_fig1` | 실측 표 (20행) | radial_position, relative_thickness | 열별 | 검증 | ECS 203 abstract 2042, 그림 1 (그림 2 의 Measured 점과 같은 데이터) | 예 |
| `shimizu_n2_flow` | gas_flow | 200 | sccm | 장치 사양 | ECS 203 abstract 2042, 그림 3·4 안 표기 | 예 |
| `shimizu_sih4_flow` | gas_flow | 1000 | sccm | 장치 사양 | ECS 203 abstract 2042, 그림 3·4 안 표기 | 예 |
| `shimizu_wafer_spacing` | wafer_spacing | 4.1 | mm | 장치 사양 | ECS 203 abstract 2042, 본문 2단락 | 예 |
| `si2h6_sticking_shimizu_fit` | sticking_probability | 0.0007 | 1 | 문헌 맞춤값(비교용) | ECS 203 abstract 2042, 본문 3·5단락 | 예 |
| `sih2_sticking_shimizu_fit` | sticking_probability | 0.05 | 1 | 문헌 맞춤값(비교용) | ECS 203 abstract 2042, 본문 3·5단락 | 예 |
| `sih4_sticking_shimizu_fit` | sticking_probability | 1e-06 | 1 | 문헌 맞춤값(비교용) | ECS 203 abstract 2042, 본문 3단락 | 예 |

## 아직 값을 가져오지 않은 출처

| 출처 | 서지 | 접근 | 받는 방법 | 쓸 예정 |
|---|---|---|---|---|
| `badgwell_acc_1991` | Badgwell, Edgar, Trachtenberg, Elliott (1991). Development of an Improved Fundamental Model for the Multiwafer LPCVD Reactor. Proceedings of the 1991 American Control Conference, 2858-2865. | 유료 | IEEE Xplore (American Control Conference 학회지는 IEEE Xplore 수록). 건국대 IEL 로 받을 가능성 높음 | 검증 |
| `badgwell_edgar_trachtenberg_aiche` | Badgwell, Edgar, Trachtenberg (1992). Modeling and Scale-up of Multiwafer LPCVD Reactors. AIChE Journal. `doi:10.1002/aic.690380613` | 유료 | Wiley Online Library (AIChE Journal 1992). 건국대 Wiley 구독에 1992년 백파일이 들어 있는지 확인. 없으면 원문복사 | 검증 |
| `badgwell_ieee_tsm_1993` | Badgwell, Edgar, Trachtenberg, Yetter, Elliott, Anderson (1993). In Situ Measurement of Wafer Temperatures in a Low-Pressure Chemical Vapor Deposition Furnace. IEEE Transactions on Semiconductor Manufacturing 6(1), 65-71. `doi:10.1109/66.210659` | 유료 | IEEE Xplore. 국내 대학 대부분 IEL(1988년 이후 원문) 구독 → 건국대 도서관 → 학술DB → IEEE Xplore 에서 DOI 로 검색. 가장 받기 쉬운 유료 논문 | 검증 |
| `badgwell_jes_1992` | Badgwell, Edgar, Trachtenberg, Elliott (1992). Experimental Verification of a Fundamental Model for Multiwafer Low-Pressure Chemical Vapor Deposition of Polysilicon. Journal of the Electrochemical Society 139(2), 524-532. | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 검증 |
| `badgwell_jes_wafer_temperature` | Badgwell, Trachtenberg, Edgar (1994). Modeling the Wafer Temperature Profile in a Multiwafer LPCVD Furnace. Journal of the Electrochemical Society 141(1), 161-172. `doi:10.1149/1.2054678` | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `badgwell_phd_1992` | Badgwell (1992). (제목 확인 필요). University of Texas at Austin (PhD). — 서지 미확인 | 유료 | ProQuest Dissertations. RISS → 해외학위논문(해외박사) 메뉴에서 'Badgwell' 검색 (KERIS 공동 구매분이면 회원 기관 무료). 없으면 건국대 ProQuest 구독 확인 | 검증 |
| `berkeley_erl_90_122` | Galewski (1990). Hot-Wall Silicon Epitaxy. UC Berkeley ERL. `UCB/ERL M90/122` | 무료 | 무료: UC Berkeley EECS 기술보고서 | 엔진 입력 |
| `brown_kamins_1979` | Brown, Kamins (1979). An Analysis of LPCVD System Parameters for Polysilicon, Silicon Nitride and Silicon Dioxide Deposition. Solid State Technology 22(7), 51-58. — 서지 미확인 | 유료 | 잡지(Solid State Technology) 1979. 국내 소장 드묾 → RISS 해외 원문복사 또는 KISTI ScienceON 원문복사 신청 | 엔진 입력 |
| `buss_jap_1988` | Buss, Ho, Breiland, Coltrin (1988). Reactive Sticking Coefficients for Silane and Disilane on Polycrystalline Silicon. Journal of Applied Physics 63(8), 2808-2819. | 유료 | AIP Publishing (J. Appl. Phys.). 건국대 AIP 구독과 1988년 백파일 포함 여부 확인. 안 되면 원문복사 | 엔진 입력 |
| `buss_osti_6014713` | Buss, Ho, Breiland, Coltrin (연도 미상). Reactive Sticking Coefficients of Silane on Silicon. Sandia National Laboratories (학회 발표 원고). `OSTI 6014713` | 무료 | 무료: OSTI 서지 페이지의 'Full Text' 버튼 (스캔본일 수 있음) | 엔진 입력 |
| `coltrin_kee_evans_1989` | Coltrin, Kee, Evans (1989). A Mathematical Model of the Fluid Mechanics and Gas-Phase Chemistry in a Rotating Disk Chemical Vapor Deposition Reactor. Journal of the Electrochemical Society 136, 819-829. — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `coltrin_kee_miller_1984` | Coltrin, Kee, Miller (1984). (제목 확인 필요). Journal of the Electrochemical Society 131, 425. — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `coltrin_kee_miller_1986` | Coltrin, Kee, Miller (1986). (제목 확인 필요). Journal of the Electrochemical Society 133, 1206. — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `coronell_jensen_1992` | Coronell, Jensen (1992). Analysis of Transition Regime Flows in Low Pressure Chemical Vapor Deposition Reactors Using the Direct Simulation Monte Carlo Method. Journal of the Electrochemical Society 139(8), 2264-2273. `doi:10.1149/1.2221213` | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 문헌 맞춤값(비교용) |
| `coronell_jensen_1994` | Coronell, Jensen (1994). Monte Carlo Study of Radiation Heat Transfer in the Multiwafer LPCVD Reactor. Journal of the Electrochemical Society 141(2). — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 문헌 맞춤값(비교용) |
| `coronell_mit_1993` | Coronell (1993). Simulation and Analysis of Rarefied Gas Flows in Chemical Vapor Deposition Processes. MIT, Department of Chemical Engineering (PhD). `hdl:1721.1/12493` | 무료 | 무료: MIT DSpace (스캔본 PDF). 링크가 안 열리면 RISS 해외학위논문에서 'Coronell' 검색 | 문헌 맞춤값(비교용) |
| `duverneuil_couderc_1992` | Duverneuil, Couderc (1992). Two-Dimensional Modeling of Low Pressure Chemical Vapor Deposition Hot Wall Tubular Reactors. Journal of the Electrochemical Society 139(1). — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 문헌 맞춤값(비교용) |
| `girshick_jes_1999` | Girshick, Swihart (1999). (제목 확인 필요). Journal of the Electrochemical Society. — 서지 미확인 | 무료 | 무료: 공저자(Swihart, 버펄로대) 홈페이지 공개 재인쇄본 | 엔진 입력 |
| `heo_snu_ms_lpcvd` | Heo (연도 미상). Multiwafer LPCVD에 대한 박막 증착 모델링. 서울대학교 대학원 기계공학과 (석사, 지도교수 최만수). `hdl:10371/51755` — 서지 미확인 | 확인 필요 | RISS 학위논문에서 제목 검색 → '원문보기' | 문헌 맞춤값(비교용) |
| `ho_1994_jpc` | Ho (1994). (제목 확인 필요). Journal of Physical Chemistry 98, 10138. — 서지 미확인 | 유료 | ACS Publications. 건국대 ACS 구독(화학 분야라 구독 가능성 높음)과 1994년 백파일 포함 여부 확인 | 엔진 입력 |
| `houf_grcar_breiland_1993` | Houf, Grcar, Breiland (1993). A Model for Low Pressure Chemical Vapor Deposition in a Hot-Wall Tubular Reactor. Materials Science and Engineering B 17, 163-171. `doi:10.1016/0921-5107(93)90100-2` | 유료 | ScienceDirect (Materials Science and Engineering B 1993). 국내 대학 ScienceDirect 구독은 보통 1995년 이후라 1993년은 백파일 구매 여부에 달림. 안 되면 RISS·ScienceON 원문복사 | 검증 |
| `jensen_graves_1983` | Jensen, Graves (1983). Modeling and Analysis of Low Pressure CVD Reactors. Journal of the Electrochemical Society 130(9), 1950-1957. | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `kaist_poly_growth_mechanism` | 저자 미상 (연도 미상). Growth Mechanism of Polycrystalline Silicon Using Silane Gases by LPCVD (사일렌 가스를 사용하여 저압화학증착법으로 증착한 다결정 실리콘의 성장에 관한 연구). KAIST. `hdl:10203/47223` — 서지 미확인 | 확인 필요 | RISS 학위논문에서 제목 검색. KAIST DSpace 에는 파일이 없음 | 검증 |
| `kleijn_thesis_1991` | Kleijn (1991). Transport Phenomena in Chemical Vapor Deposition Reactors. Delft University of Technology (PhD). | 확인 필요 | TU Delft repository 에서 제목 검색 (오래된 학위논문은 스캔본이 공개된 경우가 많음) | 참고(수치 없음) |
| `nist_janaf_sih4` | 저자 미상 (연도 미상). (제목 확인 필요). NIST-JANAF Thermochemical Tables. `H-093` — 서지 미확인 | 무료 | 무료: NIST-JANAF 웹 표 | 엔진 입력 |
| `park_choi_cho_ksme_2000` | Park, Choi, Cho (2000). 저압 증기 화합물 증착 공정에서 복사열전달 및 물질전달 해석 (Analysis of Radiative Heat Transfer and Mass Transfer During Multi-Wafer Low Pressure Chemical Vapor Deposition Process). 대한기계학회논문집 B 24(1), 9-20. `doi:10.22634/KSME-B.2000.24.1.9` | 무료 | 무료: 코리아사이언스 논문 페이지의 PDF 버튼 (이 작업 공간에서는 사이트가 막혀 직접 못 받음) | 문헌 맞춤값(비교용) |
| `park_snu_phd_1997` | Park (1997). 실리콘계 박막제조 공정에서 열 및 물질전달과 입자역학에 관한 연구. 서울대학교 대학원 (박사, 지도교수 최만수). `hdl:10371/51868` | 확인 필요 | RISS 학위논문에서 제목 검색 → '원문보기'. S-Space 에는 파일이 없을 수 있음 | 문헌 맞춤값(비교용) |
| `ravindra_1998_emissivity` | Ravindra, Abedrabbo, Chen, Tong, Nanda, Speranza (1998). Temperature-Dependent Emissivity of Silicon-Related Materials and Structures. IEEE Transactions on Semiconductor Manufacturing 11(1), 30-39. `doi:10.1109/66.661282` | 무료 | IEEE Xplore (건국대 IEL) 또는 ResearchGate 저자 공개본 | 엔진 입력 |
| `ravindra_2001_emissivity` | Ravindra, Sopori, Gokce, Cheng, Shenoy, Jin, Abedrabbo, Chen, Zhang (2001). Emissivity Measurements and Modeling of Silicon-Related Materials: An Overview. International Journal of Thermophysics 22(5), 1593-1611. `doi:10.1023/A:1012869710173` | 유료 | Springer (Int. J. Thermophysics). 건국대 SpringerLink 구독 확인 | 엔진 입력 |
| `roenigk_jensen_1985` | Roenigk, Jensen (1985). Analysis of Multicomponent LPCVD Processes. Journal of the Electrochemical Society 132(2), 448-454. `doi:10.1149/1.2113863` — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `sandia_sand94_0033` | Creighton, Coltrin (1994). Heterogeneous Reaction Mechanisms and Kinetics Relevant to the CVD of Semiconductor Materials. Sandia National Laboratories. `SAND94-0033; OSTI 10146724` | 무료 | 무료: OSTI (받아서 원문 대조 완료) | 참고(수치 없음) |
| `shimizu_mrs_2002` | Shimizu, Ogino, Sugiyama, Koshi, Shimogaki (2002). Phenomenological and Elementary Reaction Analysis of Poly-crystalline Silicon CVD Process. MRS Proceedings. | 유료 | Cambridge Core MRS Online Proceedings 유료 → 원문복사가 현실적 | 검증 |
| `snu_1996_sih4_decomposition` | 저자 미상 (1996). Si 및 BST 박막 제조를 위한 화학 증착 공정에서 반응물의 분해 특성에 관한 연구. 서울대학교 대학원 (박사, 지도교수 문상흡). `hdl:10371/59490` — 서지 미확인 | 확인 필요 | RISS 학위논문에서 제목 검색 → '원문보기' | 엔진 입력 |
| `twente_osti_6154972` | 저자 미상 (연도 미상). Extraction of Kinetic Parameters for the Chemical Vapor Deposition of Polycrystalline Silicon at Medium and Low Pressures. Journal of the Electrochemical Society. `OSTI 6154972` — 서지 미확인 | 확인 필요 | OSTI 서지 페이지만 공개. 본문은 JES 유료 → IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `weerts_ces_1996` | Weerts, de Croon, Marin (1996). Low Pressure Chemical Vapour Deposition of Polycrystalline Silicon: Validation and Assessment of Reactor Models. Chemical Engineering Science 51(10), 2109-2118. `doi:10.1016/0009-2509(96)00068-1` | 유료 | ScienceDirect (Chem. Eng. Sci. 1996). 국내 대학 ScienceDirect 구독 범위(보통 1995년 이후)에 들어갈 가능성이 높음 | 검증 |
| `weerts_decroon_marin` | Weerts, de Croon, Marin (1997). Low-Pressure Chemical Vapor Deposition of Polycrystalline Silicon: Analysis of Nonuniform Growth in an Industrial-Scale Reactor. Journal of the Electrochemical Society 144(9), 3213-3221. | 무료 | TU/e 연구 포털(research.tue.nl)에 공개본 다운로드 기록이 있음 → 논문 페이지에서 PDF 받기. 없으면 IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 검증 |
| `weerts_idis_report_1995` | Weerts, de Wild, de Croon (1995). Polysilicon Deposition, LPCVD Reactor Modelling and Design: Final Report of the Interreg-IDIS Programme. Eindhoven University of Technology, Chemische Reactor Technologie. | 확인 필요 | TU/e 포털에 PDF 없음. 필요하면 TU/e 도서관에 문의 | 참고(수치 없음) |
| `weerts_kinetics` | Weerts, de Croon, Marin (연도 미상). (제목 확인 필요). Journal of the Electrochemical Society (추정, 확인 필요). — 서지 미확인 | 유료 | 제목·권호 확인 후 받기. scite 저자 페이지 초록만 확인함 | 엔진 입력 |

## 2차 인용

| id | 가져온 곳 | 원 출처 | 원 출처 접근 |
|---|---|---|---|
| `sih4_rsc_625c_lpcvd_buss_via_sand89` | `sandia_sand89_2090` | `buss_jap_1988` | 유료 |
