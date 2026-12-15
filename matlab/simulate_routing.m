function r = simulate_routing(t, c, adaptive)
%SIMULATE_ROUTING Send bundles through the contact windows (Algorithm 1).
%   adaptive = false sends in order of creation. adaptive = true sorts by
%   P = w1*Criticality + w2*Energy + w3*(1/PredictedLatency) + w4*Rb.
%   Rb is the same for all bundles in a window, so the w4 term shifts every
%   score equally and is left out of the sort.

if adaptive
    w = c.paper.weights;
    score = w(1) * t.critical + w(2) * t.energy + w(3) * t.inverse_latency;
    [~, order] = sort(-score);
else
    order = (1:numel(t.size_kb))';
end

delivered = -ones(numel(t.size_kb), 1);
window = 0;
used = 0;
for k = 1:numel(order)
    bundle = order(k);
    % A bundle larger than one window may use a complete window of its own.
    if used > 0 && used + t.size_kb(bundle) > c.paper.window_capacity_kb
        window = window + 1;
        used = 0;
    end
    if window >= c.paper.windows
        break
    end
    delivered(bundle) = window;
    used = used + t.size_kb(bundle);
end

done = delivered >= 0;
r.delivery_ratio = mean(done);
r.critical_latency = mean(delivered(done & t.critical));
r.delivered_window = delivered;
end
