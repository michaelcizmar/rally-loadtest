#!/usr/bin/env python3
"""
Sharding Performance Analysis Script

This script analyzes Rally results across different sharding configurations
to understand the performance implications of sharding.
"""

import json
import sys
import argparse
import subprocess
from pathlib import Path
from typing import Dict, List, Any
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

class ShardingAnalyzer:
    def __init__(self, rally_results_dir: str = ".rally/benchmarks/races"):
        self.rally_results_dir = rally_results_dir
        self.results_dir = Path(rally_results_dir).expanduser()
        self.results = {}
        
    def list_races(self) -> List[Dict[str, Any]]:
        """List all available Rally races from filesystem"""
        races = []
        races_dir = self.results_dir
        
        if not races_dir.exists():
            print(f"Races directory not found: {races_dir}")
            return races
        
        # List all race directories
        for race_dir in races_dir.iterdir():
            if race_dir.is_dir():
                race_json = race_dir / "race.json"
                if race_json.exists():
                    try:
                        with open(race_json, 'r') as f:
                            race_data = json.load(f)
                        
                        # Filter for sharding-related races based on user tags or track name
                        user_tags = str(race_data.get('user-tags', {})).lower()
                        track = str(race_data.get('track', '')).lower()
                        challenge = str(race_data.get('challenge', '')).lower()
                        
                        if 'shard' in user_tags or 'shard' in track or 'shard' in challenge:
                            races.append({
                                'race_id': race_dir.name,
                                'timestamp': race_data.get('race-timestamp', ''),
                                'description': f"{race_data.get('challenge', 'unknown')} - {user_tags}"
                            })
                    except (json.JSONDecodeError, IOError) as e:
                        print(f"Error reading race {race_dir.name}: {e}")
                        continue
        
        return races
    
    def load_race_results(self, race_id: str) -> Dict[str, Any]:
        """Load results for a specific race from file-based datastore"""
        try:
            # Rally stores race results in .rally/benchmarks/races/<race-id>/race.json
            race_file = Path(self.rally_results_dir).expanduser() / race_id / "race.json"
            if not race_file.exists():
                print(f"Race file not found: {race_file}")
                return {}
            
            with open(race_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"Error loading race {race_id}: {e}")
            return {}
    
    def extract_sharding_metrics(self, race_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract sharding-specific metrics from race data"""
        metrics = {
            'race_id': race_data.get('race-id', 'unknown'),
            'timestamp': race_data.get('race-timestamp', 'unknown'),
            'challenge': race_data.get('challenge', 'unknown'),
            'user_tags': str(race_data.get('user-tags', {}))
        }
        
        # Extract shard count from user tags
        # Check most specific tags first to avoid partial matches
        user_tags = str(race_data.get('user-tags', {})).lower()
        if 'extreme' in user_tags:
            metrics['shard_count'] = 100
        elif 'oversharded' in user_tags:
            metrics['shard_count'] = 30
        elif 'moderate' in user_tags:
            metrics['shard_count'] = 15
        elif 'balanced' in user_tags:
            metrics['shard_count'] = 6
        elif 'optimal' in user_tags and 'single' not in user_tags:
            metrics['shard_count'] = 3
        elif 'single' in user_tags:
            metrics['shard_count'] = 1
        else:
            # Try to get from cluster info
            cluster = race_data.get('cluster', {})
            shards = cluster.get('distribution-version', {})
            metrics['shard_count'] = 3  # default
        
        # Extract performance metrics from op_metrics
        if 'results' in race_data:
            results = race_data['results']
            op_metrics = results.get('op_metrics', [])
            
            for op in op_metrics:
                op_name = op.get('operation', '')
                throughput = op.get('throughput', {})
                latency = op.get('latency', {})
                
                # Index operation metrics
                if 'index' in op_name.lower() or 'append' in op_name.lower():
                    metrics['indexing_throughput'] = throughput.get('median', 0)
                    metrics['indexing_latency_p50'] = latency.get('50_0', 0)
                    metrics['indexing_latency_p95'] = latency.get('90_0', 0)  # Rally uses 90th, not 95th
                    metrics['indexing_latency_p99'] = latency.get('99_0', 0)
                
                # Search operation metrics
                elif 'search' in op_name.lower():
                    # Use first search operation found, or aggregate multiple
                    if 'search_throughput' not in metrics:
                        metrics['search_throughput'] = throughput.get('median', 0)
                        metrics['search_latency_p50'] = latency.get('50_0', 0)
                        metrics['search_latency_p95'] = latency.get('90_0', 0)  # Rally uses 90th, not 95th
                        metrics['search_latency_p99'] = latency.get('99_0', 0)
        
        return metrics
    
    def analyze_sharding_impact(self, races: List[str]) -> pd.DataFrame:
        """Analyze sharding impact across multiple races"""
        all_metrics = []
        
        for race_id in races:
            race_data = self.load_race_results(race_id)
            if race_data:
                metrics = self.extract_sharding_metrics(race_data)
                all_metrics.append(metrics)
        
        return pd.DataFrame(all_metrics)
    
    def generate_report(self, df: pd.DataFrame, output_file: str = "sharding_analysis_report.html"):
        """Generate comprehensive sharding analysis report"""
        if df.empty:
            print("No data available for analysis")
            return
        
        # Create visualizations
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        fig.suptitle('Sharding Performance Analysis', fontsize=16)
        
        # 1. Search Throughput vs Shard Count
        axes[0, 0].scatter(df['shard_count'], df['search_throughput'], alpha=0.7)
        axes[0, 0].set_xlabel('Number of Shards')
        axes[0, 0].set_ylabel('Search Throughput (ops/sec)')
        axes[0, 0].set_title('Search Throughput vs Shard Count')
        axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Search Latency vs Shard Count
        axes[0, 1].scatter(df['shard_count'], df['search_latency_p95'], alpha=0.7, label='P95')
        axes[0, 1].scatter(df['shard_count'], df['search_latency_p99'], alpha=0.7, label='P99')
        axes[0, 1].set_xlabel('Number of Shards')
        axes[0, 1].set_ylabel('Search Latency (ms)')
        axes[0, 1].set_title('Search Latency vs Shard Count')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Indexing Throughput vs Shard Count
        axes[0, 2].scatter(df['shard_count'], df['indexing_throughput'], alpha=0.7)
        axes[0, 2].set_xlabel('Number of Shards')
        axes[0, 2].set_ylabel('Indexing Throughput (ops/sec)')
        axes[0, 2].set_title('Indexing Throughput vs Shard Count')
        axes[0, 2].grid(True, alpha=0.3)
        
        # 4. Aggregation Performance vs Shard Count
        if 'agg_throughput' in df.columns and df['agg_throughput'].notna().any():
            axes[1, 0].scatter(df['shard_count'], df['agg_throughput'], alpha=0.7)
            axes[1, 0].set_xlabel('Number of Shards')
            axes[1, 0].set_ylabel('Aggregation Throughput (ops/sec)')
            axes[1, 0].set_title('Aggregation Throughput vs Shard Count')
        else:
            axes[1, 0].text(0.5, 0.5, 'Aggregation metrics not available', 
                          ha='center', va='center', transform=axes[1, 0].transAxes)
            axes[1, 0].set_title('Aggregation Throughput (No Data)')
        axes[1, 0].grid(True, alpha=0.3)
        
        # 5. Latency Distribution
        latency_cols = ['search_latency_p50', 'search_latency_p95', 'search_latency_p99']
        df_latency = df[['shard_count'] + latency_cols].melt(
            id_vars=['shard_count'], 
            var_name='percentile', 
            value_name='latency'
        )
        sns.boxplot(data=df_latency, x='shard_count', y='latency', hue='percentile', ax=axes[1, 1])
        axes[1, 1].set_title('Latency Distribution by Shard Count')
        axes[1, 1].tick_params(axis='x', rotation=45)
        
        # 6. Performance Efficiency (Throughput/Latency ratio)
        if 'search_throughput' in df.columns and 'search_latency_p95' in df.columns:
            df['efficiency'] = df['search_throughput'] / df['search_latency_p95'].replace(0, float('inf'))
            axes[1, 2].scatter(df['shard_count'], df['efficiency'], alpha=0.7)
            axes[1, 2].set_xlabel('Number of Shards')
            axes[1, 2].set_ylabel('Efficiency (Throughput/P95 Latency)')
            axes[1, 2].set_title('Performance Efficiency vs Shard Count')
        else:
            axes[1, 2].text(0.5, 0.5, 'Efficiency metrics not available', 
                          ha='center', va='center', transform=axes[1, 2].transAxes)
            axes[1, 2].set_title('Performance Efficiency (No Data)')
        axes[1, 2].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('sharding_analysis_charts.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        # Generate summary statistics
        print("\n" + "="*80)
        print("SHARDING PERFORMANCE ANALYSIS SUMMARY")
        print("="*80)
        
        print(f"\nTotal races analyzed: {len(df)}")
        print(f"Shard count range: {df['shard_count'].min()} - {df['shard_count'].max()}")
        
        # Find optimal shard count for different metrics
        if 'search_throughput' in df.columns:
            best_throughput = df.loc[df['search_throughput'].idxmax()]
            print(f"\nBest search throughput: {best_throughput['search_throughput']:.2f} ops/sec")
            print(f"  Achieved with: {best_throughput['shard_count']} shards")
            print(f"  Race ID: {best_throughput['race_id']}")
        
        if 'search_latency_p95' in df.columns:
            best_latency = df.loc[df['search_latency_p95'].idxmin()]
            print(f"\nBest search latency (P95): {best_latency['search_latency_p95']:.2f} ms")
            print(f"  Achieved with: {best_latency['shard_count']} shards")
            print(f"  Race ID: {best_latency['race_id']}")
        
        # Calculate efficiency metrics
        if 'efficiency' in df.columns:
            best_efficiency = df.loc[df['efficiency'].idxmax()]
            print(f"\nBest efficiency: {best_efficiency['efficiency']:.2f}")
            print(f"  Achieved with: {best_efficiency['shard_count']} shards")
            print(f"  Race ID: {best_efficiency['race_id']}")
        
        # Save detailed results
        df.to_csv('sharding_analysis_results.csv', index=False)
        print(f"\nDetailed results saved to: sharding_analysis_results.csv")
        print(f"Charts saved to: sharding_analysis_charts.png")

def main():
    parser = argparse.ArgumentParser(description='Analyze Rally sharding performance results')
    parser.add_argument('--races', nargs='+', help='Specific race IDs to analyze')
    parser.add_argument('--all', action='store_true', help='Analyze all available sharding races')
    parser.add_argument('--output', default='sharding_analysis_report.html', help='Output report file')
    
    args = parser.parse_args()
    
    analyzer = ShardingAnalyzer()
    
    if args.all:
        races = analyzer.list_races()
        race_ids = [race['race_id'] for race in races]
        print(f"Found {len(race_ids)} sharding-related races")
    elif args.races:
        race_ids = args.races
    else:
        print("Please specify --races or --all")
        sys.exit(1)
    
    if not race_ids:
        print("No races found to analyze")
        sys.exit(1)
    
    print(f"Analyzing {len(race_ids)} races...")
    df = analyzer.analyze_sharding_impact(race_ids)
    
    if df.empty:
        print("No valid data found in the specified races")
        sys.exit(1)
    
    analyzer.generate_report(df, args.output)

if __name__ == "__main__":
    main()