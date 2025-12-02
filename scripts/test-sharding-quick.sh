#!/bin/bash

# Quick test script for sharding performance experiments
# This runs just a few experiments to verify everything works

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_status "Starting quick sharding test (2 experiments only)"
print_status "This will test: optimal-shards with single and optimal shard configs"

# Check if cluster is running
print_status "Checking if Elasticsearch cluster is running..."
if ! curl -s http://localhost:9200/_cluster/health > /dev/null 2>&1; then
    print_error "Elasticsearch cluster is not running. Please start it first:"
    print_error "  poetry run poe cluster_up"
    exit 1
fi

print_success "Elasticsearch cluster is running"

# Create results directory
RESULTS_DIR="sharding-test-quick-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$RESULTS_DIR"
print_status "Results will be saved to: $RESULTS_DIR"

# Test 1: optimal-shards with single shard
print_status "Test 1/2: Running optimal-shards with single shard"
if ./run-sharding-experiment.sh --challenge "optimal-shards" --shards "single" --tag "quick-test-single" >> "$RESULTS_DIR/test1-single.log" 2>&1; then
    print_success "Test 1 completed successfully"
else
    print_error "Test 1 failed - check $RESULTS_DIR/test1-single.log"
fi

# Test 2: optimal-shards with optimal shard
print_status "Test 2/2: Running optimal-shards with optimal shard"
if ./run-sharding-experiment.sh --challenge "optimal-shards" --shards "optimal" --tag "quick-test-optimal" >> "$RESULTS_DIR/test2-optimal.log" 2>&1; then
    print_success "Test 2 completed successfully"
else
    print_error "Test 2 failed - check $RESULTS_DIR/test2-optimal.log"
fi

print_success "Quick test completed!"
print_status "Check results in: $RESULTS_DIR/"
print_status "View Rally results with: poetry run poe rally_list_races (in WSL or Linux)"