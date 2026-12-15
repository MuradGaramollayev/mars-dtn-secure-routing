function s = legitimate_stream(c, total)
%LEGITIMATE_STREAM Independent Poisson senders seen at the gateway.
node = randi(c.assumed.nodes, total, 1);
time = zeros(total, 1);
sequence = zeros(total, 1);
for k = 1:c.assumed.nodes
    mine = find(node == k);
    time(mine) = cumsum(-c.assumed.mean_gap_s * log(rand(numel(mine), 1)));
    sequence(mine) = cumsum(1 + (rand(numel(mine), 1) < c.assumed.bundle_loss));
end
[s.time, order] = sort(time);
s.node = node(order);
s.sequence = sequence(order);
s.critical = rand(total, 1) < c.paper.critical_fraction;
s.size_kb = bundle_sizes(s.critical, c.paper);
s.attack = false(total, 1);
end
