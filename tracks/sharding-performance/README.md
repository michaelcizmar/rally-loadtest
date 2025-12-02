# Sharding Performance Track

This track is designed to test the performance implications of different sharding configurations in Elasticsearch. It helps understand how shard count affects indexing, searching, and aggregation performance.

## Overview

The sharding performance track tests various shard configurations to understand:
- How shard count affects search performance
- Impact of oversharding on query coordination overhead
- Effect of undersharding on parallel processing capabilities
- Sharding impact on aggregation performance
- Cross-shard query coordination costs

## Shard Configurations

### Available Configurations

1. **Single Shard** (`single-shard.json`)
   - 1 shard, 0 replicas
   - Baseline for comparison
   - No sharding overhead

2. **Optimal Shards** (`optimal-shards.json`)
   - 3 shards, 1 replica
   - Recommended for ~200MB data
   - Good balance of parallelism and coordination

3. **Balanced Shards** (`balanced-shards.json`)
   - 6 shards, 1 replica
   - Good for parallel processing
   - Moderate coordination overhead

4. **Moderately Oversharded** (`moderately-oversharded.json`)
   - 15 shards, 1 replica
   - 5x optimal shard count
   - Tests moderate oversharding impact

5. **Oversharded** (`oversharded.json`)
   - 30 shards, 1 replica
   - 10x optimal shard count
   - Tests excessive sharding impact

6. **Extreme Oversharded** (`extreme-oversharded.json`)
   - 100 shards, 1 replica
   - 33x optimal shard count
   - Tests extreme oversharding impact

## Challenges

### 1. Optimal Shards
Tests the recommended shard configuration with various workloads.

### 2. Single Shard
Baseline test with no sharding to compare against sharded configurations.

### 3. Balanced Shards
Tests a balanced shard count that provides good parallelism.

### 4. Moderately Oversharded
Tests moderate oversharding to understand the impact of too many shards.

### 5. Oversharded
Tests excessive sharding to measure coordination overhead.

### 6. Extreme Oversharded
Tests extreme oversharding to understand the limits of sharding.

### 7. Mixed Workload
Combines indexing, searching, and updating to test real-world scenarios.

### 8. Concurrent Searches
High concurrent search load to test sharding coordination overhead.

### 9. Aggregation Stress
Heavy aggregation workload to test sharding impact on complex queries.

### 10. Sharding Coordination
Tests cross-shard queries and coordination overhead.

## Query Types

### Simple Search Queries
- Text search
- Country filtering
- Geographic distance search
- Population range queries
- Multi-country searches
- Feature class filtering

### Complex Search Queries
- Multi-field search with boosting
- Complex boolean queries
- Wildcard searches
- Regex searches

### Aggregation Queries
- Country population statistics
- Feature class distribution
- Geographic bounds aggregation
- Nested aggregations

### Sharding-Specific Queries
- Global aggregations
- Shard-level aggregations
- Cross-shard join simulation
- Routing-aware queries
- Shard coordination tests
- Large result sets
- Scatter-gather tests

### Update Queries
- Population updates
- Elevation updates
- Timestamp additions

## Running Tests

### Single Test
```bash
./run-sharding-experiment.sh --shards optimal --challenge optimal-shards --tag my-test
```

### All Configurations
```bash
./run-all-sharding-tests.sh
```

### Specific Configurations
```bash
./run-all-sharding-tests.sh --shards single,optimal,oversharded --challenges optimal-shards,mixed-workload
```

### Dry Run
```bash
./run-all-sharding-tests.sh --dry-run
```

## Analysis

### Automatic Analysis
The test runner automatically runs analysis if Python3 is available:
```bash
python3 analyze-sharding-results.py --all
```

### Manual Analysis
```bash
# Analyze specific races
python3 analyze-sharding-results.py --races race-id-1 race-id-2

# Analyze all sharding races
python3 analyze-sharding-results.py --all
```

### Analysis Output
- `sharding_analysis_results.csv` - Detailed results
- `sharding_analysis_charts.png` - Performance charts
- Console output with summary statistics

## Metrics Collected

### Standard Rally Metrics
- Throughput (ops/sec)
- Latency (P50, P95, P99)
- Error rates
- Resource utilization

### Sharding-Specific Metrics
- Shard count
- Shard size distribution
- Shard coordination overhead
- Cross-shard query count
- Shard imbalance ratio
- Search coordination time
- Aggregation coordination time
- Shard merge operations
- Segment count per shard

## Understanding Results

### Key Performance Indicators

1. **Search Throughput vs Shard Count**
   - Shows how shard count affects search performance
   - Look for the "sweet spot" where throughput peaks

2. **Search Latency vs Shard Count**
   - Shows coordination overhead impact
   - Higher shard counts may increase latency

3. **Aggregation Performance**
   - Complex aggregations are most affected by sharding
   - Look for performance degradation with high shard counts

4. **Efficiency Ratio**
   - Throughput divided by P95 latency
   - Higher is better
   - Shows optimal shard count for your workload

### Expected Patterns

- **Single Shard**: Good for small datasets, limited parallelism
- **Optimal Shards**: Best balance of performance and coordination
- **Oversharded**: May show coordination overhead, especially for aggregations
- **Extreme Oversharded**: Likely to show significant performance degradation

## Best Practices

1. **Start with Optimal**: Begin with the optimal shard count for your data size
2. **Test Your Workload**: Different workloads have different optimal shard counts
3. **Monitor Coordination Overhead**: Watch for latency increases with high shard counts
4. **Consider Aggregations**: Heavy aggregation workloads may prefer fewer shards
5. **Test Under Load**: Run tests with realistic concurrent load

## Troubleshooting

### Common Issues

1. **Cluster Not Running**
   ```bash
   poetry run poe cluster_up
   ```

2. **Permission Denied**
   ```bash
   chmod +x run-sharding-experiment.sh
   chmod +x run-all-sharding-tests.sh
   chmod +x analyze-sharding-results.py
   ```

3. **Python Dependencies**
   ```bash
   pip install pandas matplotlib seaborn
   ```

4. **No Results Found**
   - Check that experiments completed successfully
   - Verify race IDs are correct
   - Check Rally logs for errors

## Data Set

The track uses the Geonames dataset:
- 1 million documents
- ~200MB uncompressed
- Geographic data with various field types
- Good for testing different query patterns

## Customization

### Adding New Shard Configurations
1. Create new JSON file in `experiments/sharding-configs/`
2. Add configuration to `run-sharding-experiment.sh`
3. Update track.json if needed

### Adding New Query Types
1. Create new query file in track directory
2. Add operation to track.json
3. Reference in challenges

### Adding New Challenges
1. Add challenge definition to track.json
2. Update run scripts if needed
3. Test with different shard configurations