#!/bin/bash

# Sharding Performance Experiment Runner
# This script helps run sharding experiments with different shard configurations

set -e

# Source user profile to get poetry in PATH (for non-interactive shells)
if [ -f "$HOME/.bashrc" ]; then
    source "$HOME/.bashrc" 2>/dev/null || true
fi
if [ -f "$HOME/.profile" ]; then
    source "$HOME/.profile" 2>/dev/null || true
fi

# Try to find poetry
if command -v poetry &> /dev/null; then
    POETRY_CMD="poetry"
elif [ -f "$HOME/.local/bin/poetry" ]; then
    POETRY_CMD="$HOME/.local/bin/poetry"
elif [ -f "$HOME/.poetry/bin/poetry" ]; then
    POETRY_CMD="$HOME/.poetry/bin/poetry"
else
    echo "ERROR: poetry not found. Please install poetry or add it to PATH."
    exit 1
fi

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
CHALLENGE="optimal-shards"
USER_TAG=""
SHARD_CONFIG="optimal"
EXPERIMENT_NAME="sharding-test"
DATASET="geonames" # geonames | vector
METRICS_ENABLED=${METRICS_ENABLED:-true}

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -c, --challenge CHALLENGE    Rally challenge to run (default: optimal-shards)"
    echo "  -t, --tag TAG               User tag for the experiment"
    echo "  -s, --shards CONFIG         Shard configuration: single, optimal, balanced, moderate, oversharded, extreme (default: optimal)"
    echo "  -d, --dataset NAME          Dataset to use: geonames or vector (default: geonames)"
    echo "  -n, --name NAME             Experiment name (default: sharding-test)"
    echo "  --no-metrics                Disable metric collection (default: enabled)"
    echo "  -h, --help                  Show this help message"
    echo ""
    echo "Environment Variables:"
    echo "  CLOUD_ID                    Elastic Cloud deployment ID (required)"
    echo "  ELASTIC_PASSWORD            Elasticsearch password (required)"
    echo "  CLOUD_PORT                  Elastic Cloud port (default: 9243)"
    echo "  METRICS_ENABLED             Enable/disable metrics (true/false, default: true)"
    echo ""
    echo "Examples:"
    echo "  $0 --shards single --tag single-shard-baseline"
    echo "  $0 --shards optimal --tag optimal-shards-test"
    echo "  $0 --shards balanced --tag balanced-shards-test"
    echo "  $0 --shards moderate --tag moderate-oversharding"
    echo "  $0 --shards oversharded --tag oversharding-test-1"
    echo "  $0 --shards extreme --tag extreme-oversharding"
    echo "  $0 --challenge sharding-coordination --shards optimal --tag coordination-test"
    echo "  $0 --shards optimal --tag test --no-metrics"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -c|--challenge)
            CHALLENGE="$2"
            shift 2
            ;;
        -t|--tag)
            USER_TAG="$2"
            shift 2
            ;;
        -s|--shards)
            SHARD_CONFIG="$2"
            shift 2
            ;;
        -d|--dataset)
            DATASET="$2"
            shift 2
            ;;
        -n|--name)
            EXPERIMENT_NAME="$2"
            shift 2
            ;;
        --no-metrics)
            METRICS_ENABLED="false"
            shift
            ;;
        -h|--help)
            show_usage
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Generate user tag if not provided
if [ -z "$USER_TAG" ]; then
    USER_TAG="${EXPERIMENT_NAME}-${SHARD_CONFIG}-$(date +%Y%m%d-%H%M%S)"
fi

print_status "Starting sharding performance experiment"
print_status "Challenge: $CHALLENGE"
print_status "Shard config: $SHARD_CONFIG"
print_status "Dataset: $DATASET"
print_status "User tag: $USER_TAG"

# Check if cluster is running
print_status "Checking if Elasticsearch cluster is running..."

# Check if CLOUD_ID is set
if [ -z "$CLOUD_ID" ]; then
    print_error "CLOUD_ID environment variable is not set"
    print_error "Please set it with: export CLOUD_ID=your-deployment.es.region.cloud.elastic.co"
    exit 1
fi

# Check if ELASTIC_PASSWORD is set
if [ -z "$ELASTIC_PASSWORD" ]; then
    print_error "ELASTIC_PASSWORD environment variable is not set"
    print_error "Please set it with: export ELASTIC_PASSWORD=your_password"
    exit 1
fi

# Set default port if not specified
CLOUD_PORT=${CLOUD_PORT:-9243}

# Check cluster health (with authentication and SSL)
print_status "Connecting to: https://${CLOUD_ID}:${CLOUD_PORT}"
if ! curl -s -u "elastic:${ELASTIC_PASSWORD}" "https://${CLOUD_ID}:${CLOUD_PORT}/_cluster/health" > /dev/null 2>&1; then
    print_error "Cannot connect to Elastic Cloud cluster at ${CLOUD_ID}:${CLOUD_PORT}"
    print_error "Please verify:"
    print_error "  - CLOUD_ID is correct (your-deployment.es.region.cloud.elastic.co)"
    print_error "  - ELASTIC_PASSWORD is correct"
    print_error "  - Cluster is running in Elastic Cloud"
    exit 1
fi

print_success "Connected to Elastic Cloud cluster"

# Resolve dataset-specific settings
case "$DATASET" in
    geonames)
        TRACK_PATH="tracks/sharding-performance/track-geonames.json"
        INDEX_SETTINGS_FILE="tracks/sharding-performance/index.json"
        INDEX_NAME="geonames"
        DEFAULT_SHARDS=3
        ;;
    vector)
        TRACK_PATH="tracks/vector-search-performance/track.json"
        INDEX_SETTINGS_FILE="tracks/vector-search-performance/index.json"
        INDEX_NAME="vector_search_test"
        DEFAULT_SHARDS=3
        ;;
    *)
        print_error "Invalid dataset: $DATASET"
        print_error "Valid options: geonames, vector"
        exit 1
        ;;
esac

# Update the track's index configuration based on shard config
print_status "Updating index configuration for $SHARD_CONFIG shards..."

case $SHARD_CONFIG in
    "single")
        SHARD_COUNT=1
        ;;
    "optimal")
        SHARD_COUNT=3
        ;;
    "balanced")
        SHARD_COUNT=6
        ;;
    "moderate")
        SHARD_COUNT=15
        ;;
    "oversharded")
        SHARD_COUNT=30
        ;;
    "extreme")
        SHARD_COUNT=100
        ;;
    *)
        print_error "Invalid shard configuration: $SHARD_CONFIG"
        print_error "Valid options: single, optimal, balanced, moderate, oversharded, extreme"
        exit 1
        ;;
esac

# Update the index.json file with the new shard count
sed -i "s/\"number_of_shards\": [0-9]*/\"number_of_shards\": $SHARD_COUNT/" "$INDEX_SETTINGS_FILE"

print_success "Updated index configuration to $SHARD_COUNT shards"

# Delete existing index to ensure fresh start with new shard count
print_status "Deleting existing index '$INDEX_NAME' (if exists)..."
curl -s -X DELETE -u "elastic:${ELASTIC_PASSWORD}" "https://${CLOUD_ID}:${CLOUD_PORT}/${INDEX_NAME}" > /dev/null 2>&1 || true
print_success "Ready for fresh index creation"

# Setup metrics collection
SAMPLER_PID=""
STOP_FILE=""

if [ "$METRICS_ENABLED" = "true" ]; then
    print_status "Setting up metric sampler..."
    
    # Create temporary stop file
    STOP_FILE=$(mktemp /tmp/sampler-stop-XXXXXX)
    
    # Start metric sampler in background
    print_status "Starting metric sampler..."
    python3 scripts/metric-sampler.py \
      --url "https://${CLOUD_ID}:${CLOUD_PORT}" \
      --index "$INDEX_NAME" \
      --output .rally/metrics-temp \
      --username elastic \
      --password "${ELASTIC_PASSWORD}" \
      --stop-file "$STOP_FILE" \
      > .rally/metrics-sampler.log 2>&1 &
    
    SAMPLER_PID=$!
    
    # Give sampler a moment to start
    sleep 2
    
    if kill -0 $SAMPLER_PID 2>/dev/null; then
        print_success "Metric sampler started (PID: $SAMPLER_PID)"
    else
        print_warning "Metric sampler failed to start, continuing without metrics"
        SAMPLER_PID=""
    fi
fi

# Run the Rally experiment
print_status "Running Rally experiment against Elastic Cloud..."
print_status "Estimated time: ~3-4 minutes per experiment (may be longer due to network latency)"
RALLY_EXIT_CODE=0
RALLY_HOME=. $POETRY_CMD run esrally race \
  --pipeline=benchmark-only \
  --target-hosts="${CLOUD_ID}:${CLOUD_PORT}" \
  --track-path="$TRACK_PATH" \
  --challenge="$CHALLENGE" \
  --user-tag="experiment:$USER_TAG,environment:cloud,dataset:$DATASET" \
  --client-options="basic_auth_user:'elastic',basic_auth_password:'${ELASTIC_PASSWORD}',use_ssl:true,verify_certs:true" \
  --kill-running-processes || RALLY_EXIT_CODE=$?

# Stop metric sampler
if [ -n "$SAMPLER_PID" ]; then
    print_status "Stopping metric sampler..."
    touch "$STOP_FILE"
    
    # Wait for sampler to finish (with timeout)
    wait_timeout=10
    waited=0
    while kill -0 $SAMPLER_PID 2>/dev/null && [ $waited -lt $wait_timeout ]; do
        sleep 1
        waited=$((waited + 1))
    done
    
    # Force kill if still running
    if kill -0 $SAMPLER_PID 2>/dev/null; then
        print_warning "Sampler didn't stop gracefully, forcing termination"
        kill -9 $SAMPLER_PID 2>/dev/null || true
    fi
    
    # Move metrics to race directory if available
    if [ -d ".rally/metrics-temp" ] && [ -f ".rally/metrics-temp/metrics.json" ]; then
        # Find the latest race directory
        LATEST_RACE=$(ls -t .rally/benchmarks/races/ 2>/dev/null | head -1)
        if [ -n "$LATEST_RACE" ] && [ -d ".rally/benchmarks/races/$LATEST_RACE" ]; then
            METRICS_DIR=".rally/benchmarks/races/$LATEST_RACE/metrics"
            mkdir -p "$METRICS_DIR"
            mv .rally/metrics-temp/* "$METRICS_DIR/" 2>/dev/null || true
            print_success "Metrics saved to race directory: $METRICS_DIR"
        else
            print_warning "Could not find race directory, metrics remain in .rally/metrics-temp"
        fi
    fi
    
    # Cleanup
    rm -f "$STOP_FILE"
    rm -rf .rally/metrics-temp 2>/dev/null || true
fi

if [ $RALLY_EXIT_CODE -eq 0 ]; then
    print_success "Experiment completed successfully!"
    print_status "Results tagged as: $USER_TAG"
    print_status "View results with: $POETRY_CMD run poe rally_list_races"
else
    print_error "Experiment failed!"
    exit 1
fi

# Restore original shard count
print_status "Restoring original index configuration..."
sed -i "s/\"number_of_shards\": [0-9]*/\"number_of_shards\": ${DEFAULT_SHARDS}/" "$INDEX_SETTINGS_FILE"

print_success "Sharding experiment completed!"
