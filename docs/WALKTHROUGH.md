# Walkthrough

Plain-English notes for explaining this project in an interview.

## One-minute version

Rovers on Mars can talk to an orbiter only for a few minutes at a time. If data is sent in the order it was created, one large image can delay an oxygen alarm by many orbits. I give each bundle a score based on how critical it is, how much energy the node has, how long delivery will take and how good the link is. In the simulation, critical messages then leave in the first or second window instead of waiting about 60 windows. Every bundle is also signed and encrypted, and a small statistical detector watches for spoofing and flooding.

## Why the numbers look like this

**Why does FIFO deliver only 7 %?** There are 2000 bundles with about 1.7 GB in total, but 120 windows of 800 KB carry only 96 MB. Most data can never be sent. The question is which data gets through.

**Why does the priority score triple the count?** Critical bundles are tiny (1 to 10 KB). All 300 of them fit into about two windows. Bundles are counted, not bytes, so sending the small ones first raises the delivery ratio. In bytes the improvement is small. Say this openly if asked.

**Why is latency 0.66 windows and not zero?** The critical bundles together need about 1650 KB, so some have to wait for the second or third window.

**Why 100 bytes of overhead?** An HMAC-SHA-256 tag has 32 bytes. AES-GCM needs a 12-byte IV and a 16-byte tag. Each security block also has a header, 20 bytes in this model. That gives 52 + 48.

**Why do 5 % of normal bundles look suspicious?** The detector uses the logarithm of the time gap and of the size. Both have a long left tail, so some harmless bundles fall outside 3.2 scaled deviations.

## Follow the code

1. `config.py`: paper values and my own assumptions are in two separate classes.
2. `routing.generate_traffic`: creates the bundles.
3. `routing.simulate`: the loop over contact windows. `adaptive=True` sorts the queue first. Everything else is the same for both methods, so the comparison is fair.
4. `bpsec.protect`: encrypts first, then signs everything (encrypt-then-MAC).
5. `anomaly.ZScoreDetector`: `fit` learns from clean traffic, `predict` never looks at the labels.

## Questions to expect

**Is this AI?** No model is trained. It is a weighted score with fixed weights. The paper calls it AI-based because the node decides autonomously. Learning the weights is future work.

**Why sign and encrypt? AES-GCM already authenticates.** GCM protects the payload and the primary block. The BIB also covers the remaining blocks, and BPSec keeps the two services separate so that a relay can check integrity without being able to decrypt.

**How are keys shared without a handshake?** They are derived from a master secret, the node ID and the sol number. Both sides can compute them before the mission. The weak point is the master secret: if it leaks, all derived keys are lost.

**What would you improve first?** Continuous arrivals, real orbiter passes instead of fixed windows, and a comparison with contact graph routing as implemented in ION.
