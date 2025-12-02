#!/usr/bin/env python3
"""
Custom metrics collector for sharding performance analysis.
This script collects sharding-specific metrics during Rally tests.
"""

import json
import time
import requests
from typing import Dict, Any, List
import logging

class ShardingMetricsCollector:
    def __init__(self, es_host: str = "localhost:9200"):
        self.es_host = es_host
        self.base_url = f"http://{es_host}"
        self.logger = logging.getLogger(__name__)
        
    def get_cluster_stats(self) -> Dict[str, Any]:
        """Get cluster statistics including shard information"""
        try:
            response = requests.get(f"{self.base_url}/_cluster/stats", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to get cluster stats: {e}")
            return {}
    
    def get_index_stats(self, index_name: str = "sharding_test") -> Dict[str, Any]:
        """Get index statistics including shard details"""
        try:
            response = requests.get(f"{self.base_url}/{index_name}/_stats", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to get index stats: {e}")
            return {}
    
    def get_shard_allocation(self) -> Dict[str, Any]:
        """Get shard allocation information"""
        try:
            response = requests.get(f"{self.base_url}/_cat/shards?format=json", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.error(f"Failed to get shard allocation: {e}")
            return []
    
    def calculate_shard_metrics(self, index_name: str = "sharding_test") -> Dict[str, Any]:
        """Calculate sharding-specific metrics"""
        metrics = {}
        
        # Get cluster stats
        cluster_stats = self.get_cluster_stats()
        if cluster_stats:
            indices_stats = cluster_stats.get('indices', {})
            if index_name in indices_stats:
                index_stats = indices_stats[index_name]
                shards = index_stats.get('shards', {})
                
                # Count shards
                total_shards = 0
                for shard_id, shard_info in shards.items():
                    if isinstance(shard_info, list):
                        total_shards += len(shard_info)
                    else:
                        total_shards += 1
                
                metrics['shard_count'] = total_shards
        
        # Get detailed index stats
        index_stats = self.get_index_stats(index_name)
        if index_stats and 'indices' in index_stats:
            index_data = list(index_stats['indices'].values())[0]
            primaries = index_data.get('primaries', {})
            
            # Shard sizes
            store = primaries.get('store', {})
            size_in_bytes = store.get('size_in_bytes', 0)
            
            if 'shard_count' in metrics and metrics['shard_count'] > 0:
                metrics['shard_size_avg'] = size_in_bytes / metrics['shard_count']
            
            # Segment information
            segments = primaries.get('segments', {})
            metrics['shard_segment_count_avg'] = segments.get('count', 0)
            
            # Merge operations
            merges = primaries.get('merges', {})
            metrics['shard_merge_operations'] = merges.get('total', 0)
        
        # Get shard allocation details
        shard_allocation = self.get_shard_allocation()
        if shard_allocation:
            shard_sizes = []
            segment_counts = []
            
            for shard in shard_allocation:
                if shard.get('index') == index_name and shard.get('prirep') == 'p':
                    size_bytes = shard.get('store', '0')
                    if size_bytes != '0':
                        try:
                            shard_sizes.append(int(size_bytes))
                        except ValueError:
                            pass
                    
                    segments = shard.get('segments', '0')
                    try:
                        segment_counts.append(int(segments))
                    except ValueError:
                        pass
            
            if shard_sizes:
                metrics['shard_size_max'] = max(shard_sizes)
                metrics['shard_size_min'] = min(shard_sizes)
                if metrics['shard_size_min'] > 0:
                    metrics['shard_imbalance_ratio'] = metrics['shard_size_max'] / metrics['shard_size_min']
                else:
                    metrics['shard_imbalance_ratio'] = 1.0
            
            if segment_counts:
                metrics['shard_segment_count_max'] = max(segment_counts)
        
        return metrics
    
    def collect_metrics(self, index_name: str = "sharding_test") -> Dict[str, Any]:
        """Collect all sharding metrics"""
        start_time = time.time()
        
        try:
            metrics = self.calculate_shard_metrics(index_name)
            
            # Add timing information
            collection_time = (time.time() - start_time) * 1000  # Convert to ms
            metrics['collection_time_ms'] = collection_time
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Failed to collect sharding metrics: {e}")
            return {'error': str(e)}

def main():
    """Main function for standalone execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Collect sharding metrics')
    parser.add_argument('--es-host', default='localhost:9200', help='Elasticsearch host')
    parser.add_argument('--index', default='sharding_test', help='Index name to analyze')
    parser.add_argument('--output', help='Output file for metrics (JSON)')
    
    args = parser.parse_args()
    
    collector = ShardingMetricsCollector(args.es_host)
    metrics = collector.collect_metrics(args.index)
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(metrics, f, indent=2)
        print(f"Metrics saved to {args.output}")
    else:
        print(json.dumps(metrics, indent=2))

if __name__ == "__main__":
    main()