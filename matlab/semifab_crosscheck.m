function out = semifab_crosscheck(case_names, outdir)
% SEMIFAB_CROSSCHECK  Weerts 1995 1차원 두 구역 LPCVD 모델(SiH4/H2, 6단계 표면 반응)의 MATLAB 독립 구현.
%
%   semifab_crosscheck           % inputs.json 의 모든 조건
%   semifab_crosscheck({'T900_P50'})
%   semifab_crosscheck({}, '/tmp/somewhere')   % 결과 폴더 지정 (기본: 이 파일 옆 results/)
%
% 결과: results/matlab_results.csv, results/matlab_run_info.txt
% 이 두 파일을 semifab 저장소 matlab/results/ 에 넣으면 Python 테스트(tests/test_matlab_crosscheck.py)가
% reference/python_reference.csv 와 비교한다.
%
% 독립성
% - 입력은 원시 상수뿐이다(inputs.json). 확산 계수(채프먼-엔스코그 + Neufeld Ω), 속도 상수(표 4.4 ΔS·ΔH),
%   빈자리 비율 θ(3차 방정식 근), 웨이퍼 사이·환형 구역 경계값 문제를 모두 여기서 다시 계산한다.
% - 풀이 방법도 Python 과 다르다. 웨이퍼 사이: Python 은 유한 체적 + 뉴턴, 여기는 bvp5c (무차원 1계 연립).
%   θ: Python 은 구간 뉴턴, 여기는 3차 다항식 근(roots) + 뉴턴 다듬기. 가장자리 플럭스 표: Python 33점, 여기 41점.
% - 식은 Weerts 1995 6.3.1 (식 6.1–6.12) 과 4.3절 (식 4.7–4.15). Python 문서 docs/phase1.md §2 와 같은 모델이다.
%
% Octave 에서는 bvp5c/bvpinit/bvpset/deval 이 없어 octave_shim/ 의 대체 풀이기(Hermite–Simpson 콜로케이션)를 쓴다.
% 판정(1단계 기준 2)은 MATLAB 실행 결과로 한다.

here = fileparts(mfilename('fullpath'));
is_octave = exist('OCTAVE_VERSION', 'builtin') ~= 0;
if is_octave
  addpath(fullfile(here, 'octave_shim'));
end
in = jsondecode(fileread(fullfile(here, 'inputs.json')));
cases = in.cases;
if nargin >= 1 && ~isempty(case_names)
  keep = false(numel(cases), 1);
  for k = 1:numel(cases), keep(k) = any(strcmp(cases(k).name, case_names)); end
  cases = cases(keep);
end

st = selftest_bessel(in);
fprintf('자체 점검 (ν=1, 1차 반응, 베셀 해): y(0) 상대 오차 %.2e, 평균 속도 상대 오차 %.2e\n', st.err_center, st.err_mean);

if nargin < 2 || isempty(outdir), outdir = fullfile(here, 'results'); end
if ~exist(outdir, 'dir'), mkdir(outdir); end
fid = fopen(fullfile(outdir, 'matlab_results.csv'), 'w');
fprintf(fid, 'case,wafer,z_m,D_m2_s,k1_m3_mol_s,k5_1_s,KH_m3_mol,peclet,conversion,y_edge,growth_m_s,nonuniformity_endpoints,interwafer_mass_balance\n');
out = struct([]);
t0 = tic;
for c = 1:numel(cases)
  cs = cases(c);
  r = run_case(in, cs);
  for w = 1:numel(r.z)
    fprintf(fid, '%s,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g\n', cs.name, w, r.z(w), ...
            r.p.D, r.p.k1, r.p.k5, r.p.KH, r.peclet, r.conversion, r.y_edge(w), r.growth(w), r.nonu(w), r.mb(w));
  end
  fprintf('%-12s Pe %.4f  전환율 %.4f  성장 첫/끝 %.4f / %.4f nm/min  (%.1f s)\n', cs.name, r.peclet, r.conversion, ...
          r.growth(1) * 6e10, r.growth(end) * 6e10, toc(t0));
  out = [out, r]; %#ok<AGROW>
end
fclose(fid);

fid = fopen(fullfile(outdir, 'matlab_run_info.txt'), 'w');
if is_octave
  fprintf(fid, 'engine: Octave %s (대체 풀이기 octave_shim, 판정용 아님)\n', version());
else
  fprintf(fid, 'engine: MATLAB %s\n', version());
end
fprintf(fid, 'date: %s\n', datestr(now, 'yyyy-mm-dd HH:MM:SS'));
fprintf(fid, 'selftest_bessel_center_rel_err: %.3e\nselftest_bessel_mean_rel_err: %.3e\n', st.err_center, st.err_mean);
fclose(fid);
end

% =====================================================================================================
function r = run_case(in, cs)
g = in.geometry;
T = cs.T_K; P = cs.p_Pa;
p = physics(in, T, P);
nu = in.nu_sih4;
L = (g.n_wafers - 1) * g.wafer_pitch_m;
A = pi * (g.tube_radius_m^2 - g.wafer_radius_m^2);
Pw = 2 * pi * g.tube_radius_m * (1 + g.boat_area_ratio);
Pe_edge = 2 * pi * g.wafer_radius_m;
F0 = in.flow.weerts_eq69_constant_m3Pa_KsSccm / in.constants.R_J_molK * (cs.sih4_sccm + cs.h2_sccm) / A;
yf = cs.sih4_sccm / (cs.sih4_sccm + cs.h2_sccm);
peclet = F0 / p.C * L / p.D;
rate = @(y) surface_rate(y, p);

% 가장자리 플럭스 표 J(y) [mol/(m² s)], 체비셰프–로바토 41점 + 무게 중심 보간
nt = 41; j = (0:nt-1).';
yn = 0.5 * (1 - cos(pi * j / (nt - 1)));
Jn = zeros(nt, 1);
for k = 2:nt
  s = interwafer(yn(k), rate, g, p, nu);
  Jn(k) = s.J;
end
bw = (-1).^j; bw([1 end]) = bw([1 end]) / 2;
Jfun = @(y) bary(yn, Jn, bw, y);

gfun = @(y) L * (Pw * rate(y) + Pe_edge * Jfun(y)) / (A * F0);
ntot = @(n) 1 + (nu - 1) * (yf - n);
ode = @(z, u) [peclet * (u(1) * ntot(u(2)) - u(2)); -gfun(min(max(u(1), 0), 1))];
bc = @(ua, ub) [ua(2) - yf; ub(1) * ntot(ub(2)) - ub(2)];
opts = bvpset('RelTol', 1e-9, 'AbsTol', 1e-13, 'NMax', 200000);
sol = bvp5c(ode, bc, bvpinit(linspace(0, 1, 41), [yf; yf]), opts);

zw = (0:g.n_wafers-1) * g.wafer_pitch_m;
U = deval(sol, zw / L);
r.p = p; r.peclet = peclet; r.z = zw; r.y_edge = U(1, :);
r.conversion = (yf - sol.y(2, end)) / yf;
r.growth = zeros(1, g.n_wafers); r.nonu = r.growth; r.mb = r.growth;
for w = 1:g.n_wafers
  s = interwafer(U(1, w), rate, g, p, nu);
  r.growth(w) = s.mean_rate * p.m_si / p.rho_si;
  re = rate(U(1, w)); rc = rate(s.y_center);
  r.nonu(w) = abs(re - rc) / (re + rc);
  r.mb(w) = s.mass_balance;
end
end

% -----------------------------------------------------------------------------------------------------
function s = interwafer(ye, rate, g, p, nu)
% 웨이퍼 사이 (높이 평균) 반경 방향 반응-확산. ρ = r/Rw, φ = N Rw/(C D) (바깥 방향 양수).
%   dy/dρ = −φ (1 + (ν−1) y)                (2성분, N_H2 = −ν N_SiH4)
%   dφ/dρ = −2 a R(y) − φ/ρ,   a = Rw²/(Δ C D)    (ρ → 0 극한: −a R(y))
%   φ(0) = 0, y(1) = ye
Rw = g.wafer_radius_m; dlt = g.wafer_pitch_m;
a = Rw^2 / (dlt * p.C * p.D);
ode = @(x, u) iw_rhs(x, u, a, rate, nu);
bc = @(ua, ub) [ua(2); ub(1) - ye];
init = @(x) [ye; -a * rate(ye) * x];
opts = bvpset('RelTol', 1e-10, 'AbsTol', 1e-14, 'NMax', 100000);
sol = bvp5c(ode, bc, bvpinit(linspace(0, 1, 21), init), opts);
s.J = -sol.y(2, end) * p.C * p.D / Rw;            % 가장자리에서 안쪽으로 들어가는 플럭스
s.mean_rate = dlt * s.J / Rw;                       % 질량 수지: 2πRwΔJ = 2·2π∫R r dr
[xg, wg] = gauss_legendre(64);                      % 직접 적분으로 따로 확인
xq = 0.5 * (xg + 1); wq = 0.5 * wg;
Yq = deval(sol, xq);
mean_q = 2 * sum(wq .* arrayfun(rate, Yq(1, :)) .* xq);
s.mass_balance = abs(mean_q - s.mean_rate) / s.mean_rate;
s.y_center = sol.y(1, 1);
end

function f = iw_rhs(x, u, a, rate, nu)
R = rate(min(max(u(1), 0), 1));
if x == 0
  f = [0; -a * R];
else
  f = [-u(2) * (1 + (nu - 1) * u(1)); -2 * a * R - u(2) / x];
end
end

% -----------------------------------------------------------------------------------------------------
function p = physics(in, T, P)
c = in.constants; R = c.R_J_molK;
p.C = P / (R * T);
% 채프먼-엔스코그 1차 근사 2성분 확산 계수, Lorentz–Berthelot 혼합, Neufeld 1972 Ω(1,1)*
aw = in.atomic_weight_g_mol;
Ms = aw.Si + 4 * aw.H; Mh = 2 * aw.H;
lj = in.lj;
sig = 0.5 * (lj.sih4_sigma_A + lj.h2_sigma_A) * 1e-10;
ts = T / sqrt(lj.sih4_eps_K * lj.h2_eps_K);
q = in.neufeld_omega11;
om = q.A / ts^q.B + q.C * exp(-q.D * ts) + q.E * exp(-q.F * ts) + q.G * exp(-q.H * ts);
mu = Ms * Mh / (Ms + Mh) * 1e-3 / c.NA_1_mol;
kT = c.kB_J_K * T;
p.D = 3 / 16 * (kT / P) * sqrt(2 * kT / (pi * mu)) / (sig^2 * om);
% 표 4.4 속도 상수 (식 4.13–4.15)
ss = in.six_step;
kth = c.kB_J_K * T / c.h_Js;
p.k1 = ss.z / 2 * kth * exp(ss.dS1_J_molK / R) * exp(-ss.dH1_kJ_mol * 1e3 / (R * T));
p.k5 = kth * exp(ss.dS5_J_molK / R) * exp(-ss.dH5_kJ_mol * 1e3 / (R * T));
p.KH = exp(ss.dSH_J_molK / R) * exp(-ss.dHH_kJ_mol * 1e3 / (R * T));
p.Lt = ss.site_density_mol_m2;
p.m_si = ss.m_si_g_mol * 1e-3;
p.rho_si = ss.rho_si_kg_m3;
end

function r = surface_rate(y, p)
% SiH4 소모 속도 [mol/(m² s)] = k1 C_SiH4 θ² L_t, 기체는 SiH4(y) + H2(1−y).
cs = p.C * y; ch = p.C * (1 - y);
th = vacant_fraction(cs, ch, p);
r = p.k1 * cs * th^2 * p.Lt;
end

function th = vacant_fraction(cs, ch, p)
% 식 (4.10) 을 θ = L*/L_t 로: a θ² − k5 (1−θ) + b θ²/(1−θ) = 0, a = 2 k1 C_S, b = k5 K_H C_H2.
% (1−θ) 를 곱한 3차식 −a θ³ + (a − k5 + b) θ² + 2 k5 θ − k5 = 0 의 (0, 1] 근. 원래 식은 (0,1) 에서 단조라 근이 하나.
a = 2 * p.k1 * cs; b = p.k5 * p.KH * ch; k5 = p.k5;
if a == 0 && b == 0, th = 1; return; end
if b == 0
  % H2 없음: 3차식은 (1−θ)(aθ² + k5θ − k5) 로 인수분해되어 θ = 1 이 가짜 근이다. 2차식 근을 상쇄 없는 꼴로.
  th = 2 * k5 / (k5 + sqrt(k5^2 + 4 * a * k5));
  return;
end
rt = roots([-a, a - k5 + b, 2 * k5, -k5]);
rt = real(rt(abs(imag(rt)) < 1e-9 & real(rt) > 0 & real(rt) < 1));
if isempty(rt), error('θ 근을 찾지 못함'); end
if numel(rt) > 1   % b 가 아주 작으면 θ≈1 가짜 근이 수치적으로 1 아래로 들어올 수 있다 → 원래 식 잔차가 작은 쪽
  fr = a * rt.^2 - k5 * (1 - rt) + b * rt.^2 ./ (1 - rt);
  [~, i] = min(abs(fr)); rt = rt(i);
end
th = rt;
for it = 1:3   % 원래 식(1−θ 로 나눈 꼴)으로 뉴턴 다듬기
  om = 1 - th;
  f = a * th^2 - k5 * om + b * th^2 / om;
  df = 2 * a * th + k5 + b * (2 * th * om + th^2) / om^2;
  th = th - f / df;
end
end

% -----------------------------------------------------------------------------------------------------
function v = bary(x, f, w, t)
% 무게 중심 보간 (2형식). 마디와 겹치면 마디 값.
d = t - x;
k = find(d == 0, 1);
if ~isempty(k), v = f(k); return; end
q = w ./ d;
v = sum(q .* f) / sum(q);
end

function [x, w] = gauss_legendre(n)
% Golub–Welsch
b = (1:n-1) ./ sqrt(4 * (1:n-1).^2 - 1);
[V, D] = eig(diag(b, 1) + diag(b, -1));
[x, i] = sort(diag(D)); x = x.';
w = 2 * V(1, i).^2;
end

function st = selftest_bessel(in)
% ν = 1, R = ks C y 일 때 해석해 y/ye = I0(φ ρ)/I0(φ), φ² = 2 ks Rw²/(D Δ).
g = in.geometry;
p.C = 1.0; p.D = 0.5;
phi = 3.0;
ks = phi^2 * p.D * g.wafer_pitch_m / (2 * g.wafer_radius_m^2);
rate = @(y) ks * p.C * y;
s = interwafer(0.6, rate, g, p, 1);
y0_exact = 0.6 / besseli(0, phi);
mean_exact = ks * p.C * 0.6 * 2 * besseli(1, phi) / (phi * besseli(0, phi));
st.err_center = abs(s.y_center / y0_exact - 1);
st.err_mean = abs(s.mean_rate / mean_exact - 1);
end
