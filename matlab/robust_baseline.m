function b = robust_baseline(x)
%ROBUST_BASELINE Median and MAD-based scale of a feature: [median, scale].
b = [median(x), 1.4826 * median(abs(x - median(x)))];
end
