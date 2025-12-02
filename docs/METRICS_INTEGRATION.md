# Metric Sampler Integration

The metric sampler has been integrated into the experiment runner scripts to automatically collect detailed Elasticsearch cluster metrics during Rally experiments.

## Overview

When you run a sharding experiment, the script now:

1. **Starts the metric sampler** before Rally begins
2. **Collects metrics** throughout the experiment (CPU, thread pools, shards, etc.)
3. **Stops the sampler** after Rally completes
4. **Saves metrics** alongside Rally race results in `.rally/benchmarks/races/<race-id>/metrics/`

## Automatic Collection

Metrics are **enabled by default**. Every experiment run will automatically collect:

- CPU utilization per node
- Thread pool metrics (search, write, refresh)
- Active tasks and concurrency
- Shard distribution and statistics
- Index-level statistics
- Cluster health information

## Usage

### Basic Usage (Metrics Enabled)

```bash
# Local cluster
./scripts/run-sharding-experiment.sh --shards optimal --tag my-test

# Cloud cluster
./scripts/run-sharding-experiment-cloud.sh --shards optimal --tag my-test
```

Metrics will be automatically collected and saved.

### Disable Metrics Collection

If you want to skip metrics collection (faster, but no detailed metrics):

```bash
# Via command line flag
./scripts/run-sharding-experiment.sh --shards optimal --tag my-test --no-metrics

# Via environment variable
METRICS_ENABLED=false ./scripts/run-sharding-experiment.sh --shards optimal --tag my-test
```

## Output Location

Metrics are saved in the Rally race directory:

```
.rally/benchmarks/races/<race-id>/
├── race.json              # Rally race results
├── metrics/               # Metric sampler output
│   ├── metrics.json      # Complete structured metrics
│   └── metrics.csv       # Flattened CSV for analysis
└── ...
```

## Metrics Collected

### Node-Level Metrics
- CPU usage percentage
- System load averages (1m, 5m, 15m)
- Memory usage
- Thread pool stats:
  - Active threads
  - Queue depth
  - Rejected requests
  - Completed operations

### Cluster-Level Metrics
- Cluster health status
- Node counts
- Data node counts

### Task Metrics
- Active search tasks
- Task distribution by node

### Shard Metrics
- Total shard count
- Primary/replica distribution
- Shard sizes (min, max, average)
- Shard distribution by node

### Index Metrics
- Document count
- Index size
- Search/indexing operation counts
- Operation timing

## Integration Details

### How It Works

1. **Before Rally starts:**
   - Creates a temporary stop file
   - Starts `metric-sampler.py` in the background
   - Waits 2 seconds for sampler to initialize

2. **During Rally:**
   - Sampler collects metrics every 1 second
   - Metrics are written to temporary directory

3. **After Rally completes:**
   - Creates stop file to signal sampler to stop
   - Waits up to 10 seconds for graceful shutdown
   - Moves metrics to race directory
   - Cleans up temporary files

### Error Handling

- If sampler fails to start, experiment continues without metrics
- If sampler doesn't stop gracefully, it's force-killed after timeout
- If race directory isn't found, metrics remain in temporary location

## Viewing Metrics

### JSON Format

```bash
# View complete metrics
cat .rally/benchmarks/races/<race-id>/metrics/metrics.json | jq .
```

### CSV Format

```bash
# View CSV metrics
cat .rally/benchmarks/races/<race-id>/metrics/metrics.csv

# Or analyze with pandas
python3 -c "
import pandas as pd
df = pd.read_csv('.rally/benchmarks/races/<race-id>/metrics/metrics.csv')
print(df.describe())
"
```

## Troubleshooting

### Sampler Not Starting

Check the sampler log:
```bash
cat .rally/metrics-sampler.log
```

Common issues:
- Elasticsearch not accessible
- Authentication credentials incorrect
- Python not found in PATH

### Metrics Missing

If metrics directory is empty:
1. Check if sampler started: Look for "Metric sampler started" message
2. Check sampler log: `.rally/metrics-sampler.log`
3. Verify Elasticsearch is accessible during experiment
4. Check if index exists (sampler needs index to collect shard metrics)

### Performance Impact

The sampler makes multiple API calls per second. Impact is minimal but:
- Uses network bandwidth
- Adds slight load to Elasticsearch cluster
- For very high-frequency experiments, consider disabling metrics

## Future Enhancements

Planned improvements:
- [ ] Integrate metrics into analysis script (`analyze-sharding-results.py`)
- [ ] Add CPU correlation analysis (shards_per_vcpu)
- [ ] Create visualizations from collected metrics
- [ ] Support custom sampling intervals
- [ ] Add cluster metadata to experiment tags

## Related Documentation

- [Metric Sampler README](../scripts/README-metric-sampler.md) - Detailed sampler documentation
- [Project Plan](../PROJECT_PLAN.md) - Overall project roadmap
- [Sharding Analysis](../docs/SHARDING_PERFORMANCE_ANALYSIS.md) - Analysis methodology
