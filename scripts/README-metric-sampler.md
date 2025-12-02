# Metric Sampler

The `metric-sampler.py` script collects detailed Elasticsearch cluster metrics during Rally experiments. It runs in the background and samples metrics at regular intervals, outputting both JSON and CSV formats for analysis.

## Features

- **CPU Utilization**: Per-node CPU usage and load averages
- **Thread Pool Metrics**: Active, queue, and rejected counts for search, write, and refresh pools
- **Active Tasks**: Current search task concurrency
- **Shard Statistics**: Distribution, sizes, and counts
- **Index Statistics**: Document counts, sizes, search/indexing operations
- **Cluster Health**: Status and node counts

## Usage

### Basic Usage

```bash
# Local cluster (no cert verification)
python3 scripts/metric-sampler.py \
  --url https://localhost:9200 \
  --index geonames \
  --output ./metrics-output \
  --username elastic \
  --password "$ELASTIC_PASSWORD" \
  --no-verify-certs

# Cloud cluster (with cert verification)
python3 scripts/metric-sampler.py \
  --url https://my-deployment.es.cloud.elastic.co:9243 \
  --index geonames \
  --output ./metrics-output \
  --username elastic \
  --password "$ELASTIC_PASSWORD"
```

### With Stop File

Use a stop file to control when sampling stops (useful when integrated with experiment runners):

```bash
# Start sampler
python3 scripts/metric-sampler.py \
  --url https://localhost:9200 \
  --index geonames \
  --output ./metrics-output \
  --username elastic \
  --password "$ELASTIC_PASSWORD" \
  --stop-file /tmp/sampler.stop \
  --no-verify-certs &

SAMPLER_PID=$!

# Run your experiment...
# ...

# Stop sampler by creating the stop file
touch /tmp/sampler.stop
wait $SAMPLER_PID
```

### Custom Sampling Interval

```bash
# Sample every 2 seconds instead of default 1 second
python3 scripts/metric-sampler.py \
  --url https://localhost:9200 \
  --index geonames \
  --output ./metrics-output \
  --interval 2.0 \
  --username elastic \
  --password "$ELASTIC_PASSWORD" \
  --no-verify-certs
```

## Output Files

The sampler creates two files in the output directory:

### `metrics.json`

Complete structured JSON with all sampled metrics:

```json
{
  "metadata": {
    "es_url": "https://localhost:9200",
    "index_name": "geonames",
    "sample_count": 120,
    "interval_seconds": 1.0,
    "start_time": "2024-11-03T12:00:00",
    "end_time": "2024-11-03T12:02:00"
  },
  "samples": [
    {
      "timestamp": "2024-11-03T12:00:00",
      "cluster": { ... },
      "nodes": { ... },
      "tasks": { ... },
      "shards": { ... },
      "index": { ... }
    }
  ]
}
```

### `metrics.csv`

Flattened CSV format for easy analysis in spreadsheet tools or pandas:

```csv
timestamp,cluster_status,node_count,cpu_percent_avg,cpu_percent_max,thread_pool_search_active_total,thread_pool_search_queue_total,thread_pool_search_rejected_total,...
2024-11-03T12:00:00,green,3,45.2,67.8,12,0,0,...
```

## Integration with Experiment Runners

The metric sampler is designed to be integrated into experiment runner scripts. Example integration:

```bash
#!/bin/bash

# Start metric sampler in background
METRICS_DIR="./experiment-metrics-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$METRICS_DIR"

python3 scripts/metric-sampler.py \
  --url https://localhost:9200 \
  --index geonames \
  --output "$METRICS_DIR" \
  --username elastic \
  --password "$ELASTIC_PASSWORD" \
  --stop-file "$METRICS_DIR/.stop" \
  --no-verify-certs &

SAMPLER_PID=$!

# Run Rally experiment
poetry run esrally race \
  --pipeline=benchmark-only \
  --target-hosts=localhost:9200 \
  --track-path=tracks/sharding-performance/track-geonames.json \
  --challenge=optimal-shards \
  --user-tag="test-run-1"

# Stop sampler
touch "$METRICS_DIR/.stop"
wait $SAMPLER_PID

echo "Metrics saved to: $METRICS_DIR"
```

## Metrics Collected

### Node-Level Metrics (per node)
- `cpu_percent`: CPU usage percentage
- `load_1m`, `load_5m`, `load_15m`: System load averages
- `mem_total_virtual_bytes`: Total virtual memory
- `thread_pool_search_active`: Active search threads
- `thread_pool_search_queue`: Queued search requests
- `thread_pool_search_rejected`: Rejected search requests
- `thread_pool_search_completed`: Completed search operations
- `thread_pool_write_active`: Active write threads
- `thread_pool_write_queue`: Queued write requests
- `thread_pool_write_rejected`: Rejected write requests
- `thread_pool_write_completed`: Completed write operations

### Cluster-Level Metrics
- `cluster_status`: Cluster health status (green/yellow/red)
- `cluster_nodes`: Total number of nodes
- `cluster_data_nodes`: Number of data nodes

### Task Metrics
- `total_search_tasks`: Current active search tasks
- `search_tasks_by_node`: Search tasks per node

### Shard Metrics
- `total_shards`: Total number of shards
- `primary_shards`: Number of primary shards
- `replica_shards`: Number of replica shards
- `shards_by_node`: Shard distribution per node
- `avg_shard_size_bytes`: Average shard size
- `min_shard_size_bytes`: Minimum shard size
- `max_shard_size_bytes`: Maximum shard size

### Index Metrics
- `index_docs_count`: Total document count
- `index_size_bytes`: Index size in bytes
- `search_total`: Total search operations
- `search_time_millis`: Total search time
- `indexing_total`: Total indexing operations
- `indexing_time_millis`: Total indexing time

## Analysis

The CSV output can be easily analyzed with pandas:

```python
import pandas as pd

df = pd.read_csv('metrics.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Plot CPU usage over time
df.plot(x='timestamp', y='cpu_percent_avg', title='CPU Usage')

# Find peak thread pool queue
max_queue = df['thread_pool_search_queue_total'].max()
print(f"Max search queue: {max_queue}")

# Calculate average CPU during experiment
avg_cpu = df['cpu_percent_avg'].mean()
print(f"Average CPU: {avg_cpu:.1f}%")
```

## Troubleshooting

### Connection Errors

If you see connection errors:
- Verify the Elasticsearch URL is correct
- Check that authentication credentials are correct
- For local clusters, use `--no-verify-certs`
- Ensure the cluster is running and accessible

### Missing Metrics

Some metrics may be missing if:
- The index doesn't exist yet (wait for Rally to create it)
- The cluster doesn't have sufficient permissions
- The Elasticsearch version doesn't support certain endpoints

### Performance Impact

The sampler makes multiple API calls per sample interval. For very high-frequency sampling (< 0.5s), consider:
- Reducing sampling frequency
- Monitoring the sampler's own resource usage
- Using a dedicated monitoring node if available

## Requirements

- Python 3.12+
- Access to Elasticsearch cluster
- Valid authentication credentials
- Network access to Elasticsearch endpoint

No additional Python packages required (uses standard library only).
