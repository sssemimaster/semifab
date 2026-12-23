# 인용 기록

> 이 파일은 `python -m semifab.citations > docs/citations.md` 로 만든다. 손으로 고치지 말고 `data/` 를 고친 뒤 다시 만든다.

어느 출처에서 어떤 값을 가져왔고, 원문 어디에 있으며, 어디에 쓰는지 정리한 표입니다.

- 출처 251개 중 값을 가져온 출처 105개
- 파라미터 554개, 실측 표 67개 (원문 대조 완료 452개)
- 2차 인용 74개 (다른 문헌이 인용한 값을 가져온 것. 원 출처를 따로 적음)

쓰임새: `model_input` 엔진 입력, `validation` 검증, `scale_check` 규모 확인, `spec` 장치 사양, `literature_fit` 문헌 맞춤값(비교용), `reference` 참고(수치 없음)

## 값을 가져온 출처

### `agarwal_1971_si_emissivity`

Agarwal, Tata, Jain, Borle (1971). Total emissivity of silicon at high temperatures. J. Phys. D (1971). — 서지 미확인

- 접근: 유료
- 받는 방법: 초록 무료. 원문은 IOP 구독 확인

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_total_emissivity_range_agarwal` | total_emissivity | 0.42–0.78 | 1 | 규모 확인 | 초록 | 아니오 |

### `aiga_050_08_silane`

저자 미상 (2008). Storage and handling of silane and silane mixtures (AIGA 050/08). AIGA. — 서지 미확인

- 접근: 무료
- 받는 방법: AIGA 공개 문서 050/08

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `aiga_silane_alarm_level` | gas_alarm_level | 5 | ppm | 장치 사양 | — | 아니오 |

### `airliquide_gas_encyclopedia_silane`

저자 미상 (연도 미상). Gas Encyclopedia — Silane. Air Liquide.

- 접근: 무료
- 받는 방법: 무료 웹 페이지
- 주소: https://encyclopedia.airliquide.com/silane

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `sih4_critical_temperature_airliquide` | critical_temperature | -3.45 | degC | 규모 확인 | Air Liquide Gas Encyclopedia, Silane, Critical point (48.4 bar) | 아니오 |
| `sih4_lower_flammability_limit` | lower_flammability_limit | 1.4 | percent | 장치 사양 | Air Liquide Gas Encyclopedia, Silane, Safety (NFPA 325, IEC 80079-20-1) | 아니오 |
| `sih4_thermal_conductivity_0c_airliquide` | thermal_conductivity | 20.345 | mW/(m*K) | 규모 확인 | Air Liquide Gas Encyclopedia, Silane, Gas phase | 아니오 |
| `sih4_viscosity_0c_airliquide` | dynamic_viscosity | 1.0704e-05 | Pa*s | 규모 확인 | Air Liquide Gas Encyclopedia, Silane, Gas phase (1.0704E-4 Po) | 아니오 |

### `ansys_chemkin_lpcvd_sample`

저자 미상 (2026). Chemkin CVD Manual, ch. 5 LPCVD Thermal Analyzer sample and ch. 6 LPCVD Furnace Model sample (lpcvd_furnace__poly_si_deposition). Ansys public help (ansyshelp.ansys.com, v261).

- 접근: 무료
- 받는 방법: 무료: Ansys 공개 도움말. 5.1, 5.2, 6.1, 6.2 절
- 주소: https://ansyshelp.ansys.com/public/views/secured/corp/v261/en/chemkin_cvd/pgfId-1037966.html

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `chemkin_sample_pressure` | pressure | 0.325 | Torr | 규모 확인 | Chemkin CVD Manual 6.1 Model Input | 아니오 |
| `chemkin_sample_reactor_length` | reactor_length | 228.6 | cm | 규모 확인 | Chemkin CVD Manual 5.1 / 6.1 Model Input | 아니오 |
| `chemkin_sample_si_incorporation` | silicon_utilization | 16.395 | percent | 규모 확인 | Chemkin CVD Manual 6.2 Model Results | 아니오 |
| `chemkin_sample_wafer_count` | wafer_count | 150 | 1 | 규모 확인 | Chemkin CVD Manual 6.1 Model Input | 아니오 |
| `chemkin_sample_wafer_spacing` | wafer_spacing | 0.47919 | cm | 규모 확인 | Chemkin CVD Manual 6.1 Model Input | 아니오 |

### `ansys_chemkin_tran_dat`

저자 미상 (2025). Chemkin Input Manual, Table 5.1: Species in Transport Database (tran.dat). Ansys Help (Chemkin 2025 R1).

- 접근: 무료
- 받는 방법: 무료 공개 도움말 페이지
- 주소: https://ansyshelp.ansys.com/public/Views/Secured/corp/v251/en/chemkin_in/marker-1084831.html

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `h2_lj_epsilon_chemkin` | lennard_jones_epsilon_over_k | 38 | K | 규모 확인 | Chemkin Input Manual 표 5.1 | 아니오 |
| `h2_lj_sigma_chemkin` | lennard_jones_sigma | 2.92 | angstrom | 규모 확인 | Chemkin Input Manual 표 5.1 | 아니오 |
| `h2sisih2_lj_epsilon_chemkin` | lennard_jones_epsilon_over_k | 312.6 | K | 엔진 입력 | Chemkin Input Manual 표 5.1 | 아니오 |
| `h2sisih2_lj_sigma_chemkin` | lennard_jones_sigma | 4.601 | angstrom | 엔진 입력 | Chemkin Input Manual 표 5.1 | 아니오 |
| `h3sisih_lj_epsilon_chemkin` | lennard_jones_epsilon_over_k | 312.6 | K | 엔진 입력 | Chemkin Input Manual 표 5.1 | 아니오 |
| `h3sisih_lj_sigma_chemkin` | lennard_jones_sigma | 4.601 | angstrom | 엔진 입력 | Chemkin Input Manual 표 5.1 | 아니오 |
| `si2h6_lj_epsilon_chemkin` | lennard_jones_epsilon_over_k | 301.3 | K | 엔진 입력 | Chemkin Input Manual 표 5.1 | 아니오 |
| `si2h6_lj_sigma_chemkin` | lennard_jones_sigma | 4.828 | angstrom | 엔진 입력 | Chemkin Input Manual 표 5.1 | 아니오 |
| `sih2_lj_epsilon_chemkin` | lennard_jones_epsilon_over_k | 133.1 | K | 엔진 입력 | Chemkin Input Manual 표 5.1 | 아니오 |
| `sih2_lj_sigma_chemkin` | lennard_jones_sigma | 3.803 | angstrom | 엔진 입력 | Chemkin Input Manual 표 5.1 | 아니오 |
| `sih4_lj_epsilon_chemkin` | lennard_jones_epsilon_over_k | 207.6 | K | 규모 확인 | Chemkin Input Manual 표 5.1 | 아니오 |
| `sih4_lj_sigma_chemkin` | lennard_jones_sigma | 4.084 | angstrom | 규모 확인 | Chemkin Input Manual 표 5.1 | 아니오 |

### `asm_sonora_product_page`

저자 미상 (연도 미상). SONORA 300 mm batch vertical furnace. ASM International.

- 접근: 무료
- 받는 방법: 무료 웹 페이지
- 주소: https://www.asm.com/our-technology-products/vertical-furnace/sonora

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `asm_sonora_max_batch_300mm` | wafer_count | 150 | 1 | 규모 확인 | ASM SONORA 제품 페이지 Major features | 아니오 |

### `badgwell_edgar_trachtenberg_aiche`

Badgwell, Edgar, Trachtenberg (1992). Modeling and Scale-up of Multiwafer LPCVD Reactors. AIChE Journal. `doi:10.1002/aic.690380613`

- 접근: 유료
- 받는 방법: Wiley Online Library (AIChE Journal 1992). 건국대 Wiley 구독에 1992년 백파일이 들어 있는지 확인. 없으면 원문복사
- 장치: two industrial-scale polysilicon reactors (SEMATECH 등)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `aiche1992_fn2d_first_wafer_position` | wafer_position | 0.786 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_fn2d_last_wafer_position` | wafer_position | 1.5 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_boat_to_tube_area_ratio` | area_ratio | 0.0767 | 1 | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_fig10` | 실측 표 (16행) | boat_position, nonuniformity_mean_of_visible_markers, nonuniformity_min_marker, nonuniformity_max_marker, n_markers_read | 열별 | 검증 | AIChE J. 38(6) 그림 10, p.934 (PDF p9); 조건 표 2·본문 | 예 |
| `aiche1992_ut_fig9` | 실측 표 (16행) | boat_position, growth_rate_mean_of_visible_markers, growth_rate_min_marker, growth_rate_max_marker, n_markers_read | 열별 | 검증 | AIChE J. 38(6) 그림 9, p.933 (PDF p8); 조건 표 2·본문 | 예 |
| `aiche1992_ut_first_wafer_position` | wafer_position | 0.466 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_last_wafer_position` | wafer_position | 0.703 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_profile_tc1_position` | thermocouple_position | 0.33 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_profile_tc2_position` | thermocouple_position | 0.483 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_profile_tc3_position` | thermocouple_position | 0.635 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_reactor_length` | reactor_length | 1.17 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_tube_inner_radius` | tube_inner_radius | 0.075 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_wafer_radius` | wafer_radius | 0.05 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |
| `aiche1992_ut_wafer_spacing` | wafer_spacing | 0.00483 | m | 장치 사양 | AIChE J. 38(6) 표 4, p.933 (PDF p8, 이미지로 확인) | 예 |

### `badgwell_ieee_tsm_1993`

Badgwell, Edgar, Trachtenberg, Yetter, Elliott, Anderson (1993). In Situ Measurement of Wafer Temperatures in a Low-Pressure Chemical Vapor Deposition Furnace. IEEE Transactions on Semiconductor Manufacturing 6(1), 65-71. `doi:10.1109/66.210659`

- 접근: 유료
- 받는 방법: IEEE Xplore. 국내 대학 대부분 IEL(1988년 이후 원문) 구독 → 건국대 도서관 → 학술DB → IEEE Xplore 에서 DOI 로 검색. 가장 받기 쉬운 유료 논문
- 장치: multiwafer LPCVD furnace, 150-wafer load
- 이 출처가 가리키는 출처: `badgwell_jes_1992`, `jensen_graves_1983`, `roenigk_jensen_1985`, `badgwell_acc_1991`, `svehla_nasa_tr_r132`
- 이 출처를 인용한 곳: `badgwell_jes_wafer_temperature`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `badgwell1993_boat_to_tube_area_ratio` | area_ratio | 0.0732 | 1 | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_fig12` | 실측 표 (30행) | boat_position, growth_rate | 열별 | 검증 | IEEE TSM 6(1) 그림 12, p.69 (PDF p5); 조건 p.69 본문 | 예 |
| `badgwell1993_fig13` | 실측 표 (30행) | boat_position, thickness_nonuniformity | 열별 | 검증 | IEEE TSM 6(1) 그림 13, p.70 (PDF p6) | 예 |
| `badgwell1993_first_wafer_position` | wafer_position | 0.744 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_injector1_position` | injector_position | 1.14 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_injector2_position` | injector_position | 1.36 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_last_wafer_position` | wafer_position | 1.47 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_liner_inner_radius` | liner_inner_radius | 0.145 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_profile_tc1_position` | thermocouple_position | 0.572 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_profile_tc2_position` | thermocouple_position | 0.793 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_profile_tc3_position` | thermocouple_position | 1.13 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_profile_tc4_position` | thermocouple_position | 1.51 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_profile_tc5_position` | thermocouple_position | 1.61 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_reactor_length` | reactor_length | 2.286 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_table3` | 실측 표 (11행) | wafer_position, tc1, tc2, tc3, tc4, tc5, tc6, tc7, tc8, tc9 | 열별 | 검증 | IEEE TSM 6(1) 표 III, p.68 (PDF p4); 조건은 p.66-67 본문 | 예 |
| `badgwell1993_tube_inner_radius` | tube_inner_radius | 0.16 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_wafer_radius` | wafer_radius | 0.075 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_wafer_spacing` | wafer_spacing | 0.00479 | m | 장치 사양 | IEEE TSM 6(1) 표 I, p.66 (PDF p2) | 예 |
| `badgwell1993_wafer_tc_absolute_accuracy` | temperature_accuracy | 1.5 | degC | 장치 사양 | IEEE TSM 6(1) p.68 본문 (PDF p4) | 예 |
| `badgwell1993_wafer_tc_relative_accuracy` | temperature_accuracy | 0.2 | degC | 장치 사양 | IEEE TSM 6(1) p.68 본문 (PDF p4) | 예 |
| `h2_thermal_conductivity_badgwell` | thermal_conductivity | 0.00094 | cal/(cm*s*K) | 규모 확인 | IEEE TSM 6(1) p.69 본문 (PDF p5) (원 출처 `svehla_nasa_tr_r132`) | 예 |
| `n2_thermal_conductivity_badgwell` | thermal_conductivity | 0.00015 | cal/(cm*s*K) | 규모 확인 | IEEE TSM 6(1) p.69 본문 (PDF p5) (원 출처 `svehla_nasa_tr_r132`) | 예 |
| `sih4_thermal_conductivity_badgwell` | thermal_conductivity | 0.0002 | cal/(cm*s*K) | 규모 확인 | IEEE TSM 6(1) p.69 본문 (PDF p5) (원 출처 `svehla_nasa_tr_r132`) | 예 |

### `badgwell_jes_1992`

Badgwell, Edgar, Trachtenberg, Elliott (1992). Experimental Verification of a Fundamental Model for Multiwafer Low-Pressure Chemical Vapor Deposition of Polysilicon. Journal of the Electrochemical Society 139(2), 524-532.

- 접근: 유료
- 받는 방법: IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차
- 장치: industrial hot-wall multiwafer furnace (SEMATECH)
- 이 출처를 인용한 곳: `badgwell_ieee_tsm_1993`, `badgwell_jes_wafer_temperature`, `park_choi_cho_ksme_2000`, `park_choi_cho_ksme_2000 (sih4_surface_k1_badgwell)`, `park_choi_cho_ksme_2000 (sih4_surface_k2_badgwell)`, `park_choi_cho_ksme_2000 (sih4_surface_k3_badgwell)`, `sandia_sand94_0033`, `weerts_ces_1996`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `badgwell1992_jes_table4` | 실측 표 (28행) | run, temperature_setpoint, sih4_mole_fraction, total_inlet_flow, pressure, wafer_1, wafer_13, wafer_26, wafer_51, wafer_76, wafer_101, wafer_126, wafer_138, wafer_150 | 열별 | 검증 | J. Electrochem. Soc. 139(2) 표 IV, p.527 (PDF p4, 이미지로 확인); 조건 표 I·II p.526-527 | 예 |
| `badgwell1992_jes_table5` | 실측 표 (28행) | run, temperature_setpoint, sih4_mole_fraction, total_inlet_flow, pressure, wafer_1, wafer_13, wafer_26, wafer_51, wafer_76, wafer_101, wafer_126, wafer_138, wafer_150 | 열별 | 검증 | J. Electrochem. Soc. 139(2) 표 V, p.528 (PDF p5, 이미지로 확인); 조건 표 I·II p.526-527 | 예 |
| `badgwell1992_jes_table6` | 실측 표 (16행) | wafer, run1, run2, run3 | 열별 | 검증 | J. Electrochem. Soc. 139(2) 표 VI, p.529 (PDF p6, 이미지로 확인) | 예 |
| `badgwell1992_jes_table7` | 실측 표 (16행) | wafer, run1, run2, run3 | 열별 | 검증 | J. Electrochem. Soc. 139(2) 표 VII, p.530 (PDF p7, 이미지로 확인) | 예 |
| `badgwell_jes1992_k1_isothermal` | arrhenius_prefactor | 3.7e+08 | mol/(m^2*s*atm) | 문헌 맞춤값(비교용) | J. Electrochem. Soc. 139(2) 표 VIII, p.530 (PDF p7, 이미지로 확인) | 예 |
| `badgwell_jes1992_k1_thermal` | arrhenius_prefactor | 2e+09 | mol/(m^2*s*atm) | 문헌 맞춤값(비교용) | J. Electrochem. Soc. 139(2) 표 IX, p.530 (PDF p7, 이미지로 확인) | 예 |
| `badgwell_jes1992_k2_isothermal` | h2_inhibition_constant | 41 | atm^-0.5 | 문헌 맞춤값(비교용) | J. Electrochem. Soc. 139(2) 표 VIII, p.530 (PDF p7, 이미지로 확인) | 예 |
| `badgwell_jes1992_k2_thermal` | h2_inhibition_constant | 370 | atm^-0.5 | 문헌 맞춤값(비교용) | J. Electrochem. Soc. 139(2) 표 IX, p.530 (PDF p7, 이미지로 확인) | 예 |
| `badgwell_jes1992_k3_isothermal` | sih4_inhibition_constant | 15000 | 1/atm | 문헌 맞춤값(비교용) | J. Electrochem. Soc. 139(2) 표 VIII, p.530 (PDF p7, 이미지로 확인) | 예 |
| `badgwell_jes1992_k3_thermal` | sih4_inhibition_constant | 110000 | 1/atm | 문헌 맞춤값(비교용) | J. Electrochem. Soc. 139(2) 표 IX, p.530 (PDF p7, 이미지로 확인) | 예 |
| `badgwell_jes1992_thermal_a1` | axial_end_temperature_drop_coefficient | 240 | K | 문헌 맞춤값(비교용) | J. Electrochem. Soc. 139(2) 표 IX와 식 [2], p.525·530 | 예 |
| `badgwell_jes1992_thermal_b0` | wafer_center_edge_temperature_drop_mid_load | 1.1 | K | 문헌 맞춤값(비교용) | J. Electrochem. Soc. 139(2) 표 IX와 식 [3]-[4], p.525·530 | 예 |
| `badgwell_jes1992_thermal_b1` | wafer_center_edge_temperature_drop_end_coefficient | 3900 | K | 문헌 맞춤값(비교용) | J. Electrochem. Soc. 139(2) 표 IX와 식 [4], p.525·530 | 예 |
| `jes1992_sematech_first_wafer_position` | wafer_position | 0.744 | m | 장치 사양 | J. Electrochem. Soc. 139(2) 표 III, p.527 (PDF p4, 이미지로 확인) | 예 |
| `jes1992_sematech_last_wafer_position` | wafer_position | 1.47 | m | 장치 사양 | J. Electrochem. Soc. 139(2) 표 III, p.527 (PDF p4, 이미지로 확인) | 예 |
| `jes1992_ut_reactor_length` | reactor_length | 1.186 | m | 장치 사양 | J. Electrochem. Soc. 139(2) 표 III, p.527 (PDF p4, 이미지로 확인) | 예 |

### `berkeley_erl_90_44`

Lin (1990). Modeling and Characterization of Semiconductor Manufacturing Equipment: An Application to LPCVD Reactors. UC Berkeley ERL. `UCB/ERL M90/44`

- 접근: 무료
- 받는 방법: 무료: UC Berkeley EECS 기술보고서 (받아서 원문 대조 완료)
- 주소: https://www2.eecs.berkeley.edu/Pubs/TechRpts/1990/ERL-90-44.pdf
- 장치: production LPCVD furnace, undoped polysilicon
- 이 출처를 인용한 곳: `lin_spanos_ieee_tsm_1990`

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

### `berkeley_nanolab_process_specs`

저자 미상 (연도 미상). Process specifications 5.9 10SUPLYB (Tystar10) and 5.15.1 15POLY.002 (Tystar15), undoped polysilicon. UC Berkeley Marvell NanoLab (Google Sheets linked from process_specifications page).

- 접근: 무료
- 받는 방법: 무료: 페이지에서 5.9 와 5.15.1 링크(구글 시트)를 연다
- 주소: https://nanolab.berkeley.edu/public/manuals/process_specifications.shtml

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `berkeley_poly_nonuniformity_limit` | thickness_nonuniformity_upper_bound | 10 | percent | 장치 사양 | 5.9, 5.15.1 사양 시트 | 아니오 |
| `berkeley_tystar10_target_thickness` | target_thickness | 3300 | angstrom | 규모 확인 | 5.9 10SUPLYB 사양 시트 | 아니오 |
| `berkeley_tystar15_target_thickness` | target_thickness | 3300 | angstrom | 규모 확인 | 5.15.1 15POLY.002 사양 시트 | 아니오 |

### `brooks_5850e_web`

저자 미상 (연도 미상). 5850E Series Thermal Mass Flow Controllers & Meters (제품 페이지). Brooks Instrument. — 서지 미확인

- 접근: 무료
- 받는 방법: 제조사 제품 페이지
- 주소: https://www.brooksinstrument.com/product/5850e-series

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `brooks5850e_accuracy_full_scale` | mfc_accuracy_full_scale | 1 | percent | 장치 사양 | 제품 페이지 사양 'Accuracy Range' (20 slpm 이하) | 아니오 |

### `brooks_gf100_datasheet`

저자 미상 (연도 미상). (제목 확인 필요). Brooks Instrument. — 서지 미확인

- 접근: 무료
- 받는 방법: 제조사 웹 사양서

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `brooks_gf100_accuracy` | flow_accuracy | 0.15 | percent_of_setpoint | 장치 사양 | — | 아니오 |
| `brooks_gf100_response_time` | settling_time | 0.3–1 | s | 장치 사양 | — | 아니오 |

### `burcat_goos_ijck_2018`

Burcat, Goos (2018). Ideal gas thermochemical properties of silicon containing inorganic, organic compounds, radicals, and ions. International Journal of Chemical Kinetics. `10.1002/kin.21188` — 서지 미확인

- 접근: 무료
- 받는 방법: 무료: DLR elib 저자본 PDF
- 주소: https://elib.dlr.de/123629/1/2018_Burcat_Goos_IJCK_author_final.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si3h8_entropy_burcat_goos` | standard_entropy_298K | 343.103 | J/(mol*K) | 규모 확인 | 표 1 Si3H8 행 | 아니오 |
| `si3h8_formation_enthalpy_burcat_goos_g3b3` | standard_enthalpy_of_formation_298K | 109.228 | kJ/mol | 규모 확인 | 표 1 Si3H8 행 (본문 p.19 에서는 109.2 ± 8 kJ/mol) | 아니오 |

### `carwile_hoge_1966`

Carwile, Hoge (1966). Thermal Conductivity of Vitreous Silica: Selected Values. U.S. Army Natick Laboratories (DTIC AD0636276). `DTIC AD0636276`

- 접근: 무료
- 받는 방법: 무료: DTIC PDF
- 주소: https://apps.dtic.mil/sti/pdfs/AD0636276.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `fused_silica_k_carwile_hoge` | 실측 표 (8행) | temperature, k | 열별 | 엔진 입력 | U.S. Army Natick Labs, Thermal Conductivity of Vitreous Silica: Selected Values (1966), 표 1 | 아니오 |

### `chemicals_py_package`

Bell (2024). chemicals (Python package) 1.5.2 data files. PyPI / GitHub CalebBell/chemicals (MIT License).

- 접근: 무료
- 받는 방법: 무료: pip download chemicals (MIT). 데이터는 휠 안의 .tsv 파일
- 주소: https://github.com/CalebBell/chemicals
- 이 출처가 가리키는 출처: `vdi_heat_atlas_2010`, `poling_properties_gases_liquids`, `nist_janaf_sih4`, `yaws_critical_properties`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `h2_lj_epsilon_poling` | lennard_jones_epsilon_over_k | 59.7 | K | 엔진 입력 | chemicals 1.5.2, Viscosity/PolingLJ.tsv 39행 (원 출처 `poling_properties_gases_liquids`) | 예 |
| `h2_lj_sigma_poling` | lennard_jones_sigma | 2.827 | angstrom | 엔진 입력 | chemicals 1.5.2, Viscosity/PolingLJ.tsv 39행 (원 출처 `poling_properties_gases_liquids`) | 예 |
| `he_lj_epsilon_poling` | lennard_jones_epsilon_over_k | 10.22 | K | 엔진 입력 | chemicals 1.5.2, Viscosity/PolingLJ.tsv 46행 (원 출처 `poling_properties_gases_liquids`) | 예 |
| `he_lj_sigma_poling` | lennard_jones_sigma | 2.551 | angstrom | 엔진 입력 | chemicals 1.5.2, Viscosity/PolingLJ.tsv 46행 (원 출처 `poling_properties_gases_liquids`) | 예 |
| `n2_lj_epsilon_poling` | lennard_jones_epsilon_over_k | 71.4 | K | 엔진 입력 | chemicals 1.5.2, Viscosity/PolingLJ.tsv 57행 (원 출처 `poling_properties_gases_liquids`) | 예 |
| `n2_lj_sigma_poling` | lennard_jones_sigma | 3.798 | angstrom | 엔진 입력 | chemicals 1.5.2, Viscosity/PolingLJ.tsv 57행 (원 출처 `poling_properties_gases_liquids`) | 예 |
| `si2h6_critical_pressure_yaws` | critical_pressure | 5.13 | MPa | 규모 확인 | chemicals 1.5.2, Critical Properties/Yaws Collection.tsv 2545행 (5130000 Pa) (원 출처 `yaws_critical_properties`) | 예 |
| `si2h6_critical_temperature_yaws` | critical_temperature | 432 | K | 규모 확인 | chemicals 1.5.2, Critical Properties/Yaws Collection.tsv 2545행 (disilane) (원 출처 `yaws_critical_properties`) | 예 |
| `sih4_S0_298_janaf` | standard_entropy | 204.653 | J/(mol*K) | 규모 확인 | chemicals 1.5.2 휠, chemicals/Reactions/JANAF_1998.tsv 282행 S0g 열 (원 출처 `nist_janaf_sih4`) | 예 |
| `sih4_cp_298_janaf` | heat_capacity_molar | 42.827 | J/(mol*K) | 규모 확인 | chemicals 1.5.2 휠, chemicals/Reactions/JANAF_1998.tsv 282행(CAS 7803-62-5) Cpg 열 (원 출처 `nist_janaf_sih4`) | 예 |
| `sih4_critical_pressure_yaws` | critical_pressure | 4.84 | MPa | 규모 확인 | chemicals 1.5.2, Critical Properties/Yaws Collection.tsv 4207행 (4840000 Pa) (원 출처 `yaws_critical_properties`) | 예 |
| `sih4_critical_temperature_yaws` | critical_temperature | 269.7 | K | 규모 확인 | chemicals 1.5.2, Critical Properties/Yaws Collection.tsv 4207행 (silane) (원 출처 `yaws_critical_properties`) | 예 |
| `sih4_dHf_298_janaf` | enthalpy_of_formation | 34.309 | kJ/mol | 규모 확인 | chemicals 1.5.2 휠, chemicals/Reactions/JANAF_1998.tsv 282행 Hfg 열 (34309.0 J/mol) (원 출처 `nist_janaf_sih4`) | 예 |
| `sih4_lj_epsilon_poling` | lennard_jones_epsilon_over_k | 207.6 | K | 엔진 입력 | chemicals 1.5.2, Viscosity/PolingLJ.tsv 70행 (원 출처 `poling_properties_gases_liquids`) | 예 |
| `sih4_lj_sigma_poling` | lennard_jones_sigma | 4.084 | angstrom | 엔진 입력 | chemicals 1.5.2, Viscosity/PolingLJ.tsv 70행 (원 출처 `poling_properties_gases_liquids`) | 예 |
| `vdi_ppds_gas_thermal_conductivity` | 실측 표 (4행) | species_code, A, B, C, D, E | 열별 | 엔진 입력 | chemicals 1.5.2 휠, chemicals/Thermal Conductivity/VDI PPDS Thermal conductivity of gases.tsv, 249행(Silane)·235행(H2)·261행(N2)·251행(He) (원 출처 `vdi_heat_atlas_2010`) | 예 |
| `vdi_ppds_gas_viscosity` | 실측 표 (4행) | species_code, A, B, C, D, E | 열별 | 엔진 입력 | chemicals 1.5.2 휠, chemicals/Viscosity/VDI PPDS Dynamic viscosity of gases polynomials.tsv, 249행(Silane)·235행(H2)·261행(N2)·251행(He) (원 출처 `vdi_heat_atlas_2010`) | 예 |

### `chemkin_surface_example`

저자 미상 (연도 미상). (제목 확인 필요). Ansys Chemkin. — 서지 미확인

- 접근: 무료
- 받는 방법: Ansys Chemkin 설치본 예제 폴더 (라이선스 필요)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_bulk_density` | mass_density | 2.33 | g/cm^3 | 엔진 입력 | — | 아니오 |
| `si_surface_site_density_chemkin` | surface_site_density | 1.66e-09 | mol/cm^2 | 엔진 입력 | — | 아니오 |

### `ciaaw_abridged_atomic_weights`

저자 미상 (연도 미상). Abridged Standard Atomic Weights. IUPAC Commission on Isotopic Abundances and Atomic Weights (CIAAW).

- 접근: 무료
- 받는 방법: 무료 웹 페이지
- 주소: https://ciaaw.org/abridged-atomic-weights.htm

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `h_atomic_weight_ciaaw` | standard_atomic_weight | 1.008 | g/mol | 엔진 입력 | CIAAW abridged table, Z=1 | 아니오 |
| `he_atomic_weight_ciaaw` | standard_atomic_weight | 4.0026 | g/mol | 엔진 입력 | CIAAW standard atomic weight, Z=2 (표준값 4.002602(2), 약식 4.0026±0.0001) | 아니오 |
| `n_atomic_weight_ciaaw` | standard_atomic_weight | 14.007 | g/mol | 엔진 입력 | CIAAW conventional atomic weight, Z=7 (표준값은 구간 [14.00643, 14.00728]) | 아니오 |
| `si_atomic_weight_ciaaw` | standard_atomic_weight | 28.085 | g/mol | 엔진 입력 | CIAAW abridged table, Z=14 | 아니오 |

### `claassen_jcg_1982`

Claassen, Bloem, Valkenburg, van den Brekel (1982). The deposition of silicon from silane in a low-pressure hot-wall system. Journal of Crystal Growth 57(2), 259-266. `doi:10.1016/0022-0248(82)90481-x`

- 접근: 유료
- 받는 방법: 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다
- 장치: Philips 저압 hot-wall 관, 3인치 웨이퍼 50장 1 cm 간격(Si3N4 위 규소 씨앗층 약 20 nm), 보트 온도차 1 °C 미만(내부 열전대로 보정), 7e-4 bar, 1000 scc/min

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `claassen1982_fig1_h2` | 실측 표 (30행) | sih4_pressure, temperature, z, growth_rate | 열별 | 검증 | J. Cryst. Growth 57(2) 그림 1, p.261 (PDF p2, 400 dpi) | 예 |
| `claassen1982_fig2_n2` | 실측 표 (15행) | sih4_pressure, temperature, z, growth_rate | 열별 | 검증 | J. Cryst. Growth 57(2) 그림 2, p.261 (PDF p2, 400 dpi) | 예 |
| `claassen1982_fig3_mix` | 실측 표 (20행) | X, z, growth_rate | 열별 | 검증 | J. Cryst. Growth 57(2) 그림 3, p.261 (PDF p3, 400 dpi) | 예 |
| `claassen1982_fig4_wafers` | 실측 표 (20행) | sih4_pressure, temperature, n_wafers, z, growth_rate | 열별 | 검증 | J. Cryst. Growth 57(2) 그림 4, p.261 (PDF p3, 400 dpi) | 예 |
| `claassen1982_fig5_h2` | 실측 표 (9행) | point, sih4_pressure, growth_rate | 열별 | 검증 | J. Cryst. Growth 57(2) 그림 5, p.261 (PDF p3, 300 dpi 를 2배 확대해 디지타이징) | 예 |
| `claassen1982_fig5_n2` | 실측 표 (7행) | point, sih4_pressure, growth_rate | 열별 | 검증 | J. Cryst. Growth 57(2) 그림 5, p.261 (PDF p3, 300 dpi 를 2배 확대해 디지타이징) | 예 |
| `claassen1982_fig6` | 실측 표 (6행) | point, h2_fraction, growth_rate | 열별 | 검증 | J. Cryst. Growth 57(2) 그림 6, p.262 (PDF p4, 300 dpi 를 2배 확대해 디지타이징) | 예 |
| `claassen1982_fig7_h2` | 실측 표 (12행) | point, sih4_pressure, temperature, growth_rate | 열별 | 검증 | J. Cryst. Growth 57(2) 그림 7, p.262 (PDF p4, 300 dpi 를 2배 확대해 디지타이징) | 예 |
| `claassen1982_fig8_n2` | 실측 표 (9행) | point, sih4_pressure, temperature, growth_rate | 열별 | 검증 | J. Cryst. Growth 57(2) 그림 8, p.262 (PDF p4, 300 dpi 를 2배 확대해 디지타이징) | 예 |

### `cobianu_isc_1997`

Cobianu, Cosmin, Modreanu, Dascalu, Holleman (1997). Contribution of gas phase reactions to the growth rate of LPCVD silicon films in the temperature range from 500 to 550 °C. 1997 International Semiconductor Conference, CAS '97 Proceedings (Sinaia), 235-238. `doi:10.1109/smicnd.1997.651587` — 서지 미확인

- 접근: 유료
- 받는 방법: 2026-12-13 사용자가 PDF 를 줌(4쪽, 원문 대조 완료). DOI 는 PDF 에 인쇄되어 있지 않고 Crossref 제목 조회로 얻었다(표지 대조 안 됨). PDF 는 저장소에 넣지 않는다
- 장치: 수평 hot-wall ASM 산업용 LPCVD(관 지름 미기재), 3인치 웨이퍼 25장, 실란 40 sccm 고정, 500·550 °C, 입력 실란 20~100 Pa, 웨이퍼 간격 6·15·60 mm 를 같은 실행에서 섞어 적재(앞쪽 적재)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `cobianu1997_fig1` | 실측 표 (17행) | temperature, input_sih4_pressure, wafer_spacing, growth_rate | 열별 | 검증 | ISC CAS'97 그림 1a·1b, p.238 (PDF p4, 300 dpi 확대 읽기, 세로 읽기 오차 약 ±0.02 nm/min(500 °C)·±0.06 nm/min(550 °C)) | 예 |

### `comfort_reif_jes_1989`

Comfort, Reif (1989). Chemical Vapor Deposition of Epitaxial Silicon from Silane at Low Temperatures: I. Very Low Pressure Deposition. Journal of the Electrochemical Society 136(8), 2386-2398. `doi:10.1149/1.2097378`

- 접근: 유료
- 받는 방법: 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다
- 장치: 저압 단일 웨이퍼 챔버(약 10 L, 100 mm 웨이퍼, 램프 가열, 펌핑 속도 일정), 실란 1~11 mTorr, H2 0.5~7 mTorr(분율 최대 약 55 %)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `comfort1989_fig3_h2` | 실측 표 (4행) | point, h2_fraction, growth_rate | 열별 | 검증 | J. Electrochem. Soc. 136(8) 그림 3, p.2389 (PDF p4, 220 dpi 로 잘라 눈으로 읽음) | 예 |

### `desai_jpcrd_1986`

Desai (1986). Thermodynamic Properties of Iron and Silicon. J. Phys. Chem. Ref. Data 15, 967-983. `doi:10.1063/1.555761`

- 접근: 무료
- 받는 방법: 무료: NIST JPCRD 재인쇄 PDF
- 주소: https://srd.nist.gov/jpcrdreprint/1.555761.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_cp_298_desai` | molar_heat_capacity | 20.007 | J/(mol*K) | 규모 확인 | J. Phys. Chem. Ref. Data 15, 967, 표 5 (p.981) 298.15 K 행 | 아니오 |
| `si_cp_uncertainty_desai` | relative_uncertainty | 3 | percent | 엔진 입력 | J. Phys. Chem. Ref. Data 15, 967, 본문 불확도 설명 | 아니오 |

### `edwards_ih_datasheet`

저자 미상 (연도 미상). (제목 확인 필요). Edwards. — 서지 미확인

- 접근: 무료
- 받는 방법: 제조사 웹 사양서

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `edwards_ih160_speed` | pumping_speed | 165 | m^3/h | 장치 사양 | — | 아니오 |
| `edwards_ih160_ultimate_pressure` | ultimate_pressure | 0.0075 | Torr | 장치 사양 | — | 아니오 |
| `edwards_ih_series_speed_range` | pumping_speed | 80–1800 | m^3/h | 장치 사양 | — | 아니오 |

### `emis_properties_crystalline_si`

Hull (1999). Properties of Crystalline Silicon (EMIS Datareviews Series No. 20), ch. 4.1 Specific heats (Kagaya, Soma; updated Brozel). INSPEC/IET. — 서지 미확인

- 접근: 유료
- 받는 방법: 책은 유료. 4.1 표 1 은 GlobalSpec 미리보기 페이지에 보임

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_cp_emis` | 실측 표 (10행) | temperature, cp | 열별 | 규모 확인 | Properties of Crystalline Silicon, 4장 4.1 표 1 (GlobalSpec 미리보기) | 아니오 |

### `gatech_poly_recipe`

저자 미상 (연도 미상). Tystar Poly 4 - PolySilicon (recipe page). Georgia Tech Institute for Electronics and Nanotechnology cleanroom.

- 접근: 무료
- 받는 방법: 무료: Georgia Tech 클린룸 레시피 페이지
- 주소: https://cleanroom.gatech.edu/articles/210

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

### `girshick_jes_2000`

Girshick, Swihart, Suh, Mahajan, Nijhawan (2000). Numerical Modeling of Gas-Phase Nucleation and Particle Growth during Chemical Vapor Deposition of Silicon. Journal of the Electrochemical Society 147(6), 2303-2311.

- 접근: 무료
- 받는 방법: 무료: 공저자(Swihart, 버펄로대) 홈페이지 공개 재인쇄본. 파일 이름은 1999 지만 실제 출판은 2000년 147권 6호
- 주소: https://www.eng.buffalo.edu/~swihart/Reprints/Girshick_JElectrochemSoc_1999.pdf
- 이 출처가 가리키는 출처: `ho_1994_jpc`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si2h6_to_sih4_sih2_kinf_A_ho` | arrhenius_prefactor | 1.81e+10 | 1/s | 엔진 입력 | JES 147(6) 표 I 2번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `si2h6_to_sih4_sih2_kinf_Ea_ho` | activation_energy | 50203 | cal/mol | 엔진 입력 | JES 147(6) 표 I 2번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_k0_A_ho` | arrhenius_prefactor | 5.21e+29 | cm^3/(mol*s) | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 아니오 |
| `sih4_decomp_k0_Ea_ho` | activation_energy | 57550 | cal/mol | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_k0_beta_ho` | temperature_exponent | -3.54 | 1 | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_kinf_A_ho` | arrhenius_prefactor | 3.12e+09 | 1/s | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_kinf_Ea_ho` | activation_energy | 54710 | cal/mol | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_kinf_beta_ho` | temperature_exponent | 1.7 | 1 | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_troe_T1_ho` | troe_temperature | 209.4 | K | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_troe_T2_ho` | troe_temperature | 2760 | K | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_troe_T3_ho` | troe_temperature | 888.3 | K | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_troe_a_ho` | troe_alpha | -0.4984 | 1 | 엔진 입력 | JES 147(6) 표 I 1번, p.2305 (PDF p3) (원 출처 `ho_1994_jpc`) | 예 |

### `goodfellow_fused_quartz_tube`

저자 미상 (연도 미상). Fused Quartz Tube technical data. Goodfellow.

- 접근: 무료
- 받는 방법: 무료: Goodfellow 제품 페이지 (Heraeus 반도체용 석영 HSQ 시리즈 데이터시트도 heraeus-conamic.com 에서 무료)
- 주소: https://www.goodfellow.com/usa/fused-quartz-tube-group

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `fused_quartz_thermal_conductivity_20c` | thermal_conductivity | 1.46 | W/(m*K) | 엔진 입력 | Goodfellow fused quartz tube, Thermal Properties | 아니오 |

### `greenlief_liehr_apl_1994`

Greenlief, Liehr (1994). Hydrogen desorption kinetics from epitaxially grown Si(100). Appl. Phys. Lett. 64, 601-603. `doi:10.1063/1.111062`

- 접근: 유료
- 받는 방법: 초록 무료

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `h2_desorption_A_greenlief` | arrhenius_prefactor | 8e+13 | 1/s | 엔진 입력 | APL 64(5) 601 초록 | 아니오 |
| `h2_desorption_Ea_greenlief` | activation_energy | 49 | kcal/mol | 엔진 입력 | APL 64(5) 601 초록 | 아니오 |

### `hangas_mrs_1991`

Hangas, Liu, Oei, McCarthy, Peters (1991). The Effect of Deposition Temperature on the Microstructure of LPCVD Polysilicon Films. MRS Proc. 239, 93. `doi:10.1557/PROC-239-93`

- 접근: 유료
- 받는 방법: 초록 무료 (Cambridge Core)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `poly_tensile_window_T_hangas` | deposition_temperature | 600 | degC | 검증 | MRS Proc. 239, 93 초록 | 아니오 |

### `henderson_helm_surfsci_1972`

Henderson, Helm (1972). Silicon homoepitaxial thin films via silane pyrolysis: a HEED and Auger electron spectroscopy study. Surface Science 30, 310-334. `doi:10.1016/0039-6028(72)90005-2`

- 접근: 유료
- 받는 방법: 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다
- 장치: 초고진공 용기(V 2e5 cm³, 시료 2 cm²), Si(111) 단결정, 직접 가열, 실란 20~150 mTorr, 823·935·987 °C

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `henderson1972_table1_k` | 실측 표 (3행) | temperature, k | 열별 | 검증 | Surf. Sci. 30, 7절 표 1, p.328 | 예 |

### `heraeus_om100_datasheet`

저자 미상 (2022). OM 100 opaque high purity quartz glass (data sheet). Heraeus.

- 접근: 무료
- 받는 방법: 무료: 제조사 PDF (heraeus-covantics.com 으로 넘겨짐)
- 주소: https://www.heraeus-conamic.com/media/Media/Documents/Products_and_Solutions/SEMI/EN/OM100_EN.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `opaque_quartz_om100` | 실측 표 (8행) | temperature, k, dL_over_L20, cp | 열별 | 규모 확인 | OM 100 데이터시트 (Heraeus, 2022), 열물성 표 | 아니오 |

### `heraeus_quartz_optics_2007`

저자 미상 (2007). Quartz Glass for Optics – Data and Properties (HQS-SO 05.2007). Heraeus Quarzglas.

- 접근: 무료
- 받는 방법: 무료: LBNL 연구자 페이지에 올라온 제조사 PDF
- 주소: https://www-eng.lbl.gov/~shuman/NEXT/MATERIALS&COMPONENTS/Quartz/Heraeus_Quartz_Properties.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `fused_silica_density_heraeus` | mass_density | 2.2 | g/cm^3 | 엔진 입력 | Quartz Glass for Optics – Data and Properties, density | 아니오 |
| `fused_silica_k_heraeus` | 실측 표 (6행) | temperature, k | 열별 | 엔진 입력 | Quartz Glass for Optics – Data and Properties (HQS-SO 05.2007), Thermal data 표, Heat conductivity | 아니오 |
| `fused_silica_max_working_temperature_heraeus` | max_service_temperature | 950–1150 | degC | 장치 사양 | Quartz Glass for Optics – Data and Properties, Max. working temperature continuous | 아니오 |
| `fused_silica_mean_cp_0_500C_heraeus` | mean_specific_heat | 964 | J/(kg*K) | 규모 확인 | Quartz Glass for Optics – Data and Properties, Thermal data, Mean specific heat | 아니오 |
| `fused_silica_mean_cp_0_900C_heraeus` | mean_specific_heat | 1052 | J/(kg*K) | 규모 확인 | Quartz Glass for Optics – Data and Properties, Thermal data, Mean specific heat | 아니오 |
| `fused_silica_mean_cte_0_600C_heraeus` | mean_thermal_expansion_coefficient | 0.54 | 1e-6/K | 엔진 입력 | Quartz Glass for Optics – Data and Properties, Thermal data, Mean expansion coefficient (5.4e-7 /K) | 아니오 |
| `fused_silica_strain_point_heraeus` | strain_temperature | 1025–1075 | degC | 장치 사양 | Quartz Glass for Optics – Data and Properties, Thermal data (합성 Suprasil 1025, 천연 Herasil/HOQ 1075) | 아니오 |

### `ho_powell_liley_jpcrd_1972`

Ho, Powell, Liley (1972). Thermal Conductivity of the Elements. J. Phys. Chem. Ref. Data 1, 279. `doi:10.1063/1.3253100`

- 접근: 무료
- 받는 방법: 무료: NIST JPCRD 재인쇄 PDF
- 주소: https://srd.nist.gov/jpcrdreprint/1.3253100.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_k_ho1972` | 실측 표 (31행) | temperature, k | 열별 | 엔진 입력 | J. Phys. Chem. Ref. Data 1, 279 (1972), 'Thermal Conductivity of Silicon' 절 RECOMMENDED VALUES 표 (p.394, PDF p117) | 예 |

### `hofer_li_heinz_1992`

Höfer, Li, Heinz (1992). Desorption of hydrogen from Si(100)2x1 at low coverages; the influence of pi-bonded dimers on the kinetics. Phys. Rev. B 45, 9485. — 서지 미확인

- 접근: 유료
- 받는 방법: 초록은 IBM Research 출판 목록 페이지에서 무료

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `h2_desorption_A_hofer` | arrhenius_prefactor | 2e+15 | 1/s | 엔진 입력 | 초록 (IBM Research 출판 목록) | 아니오 |
| `h2_desorption_Ea_hofer` | activation_energy | 2.48 | eV | 엔진 입력 | 초록 (IBM Research 출판 목록), 2차 고조파 발생으로 잰 등온 탈착 | 아니오 |

### `holleman_verweij_jes_1993`

Holleman, Verweij (1993). Extraction of Kinetic Parameters for the Chemical Vapor Deposition of Polycrystalline Silicon at Medium and Low Pressures. Journal of the Electrochemical Society 140(7), 2089-2097. `doi:10.1149/1.2220770`

- 접근: 유료
- 받는 방법: 사용자가 2026-12-12 PDF(9쪽 전문)를 보냄. 저장소에 넣지 않는다. DOI·쪽수(2089-2097)는 2026-12-13 Crossref 조회(제목·권·호·쪽 일치), PDF 표지와의 대조는 하지 않음
- 장치: horizontal three-zone hot-wall tube, 12 cm ID, 3 in. wafers, 5 mm slot spacing (U. Twente), flat temperature zone

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `holleman1993_fig10` | 실측 표 (28행) | sih4_partial_pressure, total_pressure, wafer_spacing, area_per_volume, growth_rate | 열별 | 검증 | J. Electrochem. Soc. 140(7) 그림 10, p.2094 (PDF p6, 400 dpi 디지타이징) | 예 |
| `holleman1993_fig11` | 실측 표 (13행) | sih4_partial_pressure, total_pressure, wafer_spacing, area_per_volume, growth_rate | 열별 | 검증 | J. Electrochem. Soc. 140(7) 그림 11, p.2094 (PDF p6, 400 dpi 디지타이징) | 예 |
| `holleman1993_fig2` | 실측 표 (27행) | sih4_input_pressure, total_pressure, wafer_spacing, area_per_volume, slot_position, growth_rate | 열별 | 검증 | J. Electrochem. Soc. 140(7) 그림 2, p.2090 (PDF p2, 400 dpi 디지타이징) | 예 |
| `holleman1993_fig5_region1` | 실측 표 (11행) | sih4_partial_pressure, h2_partial_pressure, growth_rate | 열별 | 검증 | J. Electrochem. Soc. 140(7) 그림 5, p.2091 (PDF p3, 400 dpi 로 렌더링해 디지타이징) | 예 |
| `holleman1993_fig7` | 실측 표 (17행) | temperature, h2_partial_pressure, delta_inverse_growth_rate | 열별 | 검증 | J. Electrochem. Soc. 140(7) 그림 7, p.2093 (PDF p5, 400 dpi 로 렌더링해 디지타이징) | 예 |
| `holleman1993_fig9` | 실측 표 (17행) | sih4_partial_pressure, total_pressure, wafer_spacing, area_per_volume, growth_rate | 열별 | 검증 | J. Electrochem. Soc. 140(7) 그림 9, p.2094 (PDF p6, 400 dpi 디지타이징) | 예 |

### `iec_60584_1`

저자 미상 (2013). IEC 60584-1:2013 Thermocouples - Part 1: EMF specifications and tolerances. International Electrotechnical Commission. `IEC 60584-1:2013` — 서지 미확인

- 접근: 유료
- 받는 방법: 유료 표준. 허용차 값은 열전대 업체 공개 표(tcdirect.co.uk 'How accurate is a thermocouple?')로 읽음. 표준 PDF 는 저장소에 넣지 않는다
- 주소: https://webstore.iec.ch/publication/2521

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `iec60584_type_k_class1_relative` | thermocouple_tolerance_relative | 0.4 | percent | 장치 사양 | IEC 60584-1 K형 허용차 등급 1, 375–1000 °C 에서 ±0.004·\|t\| (t 는 °C) | 아니오 |
| `iec60584_type_k_class2_relative` | thermocouple_tolerance_relative | 0.75 | percent | 장치 사양 | IEC 60584-1 K형 허용차 등급 2, 333–1200 °C 에서 ±0.0075·\|t\| | 아니오 |

### `kang_jksv_2016`

강승환, 김병훈, 공병환, 이재원, 고한서 (2016). 두께 균일도 향상을 위한 LPCVD 챔버 내 웨이퍼 온도 분포 분석. 한국가시화정보학회지 (Journal of the Korean Society of Visualization) 14(2), 25-30. `doi:10.5407/JKSV.2016.14.2.025`

- 접근: 확인 필요
- 받는 방법: 2026-12 사용자가 받아 줌. PDF 는 저장소에 넣지 않는다
- 주소: http://dx.doi.org/10.5407/JKSV.2016.14.2.025
- 이 출처가 가리키는 출처: `badgwell_jes_wafer_temperature`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `kang2016_cap_outer_convection_assumed` | convection_coefficient | 20 | W/(m^2*K) | 문헌 맞춤값(비교용) | 한국가시화정보학회지 14(2), 2.3절 p.28 | 예 |

### `kanthal_apm_datasheet`

저자 미상 (연도 미상). Kanthal APM resistance heating wire datasheet. Kanthal (Sandvik).

- 접근: 무료
- 받는 방법: 무료: kanthal.com 재료 데이터시트 (확산로 히터 대표 재질)
- 주소: https://kanthal.com/en/products/material-datasheets/strip/kanthal-apm

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `kanthal_apm_cp` | 실측 표 (8행) | temperature, cp | 열별 | 장치 사양 | Kanthal APM strip 데이터시트, Physical properties | 아니오 |
| `kanthal_apm_ct` | 실측 표 (12행) | temperature, resistivity_factor_Ct | 열별 | 장치 사양 | Kanthal APM strip 데이터시트, Physical properties | 아니오 |
| `kanthal_apm_emissivity_oxidized` | total_emissivity | 0.7 | 1 | 엔진 입력 | Kanthal APM strip 데이터시트, Physical properties (fully oxidized material) | 아니오 |
| `kanthal_apm_k` | 실측 표 (6행) | temperature, k | 열별 | 장치 사양 | Kanthal APM strip 데이터시트, Physical properties | 아니오 |
| `kanthal_apm_max_operating_temperature` | max_operating_temperature | 1425 | degC | 장치 사양 | Kanthal APM wire 데이터시트, Physical properties | 아니오 |
| `kanthal_apm_resistivity_20c` | electrical_resistivity | 1.45 | ohm*mm^2/m | 장치 사양 | Kanthal APM strip 데이터시트, Physical properties | 아니오 |

### `kanthal_fibrothal_brochure`

저자 미상 (연도 미상). Fibrothal heating modules and insulation systems. Kanthal.

- 접근: 무료
- 받는 방법: 무료: Kanthal 제품 PDF
- 주소: https://prodshop.kanthal.com/globalassets/kanthal-global/downloads/fibrothal-heating-modules-and-insulation-systems_b_eng_ca.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `fibrothal_embedded_element_max_temperature` | max_service_temperature | 1150 | degC | 장치 사양 | Fibrothal 브로셔, 내장형 히터 모듈 (Kanthal A-1 선, 섬유 F-3) | 아니오 |
| `fibrothal_fiber_density` | mass_density | 200 | kg/m^3 | 엔진 입력 | Fibrothal heating modules and insulation systems, Technical data (F-3/LS, F-17/LS, F-19) | 아니오 |
| `fibrothal_fiber_k` | 실측 표 (29행) | grade_code, temperature, k | 열별 | 엔진 입력 | Fibrothal heating modules and insulation systems 브로셔, Technical data 표 (열전도는 열량계 측정이라는 각주) | 아니오 |

### `kleijn_thesis_1991`

Kleijn (1991). Transport Phenomena in Chemical Vapor Deposition Reactors. Delft University of Technology (PhD).

- 접근: 확인 필요
- 받는 방법: 2026-12 사용자가 스캔본 PDF(271쪽, 150 dpi 이미지)를 구해 줌. 저장소에 넣지 않는다. 글자층이 없어 OCR 후 페이지 이미지로 대조
- 이 출처를 인용한 곳: `weerts_ces_1996`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `kleijn1991_h2_lj_epsilon` | lennard_jones_epsilon_over_k | 59.7 | K | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |
| `kleijn1991_h2_lj_sigma` | lennard_jones_sigma | 2.827 | angstrom | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |
| `kleijn1991_omegaD_0p3_1_a0` | lj_collision_integral_polynomial_coefficient | 4.2639 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 0.3–1 | 예 |
| `kleijn1991_omegaD_0p3_1_a1` | lj_collision_integral_polynomial_coefficient | -7.14 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 0.3–1 | 예 |
| `kleijn1991_omegaD_0p3_1_a2` | lj_collision_integral_polynomial_coefficient | 6.6722 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 0.3–1 | 예 |
| `kleijn1991_omegaD_0p3_1_a3` | lj_collision_integral_polynomial_coefficient | -2.3599 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 0.3–1 | 예 |
| `kleijn1991_omegaD_10_30_a0` | lj_collision_integral_polynomial_coefficient | 0.89722 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 10–30 | 예 |
| `kleijn1991_omegaD_10_30_a1` | lj_collision_integral_polynomial_coefficient | -0.019064 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 10–30 | 예 |
| `kleijn1991_omegaD_10_30_a2` | lj_collision_integral_polynomial_coefficient | 0.00044207 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 10–30 | 예 |
| `kleijn1991_omegaD_10_30_a3` | lj_collision_integral_polynomial_coefficient | -3.7962e-06 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 10–30 | 예 |
| `kleijn1991_omegaD_1_3_a0` | lj_collision_integral_polynomial_coefficient | 2.413 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 1–3 | 예 |
| `kleijn1991_omegaD_1_3_a1` | lj_collision_integral_polynomial_coefficient | -1.4086 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 1–3 | 예 |
| `kleijn1991_omegaD_1_3_a2` | lj_collision_integral_polynomial_coefficient | 0.49307 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 1–3 | 예 |
| `kleijn1991_omegaD_1_3_a3` | lj_collision_integral_polynomial_coefficient | -0.062149 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 1–3 | 예 |
| `kleijn1991_omegaD_3_10_a0` | lj_collision_integral_polynomial_coefficient | 1.2729 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 3–10 | 예 |
| `kleijn1991_omegaD_3_10_a1` | lj_collision_integral_polynomial_coefficient | -0.15195 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 3–10 | 예 |
| `kleijn1991_omegaD_3_10_a2` | lj_collision_integral_polynomial_coefficient | 0.016376 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 3–10 | 예 |
| `kleijn1991_omegaD_3_10_a3` | lj_collision_integral_polynomial_coefficient | -0.00064903 | 1 | 규모 확인 | 부록 D, 인쇄 p.245 (PDF p.255), Ω_D 행, T* 구간 3–10 | 예 |
| `kleijn1991_si2h4_lj_epsilon` | lennard_jones_epsilon_over_k | 312.6 | K | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |
| `kleijn1991_si2h4_lj_sigma` | lennard_jones_sigma | 4.601 | angstrom | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |
| `kleijn1991_si2h6_lj_epsilon` | lennard_jones_epsilon_over_k | 301.3 | K | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |
| `kleijn1991_si2h6_lj_sigma` | lennard_jones_sigma | 4.828 | angstrom | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |
| `kleijn1991_sih2_lj_epsilon` | lennard_jones_epsilon_over_k | 133.1 | K | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |
| `kleijn1991_sih2_lj_sigma` | lennard_jones_sigma | 3.803 | angstrom | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |
| `kleijn1991_sih4_lj_epsilon` | lennard_jones_epsilon_over_k | 207.6 | K | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |
| `kleijn1991_sih4_lj_sigma` | lennard_jones_sigma | 4.084 | angstrom | 규모 확인 | 부록 C, 인쇄 p.244 (PDF p.254) | 예 |

### `krulevitch_mrs_1990`

Krulevitch, Nguyen, Johnson, Howe, Wenk, Gronsky (1990). LPCVD Polycrystalline Silicon Thin Films: The Evolution of Structure, Texture and Stress. MRS Proc. 202, 167. `doi:10.1557/PROC-202-167`

- 접근: 유료
- 받는 방법: 초록 무료 (Cambridge Core)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `poly_compressive_above_T_krulevitch` | deposition_temperature | 620 | degC | 검증 | MRS Proc. 202, 167 초록 | 아니오 |
| `poly_tensile_amorphous_crystallize_T_krulevitch` | deposition_temperature | 605 | degC | 검증 | MRS Proc. 202, 167 초록 | 아니오 |

### `lee_skku_thesis_2015`

이승호 (2015). LPCVD 공정 적용을 위한 복합 열전달 메커니즘에 대한 연구 (Study on Combined Heat Transfer Mechanism for LPCVD Process). 성균관대학교 일반대학원 기계공학과 (석사학위논문, 지도교수 고한서).

- 접근: 무료
- 받는 방법: 무료: 국내 학위논문 원문(저작자표시-비영리-변경금지 2.0). 2026-12 사용자가 받아 줌. PDF 는 저장소에 넣지 않는다
- 장치: industrial vertical LPCVD (SiC, SiO2, Si3N4 boats, CFD) and a 300 °C atmospheric mock-up with 4 inch wafers

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `lee2015_mockup_edge_center` | 실측 표 (30행) | reflect_radius, wafer_index, dT_edge_center | 열별 | 검증 | 성균관대 석사논문 2015, 표 4.1 (p.69); 실험 조건 4.1절 (p.61) | 예 |
| `lee2015_mockup_reflector_rise` | 실측 표 (85행) | reflect_radius, wafer_index, is_edge, dT_rise | 열별 | 검증 | 성균관대 석사논문 2015, 표 4.2·4.3 (p.69) | 예 |
| `lee2015_si3n4_cfd_edge_center` | wafer_edge_to_center_temperature_difference | 4–5 | K | 규모 확인 | 성균관대 석사논문 2015, 표 3.4 (p.58) | 예 |
| `lee2015_si3n4_measured_air` | measured_temperature | 690 | degC | 규모 확인 | 성균관대 석사논문 2015, 본문 p.52 | 예 |
| `lee2015_si3n4_measured_n2` | measured_temperature | 710 | degC | 규모 확인 | 성균관대 석사논문 2015, 본문 p.52 | 예 |
| `lee2015_sic_heater_zone_C` | heater_zone_temperature | 727 | degC | 규모 확인 | 성균관대 석사논문 2015, 표 3.3 (p.26) | 예 |
| `lee2015_sic_heater_zone_CL` | heater_zone_temperature | 700 | degC | 규모 확인 | 성균관대 석사논문 2015, 표 3.3 (p.26) | 예 |
| `lee2015_sic_heater_zone_CU` | heater_zone_temperature | 727 | degC | 규모 확인 | 성균관대 석사논문 2015, 표 3.3 (p.26) | 예 |
| `lee2015_sic_heater_zone_L` | heater_zone_temperature | 827 | degC | 규모 확인 | 성균관대 석사논문 2015, 표 3.3 (p.26) | 예 |
| `lee2015_sic_heater_zone_U` | heater_zone_temperature | 730 | degC | 규모 확인 | 성균관대 석사논문 2015, 표 3.3 (p.26) | 예 |
| `lee2015_sic_tc_setpoint` | thermocouple_temperature | 710 | degC | 규모 확인 | 성균관대 석사논문 2015, 본문 p.28 | 예 |
| `lee2015_sio2_ringboat_pressure` | process_pressure | 70 | Pa | 규모 확인 | 성균관대 석사논문 2015, 본문 p.38 | 예 |

### `liao_crowley_kamins_1989`

Liao, Crowley, Kamins (1989). Chemical Vapor Deposition of Polycrystalline Silicon in a Rapid Thermal Processor. MRS Proceedings.

- 접근: 유료
- 받는 방법: Cambridge Core MRS Online Proceedings 유료. 국내 대학 구독이 드물어 RISS·KISTI ScienceON 원문복사가 현실적
- 장치: cold-wall rapid thermal processor (furnace 아님)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `sih4_poly_ea_liao_kamins` | apparent_activation_energy | 1.5 | eV | 엔진 입력 | — | 아니오 |

### `macquarie_alpha303i_208427`

저자 미상 (연도 미상). TEL ALPHA-303i Nitride, asset 208427. Macquarie. — 서지 미확인

- 접근: 무료
- 받는 방법: Macquarie 중고 장비 목록에서 208427

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `alpha303i_listing_product_wafers` | product_wafers | 100 | 1 | 장치 사양 | — | 아니오 |

### `marrero_mason_jpcrd_1972`

Marrero, Mason (1972). Gaseous Diffusion Coefficients. Journal of Physical and Chemical Reference Data 1(1), 3-118. `doi:10.1063/1.3253094`

- 접근: 무료
- 받는 방법: 무료: NIST SRD 재인쇄 PDF. 사용자가 받아 줌(스캔본, 글자층 없음 → 쪽 이미지로 대조)
- 주소: https://srd.nist.gov/jpcrdreprint/1.3253094.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `mm1972_ar_h2_A` | diffusion_correlation_A | 0.0235 | atm*cm^2/(s*K^s) | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), Ar-H2 행 | 예 |
| `mm1972_ar_h2_S` | diffusion_correlation_S | 39.8 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), Ar-H2 행 | 예 |
| `mm1972_ar_h2_Sprime` | diffusion_correlation_Sprime | 0 | K^2 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), Ar-H2 행 | 예 |
| `mm1972_ar_h2_phi0_over_k` | diffusion_correlation_phi0_over_k | 4.88e+07 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), Ar-H2 행 | 예 |
| `mm1972_ar_h2_s` | diffusion_correlation_s | 1.519 | 1 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), Ar-H2 행 | 예 |
| `mm1972_h2_n2_A` | diffusion_correlation_A | 0.01539 | atm*cm^2/(s*K^s) | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), H2-N2 행 | 예 |
| `mm1972_h2_n2_S` | diffusion_correlation_S | -2.8 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), H2-N2 행 | 예 |
| `mm1972_h2_n2_Sprime` | diffusion_correlation_Sprime | 1067 | K^2 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), H2-N2 행 | 예 |
| `mm1972_h2_n2_phi0_over_k` | diffusion_correlation_phi0_over_k | 3.16e+07 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), H2-N2 행 | 예 |
| `mm1972_h2_n2_s` | diffusion_correlation_s | 1.548 | 1 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), H2-N2 행 | 예 |
| `mm1972_he_ar_A` | diffusion_correlation_A | 0.01521 | atm*cm^2/(s*K^s) | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-Ar 행 | 예 |
| `mm1972_he_ar_S` | diffusion_correlation_S | 1.71 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-Ar 행 | 예 |
| `mm1972_he_ar_Sprime` | diffusion_correlation_Sprime | 0 | K^2 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-Ar 행 | 예 |
| `mm1972_he_ar_phi0_over_k` | diffusion_correlation_phi0_over_k | 4.1e+07 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-Ar 행 | 예 |
| `mm1972_he_ar_s` | diffusion_correlation_s | 1.552 | 1 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-Ar 행 | 예 |
| `mm1972_he_h2_A` | diffusion_correlation_A | 0.027 | atm*cm^2/(s*K^s) | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-H2 행 | 예 |
| `mm1972_he_h2_S` | diffusion_correlation_S | 0 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-H2 행 | 예 |
| `mm1972_he_h2_Sprime` | diffusion_correlation_Sprime | 0 | K^2 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-H2 행 | 예 |
| `mm1972_he_h2_phi0_over_k` | diffusion_correlation_phi0_over_k | 5.34e+06 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-H2 행 | 예 |
| `mm1972_he_h2_s` | diffusion_correlation_s | 1.51 | 1 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-H2 행 | 예 |
| `mm1972_he_n2_A` | diffusion_correlation_A | 0.0158 | atm*cm^2/(s*K^s) | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-N2 행 | 예 |
| `mm1972_he_n2_S` | diffusion_correlation_S | 0 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-N2 행 | 예 |
| `mm1972_he_n2_Sprime` | diffusion_correlation_Sprime | 0 | K^2 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-N2 행 | 예 |
| `mm1972_he_n2_phi0_over_k` | diffusion_correlation_phi0_over_k | 2.65e+07 | K | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-N2 행 | 예 |
| `mm1972_he_n2_s` | diffusion_correlation_s | 1.524 | 1 | 검증 | J. Phys. Chem. Ref. Data 1, 표 12 p.35 (PDF p34), He-N2 행 | 예 |

### `matheson_silane_datasheet`

저자 미상 (연도 미상). Silane data sheet. Matheson. — 서지 미확인

- 접근: 무료
- 받는 방법: Matheson 가스 자료 silane.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `matheson_sih4_cylinder_fill` | cylinder_fill | 10 | kg | 장치 사양 | — | 아니오 |
| `matheson_sih4_cylinder_pressure` | cylinder_pressure | 275–1250 | psig | 장치 사양 | — | 아니오 |

### `mcbride_nasa_tm4513`

McBride, Gordon, Reno (1993). Coefficients for Calculating Thermodynamic and Transport Properties of Individual Species. NASA TM-4513. `NASA TM-4513 (NTRS 19940013151)`

- 접근: 무료
- 받는 방법: 무료: NASA NTRS 에서 TM-4513 검색. 같은 계수가 Cantera 의 cantera/data/nasa_gas.yaml 에 들어 있음 (pip install cantera)
- 주소: https://ntrs.nasa.gov/citations/19940013151

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `nasa7_sih4_mcbride` | 실측 표 (2행) | T_min, T_max, a1, a2, a3, a4, a5, a6, a7 | 열별 | 엔진 입력 | Cantera 3.2.0 휠 cantera/data/nasa_gas.yaml, species SiH4 (note 'J 6/76') | 예 |

### `mit_mtl_poly_recipe`

저자 미상 (연도 미상). tube6B-thickpoly - Standard Operating Procedure (Thermco LPCVD polysilicon reactor). MIT Microsystems Technology Laboratories.

- 접근: 무료
- 받는 방법: 무료: MIT MTL SOP 페이지 (더 이상 갱신하지 않는다고 적혀 있음)
- 주소: https://mtlsites.mit.edu/fabrication/sops/tube6b-thickpoly.html

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `mit_mtl_poly_deposition_rate` | deposition_rate | 100 | angstrom/min | 규모 확인 | — | 아니오 |
| `mit_mtl_poly_nonuniformity` | thickness_nonuniformity_upper_bound | 1 | percent | 규모 확인 | — | 아니오 |

### `mit_mtl_tubeb4_fom`

저자 미상 (연도 미상). MV.B4-Poly equipment page (MRL 718) and TubeB4-Poly SOP. MIT (scholvin equipment export; MTL SOP).

- 접근: 무료
- 받는 방법: 무료: MIT 장비 페이지와 mtlsites.mit.edu/fabrication/sops/tubeb4-poly.html
- 주소: https://web.mit.edu/scholvin/www/mq753/Export/MV.B4-Poly.html

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `mit_mtl_tubeb4_deposition_rate` | deposition_rate | 100 | angstrom/min | 규모 확인 | MV.B4-Poly 장비 페이지, Characteristics/FOM 칸 | 아니오 |

### `mks_253b_manual`

저자 미상 (1999). MKS Type 253B Exhaust Throttle Valve Instruction Manual (118843-P1 Rev C). MKS Instruments (사본 Univ. of Utah Nanofab). `118843-P1` — 서지 미확인

- 접근: 무료
- 받는 방법: 무료: Univ. of Utah Nanofab 장비 문서
- 주소: https://www.nanofab.utah.edu/wp-content/uploads/2022/10/Throttle-valve-253B-manual.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `mks253b_full_stroke_time` | valve_full_stroke_time | 7.5 | s | 장치 사양 | 사양 절 | 아니오 |
| `mks253b_kf40_conductance` | valve_conductance_range | 0.07–24 | L/s | 장치 사양 | 253B-20-40-1 (KF-40) | 아니오 |

### `mks_722c_datasheet`

저자 미상 (연도 미상). 722C General Purpose Absolute Baratron Capacitance Manometer. MKS Instruments. — 서지 미확인

- 접근: 무료
- 받는 방법: 제조사 사양서 PDF
- 주소: https://www.mks.com/mam/celum/celum_assets/mks/resources/722C-DS.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `mks_baratron_general_accuracy_reading` | pressure_gauge_accuracy_reading | 0.5 | percent | 장치 사양 | 722C 사양서 'Accuracy 0.5% of Reading' | 아니오 |

### `mks_gas_correction_factors`

저자 미상 (2012). Gas Correction Factors for Thermal-based Mass Flow Controllers. MKS Instruments (사본 Univ. of Arizona 클린룸).

- 접근: 무료
- 받는 방법: 무료: MKS 웹 페이지(mks.com Gas Correction Factors) 또는 대학 사본
- 주소: https://nfc.arizona.edu/sites/default/files/2022-02/mfc_correction.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `mks_mfc_gas_correction` | 실측 표 (9행) | gas_code, cp, density_0C, correction_factor | 열별 | 엔진 입력 | MKS 'Gas Correction Factors for Thermal-based Mass Flow Controllers' 표 (Univ. Arizona 클린룸 사본 PDF) | 아니오 |

### `mks_mass_flow_technote`

저자 미상 (연도 미상). Mass Flow Technology. MKS Instruments.

- 접근: 무료
- 받는 방법: 무료 웹 페이지
- 주소: https://www.mks.com/mass-flow-technology-technote

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `stp_reference_mks_pressure` | standard_flow_reference_pressure | 100000 | Pa | 장치 사양 | Mass Flow Technology 본문 STP 정의 (0.9869 atm, 100 kPa) | 아니오 |
| `stp_reference_mks_temperature` | standard_flow_reference_temperature | 273.15 | K | 장치 사양 | Mass Flow Technology 본문 STP 정의 | 아니오 |

### `momentive_quartz_properties`

저자 미상 (연도 미상). Quartz Properties (fused quartz typical properties). Momentive Technologies.

- 접근: 무료
- 받는 방법: 무료 웹 페이지
- 주소: https://momentivetech.com/?p=13612

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `fused_quartz_cp_20c_momentive` | specific_heat | 670 | J/(kg*K) | 규모 확인 | Momentive Technologies 'Quartz Properties' 페이지, Mechanical/Thermal 표 | 아니오 |
| `fused_quartz_design_tensile_strength_momentive` | tensile_strength | 48 | MPa | 장치 사양 | Momentive Technologies 'Quartz Properties' 페이지, Mechanical Properties (4.8e7 Pa, 7000 psi) | 아니오 |

### `moov_alpha303i_listing`

저자 미상 (연도 미상). Used TEL Alpha-303i listing. Moov. — 서지 미확인

- 접근: 무료
- 받는 방법: Moov 중고 장비 목록에서 TEL alpha303i

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `alpha303i_listing_forks` | transfer_forks | 5 | 1 | 장치 사양 | — | 아니오 |
| `alpha303i_listing_load_ports` | load_ports | 2 | 1 | 장치 사양 | — | 아니오 |
| `alpha303i_listing_stocker_carriers` | stocker_capacity | 16 | 1 | 장치 사양 | — | 아니오 |

### `neufeld_jcp_1972`

Neufeld, Janzen, Aziz (1972). Empirical Equations to Calculate 16 of the Transport Collision Integrals Omega(l,s)* for the Lennard-Jones (12-6) Potential. Journal of Chemical Physics 57(3), 1100-1102. `doi:10.1063/1.1678363`

- 접근: 유료
- 받는 방법: AIP Publishing(pubs.aip.org) 유료. 사용자가 PDF 를 받아 줌(저장소에는 넣지 않음)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `neufeld1972_omega11_A` | lj_collision_integral_coefficient_A | 1.06036 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (1,1) 행 | 예 |
| `neufeld1972_omega11_B` | lj_collision_integral_coefficient_B | 0.1561 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (1,1) 행 | 예 |
| `neufeld1972_omega11_C` | lj_collision_integral_coefficient_C | 0.193 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (1,1) 행 | 예 |
| `neufeld1972_omega11_D` | lj_collision_integral_coefficient_D | 0.47635 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (1,1) 행 | 예 |
| `neufeld1972_omega11_E` | lj_collision_integral_coefficient_E | 1.03587 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (1,1) 행 | 예 |
| `neufeld1972_omega11_F` | lj_collision_integral_coefficient_F | 1.52996 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (1,1) 행 | 예 |
| `neufeld1972_omega11_G` | lj_collision_integral_coefficient_G | 1.76474 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (1,1) 행 | 예 |
| `neufeld1972_omega11_H` | lj_collision_integral_coefficient_H | 3.89411 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (1,1) 행 | 예 |
| `neufeld1972_omega22_A` | lj_collision_integral_coefficient_A | 1.16145 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |
| `neufeld1972_omega22_B` | lj_collision_integral_coefficient_B | 0.14874 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |
| `neufeld1972_omega22_C` | lj_collision_integral_coefficient_C | 0.52487 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |
| `neufeld1972_omega22_D` | lj_collision_integral_coefficient_D | 0.7732 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |
| `neufeld1972_omega22_E` | lj_collision_integral_coefficient_E | 2.16178 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |
| `neufeld1972_omega22_F` | lj_collision_integral_coefficient_F | 2.43787 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |
| `neufeld1972_omega22_P` | lj_collision_integral_coefficient_P | 7.27371 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |
| `neufeld1972_omega22_R` | lj_collision_integral_coefficient_R | -0.0006435 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |
| `neufeld1972_omega22_S` | lj_collision_integral_coefficient_S | 18.0323 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |
| `neufeld1972_omega22_W` | lj_collision_integral_coefficient_W | -0.7683 | 1 | 엔진 입력 | J. Chem. Phys. 57, p.1101 표 I, (2,2) 행 | 예 |

### `nist_janaf_si`

Chase (1998). NIST-JANAF Thermochemical Tables, Silicon (reference state), table Si-001. NIST. `JANAF Si-001`

- 접근: 무료
- 받는 방법: 무료: janaf.nist.gov 에서 'Si-001'
- 주소: https://janaf.nist.gov/tables/Si-001.txt

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_cp_janaf` | 실측 표 (15행) | temperature, cp | 열별 | 엔진 입력 | JANAF 표 Si-001 (Si1(ref)), T, Cp 열 | 아니오 |

### `nist_janaf_sih4`

Chase (1998). NIST-JANAF Thermochemical Tables, Silane (SiH4) ideal gas, table H-093. NIST. `JANAF H-093`

- 접근: 무료
- 받는 방법: 무료: janaf.nist.gov 에서 'H-093' (탭 구분 텍스트 다운로드 가능)
- 주소: https://janaf.nist.gov/tables/H-093.txt
- 이 출처를 인용한 곳: `chemicals_py_package`, `chemicals_py_package (sih4_S0_298_janaf)`, `chemicals_py_package (sih4_cp_298_janaf)`, `chemicals_py_package (sih4_dHf_298_janaf)`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `sih4_janaf_h093` | 실측 표 (13행) | temperature, cp, S, H_minus_H298 | 열별 | 규모 확인 | janaf.nist.gov/tables/H-093.txt | 아니오 |

### `nist_slowflows_page`

저자 미상 (연도 미상). Gas Flow Standard for Calibrating and Modeling Meters Used to Measure Semiconductor Process Gases - SlowFlowS. NIST Fluid Metrology Group.

- 접근: 무료
- 받는 방법: 무료 웹 페이지
- 주소: https://www.nist.gov/node/1818941

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `sccm_reference_nist_slowflows` | standard_flow_reference_temperature | 274.15 | K | 장치 사양 | SlowFlowS 페이지 본문 'sccm (standard cm3/min at 274.15 K and 101.325 kPa)' | 아니오 |
| `sccm_reference_nist_slowflows_pressure` | standard_flow_reference_pressure | 101325 | Pa | 장치 사양 | SlowFlowS 페이지 본문 | 아니오 |

### `park_choi_cho_ksme_2000`

Park, Choi, Cho (2000). 저압 증기 화합물 증착 공정에서 복사열전달 및 물질전달 해석 (Analysis of Radiative Heat Transfer and Mass Transfer During Multi-Wafer Low Pressure Chemical Vapor Deposition Process). 대한기계학회논문집 B 24(1), 9-20. `doi:10.22634/KSME-B.2000.24.1.9`

- 접근: 무료
- 받는 방법: 무료: 코리아사이언스 논문 페이지의 PDF 버튼 (이 작업 공간에서는 사이트가 막혀 직접 못 받음)
- 주소: https://koreascience.kr/article/JAKO200027542983826.page
- 장치: horizontal multiwafer LPCVD, 150 wafers (2차원 모델)
- 이 출처가 가리키는 출처: `duverneuil_couderc_1992`, `jensen_graves_1983`, `roenigk_jensen_1985`, `houf_grcar_breiland_1993`, `badgwell_jes_1992`, `badgwell_jes_wafer_temperature`, `coronell_jensen_1994`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `h2_lj_epsilon_park` | lennard_jones_epsilon_over_k | 59.7 | K | 엔진 입력 | 대한기계학회논문집 B 24(1) 표 3, p.16 (PDF p8) | 예 |
| `h2_lj_sigma_park` | lennard_jones_sigma | 2.827 | angstrom | 엔진 입력 | 대한기계학회논문집 B 24(1) 표 3, p.16 (PDF p8) | 예 |
| `park2000_furnace_radius` | heater_radius | 18 | cm | 장치 사양 | 대한기계학회논문집 B 24(1) 표 2, p.15 (PDF p7) | 예 |
| `park2000_quartz_tube_thickness` | tube_wall_thickness | 5 | mm | 장치 사양 | 대한기계학회논문집 B 24(1) 표 2, p.15 (PDF p7) | 예 |
| `park2000_wafer_thickness` | wafer_thickness | 0.5 | mm | 장치 사양 | 대한기계학회논문집 B 24(1) 표 2, p.15 (PDF p7) | 예 |
| `sih4_lj_epsilon_park` | lennard_jones_epsilon_over_k | 207.6 | K | 엔진 입력 | 대한기계학회논문집 B 24(1) 표 3, p.16 (PDF p8) | 예 |
| `sih4_lj_sigma_park` | lennard_jones_sigma | 4.084 | angstrom | 엔진 입력 | 대한기계학회논문집 B 24(1) 표 3, p.16 (PDF p8) | 예 |
| `sih4_surface_activation_temperature_park` | activation_temperature | 18500 | K | 문헌 맞춤값(비교용) | 대한기계학회논문집 B 24(1) 식 (28), p.16 (PDF p8) | 예 |
| `sih4_surface_k1_badgwell` | arrhenius_prefactor | 2e+09 | mol/(m^2*s*atm) | 문헌 맞춤값(비교용) | 대한기계학회논문집 B 24(1) 표 4, p.16 (PDF p8) (원 출처 `badgwell_jes_1992`) | 예 |
| `sih4_surface_k1_roenigk_jensen` | arrhenius_prefactor | 1.6e+09 | mol/(m^2*s*atm) | 문헌 맞춤값(비교용) | 대한기계학회논문집 B 24(1) 표 4, p.16 (PDF p8) (원 출처 `roenigk_jensen_1985`) | 예 |
| `sih4_surface_k2_badgwell` | h2_inhibition_constant | 370 | atm^-0.5 | 문헌 맞춤값(비교용) | 대한기계학회논문집 B 24(1) 표 4, p.16 (PDF p8) (원 출처 `badgwell_jes_1992`) | 예 |
| `sih4_surface_k2_roenigk_jensen` | h2_inhibition_constant | 60 | atm^-0.5 | 문헌 맞춤값(비교용) | 대한기계학회논문집 B 24(1) 표 4, p.16 (PDF p8) (원 출처 `roenigk_jensen_1985`) | 예 |
| `sih4_surface_k3_badgwell` | sih4_inhibition_constant | 110000 | 1/atm | 문헌 맞춤값(비교용) | 대한기계학회논문집 B 24(1) 표 4, p.16 (PDF p8) (원 출처 `badgwell_jes_1992`) | 예 |
| `sih4_surface_k3_roenigk_jensen` | sih4_inhibition_constant | 70000 | 1/atm | 문헌 맞춤값(비교용) | 대한기계학회논문집 B 24(1) 표 4, p.16 (PDF p8) (원 출처 `roenigk_jensen_1985`) | 예 |

### `park_kjmr_1991`

박영진, 전하웅, 이승석, 이석희, 우상호, 김종철, 박헌섭, 천희곤, 오계환 (1991). 반구형 LPCVD 다결정 실리콘 박막의 구조 및 특성 (Structure and Properties of Hemispherical Grain LPCVD Polycrystalline Silicon Films). 한국재료학회지 (Korean Journal of Materials Research) 1(2), 77-85.

- 접근: 확인 필요
- 받는 방법: 2026-12 사용자가 국내 학술 DB 에서 받아 줌(스캔본). PDF 는 저장소에 넣지 않는다
- 장치: Anicon vertical LPCVD, 100% SiH4, 6 inch, 570-615 °C, <=1000 mTorr, <=300 sccm

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `park1991_amorphous_crystalline_570C` | structure_observation_temperature | 570 | degC | 검증 | 한국재료학회지 1(2) 1991, 그림 7·8, 본문 p.82 | 예 |
| `park1991_ea_1000mtorr` | apparent_activation_energy | 16.34 | kcal/mol | 문헌 맞춤값(비교용) | 한국재료학회지 1(2) 1991, 그림 3·본문 p.79 | 예 |
| `park1991_ea_500mtorr` | apparent_activation_energy | 19.05 | kcal/mol | 문헌 맞춤값(비교용) | 한국재료학회지 1(2) 1991, 그림 3·본문 p.79 | 예 |
| `park1991_fig3` | 실측 표 (18행) | pressure, temperature, growth_rate | 열별 | 검증 | 한국재료학회지 1(2), 그림 3 (p.79) | 아니오 |
| `park1991_hsg_area_gain` | surface_area_ratio | 2 | 1 | 검증 | 한국재료학회지 1(2) 1991, 그림 6·본문 p.81 | 예 |
| `park1991_hsg_temperature_1000mtorr` | hsg_transition_temperature | 610 | degC | 검증 | 한국재료학회지 1(2) 1991, 본문 p.79, 그림 4 (p.80) | 예 |
| `park1991_hsg_temperature_100mtorr` | hsg_transition_temperature | 580 | degC | 검증 | 한국재료학회지 1(2) 1991, 본문 p.79, 그림 4 (p.80) | 예 |
| `park1991_hsg_temperature_300mtorr` | hsg_transition_temperature | 595 | degC | 검증 | 한국재료학회지 1(2) 1991, 본문 p.79, 그림 4 (p.80) | 예 |
| `park1991_hsg_temperature_500mtorr` | hsg_transition_temperature | 600 | degC | 검증 | 한국재료학회지 1(2) 1991, 본문 p.79, 그림 4 (p.80) | 예 |

### `raghunath_lin_si3h8_kinetics`

Raghunath, Lin (2013). Ab Initio Chemical Kinetics for SiH2 + Si2H6 and SiH3 + Si2H5 Reactions and the Related Unimolecular Decomposition of Si3H8 under a-Si/H CVD Conditions. Journal of Physical Chemistry A 117, 10811-10823. `10.1021/jp407553a` — 서지 미확인

- 접근: 무료
- 받는 방법: 무료: 국립양밍교통대(NYCU) 기관 저장소 ir.lib.nycu.edu.tw 핸들 11536/22965 의 PDF (WebFetch 로 읽음)
- 주소: https://ir.lib.nycu.edu.tw/bitstream/11536/22965/1/000326259700002.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `k1_sih2_si2h6_to_si3h8_kinf_A_raghunath_lin` | arrhenius_prefactor_high_pressure_limit | 2.55e+07 | cm^3/(molecule*s) | 규모 확인 | 표 4 k∞ 행 (p.10816), k = A·T^n·exp(-Ea/RT), 표 범위 300-600 K | 아니오 |
| `si3h8_decomposition_h2_sih3sihsih_kinf_A_raghunath_lin` | arrhenius_prefactor_high_pressure_limit | 8.86e+12 | 1/s | 규모 확인 | 표 6 Si3H8 → H2 + SiH3SiH2SiH, k∞ 행 (p.10821), k = A·T^n·exp(-Ea/RT), 표 범위 300-1000 K | 아니오 |
| `si3h8_decomposition_h2_sisih32_kinf_A_raghunath_lin` | arrhenius_prefactor_high_pressure_limit | 9.46e+22 | 1/s | 규모 확인 | 표 6 Si3H8 → H2 + Si(SiH3)2, k∞ 행 (p.10821), k = A·T^n·exp(-Ea/RT), 표 범위 300-1000 K | 아니오 |
| `si3h8_decomposition_sih3_si2h5_kinf_A_raghunath_lin` | arrhenius_prefactor_high_pressure_limit | 2.02e+23 | 1/s | 규모 확인 | 표 6 Si3H8 → SiH3 + Si2H5, k∞ 행 (p.10821), k = A·T^n·exp(-Ea/RT), 표 범위 300-1000 K | 아니오 |
| `si3h8_decomposition_sih4_sih3sih_kinf_A_raghunath_lin` | arrhenius_prefactor_high_pressure_limit | 8.59e+38 | 1/s | 규모 확인 | 표 6 Si3H8 → SiH4 + SiH3SiH, k∞ 행 (p.10821), k = A·T^n·exp(-Ea/RT), 표 범위 300-1000 K | 아니오 |
| `si3h8_decomposition_to_sih2_si2h6_kinf_A_raghunath_lin` | arrhenius_prefactor_high_pressure_limit | 7.64e+33 | 1/s | 규모 확인 | 표 6 Si3H8 → SiH2 + Si2H6, k∞ 행 (p.10821), k = A·T^n·exp(-Ea/RT), 표 범위 300-1000 K | 아니오 |
| `si3h8_heat_of_formation_0K_raghunath_lin` | standard_enthalpy_of_formation_0K | 33.5 | kcal/mol | 규모 확인 | 표 2 (p.10814) | 아니오 |
| `sih2_plus_si2h6_to_si3h8_exothermicity_raghunath_lin` | reaction_enthalpy | -55 | kcal/mol | 규모 확인 | 초록 (저장소 페이지) | 아니오 |

### `ravindra_1998_emissivity`

Ravindra, Abedrabbo, Chen, Tong, Nanda, Speranza (1998). Temperature-Dependent Emissivity of Silicon-Related Materials and Structures. IEEE Transactions on Semiconductor Manufacturing 11(1), 30-39. `doi:10.1109/66.661282`

- 접근: 무료
- 받는 방법: IEEE Xplore (건국대 IEL) 또는 ResearchGate 저자 공개본
- 이 출처가 가리키는 출처: `sato_jjap_1967`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_spectral_emissivity_3p5um_sato` | spectral_emissivity | 0.7 | 1 | 규모 확인 | IEEE TSM 11(1) p.30 서론 끝 (PDF p1) (원 출처 `sato_jjap_1967`) | 예 |

### `refractiveindex_info_database`

Polyanskiy (2024). refractiveindex.info database (YAML data files). GitHub polyanskiy/refractiveindex.info-database (CC0 1.0). `Polyanskiy, Sci. Data 11, 94 (2024)`

- 접근: 무료
- 받는 방법: 무료: GitHub 저장소 (CC0, 저작권 포기). database/data/main/Si, SiO2 폴더
- 주소: https://github.com/polyanskiy/refractiveindex.info-database
- 이 출처가 가리키는 출처: `sik_jap_1998`, `li_jpcrd_1980`, `kitamura_ao_2007`, `malitson_josa_1965`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `asi_nk_pierce1972` | 실측 표 (46행) | wavelength, n, k | 열별 | 엔진 입력 | refractiveindex.info-database database/data/main/Si/nk/Pierce.yml (CC0) (원 출처 `pierce_spicer_prb_1972`) | 예 |
| `fused_silica_sellmeier_malitson` | 실측 표 (3행) | B, C | 열별 | 엔진 입력 | refractiveindex.info-database database/data/main/SiO2/nk/Malitson.yml, DATA formula 1 coefficients (CC0) (원 출처 `malitson_josa_1965`) | 예 |
| `si_n_ir_li` | 실측 표 (210행) | temperature, wavelength, n | 열별 | 엔진 입력 | refractiveindex.info-database database/data/main/Si/nk/Li-{293K,400K,500K,600K,700K,750K}.yml (CC0) (원 출처 `li_jpcrd_1980`) | 예 |
| `si_nk_green2008` | 실측 표 (121행) | wavelength, n, k | 열별 | 엔진 입력 | refractiveindex.info-database database/data/main/Si/nk/Green-2008.yml (CC0) (원 출처 `green_semsc_2008`) | 예 |
| `si_nk_sik1998` | 실측 표 (235행) | temperature, wavelength, n, k | 열별 | 엔진 입력 | refractiveindex.info-database database/data/main/Si/nk/Sik-{25C,250C,500C,700C,850C}.yml (CC0) (원 출처 `sik_jap_1998`) | 예 |
| `si_nk_vuye1993` | 실측 표 (1161행) | temperature, wavelength, n, k | 열별 | 엔진 입력 | refractiveindex.info-database database/data/main/Si/nk/Vuye-{20C,100C,...,450C}.yml (CC0) (원 출처 `vuye_tsf_1993`) | 예 |
| `sio2_nk_popova` | 실측 표 (200행) | wavelength, n, k | 열별 | 엔진 입력 | refractiveindex.info-database database/data/main/SiO2/nk/Popova.yml (CC0) (원 출처 `kitamura_ao_2007`) | 예 |

### `sachs_prueger_guerrieri_1992`

Sachs, Prueger, Guerrieri (1992). An Equipment Model for Polysilicon LPCVD. IEEE Transactions on Semiconductor Manufacturing 5(1), 3-13.

- 접근: 유료
- 받는 방법: IEEE Xplore (건국대 IEL 구독으로 Badgwell 1993 과 같은 경로). 제목으로 검색
- 장치: horizontal tube furnace, polysilicon (MIT)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `sachs1992_boat_length` | boat_length | 15.25 | cm | 장치 사양 | Sachs 외 IEEE TSM 5(1) 1992, II-A 장비 설명, p.4 (PDF p2) | 예 |
| `sachs1992_figs4_7` | 실측 표 (52행) | figure, wafer, growth_rate | 열별 | 검증 | IEEE TSM 5(1) 그림 4(p.9), 그림 5·6·7(p.10) | 예 |
| `sachs1992_liner_inner_diameter` | tube_inner_diameter | 214 | mm | 장치 사양 | Sachs 외 IEEE TSM 5(1) 1992, II-A 장비 설명, p.4 (PDF p2) | 예 |
| `sachs1992_process_tube_inner_diameter` | tube_inner_diameter | 230 | mm | 장치 사양 | Sachs 외 IEEE TSM 5(1) 1992, II-A 장비 설명, p.4 (PDF p2) | 예 |
| `sachs1992_process_tube_length` | tube_length | 224.8 | cm | 장치 사양 | Sachs 외 IEEE TSM 5(1) 1992, II-A 장비 설명, p.4 (PDF p2) | 예 |
| `sachs1992_wafer_spacing` | wafer_spacing | 0.48 | cm | 장치 사양 | Sachs 외 IEEE TSM 5(1) 1992, II-A 장비 설명, p.4 (PDF p2) | 예 |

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

### `sandia_silane_mechanism_pychemkin`

Ho, Coltrin, Breiland (1994). Sandia silane CVD gas and surface mechanism (CHEMKIN format), as shipped in ansys/pychemkin examples/data/SICH4_CVD. GitHub ansys/pychemkin (MIT License), commit 5e7d8c8240015c6256353ce16813765d559d83c2.

- 접근: 무료
- 받는 방법: 무료: GitHub 에서 저장소를 받거나 폴더의 sih4_cvd_chem.inp, sih4_cvd_surf.inp 두 파일을 받음 (MIT 라이선스)
- 주소: https://github.com/ansys/pychemkin/tree/main/examples/data/SICH4_CVD
- 이 출처가 가리키는 출처: `ho_1994_jpc`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `h2_desorption_A_sandia` | arrhenius_prefactor | 1.754e+20 | cm^2/(mol*s) | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_surf.inp 35–36행 (원 출처 `ho_1994_jpc`) | 예 |
| `h2_desorption_Ea_sandia` | activation_energy | 47000 | cal/mol | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_surf.inp 35행 (원 출처 `ho_1994_jpc`) | 예 |
| `si2h6_dissociative_adsorption_A_sandia` | arrhenius_prefactor | 8.39e+27 | cm^5/(mol^2*s) | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_surf.inp 41행 (원 출처 `ho_1994_jpc`) | 예 |
| `si2h6_to_sih4_sih2_k0_A_sandia` | arrhenius_prefactor | 5.09e+53 | cm^3/(mol*s) | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 96행 (LOW) (원 출처 `ho_1994_jpc`) | 예 |
| `si2h6_to_sih4_sih2_k0_Ea_sandia` | activation_energy | 56034 | cal/mol | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 96행 (LOW) (원 출처 `ho_1994_jpc`) | 예 |
| `si2h6_to_sih4_sih2_k0_beta_sandia` | temperature_exponent | -10.37 | 1 | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 96행 (LOW) (원 출처 `ho_1994_jpc`) | 예 |
| `si2h6_to_sih4_sih2_kinf_A_sandia` | arrhenius_prefactor | 1.81e+10 | 1/s | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 95행 (주석 A3) (원 출처 `ho_1994_jpc`) | 예 |
| `si2h6_to_sih4_sih2_kinf_Ea_sandia` | activation_energy | 50203 | cal/mol | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 95행 (원 출처 `ho_1994_jpc`) | 예 |
| `si2h6_to_sih4_sih2_kinf_beta_sandia` | temperature_exponent | 1.747 | 1 | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 95행 (원 출처 `ho_1994_jpc`) | 예 |
| `si_surface_site_density_sandia` | surface_site_density | 2.2524e-09 | mol/cm^2 | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_surf.inp 11행 (SDEN) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_eff_sih4_sandia` | third_body_efficiency | 4 | 1 | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 72행 (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_k0_A_sandia` | arrhenius_prefactor | 5.214e+29 | cm^3/(mol*s) | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 70행 (LOW) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_k0_Ea_sandia` | activation_energy | 57550 | cal/mol | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 70행 (LOW) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_k0_beta_sandia` | temperature_exponent | -3.545 | 1 | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 70행 (LOW) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_kinf_A_sandia` | arrhenius_prefactor | 3.119e+09 | 1/s | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 69행 (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_kinf_Ea_sandia` | activation_energy | 54710 | cal/mol | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 69행 (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_kinf_beta_sandia` | temperature_exponent | 1.669 | 1 | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 69행 (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_troe_T1_sandia` | troe_parameter | 209.4 | K | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 71행 (TROE) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_troe_T2_sandia` | troe_parameter | 2760 | K | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 71행 (TROE) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_troe_T3_sandia` | troe_parameter | 888.3 | K | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 71행 (TROE) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_decomp_troe_a_sandia` | troe_parameter | -0.4984 | 1 | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_chem.inp 71행 (TROE) (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_dissociative_adsorption_A_sandia` | arrhenius_prefactor | 8.39e+26 | cm^5/(mol^2*s) | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_surf.inp 34행 (원 출처 `ho_1994_jpc`) | 예 |
| `sih4_dissociative_adsorption_Ea_sandia` | activation_energy | 37450 | cal/mol | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_surf.inp 34행 (원 출처 `ho_1994_jpc`) | 예 |
| `sihx_unsaturated_sticking_sandia` | sticking_coefficient | 1 | 1 | 엔진 입력 | examples/data/SICH4_CVD/sih4_cvd_surf.inp 37–45행 (STICK) (원 출처 `ho_1994_jpc`) | 예 |

### `sato_jjap_1967`

Sato (1967). Spectral Emissivity of Silicon. Japanese Journal of Applied Physics 6(3), 339-347.

- 접근: 유료
- 받는 방법: IOPscience(JJAP). 2026-12 사용자가 PDF 를 받아 줌(스캔본, 글자 층 없음). PDF 는 저장소에 넣지 않는다
- 이 출처를 인용한 곳: `ravindra_1998_emissivity`, `ravindra_1998_emissivity (si_spectral_emissivity_3p5um_sato)`, `timans_jap_1993`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_fc_absorption_sato1967` | 실측 표 (15행) | wavelength, temperature, alpha | 열별 | 검증 | Jpn. J. Appl. Phys. 6, 339 (1967), 그림 9 (p.344, PDF p6) | 아니오 |
| `si_intrinsic_onset_sato1967` | intrinsic_onset_temperature | 570 | K | 검증 | Jpn. J. Appl. Phys. 6, 339 (1967), 본문 p.343 | 예 |
| `si_spectral_emissivity_065um_sato1967` | spectral_emissivity | 0.6 | 1 | 검증 | Jpn. J. Appl. Phys. 6, 339 (1967), 본문 p.342 | 예 |
| `si_spectral_emissivity_flat_sato1967` | spectral_emissivity | 0.7 | 1 | 검증 | Jpn. J. Appl. Phys. 6, 339 (1967), 그림 3 (p.341) 과 본문 | 아니오 |

### `schoof_jp4_2002`

Schoof, Kleijn, Van den Akker, Oosterlaken, Terhorst, Huussen (2002). Simulation and validation of SiO2 LPCVD from TEOS in a vertical 300 mm multi-wafer reactor. J. Phys. IV France 12, Pr4-51 (EUROCVD 13).

- 접근: 유료
- 받는 방법: EDP Sciences(Journal de Physique IV). 2026-12 사용자가 PDF 를 받아 줌. PDF 는 저장소에 넣지 않는다
- 장치: ASM A412 vertical hot-wall LPCVD, 300 mm x 120 wafers, TEOS SiO2
- 이 출처를 인용한 곳: `ul_vertical_300mm_teos`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `a412_s8_reverse_dG` | gibbs_energy_adjustment | 11 | kJ/mol | 문헌 맞춤값(비교용) | J. Phys. IV 12, Pr4-51, 반응식 절 (Pr4-53) | 예 |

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

### `shanks_physrev_1963`

Shanks, Maycock, Sidles, Danielson (1963). Thermal Conductivity of Silicon from 300 to 1400 K. Physical Review 130(5), 1743-1748 (1 June 1963).

- 접근: 유료
- 받는 방법: APS(Physical Review). 2026-12 사용자가 PDF 를 받아 줌. PDF 는 저장소에 넣지 않는다

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_cp_shanks1963` | 실측 표 (12행) | temperature, cp | 열별 | 검증 | Phys. Rev. 130, 1743 (1963), 표 II (p.1745, PDF p3) | 예 |
| `si_k_shanks1963` | 실측 표 (12행) | temperature, k | 열별 | 엔진 입력 | Phys. Rev. 130, 1743 (1963), 표 III (p.1745, PDF p3) | 예 |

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

### `sinniah_1989_h2_desorption`

Sinniah, Sherman, Lewis, Weinberg, Yates, Janda (1989). Hydrogen desorption from the monohydride phase on Si(100). Phys. Rev. Lett. 62, 567 (1989); J. Chem. Phys. 92, 5700 (1990).

- 접근: 무료
- 받는 방법: 무료: 같은 내용의 ONR 기술 보고서 27호 PDF (typeset.io 등). 초록은 scilit

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `h2_desorption_Ea_sinniah` | activation_energy | 45 | kcal/mol | 엔진 입력 | 초록 (scilit), 레이저 유도 열탈착, 덮임 0.006–1.0 단층 | 아니오 |

### `smc_ap74_guide`

저자 미상 (연도 미상). AP74 and AP74B Application Guide (PN 423 Rev 2). SMC. — 서지 미확인

- 접근: 무료
- 받는 방법: SMC 기술 자료 PN-423

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `smc_sih4_cylinder_change_pressure` | cylinder_change_pressure | 200 | psig | 장치 사양 | — | 아니오 |

### `svcs_vertical_furnace_guide`

저자 미상 (2022). Vertical Furnaces Reference Guide. SVCS. — 서지 미확인

- 접근: 무료
- 받는 방법: SVCS 제품 안내서

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `svcs_vertical_cooling_water` | cooling_water_flow | 10–15 | L/min | 장치 사양 | — | 아니오 |
| `svcs_vertical_exhaust_flow` | exhaust_flow | 170 | m^3/h | 장치 사양 | — | 아니오 |

### `svehla_nasa_tr_r132`

Svehla (1962). Estimated Viscosities and Thermal Conductivities of Gases at High Temperatures. NASA Technical Report R-132.

- 접근: 무료
- 받는 방법: 무료: NASA NTRS 19630012982 페이지의 PDF (미국 정부 저작물, 공개). 사용자가 받아 줌, 표 I(a)·III 를 이미지로 대조
- 주소: https://ntrs.nasa.gov/citations/19630012982
- 이 출처를 인용한 곳: `badgwell_ieee_tsm_1993`, `badgwell_ieee_tsm_1993 (h2_thermal_conductivity_badgwell)`, `badgwell_ieee_tsm_1993 (n2_thermal_conductivity_badgwell)`, `badgwell_ieee_tsm_1993 (sih4_thermal_conductivity_badgwell)`, `poling_properties_gases_liquids`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `ar_lj_epsilon_svehla` | lennard_jones_epsilon_over_k | 93.3 | K | 엔진 입력 | NASA TR R-132 표 I(a), p.20 (PDF p22) | 예 |
| `ar_lj_sigma_svehla` | lennard_jones_sigma | 3.542 | angstrom | 엔진 입력 | NASA TR R-132 표 I(a), p.20 (PDF p22) | 예 |
| `h2_lj_epsilon_svehla` | lennard_jones_epsilon_over_k | 59.7 | K | 엔진 입력 | NASA TR R-132 표 I(a), p.22 (PDF p24) | 예 |
| `h2_lj_sigma_svehla` | lennard_jones_sigma | 2.827 | angstrom | 엔진 입력 | NASA TR R-132 표 I(a), p.22 (PDF p24) | 예 |
| `he_lj_epsilon_svehla` | lennard_jones_epsilon_over_k | 10.22 | K | 엔진 입력 | NASA TR R-132 표 I(a), p.22 (PDF p24) | 예 |
| `he_lj_sigma_svehla` | lennard_jones_sigma | 2.551 | angstrom | 엔진 입력 | NASA TR R-132 표 I(a), p.22 (PDF p24) | 예 |
| `n2_lj_epsilon_svehla` | lennard_jones_epsilon_over_k | 71.4 | K | 엔진 입력 | NASA TR R-132 표 I(a), p.23 (PDF p25) | 예 |
| `n2_lj_sigma_svehla` | lennard_jones_sigma | 3.798 | angstrom | 엔진 입력 | NASA TR R-132 표 I(a), p.23 (PDF p25) | 예 |
| `sih4_lj_epsilon_svehla` | lennard_jones_epsilon_over_k | 207.6 | K | 엔진 입력 | NASA TR R-132 표 I(a), p.24 (PDF p26) | 예 |
| `sih4_lj_sigma_svehla` | lennard_jones_sigma | 4.084 | angstrom | 엔진 입력 | NASA TR R-132 표 I(a), p.24 (PDF p26); 표 III p.109 머리말에 같은 값 | 예 |
| `sih4_molar_mass_svehla` | molar_mass | 32.12 | g/mol | 규모 확인 | NASA TR R-132 표 III p.109 (PDF p111) SiH4 머리말 | 예 |
| `svehla1962_sih4_transport` | 실측 표 (15행) | temperature, cp_over_R, viscosity, thermal_conductivity_translational, thermal_conductivity_internal, thermal_conductivity_total | 열별 | 규모 확인 | NASA TR R-132 표 III, p.109 (PDF p111) 오른쪽 SiH4 칸 | 예 |

### `swenson_jpcrd_1983`

Swenson (1983). Recommended Values for the Thermal Expansivity of Silicon from 0 to 1000 K. J. Phys. Chem. Ref. Data 12, 179-182. `doi:10.1063/1.555681`

- 접근: 무료
- 받는 방법: 무료: NIST JPCRD 재인쇄 PDF
- 주소: https://srd.nist.gov/jpcrdreprint/1.555681.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_thermal_expansion_swenson1983` | 실측 표 (19행) | temperature, alpha, dL_over_L20 | 열별 | 엔진 입력 | J. Phys. Chem. Ref. Data 12, 179 (1983), 표 2 (p.181) | 예 |

### `swihart_jpcb_1999`

Swihart, Girshick (1999). Thermochemistry and kinetics of silicon hydride cluster formation during thermal decomposition of silane. Journal of Physical Chemistry B. — 서지 미확인

- 접근: 무료
- 받는 방법: 무료: 저자 홈페이지 재인쇄본 PDF
- 주소: https://www.eng.buffalo.edu/~swihart/Reprints/Swihart_JPhysChemB_1999.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si3h8_silylene_elimination_prefactor_swihart` | arrhenius_prefactor | 2e+15 | 1/s | 규모 확인 | 표 3 (WebFetch 요약이 p.68 로 적음) | 아니오 |

### `tel_alpha8_spec_sheet`

저자 미상 (연도 미상). Technical spec for vertical furnace TS4000 / TEL Alpha 8 series (model ALPHA-8S-C), 매각 공고용 사양서. 공매 사이트(openbare-verkopen.be) 게시 PDF. — 서지 미확인

- 접근: 무료
- 받는 방법: 검색 결과로 확인한 공매 공고 PDF. 주소는 원문 대조 전이라 적지 않음

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `tel_alpha8_boat_production_wafers` | boat_production_wafer_count | 150 | 1 | 장치 사양 | — | 아니오 |
| `tel_alpha8_boat_slot_count` | boat_slot_count | 170 | 1 | 장치 사양 | — | 아니오 |
| `tel_alpha8_heater_zone_count` | heater_zone_count | 5 | 1 | 장치 사양 | — | 아니오 |

### `tempress_m220_process_manual`

저자 미상 (연도 미상). Tempress M220 Process Manual (M220_383_02), horizontal diffusion/LPCVD furnace. Tempress Systems (사본 Univ. of Arizona 클린룸). `M220_383_02` — 서지 미확인

- 접근: 무료
- 받는 방법: 무료: Univ. of Arizona 나노제작 센터 장비 문서
- 주소: https://nfc.arizona.edu/sites/default/files/2022-02/m220_383_02_process_manual.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `m220_alarm_abort_delay` | alarm_persistence_time | 30 | s | 장치 사양 | 3.3 절 | 아니오 |
| `m220_alarm_branch_delay` | alarm_persistence_time | 3 | s | 장치 사양 | 3.3 절 | 아니오 |
| `m220_boat_speed` | boat_load_speed | 300 | mm/min | 장치 사양 | 4.2.7 절 flat poly 01단계 | 아니오 |
| `m220_poly_pressure` | process_pressure | 250 | mTorr | 장치 사양 | 4.2.7 절 12단계 | 아니오 |
| `m220_poly_sih4_flow` | precursor_flow | 120 | sccm | 장치 사양 | 4.2.7 절 11단계 | 아니오 |
| `m220_poly_temperature` | process_temperature | 610 | degC | 장치 사양 | 4.2.7 절 | 아니오 |
| `m220_temperature_slope` | temperature_ramp_rate | 10 | degC/min | 장치 사양 | 4.2.7 절 00단계 | 아니오 |

### `tempress_m330_gas_cabinet_manual`

저자 미상 (연도 미상). Tempress gas cabinet manual (M330). Tempress Systems (사본 Univ. of Arizona). — 서지 미확인

- 접근: 무료
- 받는 방법: Univ. of Arizona 나노제작 센터 장비 문서 m330_01

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `tempress_lpcvd_delivery_pressure` | delivery_pressure | 20 | psig | 장치 사양 | — | 아니오 |
| `tempress_n2_regulator_pressure` | n2_supply_pressure | 30 | psig | 장치 사양 | — | 아니오 |

### `timans_jap_1993`

Timans (1993). Emissivity of Silicon at Elevated Temperatures. Journal of Applied Physics 74(10), 6353-6364. `doi:10.1063/1.355159`

- 접근: 유료
- 받는 방법: AIP Publishing (J. Appl. Phys.). 2026-12 사용자가 PDF 를 받아 줌. PDF 는 저장소에 넣지 않는다
- 이 출처가 가리키는 출처: `sato_jjap_1967`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si_bg_F1_quad_timans1993` | absorption_coefficient_factor | 392 | 1/(eV*cm) | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (7) p.6356 | 예 |
| `si_bg_F1_sqrt_timans1993` | absorption_coefficient_factor | 0.504 | eV^0.5/cm | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (7) p.6356 | 예 |
| `si_bg_F2_quad_timans1993` | absorption_coefficient_factor | 5760 | 1/(eV*cm) | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (8) p.6356 | 예 |
| `si_bg_F2_sqrt_timans1993` | absorption_coefficient_factor | 18.08 | eV^0.5/cm | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (8) p.6356 | 예 |
| `si_bg_alpha3_coef_timans1993` | absorption_coefficient_factor | 536 | 1/(eV*cm) | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (9) p.6357 | 예 |
| `si_bg_alpha4_coef_timans1993` | absorption_coefficient_factor | 988 | 1/(eV*cm) | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (10) p.6357 | 예 |
| `si_bg_x0_timans1993` | threshold_offset | 0.0055 | eV | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (7)·(8) p.6356 | 예 |
| `si_eg0_timans1993` | band_gap_at_0K | 1.155 | eV | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (11) p.6357 | 예 |
| `si_eg_varshni_A_timans1993` | varshni_alpha | 0.000473 | eV/K | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (11) p.6357 | 예 |
| `si_eg_varshni_B_timans1993` | varshni_beta | 635 | K | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (11) p.6357 | 예 |
| `si_fc_sato_fit_prefactor_timans1993` | free_carrier_absorption_prefactor | 0.175 | 1/(cm*um^2*K^1.5) | 문헌 맞춤값(비교용) | J. Appl. Phys. 74, 6353 (1993), 식 (24) p.6362 | 예 |
| `si_fc_sato_fit_temperature_timans1993` | free_carrier_absorption_activation_temperature | 7000 | K | 문헌 맞춤값(비교용) | J. Appl. Phys. 74, 6353 (1993), 식 (24)·(25) p.6362 | 예 |
| `si_fc_sigma_n_timans1993` | free_carrier_cross_section_coefficient | 1.01e-20 | cm^2/(um^2*K) | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (13) p.6357 | 예 |
| `si_fc_sigma_p_timans1993` | free_carrier_cross_section_coefficient | 5.1e-21 | cm^2/(um^2*K) | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (14) p.6357 | 예 |
| `si_fc_vm_prefactor_timans1993` | free_carrier_absorption_prefactor | 4.15e-05 | 1 | 문헌 맞춤값(비교용) | J. Appl. Phys. 74, 6353 (1993), 식 (25) p.6362 (원 출처 `vandenabeele_maex_jap_1992`) | 예 |
| `si_fc_vm_temperature_exponent_timans1993` | power_law_exponent | 2.95 | 1 | 문헌 맞춤값(비교용) | J. Appl. Phys. 74, 6353 (1993), 식 (25) p.6362 (원 출처 `vandenabeele_maex_jap_1992`) | 예 |
| `si_fc_vm_wavelength_exponent_timans1993` | power_law_exponent | 1.51 | 1 | 문헌 맞춤값(비교용) | J. Appl. Phys. 74, 6353 (1993), 식 (25) p.6362 (원 출처 `vandenabeele_maex_jap_1992`) | 예 |
| `si_opaque_onset_timans1993` | opacity_onset_temperature | 780 | degC | 검증 | J. Appl. Phys. 74, 6353 (1993), 4절 결과 p.6360 | 예 |
| `si_phonon_theta1_timans1993` | phonon_temperature | 212 | K | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (6) p.6356–6357 | 예 |
| `si_phonon_theta2_timans1993` | phonon_temperature | 670 | K | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (6) p.6356–6357 | 예 |
| `si_phonon_theta3_timans1993` | phonon_temperature | 1050 | K | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (9) p.6356–6357 | 예 |
| `si_phonon_theta4_timans1993` | phonon_temperature | 1420 | K | 엔진 입력 | J. Appl. Phys. 74, 6353 (1993), 식 (10) p.6356–6357 | 예 |
| `si_reflectance_timans1993` | normal_reflectance | 0.32 | 1 | 검증 | J. Appl. Phys. 74, 6353 (1993), p.6358 | 예 |
| `si_total_emissivity_heavily_doped_timans1993` | total_hemispherical_emissivity | 0.7 | 1 | 검증 | J. Appl. Phys. 74, 6353 (1993), 결론 p.6363 | 예 |
| `si_total_emissivity_light_280C_timans1993` | total_hemispherical_emissivity | 0.12 | 1 | 검증 | J. Appl. Phys. 74, 6353 (1993), 결론 p.6363 | 예 |
| `si_total_emissivity_light_limit_timans1993` | total_hemispherical_emissivity | 0.7 | 1 | 검증 | J. Appl. Phys. 74, 6353 (1993), 결론 p.6363 | 예 |

### `ul_vertical_300mm_teos`

Schoof, Kleijn, Van den Akker, Oosterlaken, Terhorst, Huussen (2002). Simulation of silicon dioxide deposition in a vertical 300 mm LPCVD furnace. Proc. ASME PVP2002 (Vol. 448-1, Computational Technologies for Fluid/Thermal/Structural/Chemical Systems), paper PVP2002-1541, pp.101-111. `PVP2002-1541`

- 접근: 유료
- 받는 방법: ASME Digital Collection. 2026-12 사용자가 PDF 를 받아 줌. PDF 는 저장소에 넣지 않는다
- 주소: https://pure.ul.ie/en/publications/simulation-of-silicon-dioxide-deposition-in-a-vertical-300-mm-lpc/
- 장치: ASM A412 vertical hot-wall LPCVD, 300 mm x 120 wafers, TEOS SiO2
- 이 출처가 가리키는 출처: `schoof_jp4_2002`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `a412_base_pressure` | process_pressure | 500 | mTorr | 규모 확인 | ASME PVP2002-1541 p.106 | 예 |
| `a412_base_temperature` | process_temperature | 928 | K | 규모 확인 | ASME PVP2002-1541 p.106 | 예 |
| `a412_base_teos_flow` | precursor_flow | 200 | sccm | 규모 확인 | ASME PVP2002-1541 p.106 | 예 |
| `a412_heater_zone_count` | heater_zone_count | 5 | 1 | 규모 확인 | ASME PVP2002-1541 p.104 | 예 |
| `a412_liner_diameter` | liner_inner_diameter | 372 | mm | 규모 확인 | ASME PVP2002-1541 p.104 | 예 |
| `a412_model_domain_height` | model_domain_height | 1219 | mm | 규모 확인 | ASME PVP2002-1541 그림 2 (p.102) | 아니오 |
| `a412_teos_apparent_Ea` | apparent_activation_energy | 146 | kJ/mol | 문헌 맞춤값(비교용) | ASME PVP2002-1541 p.108 | 예 |
| `a412_thickness_sd_T903` | within_wafer_thickness_std | 2 | percent | 규모 확인 | ASME PVP2002-1541 p.107–109 | 예 |
| `a412_thickness_sd_T978` | within_wafer_thickness_std | 4 | percent | 규모 확인 | ASME PVP2002-1541 p.107–109 | 예 |
| `a412_thickness_sd_p1500` | within_wafer_thickness_std | 2.5 | percent | 규모 확인 | ASME PVP2002-1541 p.107–109 | 예 |
| `a412_thickness_sd_p250` | within_wafer_thickness_std | 2 | percent | 규모 확인 | ASME PVP2002-1541 p.107–109 | 예 |
| `a412_wafer_count` | wafer_count | 120 | 1 | 규모 확인 | ASME PVP2002-1541 p.101 초록·p.104 | 예 |
| `a412_wafer_spacing` | wafer_spacing | 6.86 | mm | 규모 확인 | ASME PVP2002-1541 p.104 | 예 |
| `a412_wafer_thickness` | wafer_thickness | 0.775 | mm | 규모 확인 | ASME PVP2002-1541 p.104 | 예 |

### `us11450542_patent`

저자 미상 (연도 미상). Rounded vertical wafer vessel rods (US 11,450,542). USPTO. `US11450542`

- 접근: 무료
- 받는 방법: 무료: Google Patents 에서 US11450542 (같은 계열 US11908719, US12438023)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us11450542_wafer_pitch_vertical` | wafer_spacing | 6–10 | mm | 규모 확인 | US11450542 본문 ('typical vertical spacing ... about 6 mm to about 10 mm') | 아니오 |

### `us4657616_insitu_cvd_cleaner`

저자 미상 (연도 미상). In-situ CVD chamber cleaner (US 4657616). USPTO. `US4657616` — 서지 미확인

- 접근: 무료
- 받는 방법: 2026-12-23 5K 통합 물리엔진 준비 웹 검색에서 찾은 페이지(검색 결과 발췌로 읽음)
- 주소: https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4657616

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `poly_tube_clean_film_thickness` | accumulated_film_before_clean | 5–25 | um | 엔진 입력 | 배경 설명(세정 주기 문장) | 아니오 |

### `us4897360_patent`

저자 미상 (연도 미상). Polysilicon thin film process (US 4,897,360). USPTO. `US4897360`

- 접근: 무료
- 받는 방법: 무료: Google Patents 또는 USPTO 에서 US4897360

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us4897360_leak_check_limit` | leak_rate_upper_bound | 10 | mTorr/min | 장치 사양 | US4897360 명세서 본문 (운전 절차) | 아니오 |
| `us4897360_silane_mfc_correction_factor` | mfc_gas_correction_factor | 0.6 | 1 | 장치 사양 | US4897360 명세서 본문 | 아니오 |

### `us5316472_vertical_boat_heat_treatment`

저자 미상 (연도 미상). Vertical boat used for heat treatment of semiconductor wafer and vertical heat treatment apparatus (US 5,316,472). USPTO. — 서지 미확인

- 접근: 무료
- 받는 방법: 검색 결과 주소에서 읽은 특허 번호 5316472. 원문 대조 전

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us5316472_heater_zone_count_example` | heater_zone_count | 3 | 1 | 장치 사양 | — | 아니오 |

### `us5561087_patent`

저자 미상 (연도 미상). Method of forming a uniform thin film by cooling wafers during CVD (US 5,561,087). USPTO. `US5561087`

- 접근: 무료
- 받는 방법: 무료: Google Patents 에서 US5561087 (같은 계열 US5702531)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us5561087_center_edge_dT_during_ramp` | wafer_center_edge_temperature_difference | 30 | degC | 규모 확인 | US5561087 / US5702531 본문, 그림 4 설명 | 아니오 |

### `us5820366_dual_vertical_furnace`

저자 미상 (연도 미상). Dual vertical thermal processing furnace (US 5,820,366). USPTO. — 서지 미확인

- 접근: 무료
- 받는 방법: 검색 결과 주소에서 읽은 특허 번호 5820366. 원문 대조 전

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us5820366_wafer_pitch_conventional_range` | boat_wafer_pitch | 3–5 | mm | 장치 사양 | — | 아니오 |

### `us6344387_wafer_boat_film_formation`

저자 미상 (연도 미상). Wafer boat and film formation method (US 6,344,387). USPTO. — 서지 미확인

- 접근: 무료
- 받는 방법: 검색 결과 주소에서 읽은 특허 번호 6344387. 원문 대조 전

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us6344387_wafer_pitch_8inch` | boat_wafer_pitch | 10 | mm | 장치 사양 | — | 아니오 |

### `us6498082_patent`

저자 미상 (연도 미상). Method of forming a polysilicon layer (US 6,498,082). USPTO. `US6498082`

- 접근: 무료
- 받는 방법: 무료: Google Patents 또는 USPTO 에서 US6498082

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us6498082_vertical_poly_deposition_rate` | deposition_rate | 100 | angstrom/min | 규모 확인 | US6498082 명세서 본문 | 아니오 |

### `us7109131_patent`

저자 미상 (연도 미상). System and method for hydrogen-rich selective oxidation (US 7,109,131). USPTO. — 서지 미확인

- 접근: 무료
- 받는 방법: USPTO 에서 US7109131

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us7109131_exhaust_loss_delay` | exhaust_loss_delay | 10 | s | 장치 사양 | — | 아니오 |

### `us7575431_patent`

저자 미상 (연도 미상). Vertical heat processing apparatus and method for using the same (US 7,575,431). USPTO. `US7575431`

- 접근: 무료
- 받는 방법: 무료: Google Patents 에서 US7575431

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us7575431_wafers_per_boat_300mm` | wafer_count | 50–100 | 1 | 규모 확인 | US7575431 본문 (실시예: 300 mm 웨이퍼 약 50–100장, 거의 일정한 간격) | 아니오 |

### `us7648327_wafer_engine_efem`

저자 미상 (연도 미상). Wafer engine (US 7,648,327). USPTO. — 서지 미확인

- 접근: 무료
- 받는 방법: 검색 결과 주소에서 읽은 특허 번호 7648327. 원문 대조 전

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `semi_e15_1_load_port_max_height` | load_port_max_height | 1386 | mm | 장치 사양 | — | 아니오 |
| `semi_e15_1_load_port_width` | load_port_width | 505 | mm | 장치 사양 | — | 아니오 |

### `us8510790_patent`

저자 미상 (연도 미상). US 8,510,790 종형 기판 처리 장치. USPTO. — 서지 미확인

- 접근: 무료
- 받는 방법: Google Patents 에서 US8510790

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us8510790_pod_openers` | pod_openers | 2 | 1 | 장치 사양 | — | 아니오 |

### `us8979469_patent`

저자 미상 (연도 미상). Heat treatment apparatus and method of transferring substrates (US 8,979,469). USPTO. — 서지 미확인

- 접근: 무료
- 받는 방법: Google Patents 에서 US8979469

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us8979469_carrier_slots` | carrier_slots | 25 | 1 | 장치 사양 | — | 아니오 |
| `us8979469_two_fork_150_wafer_time` | transfer_time | 2700 | s | 장치 사양 | — | 아니오 |

### `us9105591_patent`

저자 미상 (연도 미상). Rotatable and tunable heaters for semiconductor furnace (US 9,105,591). USPTO. `US9105591`

- 접근: 무료
- 받는 방법: 무료: Google Patents 에서 US9105591 (같은 계열 US8536491)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `us9105591_sidewall_heater_zones` | heater_zone_count | 5 | 1 | 규모 확인 | US9105591 배경 기술, 그림 1 설명 | 아니오 |

### `us9834378_loader_buffer_e15`

저자 미상 (연도 미상). Loader and buffer for reduced lot size (US 9,834,378). USPTO. — 서지 미확인

- 접근: 무료
- 받는 방법: 검색 결과 주소에서 읽은 특허 번호 9834378. 원문 대조 전

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `semi_e15_1_load_port_datum_height` | load_port_datum_height | 900 | mm | 장치 사양 | — | 아니오 |

### `vandenbrekel_bollen_jcg_1981`

van den Brekel, Bollen (1981). Low pressure deposition of polycrystalline silicon from silane. Journal of Crystal Growth 54(2), 310-322. `doi:10.1016/0022-0248(81)90475-9`

- 접근: 유료
- 받는 방법: 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다
- 장치: Applied Materials LPCVD 석영관 안지름 12 cm, 3구역 로, 보트 길이 50 cm, 3인치 웨이퍼 50장 1 cm 간격(연마면이 하류 쪽), 보트 구간 온도 편차 1 °C 이내, Roots 블로어 + 회전 펌프, 시료는 500 Å Si3N4 위 다결정 규소(반사율 두께)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `vandenbrekel1981_fig5_h2` | 실측 표 (5행) | point, total_flow, growth_rate, saturated_region | 열별 | 검증 | J. Cryst. Growth 54(2) 그림 5, p.313 (PDF p4, 400 dpi 디지타이징) | 예 |
| `vandenbrekel1981_fig5_n2` | 실측 표 (5행) | point, total_flow, growth_rate, saturated_region | 열별 | 검증 | J. Cryst. Growth 54(2) 그림 5, p.313 (PDF p4, 400 dpi 디지타이징) | 예 |
| `vandenbrekel1981_fig6` | 실측 표 (20행) | point, total_pressure, total_flow, sih4_mole_fraction, growth_rate, beyond_author_scope | 열별 | 검증 | J. Cryst. Growth 54(2) 그림 6, p.313 (PDF p4, 400 dpi 디지타이징) | 예 |

### `vuori_jpca_2022`

Vuori, Rautiainen, Kolehmainen, Tuononen (2022). High-Level Ab Initio Predictions of Thermochemical Properties of Organosilicon Species - Critical Evaluation of Experimental Data and a Reliable Benchmark Database for Extending Group Additivity Approaches. Journal of Physical Chemistry A 126, 1729-1742. `10.1021/acs.jpca.1c09980` — 서지 미확인

- 접근: 무료
- 받는 방법: 무료: 유바스퀼레대 JYX 저장소의 출판본 PDF
- 주소: https://jyx.jyu.fi/bitstream/123456789/80227/2/acs.jpca.1c09980.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si3h8_entropy_298K_vuori_w1x1` | standard_entropy_298K | 350.3 | J/(mol*K) | 규모 확인 | 표 1, 화합물 47 (p.1732) | 아니오 |
| `si3h8_formation_enthalpy_298K_experimental_vuori` | standard_enthalpy_of_formation_298K | 120.9 | kJ/mol | 규모 확인 | 표 2, 본문 p.1735 (열량 실험, Becerra·Walsh 편람 인용) | 아니오 |
| `si3h8_formation_enthalpy_298K_vuori_w1x1` | standard_enthalpy_of_formation_298K | 120.4 | kJ/mol | 규모 확인 | 표 1, 화합물 47 (p.1732), W1X-1 | 아니오 |
| `si3h8_heat_capacity_1000K_vuori_w1x1` | heat_capacity_1000K_as_read | 194.9 | J/(mol*K) | 규모 확인 | 표 1, 화합물 47 (p.1732) | 아니오 |
| `si3h8_heat_capacity_298K_vuori_w1x1` | heat_capacity_298K_as_read | 105.8 | J/(mol*K) | 규모 확인 | 표 1, 화합물 47 (p.1732) | 아니오 |
| `si3h8_heat_capacity_500K_vuori_w1x1` | heat_capacity_500K_as_read | 144 | J/(mol*K) | 규모 확인 | 표 1, 화합물 47 (p.1732) | 아니오 |

### `weerts_ces_1996`

Weerts, de Croon, Marin (1996). Low Pressure Chemical Vapour Deposition of Polycrystalline Silicon: Validation and Assessment of Reactor Models. Chemical Engineering Science 51(10), 2109-2118. `doi:10.1016/0009-2509(96)00068-1`

- 접근: 무료
- 받는 방법: 무료: TU/e 연구 포털(research.tue.nl)의 출판사 PDF(Taverne). 포털에서 제목으로 검색
- 장치: TEMPRESS Junior hot-wall horizontal LPCVD, 100 mm wafers x 30, 25-50 Pa, 850-950 K
- 이 출처가 가리키는 출처: `jensen_graves_1983`, `roenigk_jensen_1985`, `duverneuil_couderc_1992`, `badgwell_jes_1992`, `coronell_jensen_1992`, `kleijn_thesis_1991`, `weerts_kinetics`

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `weerts1996_fig2` | 실측 표 (26행) | temperature, pressure, z, growth_rate | 열별 | 검증 | Chem. Eng. Sci. 51(10) 그림 2a·2b, p.2114 (PDF p7); 조건 표 1 p.2110, 본문 p.2111 | 예 |
| `weerts1996_industrial_pressure` | pressure | 25 | Pa | 규모 확인 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_industrial_sih4_flow` | gas_flow | 400 | sccm | 규모 확인 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_industrial_temperature` | temperature | 900 | K | 규모 확인 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_industrial_tube_radius` | tube_inner_radius | 0.16 | m | 규모 확인 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_industrial_wafer_count` | wafer_count | 150 | 1 | 규모 확인 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_industrial_wafer_radius` | wafer_radius | 0.1 | m | 규모 확인 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_industrial_wafer_section_length` | wafer_section_length | 0.75 | m | 규모 확인 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_industrial_wafer_spacing` | wafer_spacing | 0.00503 | m | 규모 확인 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_tempress_first_wafer` | wafer_position | 0.32 | m | 장치 사양 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_tempress_last_wafer` | wafer_position | 0.61 | m | 장치 사양 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_tempress_reactor_length` | reactor_length | 0.94 | m | 장치 사양 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_tempress_sih4_flow` | gas_flow | 90 | sccm | 장치 사양 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_tempress_temperature_uniformity` | temperature_uniformity_halfwidth | 1 | K | 장치 사양 | Chem. Eng. Sci. 51(10) p.2111 (실험 절). 학위논문 6.2절 인쇄 p.179–180 (PDF p.180–181) 에 같은 진술 | 예 |
| `weerts1996_tempress_tube_radius` | tube_inner_radius | 0.067 | m | 장치 사양 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_tempress_wafer_count` | wafer_count | 30 | 1 | 장치 사양 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_tempress_wafer_radius` | wafer_radius | 0.05 | m | 장치 사양 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_tempress_wafer_section_length` | wafer_section_length | 0.29 | m | 장치 사양 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_tempress_wafer_spacing` | wafer_spacing | 0.01 | m | 장치 사양 | Chem. Eng. Sci. 51(10) 표 1, p.2110 (PDF p6) | 예 |
| `weerts1996_thickness_method_deviation` | thickness_measurement_relative_deviation | 5 | percent | 장치 사양 | Chem. Eng. Sci. 51(10) p.2111 | 예 |

### `weerts_thesis_1995`

Weerts (1995). Low pressure CVD of polycrystalline silicon: reaction kinetics and reactor modelling. Technische Universiteit Eindhoven (PhD thesis). `doi:10.6100/IR450953`

- 접근: 무료
- 받는 방법: 무료: TU/e 연구 포털 공개 PDF(Taverne). 2026-12 사용자가 받아 줌. PDF 는 저장소에 넣지 않는다
- 주소: https://doi.org/10.6100/IR450953
- 장치: jet-agitated laboratory reactor (kinetics) and TEMPRESS hot-wall LPCVD (validation)

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si3h8_adsorption_ea_low_T_weerts_tap` | apparent_activation_energy_adsorption_insertion_low_T | 5.92 | kJ/mol | 규모 확인 | 7장 표 7.3 (p.266), Si3H8 저온 구간 (388~762 K 펄스 실험, TAP) | 아니오 |
| `si3h8_adsorption_transition_temperature_weerts_tap` | transition_temperature_adsorption_mode | 710 | K | 규모 확인 | 7장 그림 7.15c (p.265) 및 본문 p.266, Si3H8 | 아니오 |
| `tempress_mfc_full_scale_assumed` | mfc_full_scale | 200 | sccm | 장치 사양 | 원문에 없음 (가정) | 아니오 |
| `weerts1995_6step_Tm` | reparameterization_temperature | 915.5 | K | 엔진 입력 | Weerts 1995 박사논문 4.3.3절 p.111 | 예 |
| `weerts1995_6step_dH1` | activation_enthalpy | 0 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dH5` | activation_enthalpy | 186 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dH5_ci95` | activation_enthalpy_ci95_halfwidth | 14 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dHH` | adsorption_enthalpy | -369 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dHH_ci95` | adsorption_enthalpy_ci95_halfwidth | 50 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dS1` | activation_entropy | -172 | J/(mol*K) | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dS1_ci95` | activation_entropy_ci95_halfwidth | 3 | J/(mol*K) | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dS5` | activation_entropy | -33 | J/(mol*K) | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dS5_ci95` | activation_entropy_ci95_halfwidth | 16 | J/(mol*K) | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dSH` | adsorption_entropy | -336 | J/(mol*K) | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_dSH_ci95` | adsorption_entropy_ci95_halfwidth | 55 | J/(mol*K) | 엔진 입력 | Weerts 1995 박사논문 표 4.4 (p.112, PDF p113) | 예 |
| `weerts1995_6step_fit_error` | model_fit_deviation | 15 | percent | 검증 | Weerts 1995 박사논문 4.3.3절 p.111 | 예 |
| `weerts1995_6step_range_h2_sih4_inlet` | fit_range_inlet_h2_to_sih4_ratio | 0–2 | 1 | 장치 사양 | Weerts 1995 박사논문 표 4.3 (p.106, PDF p107) | 예 |
| `weerts1995_6step_range_pressure` | fit_range_total_pressure | 25–50 | Pa | 장치 사양 | Weerts 1995 박사논문 표 4.3 (p.106, PDF p107) | 예 |
| `weerts1995_6step_range_temperature` | fit_range_temperature | 863–963 | K | 장치 사양 | Weerts 1995 박사논문 표 4.3 (p.106, PDF p107) | 예 |
| `weerts1995_6step_z` | surface_coordination_number | 4 | 1 | 엔진 입력 | Weerts 1995 박사논문 4.3.3절 식 (4.13) 아래, p.109–110 | 예 |
| `weerts1995_apparent_Ea` | apparent_activation_energy | 155.5 | kJ/mol | 문헌 맞춤값(비교용) | Weerts 1995 박사논문 요약 p.4 | 예 |
| `weerts1995_boat_tube_area_ratio` | boat_to_tube_area_ratio | 0.1 | 1 | 엔진 입력 | 표 6.1, p.180 | 예 |
| `weerts1995_case65_edge_nonuniformity_at_535` | wafer_edge_nonuniformity | 6.3 | percent | 문헌 맞춤값(비교용) | 6.6절 본문, p.205–206 (그림 6.14) | 예 |
| `weerts1995_case65_edge_nonuniformity_entrance` | wafer_edge_nonuniformity | 7.5 | percent | 문헌 맞춤값(비교용) | 6.6절 본문, p.206 (식 6.43, 그림 6.14) | 예 |
| `weerts1995_case65_edge_nonuniformity_exit` | wafer_edge_nonuniformity | 5.7 | percent | 문헌 맞춤값(비교용) | 6.6절 본문, p.206 | 예 |
| `weerts1995_case65_growth_first_wafer` | growth_rate | 0.2 | nm/s | 문헌 맞춤값(비교용) | 6.6절 본문, p.205 (그림 6.13 설명) | 예 |
| `weerts1995_case65_growth_last_wafer` | growth_rate | 0.14 | nm/s | 문헌 맞춤값(비교용) | 6.6절 본문, p.205 | 예 |
| `weerts1995_case65_intermediate_growth_fraction` | growth_fraction_from_gas_intermediates | 3 | percent | 문헌 맞춤값(비교용) | 6.6절 본문, p.205 | 예 |
| `weerts1995_case65_isomer_growth_fraction_max` | growth_fraction_from_si2h4_isomers | 1 | percent | 문헌 맞춤값(비교용) | 6.6절 본문, p.205 | 예 |
| `weerts1995_case65_n_wafers` | wafer_count | 150 | 1 | 장치 사양 | 표 6.5, p.204 | 예 |
| `weerts1995_case65_pressure` | pressure | 25 | Pa | 장치 사양 | 표 6.5, p.204 | 예 |
| `weerts1995_case65_sih4_conversion_entrance` | sih4_conversion | 47.8 | percent | 문헌 맞춤값(비교용) | 6.6절 본문, p.205 | 예 |
| `weerts1995_case65_sih4_conversion_exit` | sih4_conversion | 66.3 | percent | 문헌 맞춤값(비교용) | 6.6절 본문, p.205 | 예 |
| `weerts1995_case65_sih4_flow` | sih4_flow | 400 | sccm | 장치 사양 | 표 6.5, p.204 | 예 |
| `weerts1995_case65_surface_to_volume` | surface_to_volume_ratio | 168.8 | 1/m | 장치 사양 | 표 6.5 와 각주, p.204 | 예 |
| `weerts1995_case65_temperature` | temperature | 900 | K | 장치 사양 | 표 6.5, p.204 | 예 |
| `weerts1995_case65_tube_radius` | tube_radius | 0.16 | m | 장치 사양 | 표 6.5, p.204 | 예 |
| `weerts1995_case65_wafer_radius` | wafer_radius | 0.1 | m | 장치 사양 | 표 6.5, p.204 | 예 |
| `weerts1995_case65_wafer_section_length` | wafer_section_length | 0.75 | m | 장치 사양 | 표 6.5, p.204 | 예 |
| `weerts1995_case65_wafer_spacing` | wafer_spacing | 0.00503 | m | 장치 사양 | 표 6.5, p.204 | 예 |
| `weerts1995_ch2_k1_900K_100Pa` | rate_constant_sih4_decomposition | 0.0087 | 1/s | 규모 확인 | 2장 미세 혼합 분석, 식 (2.12)–(2.13) 아래 본문, 인쇄 p.44 (PDF p.45) | 예 |
| `weerts1995_ch2_k2_900K_100Pa` | rate_constant_sih2_sih4_insertion | 1.05e+06 | m^3/(mol*s) | 규모 확인 | 2장 미세 혼합 분석, 인쇄 p.44 (PDF p.45) | 예 |
| `weerts1995_ch2_km1_900K_100Pa` | rate_constant_sih2_h2_insertion | 1523 | m^3/(mol*s) | 규모 확인 | 2장 미세 혼합 분석, 인쇄 p.44 (PDF p.45) | 예 |
| `weerts1995_ch2_km2_900K_100Pa` | rate_constant_si2h6_decomposition | 15.7 | 1/s | 규모 확인 | 2장 미세 혼합 분석, 인쇄 p.44 (PDF p.45) | 예 |
| `weerts1995_collision_efficiency_ar` | collision_deactivation_efficiency | 0.3 | 1 | 엔진 입력 | 5.4.3절 p.141 | 예 |
| `weerts1995_collision_efficiency_h2` | collision_deactivation_efficiency | 0.3 | 1 | 엔진 입력 | 5.4.3절 p.141 (식 5.30 아래) | 예 |
| `weerts1995_collision_efficiency_other` | collision_deactivation_efficiency | 1 | 1 | 엔진 입력 | 5.4.3절 p.141 | 예 |
| `weerts1995_eq69_constant` | inlet_velocity_conversion_constant | 5.66e-06 | m^3*Pa/(K*s*sccm) | 엔진 입력 | 6.3.1.2 식 (6.9), p.187 (쪽 이미지에서 판독) | 예 |
| `weerts1995_fig6_6_7_model` | 실측 표 (74행) | figure, temperature, pressure, z, growth_rate | 열별 | 문헌 맞춤값(비교용) | 그림 6.6·6.7, 인쇄 p.199 (PDF p.200); 조건은 그림 설명, 반응기 치수 표 6.1 (첫 웨이퍼 0.32 m, 간격 0.01 m, 30장) | 예 |
| `weerts1995_gas1_A` | arrhenius_prefactor | 1.28e+10 | 1/s | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_gas1_A_ci95` | arrhenius_prefactor_uncertainty | 3e+08 | 1/s | 엔진 입력 | Weerts 1995 박사논문 표 5.6 (p.145, PDF p146) | 예 |
| `weerts1995_gas1_Ea` | activation_energy | 215.8 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_gas2r_A` | arrhenius_prefactor | 3.53e+09 | 1/s | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_gas2r_Ea` | activation_energy | 163.3 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_gas3_A` | arrhenius_prefactor | 9.68e+09 | 1/s | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_gas3_Ea` | activation_energy | 180.6 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_gas4_A` | arrhenius_prefactor | 60200 | 1/s | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_gas4_Ea` | activation_energy | 4.2 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_k1_fit_100Pa_900K` | unimolecular_rate_constant | 0.38 | 1/s | 규모 확인 | 5.5절 p.146 | 예 |
| `weerts1995_k1_rrkm_100Pa_900K` | unimolecular_rate_constant | 0.01 | 1/s | 규모 확인 | 5.5절 p.146 | 예 |
| `weerts1995_rrkm_collision_diameter_h3sisih_sih4` | lj_collision_diameter | 4.343 | angstrom | 규모 확인 | 부록 5B 표 5B.2 (p.170) | 예 |
| `weerts1995_rrkm_collision_diameter_si2h6_sih4` | lj_collision_diameter | 4.456 | angstrom | 규모 확인 | 부록 5B 표 5B.3, 5B.4 (p.171) | 예 |
| `weerts1995_rrkm_gas1_A` | arrhenius_prefactor | 3.53e+08 | 1/s | 문헌 맞춤값(비교용) | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 예 |
| `weerts1995_rrkm_gas1_B1` | pressure_exponent | 1.0013 | 1 | 엔진 입력 | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 예 |
| `weerts1995_rrkm_gas1_B2` | activation_energy_pressure_coefficient | -35.5 | J/mol | 엔진 입력 | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 예 |
| `weerts1995_rrkm_gas1_B3` | activation_energy_pressure_coefficient | 12.3 | J/mol | 엔진 입력 | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 예 |
| `weerts1995_rrkm_gas2r_B1` | pressure_exponent | 1.0953 | 1 | 엔진 입력 | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 예 |
| `weerts1995_rrkm_gas2r_B2` | activation_energy_pressure_coefficient | 1210 | J/mol | 엔진 입력 | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 아니오 |
| `weerts1995_rrkm_gas2r_B3` | activation_energy_pressure_coefficient | 180 | J/mol | 엔진 입력 | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 아니오 |
| `weerts1995_rrkm_gas3_B1` | pressure_exponent | 1.1076 | 1 | 엔진 입력 | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 예 |
| `weerts1995_rrkm_gas3_B2` | activation_energy_pressure_coefficient | 1970 | J/mol | 엔진 입력 | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 아니오 |
| `weerts1995_rrkm_gas3_B3` | activation_energy_pressure_coefficient | 155 | J/mol | 엔진 입력 | Weerts 1995 박사논문 표 5.4 (p.136, PDF p137) | 아니오 |
| `weerts1995_rrkm_gas4_B1` | rrkm_pressure_exponent | 1.0001 | 1 | 엔진 입력 | 표 5.4 (p.136, PDF p137) | 예 |
| `weerts1995_rrkm_gas4_B2` | rrkm_activation_energy_pressure_coefficient | 0.0786–786 | J/mol | 엔진 입력 | 표 5.4 (p.136, PDF p137) | 아니오 |
| `weerts1995_rrkm_gas4_B3` | rrkm_activation_energy_pressure_coefficient | 0.0837–837 | J/mol | 엔진 입력 | 표 5.4 (p.136, PDF p137) | 아니오 |
| `weerts1995_si_density` | density | 2330 | kg/m^3 | 엔진 입력 | Weerts 1995 박사논문 식 (4.12) 아래, p.109 | 예 |
| `weerts1995_si_molar_mass` | molar_mass | 28.086 | g/mol | 엔진 입력 | Weerts 1995 박사논문 식 (4.12) 아래, p.109 | 예 |
| `weerts1995_site_density` | surface_site_density | 1.13e-05 | mol/m^2 | 엔진 입력 | Weerts 1995 박사논문 4.3.2절 p.108 | 예 |
| `weerts1995_sticking_si2h6` | initial_sticking_probability | 0.1 | 1 | 엔진 입력 | 5.4.3절 p.142 (식 5.33 아래) | 예 |
| `weerts1995_sticking_silylene_si2h4` | initial_sticking_probability | 1 | 1 | 엔진 입력 | 5.4.3절 p.142 | 예 |
| `weerts1995_surf13_A` | arrhenius_prefactor | 4.47e+11 | 1/s | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_surf13_Ea` | activation_energy | 188.4 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_surf14_KH_prefactor` | equilibrium_prefactor | 8.99e-18 | m^3/mol | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_surf14_dH` | adsorption_enthalpy | -360.6 | kJ/mol | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_surf5_A` | arrhenius_prefactor | 38900 | m^3/(mol*s) | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_surf6_A` | arrhenius_prefactor | 1.76e+07 | m^3/(mol*s) | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_surf7_A` | arrhenius_prefactor | 1.23e+06 | m^3/(mol*s) | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_surf8_A` | arrhenius_prefactor | 1.25e+07 | m^3/(mol*s) | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_surf9_A` | arrhenius_prefactor | 1.25e+07 | m^3/(mol*s) | 엔진 입력 | Weerts 1995 박사논문 표 6.3 (p.198, PDF p199) | 예 |
| `weerts1995_tab56_A13_reparam` | reparameterized_rate_constant | 7.8 | 1/s | 엔진 입력 | 표 5.6 (p.145, PDF p146) | 예 |
| `weerts1995_tab56_A13_reparam_ci95` | reparameterized_rate_constant_uncertainty | 0.4 | 1/s | 엔진 입력 | 표 5.6 (p.145, PDF p146) | 예 |
| `weerts1995_tab56_AH_reparam` | reparameterized_equilibrium_constant | 3500 | m^3/mol | 엔진 입력 | 표 5.6 (p.145, PDF p146) | 예 |
| `weerts1995_tab56_AH_reparam_ci95` | reparameterized_equilibrium_constant_uncertainty | 500 | m^3/mol | 엔진 입력 | 표 5.6 (p.145, PDF p146) | 예 |
| `weerts1995_tab56_Ea13` | activation_energy | 188 | kJ/mol | 엔진 입력 | 표 5.6 (p.145, PDF p146) | 예 |
| `weerts1995_tab56_Ea13_ci95` | activation_energy_uncertainty | 10 | kJ/mol | 엔진 입력 | 표 5.6 (p.145, PDF p146) | 예 |
| `weerts1995_tab56_dHH_ci95` | adsorption_enthalpy_uncertainty | 23 | kJ/mol | 엔진 입력 | 표 5.6 (p.145, PDF p146) | 예 |
| `weerts1995_table6_4_model` | 실측 표 (3행) | temperature, conversion_entrance, conversion_exit | 열별 | 문헌 맞춤값(비교용) | 표 6.4, 인쇄 p.202 (PDF p.203) | 예 |
| `weerts1995_tempress_tube_inner_diameter_text` | tube_inner_diameter | 0.132 | m | 장치 사양 | 6.2절 본문, 인쇄 p.179 (PDF p.180) | 예 |

### `wong_jpca_2004`

Wong, Alva Nieto, Swihart, Broadbelt (2004). Thermochemistry of Silicon-Hydrogen Compounds Generalized from Quantum Chemical Calculations. Journal of Physical Chemistry A 108, 874-897. — 서지 미확인

- 접근: 무료
- 받는 방법: 무료: Swihart 연구실 홈페이지 재인쇄본 PDF
- 주소: https://www.eng.buffalo.edu/~swihart/Reprints/Wong_JPhysChemA_2004b.pdf

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `si3h8_formation_enthalpy_298K_experimental_wong` | standard_enthalpy_of_formation_298K | 28.9 | kcal/mol | 규모 확인 | 표 1 (p.875), H3SiSiH2SiH3 실험값 | 아니오 |

### `wray_connolly_jap_1959`

Wray, Connolly (1959). Thermal Conductivity of Clear Fused Silica at High Temperatures. J. Appl. Phys. 30, 1702-1705. `doi:10.1063/1.1735040`

- 접근: 유료
- 받는 방법: IEEE 아님. AIP 구독 확인 필요. 초록은 무료

| id | 종류 | 값 | 단위 | 쓰임새 | 원문 위치 | 원문 대조 |
|---|---|---|---|---|---|---|
| `fused_silica_k_high_t_wray` | thermal_conductivity | 0.0045–0.0055 | cal/(cm*s*K) | 규모 확인 | 초록 | 아니오 |
| `fused_silica_k_rt_wray` | thermal_conductivity | 0.0026–0.0029 | cal/(cm*s*K) | 규모 확인 | 초록 | 아니오 |

## 아직 값을 가져오지 않은 출처

| 출처 | 서지 | 접근 | 받는 방법 | 쓸 예정 |
|---|---|---|---|---|
| `ansys_chemkin_lpcvd_furnace_manual` | 저자 미상 (2025). Ansys Chemkin CVD 매뉴얼: LPCVD Furnace Model 과 Thermal Analyzer (소개·결과 장). Ansys. — 서지 미확인 | 무료 | 2026-12-22 5J 최종 제안을 위한 시뮬레이터 구성 조사에서 웹 검색으로 찾은 페이지(제품·교육 자료의 기능 설명만 확인) | 참고(수치 없음) |
| `ansys_chemkin_lpcvd_thermal_analyzer` | 저자 미상 (연도 미상). Chemkin CVD 매뉴얼 7장: LPCVD Thermal Analyzer Equations. ANSYS. — 서지 미확인 | 무료 | 2026-12-23 5K 통합 물리엔진 준비 웹 검색에서 찾은 페이지(검색 결과 발췌로 읽음) | 참고(수치 없음) |
| `asee_12418_tool_simulator` | 저자 미상 (None). 반도체 공정 장비 운용 시뮬레이터 (ASEE 12418). ASEE Peer. — 서지 미확인 | 무료 | 2026-12-22 5J 최종 제안을 위한 시뮬레이터 구성 조사에서 웹 검색으로 찾은 페이지(제품·교육 자료의 기능 설명만 확인) | 참고(수치 없음) |
| `automation_high_performance_hmi` | 저자 미상 (연도 미상). The High Performance HMI (Automation.com). Automation.com. — 서지 미확인 | 무료 | 2026-12-24 5L 조작 화면 준비 웹 검색에서 찾은 페이지(검색 결과 발췌로 읽음) | 참고(수치 없음) |
| `azzaro_duverneuil_couderc_jes_1992` | Azzaro, Duverneuil, Couderc (1992). Two-Dimensional Modeling of Low Pressure Chemical Vapor Deposition Hot Wall Tubular Reactors II. Systematic Analysis of Pure and Phosphorus In Situ Doped Polycrystalline Silicon Depositions. J. Electrochem. Soc. 139(1), 305-. `doi:10.1149/1.2069190` — 서지 미확인 | 유료 | 2026-12-13 사용자가 PDF 를 줌(8쪽). 서지는 PDF 쪽머리글과 일치하나 DOI·끝 쪽은 PDF 에서 확인하지 못했다. PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `azzaro_duverneuil_couderc_mmp_1992` | Azzaro, Duverneuil, Couderc (1992). Polycrystalline Silicon Deposition in LPCVD Reactors. Materials and Manufacturing Processes 7(1), 71-100. `doi:10.1080/10426919208947399` | 유료 | 2026-12-13 사용자가 PDF 를 줌(31쪽). 표지에 서지와 DOI 가 인쇄되어 있다. PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `badgwell_acc_1991` | Badgwell, Edgar, Trachtenberg, Elliott (1991). Development of an Improved Fundamental Model for the Multiwafer LPCVD Reactor. Proceedings of the 1991 American Control Conference, 2858-2865. | 유료 | IEEE Xplore (American Control Conference 학회지는 IEEE Xplore 수록). 건국대 IEL 로 받을 가능성 높음 | 검증 |
| `badgwell_jes_wafer_temperature` | Badgwell, Trachtenberg, Edgar (1994). Modeling the Wafer Temperature Profile in a Multiwafer LPCVD Furnace. Journal of the Electrochemical Society 141(1), 161-172. `doi:10.1149/1.2054678` | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `badgwell_phd_1992` | Badgwell (1992). (제목 확인 필요). University of Texas at Austin (PhD). — 서지 미확인 | 유료 | ProQuest Dissertations. RISS → 해외학위논문(해외박사) 메뉴에서 'Badgwell' 검색 (KERIS 공동 구매분이면 회원 기관 무료). 없으면 건국대 ProQuest 구독 확인 | 검증 |
| `berkeley_erl_90_122` | Galewski (1990). Hot-Wall Silicon Epitaxy. UC Berkeley ERL. `UCB/ERL M90/122` | 무료 | 무료: UC Berkeley EECS 기술보고서 | 엔진 입력 |
| `berkeley_tystar15_manual` | 저자 미상 (연도 미상). Chapter 5.15 Tystar15 non-MOS 200mm Poly-Si LPCVD Furnace (equipment manual). UC Berkeley Marvell NanoLab. | 무료 | 무료: Berkeley NanoLab 장비 매뉴얼 목록 → 5.15 Tystar15 (Google 문서 PDF 내보내기) | 장치 사양 |
| `brown_kamins_1979` | Brown, Kamins (1979). An Analysis of LPCVD System Parameters for Polysilicon, Silicon Nitride and Silicon Dioxide Deposition. Solid State Technology 22(7), 51-58. — 서지 미확인 | 유료 | 잡지(Solid State Technology) 1979. 국내 소장 드묾 → RISS 해외 원문복사 또는 KISTI ScienceON 원문복사 신청 | 엔진 입력 |
| `burcat_thermo_database` | Burcat, Ruscic, Goos (2023). Third Millennium Ideal Gas and Condensed Phase Thermochemical Database (incl. silicon compounds, Burcat & Goos 2018). Technion / Argonne ANL-05/20; mirror at respecth.elte.hu/burcat.php. `ANL-05/20` | 무료 | 무료: respecth.elte.hu/burcat.php 의 BURCAT.THR (2023-07 판). 규소 화합물 논문은 elib.dlr.de 저자본 | 엔진 입력 |
| `buss_jap_1988` | Buss, Ho, Breiland, Coltrin (1988). Reactive sticking coefficients for silane and disilane on polycrystalline silicon. Journal of Applied Physics 63(8), 2808-2819. `doi:10.1063/1.340982` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 검증 |
| `buss_osti_6014713` | Buss, Ho, Breiland, Coltrin (연도 미상). Reactive Sticking Coefficients of Silane on Silicon. Sandia National Laboratories (학회 발표 원고). `OSTI 6014713` | 무료 | 무료: OSTI 서지 페이지의 'Full Text' 버튼 (스캔본일 수 있음) | 엔진 입력 |
| `cadoret_hottier_jcg_1981` | Cadoret, Hottier (1981). Surface processes in low pressure chemical vapour deposition. Journal of Crystal Growth 52, 199-206. `doi:10.1016/0022-0248(81)90194-9` — 서지 미확인 | 유료 | 서지·DOI 는 체코 학술원 도서관 EDS 기록(검색 결과)으로 봄. 원문 미확인 | 참고(수치 없음) |
| `cantera_silane_yaml` | Goodwin (연도 미상). silane.yaml in early Cantera data directory. Cantera (copies on GitHub, e.g. DENG-MIT/reactorch data/silane.yaml). | 무료 | 무료: GitHub 검색 'silane.yaml' | 참고(수치 없음) |
| `coltrin_kee_evans_1989` | Coltrin, Kee, Evans (1989). A Mathematical Model of the Fluid Mechanics and Gas-Phase Chemistry in a Rotating Disk Chemical Vapor Deposition Reactor. Journal of the Electrochemical Society 136, 819-829. — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `coltrin_kee_miller_1984` | Coltrin, Kee, Miller (1984). (제목 확인 필요). Journal of the Electrochemical Society 131, 425. — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `coltrin_kee_miller_1986` | Coltrin, Kee, Miller (1986). (제목 확인 필요). Journal of the Electrochemical Society 133, 1206. — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `controlcom_going_gray` | 저자 미상 (연도 미상). Going Gray (HMI 배색 해설). Control.com. — 서지 미확인 | 무료 | 2026-12-24 5L 조작 화면 준비 웹 검색에서 찾은 페이지(검색 결과 발췌로 읽음) | 참고(수치 없음) |
| `controleng_how_to_design_hmi` | 저자 미상 (연도 미상). How to best design an HMI system(Control Engineering). — 서지 미확인 | 무료 | 웹 검색·요약에서 읽음. 주소는 확인 전이라 비워 둠 | 참고(수치 없음) |
| `coronell_jensen_1992` | Coronell, Jensen (1992). Analysis of Transition Regime Flows in Low Pressure Chemical Vapor Deposition Reactors Using the Direct Simulation Monte Carlo Method. Journal of the Electrochemical Society 139(8), 2264-2273. `doi:10.1149/1.2221213` | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 문헌 맞춤값(비교용) |
| `coronell_jensen_1994` | Coronell, Jensen (1994). Monte Carlo Study of Radiation Heat Transfer in the Multiwafer LPCVD Reactor. Journal of the Electrochemical Society 141(2). — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 문헌 맞춤값(비교용) |
| `coronell_mit_1993` | Coronell (1993). Simulation and Analysis of Rarefied Gas Flows in Chemical Vapor Deposition Processes. MIT, Department of Chemical Engineering (PhD). `hdl:1721.1/12493` | 무료 | 무료: MIT DSpace (스캔본 PDF). 링크가 안 열리면 RISS 해외학위논문에서 'Coronell' 검색 | 문헌 맞춤값(비교용) |
| `donahue_reif_jap_1985` | Donahue, Reif (1985). Silicon epitaxy at 650-800 °C using low-pressure chemical vapor deposition both with and without plasma enhancement. Journal of Applied Physics 57(8), 2757-2765. `doi:10.1063/1.335418` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `duchemin_jes_1978` | Duchemin, Bonnet, Koelsch (1978). Kinetics of silicon growth under low hydrogen pressure. Journal of the Electrochemical Society 125(4), 637-644. `doi:10.1149/1.2131515` — 서지 미확인 | 유료 | 서지는 sciencegate 검색 결과로만 봄. 원문 미확인. Weerts 박사논문(참고문헌)이 실란 분압 26 Pa 이하·1263 K 이하에서 수소 분압 제곱근 의존을 지지한다고 인용 | 참고(수치 없음) |
| `duverneuil_couderc_1992` | Duverneuil, Couderc (1992). Two-Dimensional Modeling of Low Pressure Chemical Vapor Deposition Hot Wall Tubular Reactors. Journal of the Electrochemical Society 139(1). `doi:10.1149/1.2069189` | 유료 | 사용자가 2026-12-14 PDF(9쪽 전문)를 보냄. 저장소에 넣지 않는다. DOI 는 웹 서지 검색 결과로 확인(PDF 표지에는 DOI 없음), 쪽수 296-304 는 PDF 와 일치 | 문헌 맞춤값(비교용) |
| `duverneuil_couderc_jes_1992` | Duverneuil, Couderc (1992). Two-Dimensional Modeling of Low Pressure Chemical Vapor Deposition Hot Wall Tubular Reactors I. Hypotheses, Methods, and First Results. J. Electrochem. Soc. 139(1), 296-305. `doi:10.1149/1.2069189` — 서지 미확인 | 유료 | 2026-12-13 사용자가 PDF 를 줌(9쪽, 맨 앞 쪽은 무관한 참고문헌 목록). 서지(저널·권·호·월)는 PDF 쪽머리글과 일치하나 DOI 는 PDF 에 인쇄되어 있지 않다. PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `equipsim_umd_rubloff_1999` | 저자 미상 (1999). EquiPSim: Hands-On Training in Semiconductor Equipment and Process Behavior (University of Maryland). University of Maryland (HCIL, DRUM). — 서지 미확인 | 무료 | 2026-12-22 5J 최종 제안을 위한 시뮬레이터 구성 조사에서 웹 검색으로 찾은 페이지(제품·교육 자료의 기능 설명만 확인) | 참고(수치 없음) |
| `erkov_devyatova_2007` | Erkov, Devyatova (2007). Polycrystalline-Silicon LPCVD by Silane Pyrolysis: The Effect of Hydrogen Injection. Russian Microelectronics 36(2), 120-126. `doi:10.1134/S1063739707020084` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `ezenac_catia_course_reference_view` | 저자 미상 (2026). ezenac 온라인 CATIA 강의 소개 페이지의 구동 사진·영상 (사용자가 캡처 이미지 6장과 영상 4개로 전달). ezenac. — 서지 미확인 | 무료 | 사용자가 2026-12-22 에 대화로 전달한 화면. 저장소에 이미지·영상을 넣지 않음(저작물) | 참고(수치 없음) |
| `gates_kulkarni_apl_1991` | Gates, Kulkarni (1991). Kinetics of surface reactions in very low-pressure chemical vapor deposition of Si from SiH4. Applied Physics Letters 58(25), 2963-2965. `doi:10.1063/1.104709` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료, DOI 는 PDF 표지에 인쇄). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `gates_kulkarni_apl_1992` | Gates, Kulkarni (1992). Hydrogen coverage during Si growth from SiH4 and Si2H6. Applied Physics Letters 60(1), 53-55. `doi:10.1063/1.107371` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `green_semsc_2008` | Green (2008). Self-consistent optical parameters of intrinsic silicon at 300K including temperature coefficients. Sol. Energy Mater. Sol. Cells 92, 1305-1310. `doi:10.1016/j.solmat.2008.06.009` | 유료 | 값은 refractiveindex.info 데이터베이스에서 무료 | — |
| `greve_mrs_1993` | Greve (1993). Kinetics of epitaxial layer growth from silane on (100) silicon. MRS Symposium Proceedings 312, 237-242. `doi:10.1557/PROC-312-237` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `greve_uhvcvd_review` | Greve (연도 미상). UHV/CVD and related growth techniques for Si and other materials. 카네기멜런대 개인 웹페이지 PDF. — 서지 미확인 | 무료 | 무료: 위 주소 | 참고(수치 없음) |
| `griffiths_nilson_sand96_8614` | Griffiths, Nilson (1996). Deposition Uniformity, Particle Nucleation and the Optimum Conditions for CVD in Multi-Wafer Furnaces. Sandia National Laboratories. `SAND96-8614` — 서지 미확인 | 무료 | 2026-12-13 무료 PDF(core.ac.uk)를 웹으로 훑어 요약만 확인했다(전문 대조 안 함). 서지(번호·제목·저자)는 PDF 첫 쪽과 일치 | 참고(수치 없음) |
| `gueye_et_al_jp4_1991` | Gueye, Scheid, Taurines, Duverneuil, Bielle-Daspet, Couderc (1991). Silicon Deposition from Disilane: Experimental Study and Modelling. Journal de Physique IV 1(C2), 63-. `doi:10.1051/jp4:1991207` | 유료 | 2026-12-13 사용자가 PDF 를 줌(8쪽). 쪽머리글에 서지가, 판권 문구에 DOI 가 인쇄되어 있다. PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `heo_snu_ms_lpcvd` | Heo (연도 미상). Multiwafer LPCVD에 대한 박막 증착 모델링. 서울대학교 대학원 기계공학과 (석사, 지도교수 최만수). `hdl:10371/51755` — 서지 미확인 | 확인 필요 | RISS 학위논문에서 제목 검색 → '원문보기' | 문헌 맞춤값(비교용) |
| `hitchman_tsf_1979` | Hitchman, Kane, Widmer (1979). Polysilicon growth kinetics in a low pressure chemical vapour deposition reactor. Thin Solid Films 59(2), 231-247. `doi:10.1016/0040-6090(79)90296-7` — 서지 미확인 | 유료 | Elsevier 유료. 건국대 도서관 전자저널 또는 RISS 원문복사. 원문을 보지 못함 | 참고(수치 없음) |
| `hmi_design_semiconductor_aufaitux` | 저자 미상 (연도 미상). 반도체 제조 HMI 설계 모범 사례(Au Fait UX 블로그). — 서지 미확인 | 무료 | 웹 검색·요약에서 읽음. 주소는 확인 전이라 비워 둠 | 참고(수치 없음) |
| `ho_1994_jpc` | Ho, Coltrin, Breiland (1994). (제목 확인 필요). Journal of Physical Chemistry 98, 10138. | 유료 | ACS Publications. 건국대 ACS 구독(화학 분야라 구독 가능성 높음)과 1994년 백파일 포함 여부 확인 | 엔진 입력 |
| `hottier_cadoret_jcg_1981` | Hottier, Cadoret (1981). Surface processes in low pressure chemical vapour deposition. Journal of Crystal Growth 52, 199-206. `doi:10.1016/0022-0248(81)90194-9` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `houf_grcar_breiland_1993` | Houf, Grcar, Breiland (1993). A Model for Low Pressure Chemical Vapor Deposition in a Hot-Wall Tubular Reactor. Materials Science and Engineering B 17, 163-171. `doi:10.1016/0921-5107(93)90100-2` | 유료 | 사용자가 2026-12-14 PDF(9쪽 전문)를 보냄. 저장소에 넣지 않는다 | 문헌 맞춤값(비교용) |
| `howell_view_factor_catalog` | Howell (연도 미상). A Catalog of Radiation Heat Transfer Configuration Factors (web edition). University of Texas at Austin. | 무료 | 무료: thermalradiation.net | 엔진 입력 |
| `iastate_lpcvd_polysilicon_characterization` | 저자 미상 (None). Characterization of polycrystalline silicon films grown by LPCVD of silane. Iowa State University Digital Repository. `hdl:20.500.12876/73400` — 서지 미확인 | 무료 | 2026-12-22 5J 기획 탐색에서 웹 검색으로 찾은 서지 정보(전문은 읽지 않음) | 참고(수치 없음) |
| `ibm_plex_sans_kr` | 저자 미상 (연도 미상). IBM Plex Sans KR (글꼴). IBM. | 무료 | 2026-12-24 npm 꾸러미에서 받아 쓰는 글자만 남겨 web/vendor/plex/ 에 넣음. 라이선스 OFL-1.1(같은 폴더 LICENSE) | 참고(수치 없음) |
| `isa_high_performance_hmi` | 저자 미상 (연도 미상). The High Performance HMI (ISA). ISA. — 서지 미확인 | 무료 | 2026-12-24 5L 조작 화면 준비 웹 검색에서 찾은 페이지(검색 결과 발췌로 읽음) | 참고(수치 없음) |
| `jang_reif_apl_1992` | Jang, Reif (1992). Effects of hydrogen and deposition pressure on Si1-xGex growth rate. Applied Physics Letters 60(6), 707-709. `doi:10.1063/1.106544` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `jcg_1981_low_pressure_poly` | 저자 미상 (1981). Low pressure deposition of polycrystalline silicon from silane. Journal of Crystal Growth 54(2), 310-322. `doi:10.1016/0022-0248(81)90475-9` — 서지 미확인 | 유료 | 저자 미확인(scilit 기록에 없음). Elsevier 유료, 건국대 전자저널 또는 RISS 원문복사 | 참고(수치 없음) |
| `jensen_graves_1983` | Jensen, Graves (1983). Modeling and Analysis of Low Pressure CVD Reactors. Journal of the Electrochemical Society 130(9), 1950-1957. | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `jes_1974_silane_si111_beam` | 저자 미상 (1974). Kinetics of silane pyrolysis on a silicon (111) surface by molecular beam sampling. Journal of the Electrochemical Society 121(7), 899. `doi:10.1149/1.2401950` — 서지 미확인 | 유료 | IOP 서지 페이지에서 초록만 봄. 저자·제목 정확한 문구 미확인 | 참고(수치 없음) |
| `jes_1989_vlpcvd_epitaxy` | 저자 미상 (1989). Chemical Vapor Deposition of Epitaxial Silicon from Silane at Low Temperatures I. Very Low Pressure Deposition. Journal of the Electrochemical Society. — 서지 미확인 | 유료 | 저자·권·쪽 모두 미확인. scilit 검색 결과로 제목과 초록만 봄. 건국대 전자저널에서 제목으로 찾기 | 참고(수치 없음) |
| `jtekt_vertical_furnace_page` | 저자 미상 (연도 미상). Vertical furnace (VF-5900, VF-5700, VF-5300 stocker type). JTEKT. — 서지 미확인 | 무료 | JTEKT 반도체 장비 소개 페이지(검색 결과 요약에서 읽음) | 참고(수치 없음) |
| `kaist_poly_growth_mechanism` | 저자 미상 (연도 미상). Growth Mechanism of Polycrystalline Silicon Using Silane Gases by LPCVD (사일렌 가스를 사용하여 저압화학증착법으로 증착한 다결정 실리콘의 성장에 관한 연구). KAIST. `hdl:10203/47223` — 서지 미확인 | 확인 필요 | RISS 학위논문에서 제목 검색. KAIST DSpace 에는 파일이 없음 | 검증 |
| `kitamura_ao_2007` | Kitamura, Pilon, Jonasz (2007). Optical constants of silica glass from extreme ultraviolet to far infrared at near room temperature. Appl. Opt. 46, 8118-8133. `doi:10.1364/AO.46.008118` | 확인 필요 | 값은 refractiveindex.info 데이터베이스에서 무료 | — |
| `kleijn_jes_1991` | Kleijn (1991). A Mathematical Model for the Hydrodynamics and Gas Phase Reactions in Silicon LPCVD in a Single-Wafer Reactor. Journal of The Electrochemical Society. `J. Electrochem. Soc. 138(7), 2190–2200` | 유료 | 2026-12 사용자가 PDF 를 구해 줌. 저장소에 넣지 않는다 | 참고(수치 없음) |
| `kuhne_crt_1990_iii` | Kühne, Harnisch, Puk, Lassan (1990). On Chemical Kinetics of Silicon Deposition from Silane (III). LPCVD poly Silicon Formation in the Temperature Range 900-950 K. Crystal Research and Technology 25(8), 885-895. `doi:10.1002/crat.2170250807` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 검증 |
| `kuhne_crt_1991_v` | Kühne (1991). On Chemical Kinetics of Silicon Deposition from Silane (V). The Effect of Hydrogen Formation. Crystal Research and Technology 26(6), 691-700. `doi:10.1002/crat.2170260606` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 검증 |
| `kuhne_sst_1993` | Kühne (1993). How hydrogen influences axial growth rate distribution during silicon deposition from silane. Semiconductor Science and Technology 8(11), 2018-2022. `doi:10.1088/0268-1242/8/11/014` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `learn_foster_jap_1987` | Learn, Foster (1987). Deposition and electrical properties of in situ phosphorus-doped silicon films formed by low-pressure chemical vapor deposition. J. Appl. Phys. 61(5), 1898-1904. `doi:10.1063/1.338036` | 유료 | 2026-12-13 사용자가 PDF 를 줌(8쪽, 표지에 DOI·권·쪽 인쇄, 원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `lemiti_1994_rtlpcvd_vs_lpcvd` | 저자 미상 (1994). Lemiti 외 1994: 실란 열분해 다결정 실리콘 박막, 열벽 로(LPCVD)와 냉벽 RT-LPCVD 비교. IPR2025-00593 Exhibit 1048 (docketalarm). — 서지 미확인 | 무료 | 2026-12-22 5J 기획 탐색에서 웹 검색으로 찾은 서지 정보(전문은 읽지 않음) | 참고(수치 없음) |
| `li_jpcrd_1980` | Li (1980). Refractive index of silicon and germanium and its wavelength and temperature derivatives. J. Phys. Chem. Ref. Data 9, 561-658. `doi:10.1063/1.555624` — 서지 미확인 | 확인 필요 | 값은 refractiveindex.info 데이터베이스에서 무료. 원문은 NIST srd.nist.gov/jpcrdreprint 에 있을 수 있음 | — |
| `lin_spanos_ieee_tsm_1990` | Lin, Spanos (1990). Statistical Equipment Modeling for VLSI Manufacturing: An Application for LPCVD. IEEE Transactions on Semiconductor Manufacturing 3(4), 216-229. `IEEE Log Number 9038322` | 유료 | IEEE Xplore (건국대 도서관 경유로 받음, 이 채팅에 올린 PDF 14쪽). 저장소에는 PDF 를 넣지 않는다 | 검증 |
| `malitson_josa_1965` | Malitson (1965). Interspecimen comparison of the refractive index of fused silica. J. Opt. Soc. Am. 55, 1205-1208. `doi:10.1364/JOSA.55.001205` | 유료 | 계수는 refractiveindex.info 데이터베이스에서 무료 | — |
| `molflow_cern` | Kersevan, Ady (2019). MolFlow+ test-particle Monte Carlo vacuum simulator. CERN (GPL v3). `doi:10.18429/JACoW-IPAC2019-TUPMP037` | 무료 | 무료: CERN 배포 (GPL) | 참고(수치 없음) |
| `morin_maita_physrev_1954` | Morin, Maita (1954). (제목 확인 필요). Physical Review 96, 28. — 서지 미확인 | 유료 | APS(Physical Review 96, 28). Timans 1993·Sato 1967 참고문헌으로만 확인. 제목은 원문 확인 필요 | 엔진 입력 |
| `mrs_lpcvd_polysilicon_metrology_matrix` | 저자 미상 (None). Characterization and Metrology of Low Pressure Chemical Vapor Deposited (LPCVD) Polysilicon. MRS Online Proceedings Library (Cambridge). — 서지 미확인 | 무료 | 2026-12-22 5J 기획 탐색에서 웹 검색으로 찾은 서지 정보(전문은 읽지 않음) | 참고(수치 없음) |
| `nist_handbook_ewma_pmc324` | 저자 미상 (연도 미상). NIST/SEMATECH e-Handbook 6.3.2.4 EWMA Control Charts. NIST. — 서지 미확인 | 무료 | 2026-12-23 5K 통합 물리엔진 준비 웹 검색에서 찾은 페이지(검색 결과 발췌로 읽음) | 참고(수치 없음) |
| `oxford_instruments_plasma_training_2023` | 저자 미상 (2023). Oxford Instruments Plasma 장비 교육 과정 2023. Oxford Instruments. — 서지 미확인 | 무료 | 2026-12-22 5J 최종 제안을 위한 시뮬레이터 구성 조사에서 웹 검색으로 찾은 페이지(제품·교육 자료의 기능 설명만 확인) | 참고(수치 없음) |
| `park_snu_phd_1997` | Park (1997). 실리콘계 박막제조 공정에서 열 및 물질전달과 입자역학에 관한 연구. 서울대학교 대학원 (박사, 지도교수 최만수). `hdl:10371/51868` | 확인 필요 | RISS 학위논문에서 제목 검색 → '원문보기'. S-Space 에는 파일이 없을 수 있음 | 문헌 맞춤값(비교용) |
| `pierce_spicer_prb_1972` | Pierce, Spicer (1972). Electronic structure of amorphous Si from photoemission and optical studies. Phys. Rev. B 5, 3017-3029. `doi:10.1103/PhysRevB.5.3017` | 유료 | 값은 refractiveindex.info 데이터베이스에서 무료 | — |
| `poling_properties_gases_liquids` | Poling, Prausnitz, O'Connell (2001). The Properties of Gases and Liquids, 5th ed. (Lennard-Jones parameters table). McGraw-Hill. — 서지 미확인 | 유료 | 책은 유료. 표 값은 chemicals 패키지 Viscosity/PolingLJ.tsv 에 무료 | — |
| `praturi_lutwack_hsu_jpl_1977` | Praturi, Lutwack, Hsu (1977). Chemical Vapor Deposition of Silicon from Silane Pyrolysis. Jet Propulsion Laboratory, JPL Publication 77-38. `NTRS 19770025321` | 무료 | 무료: NASA NTRS 직접 PDF | 참고(수치 없음) |
| `ravindra_2001_emissivity` | Ravindra, Sopori, Gokce, Cheng, Shenoy, Jin, Abedrabbo, Chen, Zhang (2001). Emissivity Measurements and Modeling of Silicon-Related Materials: An Overview. International Journal of Thermophysics 22(5), 1593-1611. `doi:10.1023/A:1012869710173` | 유료 | Springer (Int. J. Thermophysics). 건국대 SpringerLink 구독 확인 | 엔진 입력 |
| `rinaldi_jp4_1999` | Rinaldi, Carrà, Rampoldi, Martignoni, Masi (1999). LPCVD vertical furnace optimization for undoped polysilicon film deposition. J. Phys. IV France 09, Pr8-189-Pr8-196 (EuroCVD 12). `doi:10.1051/jp4:1999823` | 확인 필요 | 초록 무료. PDF 링크가 있으나 유료 표시도 있음 — 사용자에게 검색어로 요청 | 검증 |
| `robbins_jap_1991` | Robbins, Glasper, Cullis, Leong (1991). A model for heterogeneous growth of Si1-xGex films from hydrides. Journal of Applied Physics 69(6), 3729-3732. `doi:10.1063/1.348466` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `robertson_jcp_1986_silane_surface` | 저자 미상 (1986). Reaction mechanism and kinetics of silane pyrolysis on a hydrogenated amorphous silicon surface. Journal of Chemical Physics 85, 3623. — 서지 미확인 | 유료 | ADS 서지(1986JChPh..85.3623R)로 초록만 봄. 저자 전체 미확인 | 참고(수치 없음) |
| `roenigk_jensen_1985` | Roenigk, Jensen (1985). Analysis of Multicomponent LPCVD Processes. Journal of the Electrochemical Society 132(2), 448-454. `doi:10.1149/1.2113863` — 서지 미확인 | 유료 | IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 엔진 입력 |
| `rosler_sst_1977` | Rosler (1977). Low pressure CVD production processes for poly, nitride and oxide. Solid State Technology 20(4), 63. — 서지 미확인 | 확인 필요 | 원문 서지·DOI 미확인. Crossref 에서 같은 제목이 Microelectronics Reliability 16(5), 554 (doi:10.1016/0026-2714(77)90236-0)로 나오나 초록 목록 항목으로 보임 — 원문 DOI 로 쓰지 않는다. 건국대 도서관 확인 필요 | 검증 |
| `sandia_sand94_0033` | Creighton, Coltrin (1994). Heterogeneous Reaction Mechanisms and Kinetics Relevant to the CVD of Semiconductor Materials. Sandia National Laboratories. `SAND94-0033; OSTI 10146724` | 무료 | 무료: OSTI (받아서 원문 대조 완료) | 참고(수치 없음) |
| `semi_e12` | 저자 미상 (연도 미상). SEMI E12 - Guide for Standardized Pressure, Temperature, Density, and Flow Units Used in Mass Flow Meters and Mass Flow Controllers. SEMI. `SEMI E12-0421` — 서지 미확인 | 유료 | 유료 표준 (SEMI 스토어). 원문 커밋 금지 | 장치 사양 |
| `semi_e95_gui_article_semiconductor_digest` | 저자 미상 (연도 미상). 반도체 업계 표준 GUI SEMI E95-0200 소개 기사(Semiconductor Digest, 2000). — 서지 미확인 | 무료 | 웹 검색·요약에서 읽음. 주소는 확인 전이라 비워 둠 | 참고(수치 없음) |
| `semulator3d_virtual_fab_reviews` | 저자 미상 (2023). Review of virtual wafer process modeling and metrology for advanced technology development (SPIE JM3 22(3) 031209). SPIE. `doi:10.1117/1.JMM.22.3.031209` — 서지 미확인 | 무료 | 2026-12-22 5J 최종 제안을 위한 시뮬레이터 구성 조사에서 웹 검색으로 찾은 페이지(제품·교육 자료의 기능 설명만 확인) | 참고(수치 없음) |
| `shimizu_mrs_2002` | Shimizu, Ogino, Sugiyama, Koshi, Shimogaki (2002). Phenomenological and Elementary Reaction Analysis of Poly-crystalline Silicon CVD Process. MRS Proceedings. | 유료 | Cambridge Core MRS Online Proceedings 유료 → 원문복사가 현실적 | 검증 |
| `sik_jap_1998` | Šik, Hora, Humlíček (1998). Optical functions of silicon at high temperatures. J. Appl. Phys. 84, 6291-6298. `doi:10.1063/1.368951` | 유료 | 값은 refractiveindex.info 데이터베이스에서 무료 | — |
| `snu_1996_sih4_decomposition` | 저자 미상 (1996). Si 및 BST 박막 제조를 위한 화학 증착 공정에서 반응물의 분해 특성에 관한 연구. 서울대학교 대학원 (박사, 지도교수 문상흡). `hdl:10371/59490` — 서지 미확인 | 확인 필요 | RISS 학위논문에서 제목 검색 → '원문보기' | 엔진 입력 |
| `tel_evaros_linkedin_post` | 저자 미상 (연도 미상). TEL EVAROS batch thermal processing system for 300 mm wafers (소개 게시글). LinkedIn. — 서지 미확인 | 무료 | LinkedIn 게시글 검색 요약. 제조사 보도자료와 대조하지 않음 | 참고(수치 없음) |
| `tempress_gas_cabinet_manual_arizona` | 저자 미상 (연도 미상). Tempress 가스 캐비닛 참조 매뉴얼(애리조나대 MNFC 게시). — 서지 미확인 | 무료 | 웹 검색·요약에서 읽음. 주소는 확인 전이라 비워 둠 | 참고(수치 없음) |
| `threejs_0_187_0_npm` | three.js 저자들 (2026). three.js 0.187.0 (npm 패키지 three@0.187.0, 코어와 애드온 23개). npm registry. `npm:three@0.187.0` | 무료 | tools/vendor_three.py 가 npm pack 으로 받아 web/vendor/three/ 에 복사(코어, 애드온, MIT 라이선스 파일, VERSION.txt) | 참고(수치 없음) |
| `trainingmag_applied_materials_simulators` | 저자 미상 (None). Eye on Innovation (Training Magazine): Applied Materials 장비 훈련 시뮬레이터. Training Magazine. — 서지 미확인 | 무료 | 2026-12-22 5J 최종 제안을 위한 시뮬레이터 구성 조사에서 웹 검색으로 찾은 페이지(제품·교육 자료의 기능 설명만 확인) | 참고(수치 없음) |
| `tystar_mini_tytan_4600_manual_nist` | 저자 미상 (연도 미상). NIST 나노팹 Tystar mini Tytan 4600 사용 설명서. — 서지 미확인 | 무료 | 웹 검색·요약에서 읽음. 주소는 확인 전이라 비워 둠 | 참고(수치 없음) |
| `us10340168_load_port_efem` | 저자 미상 (연도 미상). 로드포트와 EFEM 특허. USPTO/Google Patents. `US 10340168` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us10605530_liner_flange_injector` | 저자 미상 (연도 미상). Assembly of a liner and a flange for a vertical furnace as well as the liner and the vertical furnace (US 10,605,530). USPTO. — 서지 미확인 | 무료 | 검색 결과 주소에서 읽은 특허 번호 10605530. 원문 대조 전 | 장치 사양 |
| `us10883175_vertical_furnace_liner` | 저자 미상 (연도 미상). 수직 로와 라이너 특허. USPTO/Google Patents. `US 10883175` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us11022968_post_pm_recovery` | 저자 미상 (None). Methods and systems for applying run-to-run control and virtual metrology to reduce equipment recovery time (US 11022968). USPTO. `US11022968` — 서지 미확인 | 무료 | 2026-12-22 5J 최종 제안을 위한 시뮬레이터 구성 조사에서 웹 검색으로 찾은 페이지(제품·교육 자료의 기능 설명만 확인) | 참고(수치 없음) |
| `us11227782_vertical_batch_furnace_assembly` | 저자 미상 (연도 미상). 수직 배치로 조립체 특허. USPTO/Google Patents. `US 11227782` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us11348814_transfer_abnormality_mapping` | 저자 미상 (연도 미상). 이송 이상 감지 특허. USPTO/Google Patents. `US 11348814` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us12009241_cassette_detector` | 저자 미상 (연도 미상). 카세트 감지기가 있는 수직 배치로 특허. USPTO/Google Patents. `US 12009241` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us12087606_efem_bottom_purge` | 저자 미상 (연도 미상). EFEM 과 비활성 가스 공급량 제어 특허. USPTO/Google Patents. `US 12087606` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us12467141_injector_reaction_chamber` | 저자 미상 (연도 미상). 반응실 안 주입관 특허. USPTO/Google Patents. `US 12467141` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us3900597_poly_silane_vacuum` | 저자 미상 (1975). System and process for deposition of polycrystalline silicon with silane in vacuum (US 3900597). USPTO / Google Patents. `US3900597` — 서지 미확인 | 무료 | 2026-12-22 5J 기획 탐색에서 웹 검색으로 찾은 서지 정보(전문은 읽지 않음) | 참고(수치 없음) |
| `us5171972_heat_treating_furnace` | 저자 미상 (연도 미상). 열처리 로 특허. USPTO/Google Patents. `US 5171972` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us5249960_forced_cooling_apparatus` | 저자 미상 (연도 미상). 열처리 장치 강제 냉각 장치 특허. USPTO/Google Patents. `US 5249960` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us5256566_insitu_doped_silicon` | 저자 미상 (None). Method for in-situ doping of deposited silicon (US 5256566). USPTO. `US5256566` — 서지 미확인 | 무료 | 2026-12-22 5J 기획 탐색에서 웹 검색으로 찾은 서지 정보(전문은 읽지 않음) | 참고(수치 없음) |
| `us5310339_heat_treatment_wafer_boat` | 저자 미상 (연도 미상). Heat treatment apparatus having a wafer boat (US 5,310,339). USPTO. — 서지 미확인 | 무료 | 검색 결과 주소에서 읽은 특허 번호 5310339. 원문 대조 전 | 장치 사양 |
| `us5387265_kokusai_cassette_stocker` | 저자 미상 (연도 미상). 웨이퍼 이송 수단이 있는 반응로 특허(국제전기). USPTO/Google Patents. `US 5387265` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us5447294_vertical_heat_treatment_boat_section` | 저자 미상 (연도 미상). 수직형 열처리 시스템 특허. USPTO/Google Patents. `US 5447294` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us5618349_multi_hole_inner_tube` | 저자 미상 (연도 미상). 웨이퍼 안·웨이퍼 사이·배치 사이 균일도 향상 특허. USPTO/Google Patents. `US 5618349` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us5676869_vertical_heat_treatment_apparatus` | 저자 미상 (연도 미상). 수직 열처리 장치 특허. USPTO/Google Patents. `US 5676869` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us6027569_lpcvd_gas_injection` | 저자 미상 (연도 미상). LPCVD 로 가스 주입 시스템 특허. USPTO/Google Patents. `US 6027569` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us6161054_cell_control` | 저자 미상 (연도 미상). Cell control method and apparatus (US 6161054). USPTO. `US6161054` — 서지 미확인 | 무료 | 2026-12-23 5K 통합 물리엔진 준비 웹 검색에서 찾은 페이지(검색 결과 발췌로 읽음) | 참고(수치 없음) |
| `us6187102_thermal_treatment_double_tube` | 저자 미상 (연도 미상). 열처리 장치 특허(이중관). USPTO/Google Patents. `US 6187102` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us6197373_lpcvd_gas_injection_methods` | 저자 미상 (연도 미상). LPCVD 로 가스 주입 방법 특허. USPTO/Google Patents. `US 6197373` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us6222164_temperature_control_thermal_reactor` | 저자 미상 (None). Temperature control system for a thermal reactor (US 6222164). USPTO. `US6222164` — 서지 미확인 | 무료 | 2026-12-22 5J 기획 탐색에서 웹 검색으로 찾은 서지 정보(전문은 읽지 않음) | 참고(수치 없음) |
| `us6407368_flat_zone_profile` | 저자 미상 (연도 미상). 저압 수직 로의 평탄 온도 분포 유지 특허. USPTO/Google Patents. `US 6407368` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us6692249_hot_liner_fixture` | 저자 미상 (연도 미상). 뜨거운 라이너 삽입·제거 지그 특허. USPTO/Google Patents. `US 6692249` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us6706205_processing_article` | 저자 미상 (연도 미상). Semiconductor processing article (US 6706205). USPTO. `US6706205` — 서지 미확인 | 무료 | 2026-12-23 5K 통합 물리엔진 준비 웹 검색에서 찾은 페이지(검색 결과 발췌로 읽음) | 참고(수치 없음) |
| `us6909993_lpcvd_gas_supply_mfc` | 저자 미상 (연도 미상). 제조 장치 고장 진단 특허(LPCVD). USPTO/Google Patents. `US 6909993` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us6929699_gas_injectors_vertical_furnace` | 저자 미상 (연도 미상). 수직 로 가스 주입관(injector) 특허. USPTO/Google Patents. `US 6929699` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us6937963_lpcvd_water_cooled_trap` | 저자 미상 (연도 미상). 생산 설비 불규칙 정지 회피 특허(LPCVD). USPTO/Google Patents. `US 6937963` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us7305275_silane_lpcvd_gate_valve` | 저자 미상 (연도 미상). 반도체 공장 재료 공급 시스템 특허. USPTO/Google Patents. `US 7305275` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us7974525_heat_processing_furnace_cooling_air` | 저자 미상 (연도 미상). 열처리 로와 수직형 장치 특허. USPTO/Google Patents. `US 7974525` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us7981815_cassette_stage_shelves` | 저자 미상 (연도 미상). 반도체 장치 제조 방법·기판 처리 장치 특허. USPTO/Google Patents. `US 7981815` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us8025739_process_furnace_manifold` | 저자 미상 (연도 미상). 반도체 제조 방법 특허(공정로 구조). USPTO/Google Patents. `US 8025739` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us8167521_vertical_heat_processing_apparatus` | 저자 미상 (연도 미상). Substrate transfer apparatus and vertical heat processing apparatus (US 8,167,521). USPTO. — 서지 미확인 | 무료 | 검색 결과 주소에서 읽은 특허 번호 8167521. 원문 대조 전 | 장치 사양 |
| `us8591657_substrate_processing_manifold` | 저자 미상 (연도 미상). Substrate processing apparatus and method of manufacturing semiconductor device (US 8,591,657). USPTO. — 서지 미확인 | 무료 | 검색 결과 주소에서 읽은 특허 번호 8591657. 원문 대조 전 | 장치 사양 |
| `us8791031_substrate_processing_shutter` | 저자 미상 (연도 미상). Method of manufacturing semiconductor device, method of processing substrate and substrate processing apparatus (US 8,791,031). USPTO. — 서지 미확인 | 무료 | 검색 결과 주소에서 읽은 특허 번호 8791031. 원문 대조 전 | 장치 사양 |
| `us8821098_load_port_purge_stage` | 저자 미상 (연도 미상). 로드포트 특허. USPTO/Google Patents. `US 8821098` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us8847343_vertical_hot_wall_furnace` | 저자 미상 (연도 미상). 배치형 수직 핫월 로 특허. USPTO/Google Patents. `US 8847343` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us9099507_vertical_heat_treatment_cooling` | 저자 미상 (연도 미상). 수직 열처리 장치와 냉각 방법 특허. USPTO/Google Patents. `US 9099507` — 서지 미확인 | 무료 | 웹 검색 결과에서 요약을 읽음(원문 전체는 읽지 않음). 식별자로 특허청·구글 특허 검색에서 확인 | 참고(수치 없음) |
| `us9240360_r2r_virtual_metrology` | 저자 미상 (None). Run-to-run control utilizing virtual metrology in semiconductor manufacturing (US 9240360). USPTO. `US9240360` — 서지 미확인 | 무료 | 2026-12-22 5J 최종 제안을 위한 시뮬레이터 구성 조사에서 웹 검색으로 찾은 페이지(제품·교육 자료의 기능 설명만 확인) | 참고(수치 없음) |
| `vandenabeele_maex_jap_1992` | Vandenabeele, Maex (1992). (제목 확인 필요). Journal of Applied Physics 72, 5867. — 서지 미확인 | 유료 | AIP Publishing (J. Appl. Phys. 72, 5867). Timans 1993 참고문헌 12 로만 확인. 제목은 원문 확인 필요 | — |
| `vdi_heat_atlas_2010` | 저자 미상 (2010). VDI Heat Atlas, 2nd ed. (PPDS gas property polynomials). Springer. — 서지 미확인 | 유료 | 책은 유료. 다항식 계수는 chemicals 패키지에 무료로 실려 있음 | — |
| `view3d_walton` | Walton (2002). View3D view factor program (adaptive integration, NISTIR 6925). NIST (public domain); maintained ports at NREL GitHub and SourceForge. `NISTIR 6925` | 무료 | 무료: GitHub NREL/View3D-3.2 | 참고(수치 없음) |
| `vuye_tsf_1993` | Vuye, Fisson, Nguyen Van, Wang, Rivory, Abelès (1993). Temperature dependence of the dielectric function of silicon using in situ spectroscopic ellipsometry. Thin Solid Films 233, 166-170. `doi:10.1016/0040-6090(93)90082-Z` | 유료 | 값은 refractiveindex.info 데이터베이스에서 무료 | — |
| `waltech_rubin_graphics_reference` | 저자 미상 (2026). VERA RUBIN STUDIO (월텍남 3D 데이터센터) 인터랙티브 3D 페이지. waltech.up.railway.app. — 서지 미확인 | 무료 | 사용자가 그래픽 수준 참고용으로 알려 준 페이지. 하드웨어 가속 Chrome 이 필요 | 참고(수치 없음) |
| `weerts_decroon_marin` | Weerts, de Croon, Marin (1997). Low-Pressure Chemical Vapor Deposition of Polycrystalline Silicon: Analysis of Nonuniform Growth in an Industrial-Scale Reactor. Journal of the Electrochemical Society 144(9), 3213-3221. | 무료 | TU/e 연구 포털(research.tue.nl)에 공개본 다운로드 기록이 있음 → 논문 페이지에서 PDF 받기. 없으면 IOPscience(ECS) 유료. 건국대 도서관 → 전자저널에서 'Journal of the Electrochemical Society' 제공 연도에 출판 연도가 들어가는지 확인. 없으면 RISS 해외학술논문 → 원문복사 신청 또는 도서관 상호대차 | 검증 |
| `weerts_idis_report_1995` | Weerts, de Wild, de Croon (1995). Polysilicon Deposition, LPCVD Reactor Modelling and Design: Final Report of the Interreg-IDIS Programme. Eindhoven University of Technology, Chemische Reactor Technologie. | 확인 필요 | TU/e 포털에 PDF 없음. 필요하면 TU/e 도서관에 문의 | 참고(수치 없음) |
| `weerts_jes_1997` | Weerts, de Croon, Marin (1997). Low-Pressure Chemical Vapor Deposition of Polycrystalline Silicon: Analysis of Nonuniform Growth in an Industrial-Scale Reactor. Journal of the Electrochemical Society 144(9), 3213-3221. `doi:10.1149/1.1837986` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `weerts_kinetics` | Weerts, de Croon, Marin (연도 미상). (제목 확인 필요). Journal of the Electrochemical Society (추정, 확인 필요). — 서지 미확인 | 유료 | 제목·권호 확인 후 받기. scite 저자 페이지 초록만 확인함 | 엔진 입력 |
| `weerts_surfsci_1996` | Weerts, de Croon, Marin (1996). The adsorption of silane, disilane and trisilane on polycrystalline silicon: a transient kinetic study. Surface Science 367, 321-339. `doi:10.1016/s0039-6028(96)00876-x` | 유료 | 2026-12-13 사용자가 PDF 를 줌(원문 대조 완료). PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `yaws_critical_properties` | Yaws (2014). Yaws' Critical Property Data for Chemical Engineers and Chemists. Knovel. — 서지 미확인 | 유료 | 책은 유료. 값은 chemicals 패키지 Critical Properties/Yaws Collection.tsv 에 무료 | — |
| `yeckel_middleman_hochberg_1989` | Yeckel, Middleman, Hochberg (1989). The Origin of Nonuniform Growth of LPCVD Films from Silane Gas Mixtures. J. Electrochem. Soc. 136(7), 2038-2049. `doi:10.1149/1.2097155` — 서지 미확인 | 유료 | 2026-12-13 사용자가 PDF 를 줌(13쪽 중 앞 12쪽이 이 논문, 원문 대조 완료). 제목·저자·권·쪽은 PDF 와 Crossref 조회가 일치하나 DOI 자체는 PDF 에 인쇄되어 있지 않다. PDF 는 저장소에 넣지 않는다 | 참고(수치 없음) |
| `zhou_materials_2024` | Zhou, Zhan, Lv, Guo, Jiang (2024). Deposition Contribution Rates and Simulation Model Refinement for Polysilicon Films Deposited by Large-Sized Tubular Low-Pressure Chemical Vapor Deposition Reactors. Materials (Basel) 17(23), 5952. `doi:10.3390/ma17235952` | 무료 | 무료: PubMed Central 전문 | 규모 확인 |

## 2차 인용

| id | 가져온 곳 | 원 출처 | 원 출처 접근 |
|---|---|---|---|
| `asi_nk_pierce1972` | `refractiveindex_info_database` | `pierce_spicer_prb_1972` | 유료 |
| `fused_silica_sellmeier_malitson` | `refractiveindex_info_database` | `malitson_josa_1965` | 유료 |
| `h2_desorption_A_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `h2_desorption_Ea_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `h2_lj_epsilon_poling` | `chemicals_py_package` | `poling_properties_gases_liquids` | 유료 |
| `h2_lj_sigma_poling` | `chemicals_py_package` | `poling_properties_gases_liquids` | 유료 |
| `h2_thermal_conductivity_badgwell` | `badgwell_ieee_tsm_1993` | `svehla_nasa_tr_r132` | 무료 |
| `he_lj_epsilon_poling` | `chemicals_py_package` | `poling_properties_gases_liquids` | 유료 |
| `he_lj_sigma_poling` | `chemicals_py_package` | `poling_properties_gases_liquids` | 유료 |
| `n2_lj_epsilon_poling` | `chemicals_py_package` | `poling_properties_gases_liquids` | 유료 |
| `n2_lj_sigma_poling` | `chemicals_py_package` | `poling_properties_gases_liquids` | 유료 |
| `n2_thermal_conductivity_badgwell` | `badgwell_ieee_tsm_1993` | `svehla_nasa_tr_r132` | 무료 |
| `si2h6_critical_pressure_yaws` | `chemicals_py_package` | `yaws_critical_properties` | 유료 |
| `si2h6_critical_temperature_yaws` | `chemicals_py_package` | `yaws_critical_properties` | 유료 |
| `si2h6_dissociative_adsorption_A_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `si2h6_to_sih4_sih2_k0_A_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `si2h6_to_sih4_sih2_k0_Ea_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `si2h6_to_sih4_sih2_k0_beta_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `si2h6_to_sih4_sih2_kinf_A_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `si2h6_to_sih4_sih2_kinf_A_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `si2h6_to_sih4_sih2_kinf_Ea_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `si2h6_to_sih4_sih2_kinf_Ea_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `si2h6_to_sih4_sih2_kinf_beta_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `si_fc_vm_prefactor_timans1993` | `timans_jap_1993` | `vandenabeele_maex_jap_1992` | 유료 |
| `si_fc_vm_temperature_exponent_timans1993` | `timans_jap_1993` | `vandenabeele_maex_jap_1992` | 유료 |
| `si_fc_vm_wavelength_exponent_timans1993` | `timans_jap_1993` | `vandenabeele_maex_jap_1992` | 유료 |
| `si_n_ir_li` | `refractiveindex_info_database` | `li_jpcrd_1980` | 확인 필요 |
| `si_nk_green2008` | `refractiveindex_info_database` | `green_semsc_2008` | 유료 |
| `si_nk_sik1998` | `refractiveindex_info_database` | `sik_jap_1998` | 유료 |
| `si_nk_vuye1993` | `refractiveindex_info_database` | `vuye_tsf_1993` | 유료 |
| `si_spectral_emissivity_3p5um_sato` | `ravindra_1998_emissivity` | `sato_jjap_1967` | 유료 |
| `si_surface_site_density_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_S0_298_janaf` | `chemicals_py_package` | `nist_janaf_sih4` | 무료 |
| `sih4_cp_298_janaf` | `chemicals_py_package` | `nist_janaf_sih4` | 무료 |
| `sih4_critical_pressure_yaws` | `chemicals_py_package` | `yaws_critical_properties` | 유료 |
| `sih4_critical_temperature_yaws` | `chemicals_py_package` | `yaws_critical_properties` | 유료 |
| `sih4_dHf_298_janaf` | `chemicals_py_package` | `nist_janaf_sih4` | 무료 |
| `sih4_decomp_eff_sih4_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_k0_A_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_k0_A_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_k0_Ea_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_k0_Ea_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_k0_beta_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_k0_beta_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_kinf_A_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_kinf_A_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_kinf_Ea_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_kinf_Ea_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_kinf_beta_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_kinf_beta_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_troe_T1_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_troe_T1_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_troe_T2_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_troe_T2_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_troe_T3_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_troe_T3_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_troe_a_ho` | `girshick_jes_2000` | `ho_1994_jpc` | 유료 |
| `sih4_decomp_troe_a_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_dissociative_adsorption_A_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_dissociative_adsorption_Ea_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sih4_lj_epsilon_poling` | `chemicals_py_package` | `poling_properties_gases_liquids` | 유료 |
| `sih4_lj_sigma_poling` | `chemicals_py_package` | `poling_properties_gases_liquids` | 유료 |
| `sih4_rsc_625c_lpcvd_buss_via_sand89` | `sandia_sand89_2090` | `buss_jap_1988` | 유료 |
| `sih4_surface_k1_badgwell` | `park_choi_cho_ksme_2000` | `badgwell_jes_1992` | 유료 |
| `sih4_surface_k1_roenigk_jensen` | `park_choi_cho_ksme_2000` | `roenigk_jensen_1985` | 유료 |
| `sih4_surface_k2_badgwell` | `park_choi_cho_ksme_2000` | `badgwell_jes_1992` | 유료 |
| `sih4_surface_k2_roenigk_jensen` | `park_choi_cho_ksme_2000` | `roenigk_jensen_1985` | 유료 |
| `sih4_surface_k3_badgwell` | `park_choi_cho_ksme_2000` | `badgwell_jes_1992` | 유료 |
| `sih4_surface_k3_roenigk_jensen` | `park_choi_cho_ksme_2000` | `roenigk_jensen_1985` | 유료 |
| `sih4_thermal_conductivity_badgwell` | `badgwell_ieee_tsm_1993` | `svehla_nasa_tr_r132` | 무료 |
| `sihx_unsaturated_sticking_sandia` | `sandia_silane_mechanism_pychemkin` | `ho_1994_jpc` | 유료 |
| `sio2_nk_popova` | `refractiveindex_info_database` | `kitamura_ao_2007` | 확인 필요 |
| `vdi_ppds_gas_thermal_conductivity` | `chemicals_py_package` | `vdi_heat_atlas_2010` | 유료 |
| `vdi_ppds_gas_viscosity` | `chemicals_py_package` | `vdi_heat_atlas_2010` | 유료 |
