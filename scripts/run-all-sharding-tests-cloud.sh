#!/bin/bash

# Comprehensive Sharding Performance Test Runner
# This script runs all sharding configurations and challenges

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BASE_TAG="sharding-comprehensive-$(date +%Y%m%d-%H%M%S)"
CHALLENGES=("optimal-shards" "single-shard" "balanced-shards" "moderately-oversharded" "oversharded" "extreme-oversharded" "mixed-workload" "concurrent-searches" "aggregation-stress" "sharding-coordination")
SHARD_CONFIGS=("single" "optimal" "balanced" "moderate" "oversharded" "extreme")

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
    echo "  -c, --challenges CHALLENGES  Comma-separated list of challenges to run (default: all)"
    echo "  -s, --shards CONFIGS         Comma-separated list of shard configs to run (default: all)"
    echo "  -t, --tag TAG                Base tag for all experiments (default: auto-generated)"
    echo "  -d, --dry-run                Show what would be run without executing"
    echo "  -h, --help                   Show this help message"
    echo ""
    echo "Available challenges:"
    for challenge in "${CHALLENGES[@]}"; do
        echo "  - $challenge"
    done
    echo ""
    echo "Available shard configs:"
    for config in "${SHARD_CONFIGS[@]}"; do
        echo "  - $config"
    done
    echo ""
    echo "Examples:"
    echo "  $0 --dry-run"
    echo "  $0 --challenges optimal-shards,single-shard --shards single,optimal"
    echo "  $0 --tag my-sharding-test"
}

# Parse command line arguments
CHALLENGES_TO_RUN=()
SHARD_CONFIGS_TO_RUN=()
DRY_RUN=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -c|--challenges)
            IFS=',' read -ra CHALLENGES_TO_RUN <<< "$2"
            shift 2
            ;;
        -s|--shards)
            IFS=',' read -ra SHARD_CONFIGS_TO_RUN <<< "$2"
            shift 2
            ;;
        -t|--tag)
            BASE_TAG="$2"
            shift 2
            ;;
        -d|--dry-run)
            DRY_RUN=true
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

# Set defaults if not specified
if [ ${#CHALLENGES_TO_RUN[@]} -eq 0 ]; then
    CHALLENGES_TO_RUN=("${CHALLENGES[@]}")
fi

if [ ${#SHARD_CONFIGS_TO_RUN[@]} -eq 0 ]; then
    SHARD_CONFIGS_TO_RUN=("${SHARD_CONFIGS[@]}")
fi

print_status "Starting comprehensive sharding performance tests"
print_status "Base tag: $BASE_TAG"
print_status "Challenges: ${CHALLENGES_TO_RUN[*]}"
print_status "Shard configs: ${SHARD_CONFIGS_TO_RUN[*]}"

if [ "$DRY_RUN" = true ]; then
    print_warning "DRY RUN MODE - No experiments will be executed"
fi

# Check if cluster is running
print_status "Checking if Elasticsearch cluster is running..."

# Check if ELASTIC_PASSWORD is set
if [ -z "$ELASTIC_PASSWORD" ]; then
    print_error "ELASTIC_PASSWORD environment variable is not set"
    print_error "Please set it with: export ELASTIC_PASSWORD=your_password"
    exit 1
fi

# Check cluster health (with authentication and SSL)
if ! curl -s -k -u "elastic:${ELASTIC_PASSWORD}" https://shard-test-4c0b5a.es.us-east-1.aws.found.io/_cluster/health > /dev/null 2>&1; then
    print_error "Elasticsearch cluster is not running or not accessible. Please start it first:"
    print_error "  docker compose up -d"
    exit 1
fi

print_success "Elasticsearch cluster is running"

# Create results directory
RESULTS_DIR="sharding-results-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$RESULTS_DIR"
print_status "Results will be saved to: $RESULTS_DIR"

# Track experiment results
EXPERIMENT_LOG="$RESULTS_DIR/experiment-log.txt"
echo "Sharding Performance Test Results - $(date)" > "$EXPERIMENT_LOG"
echo "================================================" >> "$EXPERIMENT_LOG"

# Counter for experiments
TOTAL_EXPERIMENTS=$((${#CHALLENGES_TO_RUN[@]} * ${#SHARD_CONFIGS_TO_RUN[@]}))
CURRENT_EXPERIMENT=0
SUCCESSFUL_EXPERIMENTS=0
FAILED_EXPERIMENTS=0

print_status "Total experiments to run: $TOTAL_EXPERIMENTS"
print_status "Estimated total time: ~$((TOTAL_EXPERIMENTS * 4)) minutes (~$((TOTAL_EXPERIMENTS * 4 / 60)) hours)"

# Run experiments
for challenge in "${CHALLENGES_TO_RUN[@]}"; do
    for shard_config in "${SHARD_CONFIGS_TO_RUN[@]}"; do
        CURRENT_EXPERIMENT=$((CURRENT_EXPERIMENT + 1))
        EXPERIMENT_TAG="${BASE_TAG}-${challenge}-${shard_config}"
        
        print_status "[$CURRENT_EXPERIMENT/$TOTAL_EXPERIMENTS] Running: $challenge with $shard_config shards"
        print_status "Progress: $((CURRENT_EXPERIMENT * 100 / TOTAL_EXPERIMENTS))% complete"
        echo "[$CURRENT_EXPERIMENT/$TOTAL_EXPERIMENTS] $challenge-$shard_config: $EXPERIMENT_TAG" >> "$EXPERIMENT_LOG"
        
        if [ "$DRY_RUN" = true ]; then
            print_warning "Would run: ./run-sharding-experiment.sh --challenge $challenge --shards $shard_config --tag $EXPERIMENT_TAG"
            continue
        fi
        
        # Run the experiment
        if ./run-sharding-experiment-cloud.sh --challenge "$challenge" --shards "$shard_config" --tag "$EXPERIMENT_TAG" >> "$RESULTS_DIR/${challenge}-${shard_config}.log" 2>&1; then
            print_success "Completed: $challenge with $shard_config shards"
            echo "  Status: SUCCESS" >> "$EXPERIMENT_LOG"
            SUCCESSFUL_EXPERIMENTS=$((SUCCESSFUL_EXPERIMENTS + 1))
        else
            print_error "Failed: $challenge with $shard_config shards"
            echo "  Status: FAILED" >> "$EXPERIMENT_LOG"
            FAILED_EXPERIMENTS=$((FAILED_EXPERIMENTS + 1))
        fi
        
        # Add a small delay between experiments
        sleep 5
    done
done

# Generate summary
print_status "Generating experiment summary..."

echo "" >> "$EXPERIMENT_LOG"
echo "Summary:" >> "$EXPERIMENT_LOG"
echo "  Total experiments: $TOTAL_EXPERIMENTS" >> "$EXPERIMENT_LOG"
echo "  Successful: $SUCCESSFUL_EXPERIMENTS" >> "$EXPERIMENT_LOG"
echo "  Failed: $FAILED_EXPERIMENTS" >> "$EXPERIMENT_LOG"
echo "  Success rate: $(( SUCCESSFUL_EXPERIMENTS * 100 / TOTAL_EXPERIMENTS ))%" >> "$EXPERIMENT_LOG"

print_success "All experiments completed!"
print_status "Results summary:"
print_status "  Total experiments: $TOTAL_EXPERIMENTS"
print_status "  Successful: $SUCCESSFUL_EXPERIMENTS"
print_status "  Failed: $FAILED_EXPERIMENTS"
print_status "  Success rate: $(( SUCCESSFUL_EXPERIMENTS * 100 / TOTAL_EXPERIMENTS ))%"

if [ "$DRY_RUN" = false ]; then
    print_status "Experiment log: $EXPERIMENT_LOG"
    print_status "Individual logs: $RESULTS_DIR/"
    
    # Run analysis if we have successful experiments
    if [ $SUCCESSFUL_EXPERIMENTS -gt 0 ]; then
        print_status "Running sharding performance analysis..."
        if command -v poetry &> /dev/null; then
            poetry run python3 analyze-sharding-results.py --all
            print_success "Analysis complete! Check sharding_analysis_results.csv and sharding_analysis_charts.png"
        else
            print_warning "Poetry not found. Skipping analysis. Run manually:"
            print_warning "  poetry run python3 analyze-sharding-results.py --all"
        fi
    fi
fi

print_success "Comprehensive sharding test completed!"