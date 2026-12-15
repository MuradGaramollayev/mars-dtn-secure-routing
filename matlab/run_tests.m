function run_tests()
%RUN_TESTS Checks that work in MATLAB and in GNU Octave.
c = dtn_config();

t.size_kb = [700; 200; 5];
t.critical = logical([0; 0; 1]);
t.energy = 0.5 * ones(3, 1);
t.inverse_latency = zeros(3, 1);
r = simulate_routing(t, c, false);
assert(isequal(r.delivered_window, [0; 1; 1]));
r = simulate_routing(t, c, true);
assert(r.delivered_window(3) == 0);

b = robust_baseline([1 2 3 4 100]');
assert(b(1) == 3 && abs(b(2) - 1.4826) < 1e-12);

results = run_all(40, false);
assert(abs(mean(results.fifo(:, 1)) - 7.04) < 0.3);
assert(abs(mean(results.adaptive(:, 1)) - 21.2) < 0.6);
assert(abs(mean(results.fifo(:, 2)) - 58.9) < 6);
assert(abs(mean(results.adaptive(:, 2)) - 0.66) < 0.25);
assert(abs(results.overhead(1) - 8.9) < 0.05);
assert(all(results.rates(:, 1) > 97) && all(results.rates(:, 2) < 7));
disp('all tests passed');
end
