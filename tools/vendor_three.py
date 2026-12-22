"""Three.js 를 npm 에서 받아 web/vendor/three/ 에 필요한 파일만 넣는다(5단계).

    python tools/vendor_three.py [버전]

- 본체: three.module.js, three.core.js, LICENSE(MIT)
- 애드온(examples/jsm): 아래 ADDONS 와 그 상대 import 를 따라간 파일들
- 외부 이미지·모델 파일은 넣지 않는다(장면의 형상과 환경광은 코드로 만든다).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "web" / "vendor" / "three"
ADDONS = [
    "controls/OrbitControls.js",
    "environments/RoomEnvironment.js",
    "utils/BufferGeometryUtils.js",
    "geometries/RoundedBoxGeometry.js",
    "postprocessing/EffectComposer.js",
    "postprocessing/RenderPass.js",
    "postprocessing/ShaderPass.js",
    "postprocessing/OutputPass.js",
    "postprocessing/UnrealBloomPass.js",
    "postprocessing/BokehPass.js",
    "postprocessing/SMAAPass.js",
    "postprocessing/GTAOPass.js",   # 5H: 접촉 그림자(AO)
    "renderers/CSS2DRenderer.js",
]
IMPORT = re.compile(r"""from\s+['"](\.[^'"]+)['"]""")


def main() -> None:
    version = sys.argv[1] if len(sys.argv) > 1 else "latest"
    tmp = Path(tempfile.mkdtemp())
    out = subprocess.run(["npm", "pack", f"three@{version}", "--silent"], cwd=tmp, capture_output=True, text=True, check=True)
    tgz = tmp / out.stdout.strip().splitlines()[-1]
    with tarfile.open(tgz) as t:
        t.extractall(tmp)
    pkg = tmp / "package"
    meta = (pkg / "package.json").read_text(encoding="utf-8")
    if DEST.exists():
        shutil.rmtree(DEST)
    (DEST / "addons").mkdir(parents=True)
    for f in ("build/three.module.js", "build/three.core.js"):
        shutil.copy(pkg / f, DEST / Path(f).name)
    shutil.copy(pkg / "LICENSE", DEST / "LICENSE")
    seen, todo = set(), [Path(a) for a in ADDONS]
    base = pkg / "examples" / "jsm"
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        src = base / rel
        dst = DEST / "addons" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst)
        for m in IMPORT.findall(src.read_text(encoding="utf-8")):
            todo.append(Path(os.path.normpath(rel.parent / m)))
    version_line = re.search(r'"version":\s*"([^"]+)"', meta).group(1)
    (DEST / "VERSION.txt").write_text(f"three {version_line} (MIT)\n받은 곳: npm 패키지 three@{version_line}\n포함 애드온: {len(seen)}개\n", encoding="utf-8")
    print(f"three {version_line}: 본체 2 + 애드온 {len(seen)}개 → {DEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
