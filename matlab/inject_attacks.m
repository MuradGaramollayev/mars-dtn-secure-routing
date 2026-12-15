function s = inject_attacks(s, count, c)
%INJECT_ATTACKS Add malicious bundles: half spoofed identities, half floods.
a = c.assumed;
last = s.time(end);
spoofed = floor(count / 2);
time = last * rand(count, 1);
node = randi(a.nodes, count, 1);

for first = spoofed + 1 : a.flood_burst : count
    burst = first : min(first + a.flood_burst - 1, count);
    gaps = -a.flood_mean_gap_s * log(rand(numel(burst), 1));
    time(burst) = time(first) + cumsum(gaps);
    node(burst) = node(first);
end

% A spoofer guesses the sequence number; a flooding node knows its own.
sequence = zeros(count, 1);
for k = 1:count
    previous = find(s.time < time(k) & s.node == node(k), 1, 'last');
    current = 0;
    if ~isempty(previous)
        current = s.sequence(previous);
    end
    if k <= spoofed
        span = a.spoof_sequence_span;
        sequence(k) = current + randi([-span, span]);
    else
        sequence(k) = current + 1;
    end
end

critical = rand(count, 1) < c.paper.critical_fraction;
[s.time, order] = sort([s.time; time]);
s.node = pick([s.node; node], order);
s.sequence = pick([s.sequence; sequence], order);
s.size_kb = pick([s.size_kb; bundle_sizes(critical, c.paper)], order);
s.critical = pick([s.critical; critical], order);
s.attack = pick([s.attack; true(count, 1)], order);
end

function y = pick(x, order)
y = x(order);
end
