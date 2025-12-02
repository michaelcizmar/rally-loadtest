# Demonstrating Shards On Elastic Stack Performance

This repository contains an [Elasticsearch Rally](https://esrally.readthedocs.io/)  with Docker and custom tracks for various scenarios to demonstrate the effect that oversharding, or correctly sharding but simply a lot of shards, can play on the non functional requirements of an Elastic cluster.

## Results

Detailed analysis is contained in the [write up](./docs/SHARDING_PERFORMANCE_ANALYSIS.md)

## Setup
To run 

```bash
# Run the setup script
./setup.sh

# Or manually:
poetry install
poetry run poe cluster_up
poetry run poe rally_help
```

## 📋 Prerequisites
- Docker (Compose v2 CLI)
- Poetry ≥ 1.6
- curl and jq (for health checks)

## 🏗️ Architecture

This project provides:
- **3-node Elasticsearch cluster** optimized for load testing
- **Custom Rally tracks** for different workload scenarios
- **Helper scripts** for common benchmarking tasks
- **Docker Compose** configuration tuned for performance

## 🎯 Custom Tracks

### 1. E-commerce Products (`tracks/ecommerce-products/`)
**Use case**: Product catalog search and filtering
- **Challenges**: `index-and-search`, `search-heavy`
- **Operations**: Product indexing, search, filtering, aggregations
- **Data**: 1M products with categories, prices, ratings, locations

```bash
# Run ecommerce benchmark
poetry run poe rally_ecommerce challenge=search-heavy user_tag=test-run-1
```

### 2. Log Aggregation (`tracks/log-aggregation/`)
**Use case**: High-volume log ingestion and analysis
- **Challenges**: `high-throughput-ingestion`, `search-heavy`, `mixed-workload`
- **Operations**: Log indexing, search, filtering, aggregations
- **Data**: 10M log entries with timestamps, levels, services

```bash
# Run log aggregation benchmark
poetry run poe rally_logs challenge=high-throughput-ingestion user_tag=logs-test
```

### 3. Time-Series Metrics (`tracks/time-series-metrics/`)
**Use case**: Metrics collection and monitoring
- **Challenges**: `metrics-ingestion`, `metrics-analysis`
- **Operations**: Metrics indexing, time-series queries, aggregations
- **Data**: 5M metrics with timestamps, hosts, services

```bash
# Run metrics benchmark
poetry run poe rally_metrics challenge=metrics-analysis user_tag=metrics-test
```

## 🛠️ Available Commands

### Cluster Management
```bash
poetry run poe cluster_up          # Start Elasticsearch cluster
poetry run poe cluster_down        # Stop cluster (keeps data)
poetry run poe cluster_status      # Check container status
poetry run poe cluster_logs        # Follow cluster logs
```

### Rally Operations
```bash
poetry run poe rally_help          # Show Rally help
poetry run poe rally_list_tracks   # List available tracks
poetry run poe rally_list_races    # List completed races
poetry run poe rally_compare baseline=<id> contender=<id>  # Compare runs
```

### Custom Track Benchmarks
```bash
poetry run poe rally_ecommerce     # E-commerce products track
poetry run poe rally_logs          # Log aggregation track
poetry run poe rally_metrics       # Time-series metrics track
poetry run poe rally_quick_benchmark  # Quick test with geonames track
```

### Track Creation
```bash
# Create track from live cluster
poetry run poe rally_create_track target_hosts=localhost:9200 indices=my-index track_name=my-track

# Run custom track
poetry run poe rally_race target_hosts=localhost:9200 track_path=tracks/my-track
```

## ⚙️ Configuration

### Docker Compose Tuning
The `docker-compose.yml` is optimized for load testing:
- **Memory**: 2GB heap per node (3GB container limit)
- **Performance**: Disabled monitoring, increased thread pools
- **Storage**: Persistent volumes for data retention

### Environment Variables
Create `.env` file to customize:
```bash
ELASTIC_VERSION=8.12.2
RALLY_HOME=.rally
```

### Rally Configuration
Rally stores its state in `.rally/` directory. Configure advanced options:
```bash
poetry run esrally configure --advanced
```

## 📊 Performance Monitoring

### Cluster Health
```bash
# Check cluster status
curl -s http://localhost:9200/_cluster/health | jq .

# Monitor resource usage
poetry run poe cluster_logs
```

### Rally Metrics
```bash
# List recent races
poetry run poe rally_list_races

# Compare performance
poetry run poe rally_compare baseline=2024-01-01-01-01-01 contender=2024-01-01-02-02-02
```

## 🔧 Customization

### Adding New Tracks
1. Create track directory: `tracks/my-track/`
2. Add `track.json` with track definition
3. Add index mapping: `index.json`
4. Add query files: `search_queries.json`, etc.
5. Add poe task in `pyproject.toml`

### Modifying Existing Tracks
- Edit track definitions in `tracks/*/track.json`
- Modify queries in `tracks/*/*.json`
- Adjust challenges and schedules as needed

### Cluster Tuning
- Modify `docker-compose.yml` for different cluster sizes
- Adjust JVM settings in `ES_JAVA_OPTS`
- Change shard/replica counts in track definitions

## 📈 Example Workflows

### 1. Basic Performance Test
```bash
# Start cluster
poetry run poe cluster_up

# Run quick benchmark
poetry run poe rally_quick_benchmark

# Check results
poetry run poe rally_list_races
```

### 2. E-commerce Load Test
```bash
# Run product indexing and search
poetry run poe rally_ecommerce challenge=index-and-search user_tag=ecommerce-test-1

# Run search-heavy workload
poetry run poe rally_ecommerce challenge=search-heavy user_tag=ecommerce-test-2

# Compare results
poetry run poe rally_compare baseline=ecommerce-test-1 contender=ecommerce-test-2
```

### 3. High-Volume Log Testing
```bash
# Test log ingestion performance
poetry run poe rally_logs challenge=high-throughput-ingestion user_tag=logs-ingestion

# Test mixed workload
poetry run poe rally_logs challenge=mixed-workload user_tag=logs-mixed
```

## 🐛 Troubleshooting

### Cluster Issues
```bash
# Check cluster status
poetry run poe cluster_status

# View logs
poetry run poe cluster_logs

# Restart cluster
poetry run poe cluster_down
poetry run poe cluster_up
```

### Rally Issues
```bash
# Check Rally configuration
poetry run poe rally_help

# List available tracks
poetry run poe rally_list_tracks

# Check race results
poetry run poe rally_list_races
```

### Performance Issues
- Increase heap size in `docker-compose.yml`
- Adjust bulk sizes in track definitions
- Monitor system resources during tests

## 📚 Resources

- [Elasticsearch Rally Documentation](https://esrally.readthedocs.io/)
- [Elasticsearch Performance Tuning](https://www.elastic.co/guide/en/elasticsearch/reference/current/tune-for-indexing-speed.html)
- [Docker Compose Documentation](https://docs.docker.com/compose/)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add your custom tracks or improvements
4. Test with `./setup.sh`
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.
