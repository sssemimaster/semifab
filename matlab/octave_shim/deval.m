function yi = deval(sol, xi)
% Octave 시험용 대체 (MATLAB 에는 내장). 마디 값과 기울기로 3차 에르미트 보간.
x = sol.x; Y = sol.y; F = sol.yp; xi = xi(:).';
yi = zeros(size(Y, 1), numel(xi));
for k = 1:numel(xi)
  i = find(x <= xi(k), 1, 'last'); if isempty(i), i = 1; end
  if i >= numel(x), i = numel(x) - 1; end
  h = x(i+1) - x(i); t = (xi(k) - x(i)) / h;
  h00 = 2*t^3 - 3*t^2 + 1; h10 = t^3 - 2*t^2 + t; h01 = -2*t^3 + 3*t^2; h11 = t^3 - t^2;
  yi(:, k) = h00 * Y(:, i) + h10 * h * F(:, i) + h01 * Y(:, i+1) + h11 * h * F(:, i+1);
end
end
