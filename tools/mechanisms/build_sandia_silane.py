"""Sandia 실레인 CVD 메커니즘(CHEMKIN 형식)을 Cantera YAML 로 바꾼다.

원본: GitHub ansys/pychemkin (MIT License, Copyright 2024-2025 ANSYS, Inc.)
      examples/data/SICH4_CVD/sih4_cvd_chem.inp, sih4_cvd_surf.inp
      파일 머리말의 출처: P. Ho, M. E. Coltrin, W. G. Breiland, J. Phys. Chem. 98, 10138 (1994)

쓰는 법:
    python tools/mechanisms/build_sandia_silane.py <SICH4_CVD 폴더> data/mechanisms/sandia_silane_ho1994.yaml

원본을 그대로 ck2yaml 에 넣으면 읽히지 않는 곳이 네 군데라서, 아래처럼 고친 뒤 바꾼다. 모두 형식 문제이고
반응 상수는 하나도 바꾸지 않는다. 고친 내용은 출력 YAML 의 description 에도 적는다.

1. 기체 THERMO 절에 공통 온도 줄이 없다. CHEMKIN 기본값 300 / 1000 / 2000 K 줄을 넣는다.
   (SIH4, SI2H6 등은 중간 온도 칸이 비어 있어 1000 K 를 쓰게 된다. tests 에서 1000 K 연속성을 확인한다.)
2. HE 열역학이 파일에 없다(원래 CHEMKIN 은 별도 therm.dat 에서 가져옴). NASA McBride 1993 의 He 식을 넣는다.
3. 표면 THERMO 의 지수가 'E 01' 처럼 빈칸으로 적혀 있다. 'E+01' 로 바꾼다.
4. ck2yaml 은 BULK 상을 모른다. SI(D) 를 빼고 바꾼 뒤, 고정 조성 상 'SI_bulk' 를 만들고 반응식에 다시 넣는다.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HE_NASA7 = "HE                L10/90HE  1    0    0    0G   200.000  6000.000 1000.00    0 1\n" \
    " 0.25000000E+01 0.00000000E+00 0.00000000E+00 0.00000000E+00 0.00000000E+00    2\n" \
    "-0.74537500E+03 0.92872472E+00 0.25000000E+01 0.00000000E+00 0.00000000E+00    3\n" \
    " 0.00000000E+00 0.00000000E+00-0.74537500E+03 0.92872472E+00                   4\n"



def main(src_dir: Path, out: Path) -> None:
    chem = (src_dir / "sih4_cvd_chem.inp").read_text()
    surf = (src_dir / "sih4_cvd_surf.inp").read_text()

    chem = chem.replace("\nTHERMO\n", "\nTHERMO ALL\n   300.000  1000.000  2000.000\n" + HE_NASA7, 1)
    surf = re.sub(r"E ([0-9])", r"E+\1", surf)

    bulk_density = float(re.search(r"BULK\s+SI\(D\)\s*/([0-9.]+)/", surf).group(1))
    # ck2yaml 은 BULK 상을 읽지 못하므로, 변환하는 동안만 SI(D) 를 표면 종 'XSID(S)' 로 바꿔 둔다.
    surf = re.sub(r"BULK\s+SI\(D\).*\nEND\n", "", surf)
    surf = surf.replace("  SIH(S)\n", "  SIH(S)\n  XSID(S)\n", 1)
    surf = surf.replace("SI(D)             J 3/67", "XSID(S)           J 3/67", 1)
    surf = re.sub(r"(\d*)SI\(D\)", r"\1XSID(S)", surf)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "chem.inp").write_text(chem)
        (t / "surf.inp").write_text(surf)
        subprocess.run(
            [sys.executable, "-m", "cantera.ck2yaml", "--input=chem.inp", "--surface=surf.inp",
             "--output=mech.yaml", "--no-validate"],
            cwd=t, check=True,
        )
        doc = yaml.safe_load((t / "mech.yaml").read_text())

    # 임시 표면 종 XSID(S) 를 고정 조성 상 SI_bulk 의 SI(D) 로 되돌린다.
    sp = next(x for x in doc["species"] if x["name"] == "XSID(S)")
    doc["species"].remove(sp)
    doc["species"].append({
        "name": "SI(D)",
        "composition": sp["composition"],
        "thermo": sp["thermo"],  # 원본 파일 그대로 (SI(S) 와 같은 J 3/67 계수)
        "equation-of-state": {"model": "constant-volume", "density": f"{bulk_density} g/cm^3"},
    })
    doc["phases"].append({"name": "SI_bulk", "thermo": "fixed-stoichiometry", "species": ["SI(D)"]})
    surf_phase = next(x for x in doc["phases"] if x["thermo"] == "ideal-surface")
    surf_phase["species"].remove("XSID(S)")
    surf_phase["adjacent-phases"] = ["gas", "SI_bulk"]
    for key in [k for k in doc if k.endswith("reactions")]:
        for r in doc[key]:
            r["equation"] = r["equation"].replace("XSID(S)", "SI(D)")

    doc["description"] = (
        "Sandia silane CVD mechanism (Ho, Coltrin, Breiland, J. Phys. Chem. 98, 10138, 1994), converted from "
        "ansys/pychemkin examples/data/SICH4_CVD (MIT License, Copyright 2024-2025 ANSYS, Inc.) by "
        "tools/mechanisms/build_sandia_silane.py. Format fixes only: default THERMO temperatures 300/1000/2000 K, "
        "He thermo from NASA McBride 1993 (L10/90), 'E 01' exponents, bulk Si(D) as fixed-stoichiometry phase. "
        "No rate constant changed."
    )
    out.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
