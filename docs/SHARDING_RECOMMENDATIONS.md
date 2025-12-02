# Sharding Performance Study: Recommendations & Publishing Plan

This document lays out a concrete, reproducible plan to demonstrate the cost of over‑sharding, quantify how shard count interacts with available CPU threads, and prepare the repo for a publishable blog post with charts and data.

## Goals
- Demonstrate the “over‑sharding tax” clearly: tail latency increases and throughput flattens/drops once shard concurrency exceeds available CPU threads.
- Produce reproducible results on Elastic Cloud and locally with a larger dataset.
- Ship a concise blog post, figures, and CSVs that others can run and validate.

## Experiment Matrix
- Environments (at least two sizes per node count):
  - 3‑node cluster: 2 vCPU vs 8 vCPU per node (total 6 vs 24 vCPU)
  - 2‑node cluster: 1 vCPU vs 4 vCPU per node (total 2 vs 8 vCPU)
- Shards per index: 1, 3, 6, 12, 24, 48, 96 (adjust to your node sizes and time budget)
- Workloads (already present in track):
  - Mixed: indexing + simple/complex search + aggregations
  - High concurrency: `concurrent-searches` challenge for coordination pressure
  - Aggregation heavy: `aggregation-stress`
- Concurrency: 8–32 clients for search; 4–8 for aggregations (keep current settings for comparability)

## Dataset Strategy
- Default: Full Geonames (~11.4M docs, ~3.5 GB) using `tracks/sharding-performance/track-geonames.json`.
- Optional “scale‑up” modes (if you want bigger than 3.5 GB):
  - Logical duplication via reindex into a single index (N×) with suffixed IDs.
  - Or add a second official Rally dataset (e.g., `http_logs`, `nyc_taxis`) behind a `--dataset` flag.
- Keep `track-fast.json` for quick local iterations.

## Metrics to Capture (beyond Rally)
- CPU utilization per node: `_nodes/stats os,process` → `os.cpu.percent`, cgroup throttling if present.
- Search thread‑pool pressure: `_nodes/stats thread_pool.search{active,queue,rejected}`.
- Active tasks/concurrency: `_tasks?actions=indices:data/read/search*`.
- Shard distribution/size/segments: `_cat/shards?format=json`, `_stats` (partially captured today by `sharding-metrics.py`).
- Save sampled metrics during the measurement windows; compute min/avg/max and totals per experiment.

## Repo Changes (targeted and minimal)
1) Add a lightweight sampler (new):
   - File: `scripts/metric-sampler.py`
   - Function: polls the above endpoints every 1s during a run; outputs `metrics.json` and `metrics.csv` into the experiment result folder.
   - Inputs: ES URL, auth, index name, sampling interval, stop condition (env file or parent process).

2) Update Cloud experiment runner to tag and sample:
   - File: `scripts/run-sharding-experiment-cloud.sh`
   - New flags: `--cpus-per-node`, `--nodes`, `--dataset {geonames,geonames-xN,http_logs}` (dataset optional until added).
   - Behavior: include CPU and node metadata in `--user-tag`, start `metric-sampler.py` before Rally (background), stop it after, save outputs under the result log path.
   - Continue to patch shard count via `index.json` as done today.

3) Update the comprehensive runner:
   - File: `scripts/run-all-sharding-tests-cloud.sh`
   - Accept and forward the new flags; add them to experiment tags.
   - Ensure each experiment’s result folder contains: Rally log, sampler JSON/CSV, and a small manifest (JSON) with `shards`, `nodes`, `cpus_per_node`, `challenge`, `dataset`.

4) Enhance analysis pipeline:
   - File: `analyze-sharding-results.py`
   - Merge sampler outputs (if present) to add columns:
     - `cpu_avg`, `cpu_max`, `search_queue_max`, `search_rejected_total`, `search_active_max`
     - `nodes`, `cpus_per_node`, and computed `total_vcpu = nodes * cpus_per_node`
     - `shards_per_vcpu = shard_count / total_vcpu` (key explanatory variable)
   - Additional charts:
     - p95/p99 latency vs `shards_per_vcpu` (series per CPU size)
     - `search_queue_max` and `search_rejected_total` vs shard count
     - CPU utilization vs shard count
   - Keep generating `docs/sharding_analysis_results.csv` and `docs/sharding_analysis_charts.png`.

## How To Run (Cloud)
1) Set credentials:
   - `export CLOUD_ID=your-deployment.es.region.cloud.elastic.co`
   - `export ELASTIC_PASSWORD=...`
2) Single experiment example:
   - `scripts/run-sharding-experiment-cloud.sh --challenge concurrent-searches --shards balanced --tag demo-balanced --nodes 3 --cpus-per-node 8`
3) Full matrix (example):
   - `scripts/run-all-sharding-tests-cloud.sh --challenges concurrent-searches,optimal-shards --shards single,optimal,balanced,moderate,oversharded,extreme --tag blog-$(date +%Y%m%d) --nodes 3 --cpus-per-node 8`
4) Analyze:
   - `poetry run python analyze-sharding-results.py --all`
   - Outputs: `docs/sharding_analysis_results.csv`, `docs/sharding_analysis_charts.png`

## How To Run (Local)
- Use your existing docker‑compose cluster, keep the same track and challenges.
- Set `ELASTIC_PASSWORD`, point to `localhost:9200` with `--pipeline=benchmark-only` in Rally.
- For CPU sizing comparisons locally, pin Docker CPU quotas (e.g., `--cpus="2.0"` vs `--cpus="8.0"`) and annotate runs with tags.

## Visualizations To Include
- Search p95 and p99 latency vs shard count (lines per CPU size).
- Search throughput vs shard count (lines per CPU size).
- Thread‑pool `queue` and `rejected` vs shard count.
- CPU utilization vs shard count.
- Efficiency: `throughput / p95` vs shard count.
- Optional: metrics plotted vs `shards_per_vcpu` to highlight the tipping point.

## Blog Post Outline
- Over‑sharding tax: why more shards ≠ more performance.
- Method: datasets, workloads, CPU and shards matrix, what we measured.
- Results:
  - Where the curves diverge once shards > CPU threads.
  - Thread‑pool queue/rejections as the smoking gun.
  - CPU saturation confirming we are compute‑bound.
- Guidance:
  - Start with fewer shards, target shard size ranges, then scale with data growth.
  - Watch search thread‑pool and rejections at load; add shards only if it removes hotspots without pushing coordination over CPU limits.
- Reproducibility: link to this repo, scripts, and how to run.
- Cost framing: map node sizes to $/hr to show how much extra CPU you need when over‑sharded.

## Cost/Sizing Framing
- For each environment, compute performance at target SLO (e.g., p95 <= X ms).
- Identify minimal node size meeting SLO at each shard count.
- Translate to cost (Elastic Cloud price or internal rate) and present the delta from optimal to oversharded.

## Acceptance Criteria
- Runs on at least two CPU sizes (per node) and two node counts with the same workload.
- Shows clear degradation past a `shards_per_vcpu` threshold in both latency and thread‑pool pressure.
- Analysis script aggregates sampler metrics and produces publishable charts and a CSV.
- Docs include exact run commands and tagged results for reproducibility.

## Risks & Limitations
- Network/TLS overhead on Cloud can add noise; rely on multiple runs or larger windows to smooth variance.
- Cache warmup effects: respect warmup periods and keep consistent measurement durations.
- Data distribution: extreme shard counts can increase imbalance; record `shard_imbalance_ratio` when possible.
- Replica settings: keep replicas consistent across runs (recommend 0 or 1, but unchanged throughout).

## Effort Estimate
- Metric sampler + script wiring: ~0.5 day
- Analyzer integration + new charts: ~0.5–1 day
- Docs/blog polish and figures: ~0.5 day
- Total: ~1.5–2 days (excluding cluster provisioning time)

