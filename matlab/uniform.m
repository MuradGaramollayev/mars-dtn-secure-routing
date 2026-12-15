function x = uniform(range, n)
%UNIFORM Column vector of n values drawn uniformly from [range(1), range(2)].
x = range(1) + (range(2) - range(1)) * rand(n, 1);
end
