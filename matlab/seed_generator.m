function seed_generator(seed)
%SEED_GENERATOR Fix the random stream in MATLAB and in GNU Octave.
if exist('OCTAVE_VERSION', 'builtin')
    rand('twister', seed);
else
    rng(seed, 'twister');
end
end
