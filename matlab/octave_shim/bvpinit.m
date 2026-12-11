function solinit = bvpinit(x, yinit)
% Octave 시험용 대체 (MATLAB 에는 내장). bvpinit(x, 함수 핸들 또는 열벡터).
x = x(:).';
if isa(yinit, 'function_handle')
  y0 = yinit(x(1)); y = zeros(numel(y0), numel(x));
  for k = 1:numel(x), y(:, k) = yinit(x(k)); end
else
  y = repmat(yinit(:), 1, numel(x));
end
solinit = struct('x', x, 'y', y);
end
