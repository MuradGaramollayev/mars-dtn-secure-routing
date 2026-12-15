function size_kb = bundle_sizes(critical, paper)
%BUNDLE_SIZES Payload size of each bundle, by traffic class (Table 2).
n = numel(critical);
size_kb = uniform(paper.science_size_kb, n);
telemetry = uniform(paper.critical_size_kb, n);
size_kb(critical) = telemetry(critical);
end
