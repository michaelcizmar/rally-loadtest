#!/usr/bin/env python3
"""
Elasticsearch Metric Sampler

Polls Elasticsearch cluster metrics during Rally experiments to capture:
- CPU utilization per node
- Thread pool pressure (search, write, etc.)
- Active tasks/concurrency
- Shard distribution and statistics
- Index statistics

Outputs metrics in both JSON and CSV formats for analysis.
"""

import argparse
import json
import csv
import time
import sys
import os
import signal
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
from urllib.request import Request, urlopen, HTTPSHandler, build_opener, install_opener
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode
import ssl
import base64


class ElasticsearchMetricSampler:
    """Samples Elasticsearch cluster metrics at regular intervals."""
    
    def __init__(
        self,
        es_url: str,
        username: str,
        password: str,
        index_name: str,
        output_dir: str,
        interval: float = 1.0,
        verify_certs: bool = True,
        stop_file: Optional[str] = None
    ):
        """
        Initialize the metric sampler.
        
        Args:
            es_url: Elasticsearch URL (e.g., https://localhost:9200)
            username: Username for authentication
            password: Password for authentication
            index_name: Index name to monitor
            output_dir: Directory to save metrics files
            interval: Sampling interval in seconds (default: 1.0)
            verify_certs: Whether to verify SSL certificates (default: True)
            stop_file: Path to stop file (if file exists, sampler stops)
        """
        self.es_url = es_url.rstrip('/')
        self.username = username
        self.password = password
        self.index_name = index_name
        self.output_dir = Path(output_dir)
        self.interval = interval
        self.verify_certs = verify_certs
        self.stop_file = Path(stop_file) if stop_file else None
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.running = True
        self.samples = []
        
        # Setup SSL context
        self.ssl_context = ssl.create_default_context()
        if not verify_certs:
            self.ssl_context.check_hostname = False
            self.ssl_context.verify_mode = ssl.CERT_NONE
        
        # Setup HTTP opener with SSL context
        https_handler = HTTPSHandler(context=self.ssl_context)
        opener = build_opener(https_handler)
        install_opener(opener)
        
        # Setup authentication
        credentials = f"{username}:{password}".encode('utf-8')
        self.auth_header = base64.b64encode(credentials).decode('utf-8')
        
        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        print(f"\nReceived signal {signum}, stopping sampler...")
        self.running = False
    
    def _make_request(self, endpoint: str, params: Optional[Dict[str, str]] = None) -> Optional[Dict]:
        """Make an authenticated HTTP request to Elasticsearch."""
        url = f"{self.es_url}{endpoint}"
        if params:
            url += "?" + urlencode(params)
        
        try:
            req = Request(url)
            req.add_header('Authorization', f'Basic {self.auth_header}')
            req.add_header('Content-Type', 'application/json')
            
            with urlopen(req, timeout=10) as response:
                return json.loads(response.read().decode('utf-8'))
        except HTTPError as e:
            print(f"HTTP error {e.code} for {endpoint}: {e.reason}", file=sys.stderr)
            return None
        except URLError as e:
            print(f"URL error for {endpoint}: {e.reason}", file=sys.stderr)
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error for {endpoint}: {e}", file=sys.stderr)
            return None
        except Exception as e:
            print(f"Unexpected error for {endpoint}: {e}", file=sys.stderr)
            return None
    
    def _check_stop_condition(self) -> bool:
        """Check if sampler should stop."""
        if not self.running:
            return True
        if self.stop_file and self.stop_file.exists():
            return True
        return False
    
    def _sample_node_stats(self) -> Dict[str, Any]:
        """Sample node statistics (CPU, process, thread pools)."""
        stats = self._make_request('/_nodes/stats', {'metric': 'os,process,thread_pool'})
        if not stats:
            return {}
        
        node_data = {}
        nodes = stats.get('nodes', {})
        
        for node_id, node_info in nodes.items():
            node_name = node_info.get('name', node_id)
            os_stats = node_info.get('os', {})
            process_stats = node_info.get('process', {})
            thread_pool_stats = node_info.get('thread_pool', {})
            
            # CPU metrics
            cpu_percent = os_stats.get('cpu', {}).get('percent', 0)
            load_average = os_stats.get('cpu', {}).get('load_average', {})
            
            # Process metrics
            mem_total_virtual = process_stats.get('mem', {}).get('total_virtual_in_bytes', 0)
            
            # Thread pool metrics
            search_pool = thread_pool_stats.get('search', {})
            write_pool = thread_pool_stats.get('write', {})
            refresh_pool = thread_pool_stats.get('refresh', {})
            
            node_data[node_name] = {
                'node_id': node_id,
                'cpu_percent': cpu_percent,
                'load_1m': load_average.get('1m', 0),
                'load_5m': load_average.get('5m', 0),
                'load_15m': load_average.get('15m', 0),
                'mem_total_virtual_bytes': mem_total_virtual,
                'thread_pool_search_active': search_pool.get('active', 0),
                'thread_pool_search_queue': search_pool.get('queue', 0),
                'thread_pool_search_rejected': search_pool.get('rejected', 0),
                'thread_pool_search_completed': search_pool.get('completed', 0),
                'thread_pool_write_active': write_pool.get('active', 0),
                'thread_pool_write_queue': write_pool.get('queue', 0),
                'thread_pool_write_rejected': write_pool.get('rejected', 0),
                'thread_pool_write_completed': write_pool.get('completed', 0),
                'thread_pool_refresh_active': refresh_pool.get('active', 0),
                'thread_pool_refresh_completed': refresh_pool.get('completed', 0),
            }
        
        return node_data
    
    def _sample_active_tasks(self) -> Dict[str, Any]:
        """Sample active tasks, particularly search tasks."""
        tasks = self._make_request('/_tasks', {'actions': 'indices:data/read/search*', 'detailed': 'true'})
        if not tasks:
            return {}
        
        nodes = tasks.get('nodes', {})
        total_tasks = 0
        search_tasks_by_node = {}
        
        for node_id, node_info in nodes.items():
            node_tasks = node_info.get('tasks', {})
            search_tasks = [t for t in node_tasks.values() 
                          if 'search' in t.get('action', '').lower()]
            search_tasks_by_node[node_id] = len(search_tasks)
            total_tasks += len(search_tasks)
        
        return {
            'total_search_tasks': total_tasks,
            'search_tasks_by_node': search_tasks_by_node
        }
    
    def _sample_shard_info(self) -> Dict[str, Any]:
        """Sample shard distribution and statistics."""
        shards = self._make_request('/_cat/shards', {'format': 'json', 'index': self.index_name})
        if not shards:
            return {}
        
        shard_count = len(shards)
        primary_count = sum(1 for s in shards if s.get('prirep') == 'p')
        replica_count = sum(1 for s in shards if s.get('prirep') == 'r')
        
        # Calculate shard sizes
        shard_sizes = []
        for shard in shards:
            store_str = shard.get('store', '0b')
            # Parse size string (e.g., "1.2kb", "5.3mb")
            try:
                if store_str.endswith('b'):
                    size_bytes = float(store_str[:-1])
                elif store_str.endswith('kb'):
                    size_bytes = float(store_str[:-2]) * 1024
                elif store_str.endswith('mb'):
                    size_bytes = float(store_str[:-2]) * 1024 * 1024
                elif store_str.endswith('gb'):
                    size_bytes = float(store_str[:-2]) * 1024 * 1024 * 1024
                else:
                    size_bytes = 0
                shard_sizes.append(size_bytes)
            except (ValueError, AttributeError):
                pass
        
        # Shard distribution by node
        shards_by_node = {}
        for shard in shards:
            node = shard.get('node', 'unassigned')
            shards_by_node[node] = shards_by_node.get(node, 0) + 1
        
        return {
            'total_shards': shard_count,
            'primary_shards': primary_count,
            'replica_shards': replica_count,
            'shards_by_node': shards_by_node,
            'avg_shard_size_bytes': sum(shard_sizes) / len(shard_sizes) if shard_sizes else 0,
            'min_shard_size_bytes': min(shard_sizes) if shard_sizes else 0,
            'max_shard_size_bytes': max(shard_sizes) if shard_sizes else 0,
        }
    
    def _sample_index_stats(self) -> Dict[str, Any]:
        """Sample index-level statistics."""
        stats = self._make_request(f'/{self.index_name}/_stats')
        if not stats:
            return {}
        
        indices = stats.get('indices', {})
        index_stats = indices.get(self.index_name, {})
        
        # Get total stats
        total = index_stats.get('total', {})
        primaries = index_stats.get('primaries', {})
        
        # Search stats
        search = total.get('search', {})
        indexing = total.get('indexing', {})
        
        # Store stats
        store = primaries.get('store', {})
        
        return {
            'index_docs_count': primaries.get('docs', {}).get('count', 0),
            'index_size_bytes': store.get('size_in_bytes', 0),
            'search_total': search.get('total', 0),
            'search_time_millis': search.get('time_in_millis', 0),
            'indexing_total': indexing.get('index_total', 0),
            'indexing_time_millis': indexing.get('time_in_millis', 0),
        }
    
    def _sample_cluster_info(self) -> Dict[str, Any]:
        """Sample cluster-level information."""
        health = self._make_request('/_cluster/health')
        if not health:
            return {}
        
        return {
            'cluster_status': health.get('status', 'unknown'),
            'cluster_nodes': health.get('number_of_nodes', 0),
            'cluster_data_nodes': health.get('number_of_data_nodes', 0),
        }
    
    def collect_sample(self) -> Dict[str, Any]:
        """Collect a single sample of all metrics."""
        timestamp = datetime.utcnow().isoformat()
        
        sample = {
            'timestamp': timestamp,
            'cluster': self._sample_cluster_info(),
            'nodes': self._sample_node_stats(),
            'tasks': self._sample_active_tasks(),
            'shards': self._sample_shard_info(),
            'index': self._sample_index_stats(),
        }
        
        return sample
    
    def run(self):
        """Run the sampler until stopped."""
        print(f"Starting metric sampler for index '{self.index_name}'")
        print(f"Sampling interval: {self.interval}s")
        print(f"Output directory: {self.output_dir}")
        print(f"Elasticsearch URL: {self.es_url}")
        if self.stop_file:
            print(f"Stop file: {self.stop_file}")
        print("Press Ctrl+C to stop sampling\n")
        
        start_time = time.time()
        sample_count = 0
        
        try:
            while not self._check_stop_condition():
                sample = self.collect_sample()
                if sample:
                    self.samples.append(sample)
                    sample_count += 1
                    
                    # Print progress every 10 samples
                    if sample_count % 10 == 0:
                        elapsed = time.time() - start_time
                        print(f"Collected {sample_count} samples ({elapsed:.1f}s elapsed)", flush=True)
                
                # Sleep until next sample
                time.sleep(self.interval)
        
        except KeyboardInterrupt:
            print("\nSampling interrupted by user")
        finally:
            self._save_results()
            elapsed = time.time() - start_time
            print(f"\nSampling completed: {sample_count} samples collected in {elapsed:.1f}s")
            print(f"Results saved to: {self.output_dir}")
    
    def _save_results(self):
        """Save collected samples to JSON and CSV files."""
        if not self.samples:
            print("No samples collected, nothing to save")
            return
        
        # Save JSON
        json_file = self.output_dir / 'metrics.json'
        with open(json_file, 'w') as f:
            json.dump({
                'metadata': {
                    'es_url': self.es_url,
                    'index_name': self.index_name,
                    'sample_count': len(self.samples),
                    'interval_seconds': self.interval,
                    'start_time': self.samples[0]['timestamp'] if self.samples else None,
                    'end_time': self.samples[-1]['timestamp'] if self.samples else None,
                },
                'samples': self.samples
            }, f, indent=2)
        
        print(f"Saved JSON metrics to: {json_file}")
        
        # Save CSV (flattened structure)
        csv_file = self.output_dir / 'metrics.csv'
        self._save_csv(csv_file)
        print(f"Saved CSV metrics to: {csv_file}")
    
    def _save_csv(self, csv_file: Path):
        """Save samples to CSV format (flattened for easier analysis)."""
        if not self.samples:
            return
        
        # Flatten the nested structure for CSV
        flattened_samples = []
        for sample in self.samples:
            flat = {'timestamp': sample['timestamp']}
            
            # Cluster info
            cluster = sample.get('cluster', {})
            flat.update({f'cluster_{k}': v for k, v in cluster.items()})
            
            # Node stats (aggregate across nodes)
            nodes = sample.get('nodes', {})
            if nodes:
                flat['node_count'] = len(nodes)
                flat['cpu_percent_avg'] = sum(n.get('cpu_percent', 0) for n in nodes.values()) / len(nodes)
                flat['cpu_percent_max'] = max((n.get('cpu_percent', 0) for n in nodes.values()), default=0)
                flat['thread_pool_search_active_total'] = sum(n.get('thread_pool_search_active', 0) for n in nodes.values())
                flat['thread_pool_search_queue_total'] = sum(n.get('thread_pool_search_queue', 0) for n in nodes.values())
                flat['thread_pool_search_rejected_total'] = sum(n.get('thread_pool_search_rejected', 0) for n in nodes.values())
                flat['thread_pool_write_active_total'] = sum(n.get('thread_pool_write_active', 0) for n in nodes.values())
                flat['thread_pool_write_queue_total'] = sum(n.get('thread_pool_write_queue', 0) for n in nodes.values())
                flat['thread_pool_write_rejected_total'] = sum(n.get('thread_pool_write_rejected', 0) for n in nodes.values())
            
            # Tasks
            tasks = sample.get('tasks', {})
            flat['total_search_tasks'] = tasks.get('total_search_tasks', 0)
            
            # Shards
            shards = sample.get('shards', {})
            flat.update({f'shards_{k}': v for k, v in shards.items() if k != 'shards_by_node'})
            
            # Index stats
            index = sample.get('index', {})
            flat.update({f'index_{k}': v for k, v in index.items()})
            
            flattened_samples.append(flat)
        
        # Write CSV
        if flattened_samples:
            fieldnames = flattened_samples[0].keys()
            with open(csv_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(flattened_samples)


def main():
    parser = argparse.ArgumentParser(
        description='Sample Elasticsearch cluster metrics during Rally experiments',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Local cluster (no cert verification)
  %(prog)s --url https://localhost:9200 --index geonames --output ./metrics \\
    --username elastic --password mypass --no-verify-certs

  # Cloud cluster (with cert verification)
  %(prog)s --url https://my-deployment.es.cloud.elastic.co:9243 \\
    --index geonames --output ./metrics --username elastic --password mypass

  # With stop file
  %(prog)s --url https://localhost:9200 --index geonames --output ./metrics \\
    --username elastic --password mypass --stop-file /tmp/sampler.stop
        """
    )
    
    parser.add_argument(
        '--url',
        required=True,
        help='Elasticsearch URL (e.g., https://localhost:9200)'
    )
    parser.add_argument(
        '--index',
        required=True,
        help='Index name to monitor'
    )
    parser.add_argument(
        '--output',
        required=True,
        help='Output directory for metrics files'
    )
    parser.add_argument(
        '--username',
        default='elastic',
        help='Elasticsearch username (default: elastic)'
    )
    parser.add_argument(
        '--password',
        default=None,
        help='Elasticsearch password (default: from ELASTIC_PASSWORD env var)'
    )
    parser.add_argument(
        '--interval',
        type=float,
        default=1.0,
        help='Sampling interval in seconds (default: 1.0)'
    )
    parser.add_argument(
        '--no-verify-certs',
        action='store_true',
        help='Disable SSL certificate verification (for local development)'
    )
    parser.add_argument(
        '--stop-file',
        help='Path to stop file (sampler stops when file exists)'
    )
    
    args = parser.parse_args()
    
    # Get password from environment if not provided
    password = args.password or os.environ.get('ELASTIC_PASSWORD')
    if not password:
        print("Error: Password must be provided via --password or ELASTIC_PASSWORD env var", file=sys.stderr)
        sys.exit(1)
    
    sampler = ElasticsearchMetricSampler(
        es_url=args.url,
        username=args.username,
        password=password,
        index_name=args.index,
        output_dir=args.output,
        interval=args.interval,
        verify_certs=not args.no_verify_certs,
        stop_file=args.stop_file
    )
    
    sampler.run()


if __name__ == '__main__':
    main()
