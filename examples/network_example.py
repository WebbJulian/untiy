"""
Network Example

This example demonstrates the P2P network functionality.
"""

import sys
import os
import time

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from network import NetworkManager, NetworkConfig

def main():
    """Main example function"""
    print("L1 Blockchain - Network Example")
    print("=" * 40)
    
    # Initialize network
    config = NetworkConfig(
        node_id="example_node",
        port=8080,
        bootstrap_peers=["127.0.0.1:8081", "127.0.0.1:8082"],
        max_peers=10
    )
    
    # Mock blockchain manager for network
    class MockBlockchainManager:
        def get_current_height(self):
            return 100
        
        def add_transaction(self, tx):
            print(f"Added transaction: {tx}")
        
        def process_block(self, block):
            print(f"Processed block: {block}")
    
    blockchain_manager = MockBlockchainManager()
    network = NetworkManager(config, blockchain_manager)
    
    print("Network manager initialized")
    
    # Start network
    print("\nStarting network...")
    network.start()
    print("✓ Network started")
    
    # Get network stats
    print("\nNetwork statistics:")
    stats = network.get_network_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Simulate network operations
    print("\nSimulating network operations...")
    time.sleep(1)  # Simulate some network activity
    
    # Get peer list
    peers = network.get_peer_list()
    print(f"✓ Connected to {len(peers)} peers")
    
    # Get network health
    health = network.get_network_health()
    print(f"✓ Network health score: {health['health_score']}")
    
    print("\nExample completed successfully!")

if __name__ == '__main__':
    main()
