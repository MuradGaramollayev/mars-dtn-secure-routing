function results = run_all(runs, draw)
%RUN_ALL Reproduce the Section 4 results.
%   run_all           full run with figures
%   run_all(20, false) short run without figures
c = dtn_config();
if nargin >= 1
    c.runs = runs;
end
if nargin < 2
    draw = true;
end
seed_generator(c.seed);

fifo = zeros(c.runs, 2);
adaptive = zeros(c.runs, 2);
for k = 1:c.runs
    t = generate_traffic(c);
    r = simulate_routing(t, c, false);
    fifo(k, :) = [100 * r.delivery_ratio, r.critical_latency];
    r = simulate_routing(t, c, true);
    adaptive(k, :) = [100 * r.delivery_ratio, r.critical_latency];
end

payload_kb = [1 10 50 2000];
bytes = c.paper.bib_bytes + c.paper.bcb_bytes;
overhead = 100 * bytes ./ (payload_kb * 1024 + bytes);

intensities = c.paper.attack_intensities;
samples = max(2, round(c.runs / 10));
rates = zeros(numel(intensities), 2);
for j = 1:numel(intensities)
    malicious = round(c.paper.observed_bundles * intensities(j));
    for k = 1:samples
        training = legitimate_stream(c, c.assumed.nodes * c.assumed.training_bundles_per_node);
        s = legitimate_stream(c, c.paper.observed_bundles - malicious);
        s = inject_attacks(s, malicious, c);
        flagged = detect_anomalies(s, training, c);
        rates(j, :) = rates(j, :) + 100 * [mean(flagged(s.attack)), mean(flagged(~s.attack))];
    end
end
rates = rates / samples;

fprintf('Routing, mean of %d runs          FIFO   priority   paper\n', c.runs);
fprintf('  delivered bundles (%%)        %7.2f  %7.2f   7.0 / 22.2\n', mean(fifo(:, 1)), mean(adaptive(:, 1)));
fprintf('  critical latency (windows)   %7.2f  %7.2f   60.67 / 0.74\n', mean(fifo(:, 2)), mean(adaptive(:, 2)));
fprintf('BPSec overhead (%%)\n');
fprintf('  %5d KB: %.4f\n', [payload_kb; overhead]);
fprintf('Anomaly detector, mean of %d samples\n', samples);
fprintf('  %2.0f %% malicious: detection %.2f %%, false positives %.2f %%\n', [100 * intensities; rates']);

results.fifo = fifo;
results.adaptive = adaptive;
results.overhead = overhead;
results.rates = rates;

if draw
    figure;
    subplot(1, 2, 1);
    bar([mean(fifo(:, 1)), mean(adaptive(:, 1))]);
    set(gca, 'XTickLabel', {'FIFO', 'Priority'});
    ylabel('Delivered bundles (%)');
    subplot(1, 2, 2);
    bar([mean(fifo(:, 2)), mean(adaptive(:, 2))]);
    set(gca, 'XTickLabel', {'FIFO', 'Priority'});
    ylabel('Critical latency (windows)');

    figure;
    kb = logspace(0, log10(2000), 200);
    semilogx(kb, 100 * bytes ./ (kb * 1024 + bytes));
    xlabel('Payload (KB)');
    ylabel('BPSec overhead (%)');

    figure;
    plot(100 * intensities, rates, 'o-');
    xlabel('Malicious share of traffic (%)');
    ylabel('Rate (%)');
    legend('Detection', 'False positives');
end
end
