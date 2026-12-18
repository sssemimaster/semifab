// semifab 핵심 코드와 후보 라이브러리가 Pyodide 에서 도는지 실제로 돌려 본다.
// 패키지는 jsDelivr CDN 과 PyPI 에서 받으므로 인터넷이 필요하다 (GitHub Actions 에서 실행).
//
// 핵심(numpy, scipy, pyyaml, semifab 데이터 로더, scipy Sobol 지수)이 실패하면 종료 코드 1.
// 후보 라이브러리(chaospy, SALib, cantera, numba)는 결과만 기록한다.

import { loadPyodide } from "pyodide";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { writeFileSync } from "node:fs";

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const results = {};
const log = (k, ok, detail) => {
  // Python 오류는 마지막 줄에 원인이 있으므로 끝부분을 남긴다.
  results[k] = { ok, detail: String(detail).trim().slice(-600) };
  console.log(`${ok ? "OK  " : "FAIL"} ${k}: ${results[k].detail}`);
};

const py = await loadPyodide();
py.FS.mkdir("/repo");
py.FS.mount(py.FS.filesystems.NODEFS, { root: repoRoot }, "/repo");

async function run(key, code) {
  try {
    const out = await py.runPythonAsync(code);
    log(key, true, out ?? "");
    return true;
  } catch (e) {
    log(key, false, e.message ?? e);
    return false;
  }
}

let coreOk = true;
await py.loadPackage(["micropip", "numpy", "scipy", "pyyaml"]);
coreOk &= await run("python", "import sys; sys.version.split()[0]");
coreOk &= await run("numpy+scipy", "import numpy, scipy; f'numpy {numpy.__version__}, scipy {scipy.__version__}'");
coreOk &= await run(
  "semifab 데이터 로더",
  `
import sys
sys.path.insert(0, "/repo/src")
from semifab.data import load_datasets, load_parameters
f"{len(load_parameters())} 개 파라미터, {len(load_datasets())} 개 실측 표 규칙 통과"
`
);
coreOk &= await run(
  "scipy Sobol 민감도 지수",
  `
import numpy as np
from scipy.stats import sobol_indices, uniform
def f(x):  # x: (d, n). Y = x0^2 + x1
    return x[0] ** 2 + x[1]
r = sobol_indices(func=f, n=1024, dists=[uniform(0, 1), uniform(0, 1)], rng=np.random.default_rng(0))
f"S1 = {np.round(r.first_order, 3).tolist()}"
`
);

coreOk &= await run(
  "3단계 퍼니스 기본 레시피 완주 (D3)",
  `
from semifab.furnace import Furnace
f = Furnace()
f.command("select_recipe"); f.tick(); f.command("start")
f.run_until(lambda x: x.state != "EXECUTING")
steps = sum(e["kind"] == "step_done" for e in f.events)
alarms = sum(e["kind"] == "alarm" for e in f.events)
assert (f.state, steps, alarms) == ("IDLE", 22, 0), (f.state, steps, alarms, f.latched)
f"IDLE, 단계 {steps}, 경보 {alarms}, {f.t:.0f} s"
`
);

coreOk &= await run(
  "4A 장비 표준 장입 완주 (D3, 시험 A2)",
  `
sys.path.insert(0, "/repo/tools")
import phase4a_judge
r = phase4a_judge.a2()
assert r["passed"], r["failures"]
f"장착 {r['charge_s']:.0f} s, 회수 {r['discharge_s']:.0f} s, 총 {r['total_s']:.0f} s"
`
);

coreOk &= await run(
  "4B 증착 연결 기본 런 (D3)",
  `
import json, time
import numpy as np
import phase4b_judge
t0 = time.time()
got = np.array(phase4b_judge.base_result()[0]["thickness_nm"])
want = np.array(json.load(open("/repo/results/phase4b/default_run.json", encoding="utf-8"))["thickness_nm"])
worst = float(np.max(np.abs(got - want) / want))
assert worst <= 1e-6, worst
f"CPython 저장값과 최대 상대 차 {worst:.1e}, 계산 {time.time() - t0:.0f} s"
`
);

coreOk &= await run(
  "4C 화면 모델 (D3)",
  `
import json
from semifab.ui import api
r = api.call_json("engine", "test", json.dumps({"op": "goto", "state": "EXECUTING"}))
n = 0
for sc in ["main", "transport", "temp", "gas", "cabinet", "utility", "recipe", "alarm", "trend", "auth", "analysis"]:
    v = json.loads(api.call_json("engine", "view", json.dumps({"screen": sc})))
    assert v["view"]["header"]["notice"].startswith("2단계 조건부 완료")
    n += len(v["view"]["screen"]["blocks"])
adv = json.loads(api.call_json("engine", "advance", json.dumps({"n": 200, "screen": "main"})))
assert adv["adv"]["ticks"] == 200
f"화면 11개 {n} 블록, 200틱 진행 {adv['adv']['t']:.0f} s"
`
);

for (const [name, mod] of [["chaospy", "chaospy"], ["SALib", "SALib"], ["cantera", "cantera"], ["numba", "numba"]]) {
  await run(
    `후보: ${name}`,
    `
import micropip
await micropip.install("${name}")
import ${mod}
from importlib.metadata import version
f"설치·import 성공, 버전 {version("${name}")}"
`
  );
}

await run(
  "후보: chaospy 다항식 카오스 계산",
  `
import chaospy, numpy as np
dist = chaospy.J(chaospy.Uniform(0, 1), chaospy.Uniform(0, 1))
exp = chaospy.generate_expansion(3, dist)
s = dist.sample(200, rule="sobol")
m = chaospy.fit_regression(exp, s, s[0] ** 2 + s[1])
f"평균 {float(chaospy.E(m, dist)):.4f} (정확값 0.8333)"
`
);
await run(
  "후보: SALib Sobol 계산",
  `
from SALib.sample import sobol as ss
from SALib.analyze import sobol as sa
prob = {"num_vars": 2, "names": ["a", "b"], "bounds": [[0, 1], [0, 1]]}
X = ss.sample(prob, 256, seed=0)
r = sa.analyze(prob, X[:, 0] ** 2 + X[:, 1], seed=0)
f"S1 = {[round(float(v), 3) for v in r['S1']]}"
`
);

writeFileSync(path.join(repoRoot, "tools/pyodide_check/result.json"), JSON.stringify(results, null, 2));
process.exit(coreOk ? 0 : 1);
