function t = generate_traffic(c)
%GENERATE_TRAFFIC Bundles waiting at time zero, in order of creation.
n = c.paper.bundles;
t.critical = rand(n, 1) < c.paper.critical_fraction;
overhead_kb = (c.paper.bib_bytes + c.paper.bcb_bytes) / 1024;
t.size_kb = bundle_sizes(t.critical, c.paper) + overhead_kb;
node_energy = uniform(c.assumed.energy_range, c.assumed.nodes);
t.energy = node_energy(randi(c.assumed.nodes, n, 1));
inverse = 1 ./ uniform(c.assumed.latency_minutes, n);
t.inverse_latency = (inverse - min(inverse)) / (max(inverse) - min(inverse));
end
