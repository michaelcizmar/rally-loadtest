#!/bin/bash

# Run vector search sharding experiments across all shard configurations
# Tests how sharding affects vector search performance

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VECTOR_SHARDING_SCRIPT="$SCRIPT_DIR/run-vector-sharding-experiment.sh"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_header() {
    echo -e "\n${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}\n"
}

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Default values
CHALLENGE=${CHALLENGE:-hybrid-search}
SHARD_CONFIGS=${SHARD_CONFIGS:-single,optimal,balanced,moderate,oversharded,extreme}
EXPERIMENT_PREFIX="vector-sharding"

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -c|--challenge)
            CHALLENGE="$2"
            shift 2
            ;;
        -s|--shards)
            SHARD_CONFIGS="$2"
            shift 2
            ;;
        -p|--prefix)
            EXPERIMENT_PREFIX="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  -c, --challenge CHALLENGE    Challenge to test (default: hybrid-search)"
            echo "  -s, --shards CONFIGS         Comma-separated shard configs (default: single,optimal,balanced,moderate,oversharded,extreme)"
            echo "  -p, --prefix PREFIX         Experiment tag prefix (default: vector-sharding)"
            echo "  -h, --help                  Show this help"
            echo ""
            echo "Examples:"
            echo "  $0 --challenge hybrid-search"
            echo "  $0 --challenge knn-basic --shards single,optimal,extreme"
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Check if ELASTIC_PASSWORD is set
if [ -z "$ELASTIC_PASSWORD" ]; then
    print_error "ELASTIC_PASSWORD environment variable is not set"
    print_error "Please set it with: export ELASTIC_PASSWORD=your_password"
    exit 1
fi

print_header "Vector Search Sharding Performance Test Suite"
print_status "Challenge: $CHALLENGE"
print_status "Shard configurations: $SHARD_CONFIGS"
print_status "Experiment prefix: $EXPERIMENT_PREFIX"
print_status ""

# Convert comma-separated list to array
IFS=',' read -ra SHARD_ARRAY <<< "$SHARD_CONFIGS"

TOTAL_TESTS=${#SHARD_ARRAY[@]}
CURRENT_TEST=0
FAILED_TESTS=()

print_status "Will run $TOTAL_TESTS experiments"
print_status "Estimated time: ~$((TOTAL_TESTS * 5)) minutes"
print_status ""

# Run each shard configuration
for SHARD_CONFIG in "${SHARD_ARRAY[@]}"; do
    CURRENT_TEST=$((CURRENT_TEST + 1))
    
    print_header "Test $CURRENT_TEST/$TOTAL_TESTS: $SHARD_CONFIG shards"
    
    TAG="${EXPERIMENT_PREFIX}-${CHALLENGE}-${SHARD_CONFIG}-$(date +%Y%m%d-%H%M%S)"
    
    if "$VECTOR_SHARDING_SCRIPT" \
        --shards "$SHARD_CONFIG" \
        --challenge "$CHALLENGE" \
        --tag "$TAG"; then
        print_success "Completed: $SHARD_CONFIG shards"
    else
        print_error "Failed: $SHARD_CONFIG shards"
        FAILED_TESTS+=("$SHARD_CONFIG")
    fi
    
    # Brief pause between tests
    if [ $CURRENT_TEST -lt $TOTAL_TESTS ]; then
        print_status "Waiting 10 seconds before next test..."
        sleep 10
    fi
done

# Summary
print_header "Test Suite Complete"
print_status "Total tests: $TOTAL_TESTS"
print_success "Passed: $((TOTAL_TESTS - ${#FAILED_TESTS[@]}))"
if [ ${#FAILED_TESTS[@]} -gt 0 ]; then
    print_error "Failed: ${#FAILED_TESTS[@]}"
    print_error "Failed configurations: ${FAILED_TESTS[*]}"
fi

print_status ""
print_status "View results with: poetry run poe rally_list_races"
print_status "Analyze results: python3 scripts/analyze-sharding-results.py --all"

if [ ${#FAILED_TESTS[@]} -eq 0 ]; then
    exit 0
else
    exit 1
fi
