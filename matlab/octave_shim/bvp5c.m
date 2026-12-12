function sol = bvp5c(odefun, bcfun, solinit, opts)
% Octave 시험용 대체 풀이기 (MATLAB 에는 내장 bvp5c 가 있어 이 파일을 쓰지 않는다).
% 방법: 3단 Lobatto IIIA (Hermite–Simpson) 콜로케이션, 4차. 고정 격자에서 뉴턴, 격자를 반씩 나눠 가며
% 앞뒤 해의 차이가 허용 오차 안이 될 때까지 반복. 야코비안은 마디별 df/dy 유한 차분으로 블록 조립(희소).
if nargin < 4, opts = bvpset(); end
rtol = opts.RelTol; atol = opts.AbsTol; nmax = opts.NMax;
x = solinit.x(:).'; Y = solinit.y;
prev = [];
while true
  [Y, F] = solve_on_mesh(odefun, bcfun, x, Y);
  if ~isempty(prev)
    err = max(max(abs(Y(:, 1:2:end) - prev) ./ (abs(prev) * rtol + atol)));
    if err <= 1, break; end
  end
  if 2 * numel(x) - 1 > nmax, error('bvp5c(shim): 격자 상한 초과'); end
  prev = Y;
  xm = 0.5 * (x(1:end-1) + x(2:end));
  h = diff(x);
  Ym = 0.5 * (Y(:, 1:end-1) + Y(:, 2:end)) + (h / 8) .* (F(:, 1:end-1) - F(:, 2:end));
  xn = zeros(1, 2 * numel(x) - 1); xn(1:2:end) = x; xn(2:2:end) = xm;
  Yn = zeros(size(Y, 1), numel(xn)); Yn(:, 1:2:end) = Y; Yn(:, 2:2:end) = Ym;
  x = xn; Y = Yn;
end
sol = struct('x', x, 'y', Y, 'yp', F, 'solver', 'octave-shim-hermite-simpson');
end

function [Y, F] = solve_on_mesh(odefun, bcfun, x, Y)
[n, m] = size(Y); h = diff(x);
for it = 1:60
  F = evalf(odefun, x, Y);
  xm = x(1:end-1) + h / 2;
  Ym = 0.5 * (Y(:, 1:end-1) + Y(:, 2:end)) + (h / 8) .* (F(:, 1:end-1) - F(:, 2:end));
  Fm = evalf(odefun, xm, Ym);
  R = [reshape(Y(:, 2:end) - Y(:, 1:end-1) - (h / 6) .* (F(:, 1:end-1) + 4 * Fm + F(:, 2:end)), [], 1);
       bcfun(Y(:, 1), Y(:, end))];
  % 블록 야코비안
  A = jac_points(odefun, x, Y, F); M = jac_points(odefun, xm, Ym, Fm);
  I = eye(n); rows = []; cols = []; vals = [];
  for i = 1:m-1
    dmi = 0.5 * I + h(i) / 8 * A(:, :, i);
    dmj = 0.5 * I - h(i) / 8 * A(:, :, i+1);
    Ji = -I - h(i) / 6 * (A(:, :, i) + 4 * M(:, :, i) * dmi);
    Jj = I - h(i) / 6 * (A(:, :, i+1) + 4 * M(:, :, i) * dmj);
    r0 = (i - 1) * n; [cc, rr] = meshgrid(1:n, 1:n);
    rows = [rows; r0 + rr(:); r0 + rr(:)];
    cols = [cols; (i - 1) * n + cc(:); i * n + cc(:)];
    vals = [vals; Ji(:); Jj(:)];
  end
  [Ba, Bb] = jac_bc(bcfun, Y(:, 1), Y(:, end));
  r0 = (m - 1) * n; [cc, rr] = meshgrid(1:n, 1:n);
  rows = [rows; r0 + rr(:); r0 + rr(:)];
  cols = [cols; cc(:); (m - 1) * n + cc(:)];
  vals = [vals; Ba(:); Bb(:)];
  J = sparse(rows, cols, vals, n * m, n * m);
  dY = -(J \ R);
  lam = 1; r0n = norm(R);
  while true
    Yt = Y + lam * reshape(dY, n, m);
    Rt = residual(odefun, bcfun, x, Yt);
    if norm(Rt) < r0n || lam < 1e-3, break; end
    lam = lam / 2;
  end
  Y = Yt;
  if max(abs(lam * dY)) <= 1e-13 * (1 + max(abs(Y(:)))), break; end
end
F = evalf(odefun, x, Y);
end

function R = residual(odefun, bcfun, x, Y)
h = diff(x); F = evalf(odefun, x, Y);
Ym = 0.5 * (Y(:, 1:end-1) + Y(:, 2:end)) + (h / 8) .* (F(:, 1:end-1) - F(:, 2:end));
Fm = evalf(odefun, x(1:end-1) + h / 2, Ym);
R = [reshape(Y(:, 2:end) - Y(:, 1:end-1) - (h / 6) .* (F(:, 1:end-1) + 4 * Fm + F(:, 2:end)), [], 1);
     bcfun(Y(:, 1), Y(:, end))];
end

function F = evalf(odefun, x, Y)
F = zeros(size(Y));
for k = 1:numel(x), F(:, k) = odefun(x(k), Y(:, k)); end
end

function A = jac_points(odefun, x, Y, F)
[n, m] = size(Y); A = zeros(n, n, m);
for k = 1:m
  for j = 1:n
    d = 1e-7 * max(abs(Y(j, k)), 1e-3); yp = Y(:, k); yp(j) = yp(j) + d;
    A(:, j, k) = (odefun(x(k), yp) - F(:, k)) / d;
  end
end
end

function [Ba, Bb] = jac_bc(bcfun, ya, yb)
n = numel(ya); r0 = bcfun(ya, yb); Ba = zeros(n); Bb = zeros(n);
for j = 1:n
  d = 1e-7 * max(abs(ya(j)), 1e-3); t = ya; t(j) = t(j) + d; Ba(:, j) = (bcfun(t, yb) - r0) / d;
  d = 1e-7 * max(abs(yb(j)), 1e-3); t = yb; t(j) = t(j) + d; Bb(:, j) = (bcfun(ya, t) - r0) / d;
end
end
