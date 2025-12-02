#!/bin/bash

# Clean End-to-End Test Script for Rally Sharding Performance
# This script cleans up old data and runs a complete test cycle

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

# Step 1: Verify environment
print_header "Step 1: Verify Environment"

if [ -z "$ELASTIC_PASSWORD" ]; then
    print_error "ELASTIC_PASSWORD environment variable is not set"
    print_error "Please set it with: export ELASTIC_PASSWORD=your_password"
    exit 1
fi

print_success "ELASTIC_PASSWORD is set"

# Step 2: Clean up old data
print_header "Step 2: Clean Up Old Data"

print_status "Removing old race data..."
rm -rf .rally/benchmarks/races/* 2>/dev/null || true

print_status "Removing old analysis results..."
rm -f sharding_analysis_*.csv sharding_analysis_*.png sharding_analysis_*.html 2>/dev/null || true

print_status "Removing old result directories..."
rm -rf sharding-results-* 2>/dev/null || true

print_success "Cleanup complete"

# Step 3: Verify Rally configuration
print_header "Step 3: Verify Rally Configuration"

if grep -q "datastore.type = file" .rally/rally.ini; then
    print_success "Rally configured for file-based datastore"
else
    print_error "Rally not configured correctly. Check .rally/rally.ini"
    exit 1
fi

# Step 4: Verify Elasticsearch cluster
print_header "Step 4: Verify Elasticsearch Cluster"

if curl -s -k -u "elastic:${ELASTIC_PASSWORD}" https://localhost:9200/_cluster/health > /dev/null 2>&1; then
    print_success "Elasticsearch cluster is accessible"
    HEALTH=$(curl -s -k -u "elastic:${ELASTIC_PASSWORD}" https://localhost:9200/_cluster/health | grep -o '"status":"[^"]*"' | cut -d'"' -f4)
    print_status "Cluster health: $HEALTH"
else
    print_error "Cannot connect to Elasticsearch cluster"
    print_error "Make sure it's running: docker compose up -d"
    exit 1
fi

# Step 5: Run quick single test
print_header "Step 5: Quick Test (Single Shard Config)"

print_status "Running single-shard test (~4 minutes)..."
./run-sharding-experiment.sh --shards single --tag clean-e2e-test-single

# Verify race data was saved
RACE_COUNT=$(ls -1 .rally/benchmarks/races/ 2>/dev/null | wc -l)
if [ "$RACE_COUNT" -gt 0 ]; then
    print_success "Race data saved successfully ($RACE_COUNT race)"
else
    print_error "No race data found!"
    exit 1
fi

# Step 6: Run full sharding suite
print_header "Step 6: Full Sharding Suite"

print_status "Running full sharding experiment suite with 6 configurations"
print_status "Estimated time: ~24 minutes"
print_status ""
print_status "Configurations to test:"
print_status "  - single (1 shard)"
print_status "  - optimal (3 shards)"
print_status "  - balanced (6 shards)"
print_status "  - moderate (15 shards)"
print_status "  - oversharded (30 shards)"
print_status "  - extreme (100 shards)"
print_status ""

./run-all-sharding-tests.sh --challenges optimal-shards --shards single,optimal,balanced,moderate,oversharded,extreme

# Step 7: Analyze results
print_header "Step 7: Analyze Results"

print_status "Running analysis on all races..."
poetry run python3 analyze-sharding-results.py --all

# Step 8: Summary
print_header "Test Complete!"

FINAL_RACE_COUNT=$(ls -1 .rally/benchmarks/races/ 2>/dev/null | wc -l)
print_success "Total races executed: $FINAL_RACE_COUNT"
print_success ""
print_status "Results available:"
print_status "  - sharding_analysis_results.csv (detailed metrics)"
print_status "  - sharding_analysis_charts.png (visualizations)"
print_status ""
print_status "To view charts, open: sharding_analysis_charts.png"
print_status "To view data, open: sharding_analysis_results.csv"
print_status ""

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}End-to-End Test Completed Successfully!${NC}"
echo -e "${GREEN}========================================${NC}"

