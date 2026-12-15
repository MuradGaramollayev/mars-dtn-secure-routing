function flagged = detect_anomalies(s, training, c)
%DETECT_ANOMALIES Z-score detector on sending gap, size and sequence step.
%   Reconstruction of the module described in Sections 3.4 and 4.4. The
%   field s.attack is never read here.
nodes = c.assumed.nodes;
gap = zeros(nodes, 2);
for k = 1:nodes
    gap(k, :) = robust_baseline(log(diff(training.time(training.node == k))));
end
size_class = [robust_baseline(log(training.size_kb(~training.critical)));
              robust_baseline(log(training.size_kb(training.critical)))];

n = numel(s.time);
flagged = false(n, 1);
last_time = nan(nodes, 1);
trusted = nan(nodes, 1);
latest = nan(nodes, 1);
for i = 1:n
    k = s.node(i);
    b = size_class(1 + s.critical(i), :);
    worst = abs(log(s.size_kb(i)) - b(1)) / b(2);
    sequence_score = 0;
    if ~isnan(last_time(k))
        dt = max(s.time(i) - last_time(k), 1e-6);
        step = min(abs(s.sequence(i) - trusted(k) - 1), abs(s.sequence(i) - latest(k) - 1));
        sequence_score = step / 0.5;
        worst = max([worst, abs(log(dt) - gap(k, 1)) / gap(k, 2), sequence_score]);
    end
    flagged(i) = worst > c.paper.z_threshold;
    last_time(k) = s.time(i);
    latest(k) = s.sequence(i);
    if sequence_score <= c.paper.z_threshold
        trusted(k) = s.sequence(i);
    end
end
end
