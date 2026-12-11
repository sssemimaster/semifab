function opts = bvpset(varargin)
% Octave 시험용 대체 (MATLAB 에는 내장). 이름-값 쌍을 구조체로.
opts = struct('RelTol', 1e-3, 'AbsTol', 1e-6, 'NMax', 20000);
for k = 1:2:numel(varargin), opts.(varargin{k}) = varargin{k+1}; end
end
