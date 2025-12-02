# Running a Vector Experiment

## Presteps
1. Create a populate the .env file.  You can make a copy of .env.example and update

## Step 1: Start the Elasticsearch Cluster

Start the cluster
```shell
$ poetry run poe cluster_up
```
or manually
```shell
docker compose up -d
```
and wait for cluster to be ready.  You can run cluster health checks to confirm.
```shell
curl -s -k -u "elastic:${ELASTIC_PASSWORD}" https://localhost:9200/_cluster/health
```

note .env is not read by the shell.  You'll need to export and set the ELASTIC_PASSWORD manually.

# Step 2: Run the Vector Experiment

Run the script at scripts/run-vector-experiment.sh with the parameters of the test.  Some examples are:

Basic KNN search (default)
```shell
./scripts/run-vector-experiment.sh --challenge knn-basic --tag my-vector-test
```
Hybrid search (text + vector)
```shell
./scripts/run-vector-experiment.sh --challenge hybrid-search --tag hybrid-test
```

Filtered KNN
```shell
./scripts/run-vector-experiment.sh --challenge filtered-knn --tag filtered-test
```

Vector aggregations
```shell
./scripts/run-vector-experiment.sh --challenge vector-aggregations --tag agg-test
```

Mixed workload
```shell
./scripts/run-vector-experiment.sh --challenge mixed-vector-workload --tag mixed-test
```

## Available Challenges
* knn-basic — Basic KNN search performance (indexing + KNN queries)
* hybrid-search — Hybrid text + vector search
* filtered-knn — KNN search with filters
* vector-aggregations — Vector-based aggregations
* mixed-vector-workload — Mixed vector and traditional search

## Features
* Automatic metric collection (CPU, thread pools, shards, etc.)
* Metrics saved to .rally/benchmarks/races/<race-id>/metrics/
* Can disable metrics with --no-metrics flag