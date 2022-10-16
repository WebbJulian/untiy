"""
L1 Blockchain Main Entry Point

This is the main entry point for the L1 blockchain node.
It initializes all components and starts the blockchain.
"""

import argparse
import sys
import time
import signal
from typing import Optional

from consensus import HybridConsensus, ConsensusConfig
from network import NetworkManager, NetworkConfig
from wallet import WalletManager, WalletConfig
from governance import TokenEconomics, DAOGovernance

class L1BlockchainNode:
    """Main L1 blockchain node"""
    
    def __init__(self, config: dict):
        self.config = config
        self.running = False
        
        # Initialize components
        self.consensus = None
        self.network = None
        self.wallet_manager = None
        self.token_economics = None
        self.dao_governance = None
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def initialize(self):
        """Initialize all blockchain components"""
        print("Initializing L1 Blockchain Node...")
        
        # Initialize consensus
        consensus_config = ConsensusConfig(
            block_time=self.config.get('block_time', 2.0),
            finality_rounds=self.config.get('finality_rounds', 3),
            max_validators=self.config.get('max_validators', 100),
            min_stake=self.config.get('min_stake', 1000000)
        )
        self.consensus = HybridConsensus(consensus_config)
        print("✓ Consensus initialized")
        
        # Initialize network
        network_config = NetworkConfig(
            node_id=self.config.get('node_id', 'node_1'),
            port=self.config.get('port', 8080),
            bootstrap_peers=self.config.get('bootstrap_peers', []),
            max_peers=self.config.get('max_peers', 50)
        )
        self.network = NetworkManager(network_config, self.consensus)
        print("✓ Network initialized")
        
        # Initialize wallet manager
        wallet_config = WalletConfig(
            encryption_enabled=self.config.get('encryption_enabled', True),
            auto_lock_timeout=self.config.get('auto_lock_timeout', 300),
            max_accounts=self.config.get('max_accounts', 100)
        )
        self.wallet_manager = WalletManager(config=wallet_config)
        print("✓ Wallet manager initialized")
        
        # Initialize token economics
        self.token_economics = TokenEconomics(
            initial_supply=self.config.get('initial_supply', 1000000000)
        )
        print("✓ Token economics initialized")
        
        # Initialize DAO governance
        self.dao_governance = DAOGovernance()
        print("✓ DAO governance initialized")
        
        print("All components initialized successfully!")
    
    def start(self):
        """Start the blockchain node"""
        if self.running:
            print("Node is already running")
            return
        
        print("Starting L1 Blockchain Node...")
        
        try:
            # Start consensus
            self.consensus.start()
            print("✓ Consensus started")
            
            # Start network
            self.network.start()
            print("✓ Network started")
            
            # Start main loop
            self.running = True
            self._main_loop()
            
        except Exception as e:
            print(f"Error starting node: {e}")
            self.stop()
            sys.exit(1)
    
    def stop(self):
        """Stop the blockchain node"""
        if not self.running:
            return
        
        print("Stopping L1 Blockchain Node...")
        
        self.running = False
        
        # Stop network
        if self.network:
            self.network.stop()
            print("✓ Network stopped")
        
        # Stop consensus
        if self.consensus:
            self.consensus.stop()
            print("✓ Consensus stopped")
        
        print("Node stopped successfully")
    
    def _main_loop(self):
        """Main blockchain loop"""
        print("Node is running. Press Ctrl+C to stop.")
        
        try:
            while self.running:
                # Process consensus
                self._process_consensus()
                
                # Process network
                self._process_network()
                
                # Process governance
                self._process_governance()
                
                # Sleep for a short time
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            print("\nReceived interrupt signal")
        except Exception as e:
            print(f"Error in main loop: {e}")
        finally:
            self.stop()
    
    def _process_consensus(self):
        """Process consensus operations"""
        # This would include:
        # - Block proposal
        # - Vote processing
        # - Block finalization
        # - Validator management
        pass
    
    def _process_network(self):
        """Process network operations"""
        # This would include:
        # - Message processing
        # - Peer management
        # - Block propagation
        # - State synchronization
        pass
    
    def _process_governance(self):
        """Process governance operations"""
        # This would include:
        # - Proposal processing
        # - Vote tallying
        # - Parameter updates
        # - Treasury management
        pass
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        print(f"\nReceived signal {signum}")
        self.stop()
        sys.exit(0)
    
    def get_status(self):
        """Get node status"""
        if not self.running:
            return {"status": "stopped"}
        
        status = {
            "status": "running",
            "consensus": self.consensus.get_consensus_state() if self.consensus else None,
            "network": self.network.get_network_stats() if self.network else None,
            "wallet": self.wallet_manager.get_wallet_stats() if self.wallet_manager else None,
            "token_economics": self.token_economics.get_economic_metrics() if self.token_economics else None,
            "governance": self.dao_governance.get_governance_stats() if self.dao_governance else None
        }
        
        return status

def create_default_config():
    """Create default configuration"""
    return {
        'node_id': 'node_1',
        'port': 8080,
        'block_time': 2.0,
        'finality_rounds': 3,
        'max_validators': 100,
        'min_stake': 1000000,
        'bootstrap_peers': [],
        'max_peers': 50,
        'encryption_enabled': True,
        'auto_lock_timeout': 300,
        'max_accounts': 100,
        'initial_supply': 1000000000
    }

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='L1 Blockchain Node')
    parser.add_argument('--config', type=str, help='Configuration file path')
    parser.add_argument('--node-id', type=str, help='Node ID')
    parser.add_argument('--port', type=int, help='Network port')
    parser.add_argument('--bootstrap', nargs='+', help='Bootstrap peer addresses')
    parser.add_argument('--max-validators', type=int, help='Maximum number of validators')
    parser.add_argument('--min-stake', type=int, help='Minimum stake required')
    parser.add_argument('--block-time', type=float, help='Block time in seconds')
    parser.add_argument('--no-encryption', action='store_true', help='Disable wallet encryption')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    # Create configuration
    config = create_default_config()
    
    # Override with command line arguments
    if args.node_id:
        config['node_id'] = args.node_id
    if args.port:
        config['port'] = args.port
    if args.bootstrap:
        config['bootstrap_peers'] = args.bootstrap
    if args.max_validators:
        config['max_validators'] = args.max_validators
    if args.min_stake:
        config['min_stake'] = args.min_stake
    if args.block_time:
        config['block_time'] = args.block_time
    if args.no_encryption:
        config['encryption_enabled'] = False
    
    # Create and start node
    node = L1BlockchainNode(config)
    
    try:
        node.initialize()
        node.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
        node.stop()
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
