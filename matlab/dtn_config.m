function c = dtn_config()
%DTN_CONFIG Simulation parameters.
%   Fields in c.paper are printed in Table 2 of IAC-26,B2,5,6,x108085.
%   Fields in c.assumed are choices the paper leaves open. They match
%   python/src/marsdtn/config.py.

c.seed = 2026;
c.runs = 200;

c.paper.bundles = 2000;
c.paper.weights = [0.4 0.3 0.2 0.1];
c.paper.window_capacity_kb = 800;
c.paper.windows = 120;
c.paper.critical_fraction = 0.15;
c.paper.critical_size_kb = [1 10];
c.paper.science_size_kb = [50 2000];
c.paper.bib_bytes = 52;
c.paper.bcb_bytes = 48;
c.paper.observed_bundles = 3000;
c.paper.attack_intensities = [0.05 0.10 0.20 0.30];
c.paper.z_threshold = 3.2;

c.assumed.nodes = 10;
c.assumed.energy_range = [0.2 1.0];
c.assumed.latency_minutes = [4 24];
c.assumed.mean_gap_s = 60;
c.assumed.training_bundles_per_node = 500;
c.assumed.bundle_loss = 0.01;
c.assumed.flood_mean_gap_s = 0.2;
c.assumed.flood_burst = 100;
c.assumed.spoof_sequence_span = 1000;
end
