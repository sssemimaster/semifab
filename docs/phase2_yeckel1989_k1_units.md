# Yeckel 1989 의 k1 단위와 맞춤 조건 확인 (2026-12-13)

출처: Yeckel, Middleman & Hochberg, J. Electrochem. Soc. 136(7), 2038 (1989), 사용자 제공 PDF(저장소에 넣지 않음). 모형은 바꾸지 않았고 Phase 2 는 통과하지 않았다.

## 확인된 것 [논문 서술]
1. 반응 속도는 −R1 = k1·C1² 이고 맞춤 k1 은 **2차 상수 cm³/(mol s)** 이다(Table II·III). 1차 상수가 아니다.
2. 맞춤 조건은 **896 K, 실란 0.1 torr(13.3 Pa), 30 sccm, PH3 도핑 폴리실리콘**(Meyerson & Olbricht 1984 자료)이다. PH3 가 표면 반응을 막은 계다.
3. 맞춤값: 디실란 증착 없음 5.6e7, 있음 3.9e7 cm³/(mol s). 활성화 에너지 42 kcal/mol(175.7 kJ/mol)로 923 K 에 보정했다.
4. 저자 스스로 맞춤 k1 은 "뭉친 상수"이며 고차 실란 증착을 허용하면 더 줄어든다고 쓴다. 논문의 RRKM 값: O'Neal 1.95e-2, Roenigk 약 3.5e-3, Meyerson & Jasinski 5e-4 s⁻¹(0.1 torr).

## 계산 [계산 유도] (tests/test_yeckel1989_k1_units.py)
- 2차로 읽어 0.1 torr 의 1차 환산 k1·C1: 5.6e7 → 0.100 s⁻¹, 3.9e7 → 0.070 s⁻¹. 논문이 말한 "O'Neal 값의 거의 5배"(5.1배)가 재현되고, Meyerson & Jasinski 대비로는 약 140배(3.9e7 기준)다. 곧 2차 상수 읽기가 맞다.
- 같은 896 K, 13.3 Pa 에서 엔진 Weerts 회귀 0.045 s⁻¹, Weerts RRKM 0.0012 s⁻¹(비 36). Yeckel 맞춤은 회귀의 1.6~2.2배.

## 고쳐야 할 이전 서술
`phase2_k1_discrepancy_thesis_check.md` 의 "Yeckel 100 Pa 환산 0.52"는 박사논문이 **0.1 torr 맞춤값을 100 Pa 로 압력에 비례해 늘린 외삽**이다. Yeckel 이 직접 맞춘 압력은 13.3 Pa 이고 그때 값은 0.07 s⁻¹ 다. 또 PH3 도핑 자료라서 비도핑 증착 맞춤(Weerts·Holleman)과 같은 종류의 맞춤이 아니다. "독립된 증착 맞춤 세 건이 모두 0.4 에 모인다"는 서술에서 Yeckel 은 빼거나 이 단서를 달아야 한다.

## Cobianu k4 의 단위 [추론, 미확정]
- Cobianu 의 k4 = 6.0e7·exp(−175000/RT): 지수의 175 kJ/mol 은 Yeckel 의 42 kcal/mol(175.7 kJ/mol)과 일치하고, 앞 계수 6.0e7 은 Yeckel 의 896 K 값 5.6e7 cm³/(mol s) 와 크기가 같다.
- 식을 문자 그대로 읽으면 896 K 에서 3.8e-3 으로 Yeckel 의 같은 온도 값(cm³/(mol s) 로 약 4e7)과 단위로도 크기로도 맞지 않는다. 그래서 "Yeckel 의 896 K 값과 Ea 를 옮기면서 Arrhenius 꼴이 잘못 인쇄됐다"가 가장 자연스러운 읽기지만, Cobianu 참고문헌 2(1996 ECS 초록)를 못 봐서 **추정**이다. 확정 전까지 s⁻¹ 읽기와 병기한다.

## 추가: Cobianu 본문의 k4 서술을 다시 읽음 [논문 서술, OCR 이라 일부 글자 깨짐]
- k4 를 "실란의 **단분자** 기상 분해 속도 상수"라고 부른다(곧 s⁻¹ 꼴). Yeckel 등(참고문헌 6)과 참고문헌 12 의 값과 "잘 맞고", **Meyerson·Roenigk 의 RRKM 값보다 높다**고 쓴다. 활성화 에너지 175 kJ/mol 은 Meyerson(215)이나 RRKM 보다 낮다고 쓴다.
- 문자 그대로 읽은 3.8e-3 s⁻¹(896 K)는 Roenigk 의 100 Pa 값 8.7e-3 보다 낮아서 "더 높다"는 서술과 모순된다. 따라서 인쇄된 앞 계수 6.0e7 은 서술과 맞지 않으며, 인쇄 오류 또는 다른 기준 온도의 값일 가능성이 커졌다(추정). k3·k4 는 참고문헌 2·3(Weerts 박사논문 1995 포함)에서 가져왔다고 적혀 있어, 값의 실제 출처는 참고문헌 2 이다.
- 참고문헌 2 의 후보: 같은 저자(Cobianu·Cosmin·Plugaru·Dascalu·Holleman)의 IEEE CAS 1996 논문 "LPCVD conditions generating an intense homogeneous decomposition of silane in the temperature range of 500-630 °C"(vol. 1, 249쪽). ECS 초록 96-1 Abs. 784 와 같은 연구인지, DOI 가 무엇인지는 **확인하지 못했다**.
