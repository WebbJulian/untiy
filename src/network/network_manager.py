"""
Network Manager

This module provides a high-level interface for managing the P2P network,
block synchronization, and network-level operations.
"""

import time
import threading
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from .p2p_network import P2PNetwork, MessageType, Message
from .block_sync import BlockSync, SyncStatus

@dataclass
class NetworkConfig:
    """Network configuration"""
    node_id: str
    port: int
    bootstrap_peers: List[str]
    max_peers: int = 50
    ping_interval: int = 30
    sync_interval: int = 10
    connection_timeout: int = 30

class NetworkManager:
    """High-level network manager"""
    
    def __init__(self, config: NetworkConfig, blockchain_manager):
        self.config = config
        self.blockchain_manager = blockchain_manager
        
        # Initialize network components
        self.p2p_network = P2PNetwork(
            node_id=config.node_id,
            port=config.port,
            bootstrap_peers=config.bootstrap_peers
        )
        
        self.block_sync = BlockSync(self.p2p_network, blockchain_manager)
        
        # Network state
        self.is_running = False
        self.start_time = None
        self.message_handlers: Dict[MessageType, List[Callable]] = {}
        
        # Statistics
        self.stats = {
            'messages_sent': 0,
            'messages_received': 0,
            'bytes_sent': 0,
            'bytes_received': 0,
            'sync_operations': 0,
            'peer_connections': 0,
            'peer_disconnections': 0
        }
        
        # Register default handlers
        self._register_default_handlers()
    
    def start(self):
        """Start the network manager"""
        if self.is_running:
            return
        
        self.is_running = True
        self.start_time = time.time()
        
        # Start P2P network
        self.p2p_network.start()
        
        # Start block synchronization
        self.block_sync.start_sync()
        
        # Start monitoring thread
        self._start_monitoring()
        
        print(f"Network manager started on port {self.config.port}")
    
    def stop(self):
        """Stop the network manager"""
        if not self.is_running:
            return
        
        self.is_running = False
        
        # Stop block synchronization
        self.block_sync.stop_sync()
        
        # Stop P2P network
        self.p2p_network.stop()
        
        print("Network manager stopped")
    
    def _start_monitoring(self):
        """Start network monitoring thread"""
        def monitor_loop():
            while self.is_running:
                try:
                    self._monitor_network()
                    time.sleep(10)  # Monitor every 10 seconds
                except Exception as e:
                    print(f"Network monitoring error: {e}")
        
        threading.Thread(target=monitor_loop, daemon=True).start()
    
    def _monitor_network(self):
        """Monitor network health and performance"""
        # Check peer connections
        peer_count = self.p2p_network.get_peer_count()
        if peer_count == 0:
            print("Warning: No peers connected")
        
        # Check sync status
        sync_status = self.block_sync.get_sync_status()
        if sync_status['status'] == 'error':
            print("Warning: Block sync error detected")
        
        # Update statistics
        self._update_statistics()
    
    def _update_statistics(self):
        """Update network statistics"""
        network_stats = self.p2p_network.get_network_stats()
        
        self.stats.update({
            'peer_connections': network_stats.get('connected_peers', 0),
            'uptime': time.time() - self.start_time if self.start_time else 0
        })
    
    def _register_default_handlers(self):
        """Register default message handlers"""
        # Register transaction handlers
        self.register_message_handler(MessageType.NEW_TRANSACTION, self._handle_new_transaction)
        
        # Register block handlers
        self.register_message_handler(MessageType.NEW_BLOCK, self._handle_new_block)
    
    def register_message_handler(self, message_type: MessageType, handler: Callable):
        """Register a message handler"""
        if message_type not in self.message_handlers:
            self.message_handlers[message_type] = []
        self.message_handlers[message_type].append(handler)
        
        # Also register with P2P network
        self.p2p_network.register_message_handler(message_type, self._route_message)
    
    def _route_message(self, message: Message):
        """Route message to registered handlers"""
        if message.type in self.message_handlers:
            for handler in self.message_handlers[message.type]:
                try:
                    handler(message)
                except Exception as e:
                    print(f"Error in message handler: {e}")
        
        # Update statistics
        self.stats['messages_received'] += 1
    
    def _handle_new_transaction(self, message: Message):
        """Handle new transaction message"""
        transaction_data = message.data.get('transaction')
        if transaction_data:
            # Add transaction to mempool
            self.blockchain_manager.add_transaction(transaction_data)
            
            # Forward to other peers
            self.broadcast_transaction(transaction_data, exclude_peer=message.sender)
    
    def _handle_new_block(self, message: Message):
        """Handle new block message"""
        block_data = message.data.get('block')
        if block_data:
            # Process block through blockchain manager
            self.blockchain_manager.process_block(block_data)
            
            # Forward to other peers
            self.broadcast_block(block_data, exclude_peer=message.sender)
    
    def broadcast_transaction(self, transaction: Dict, exclude_peer: str = None):
        """Broadcast transaction to all peers"""
        message_data = {
            'transaction': transaction,
            'sender': self.p2p_network.node_id,
            'timestamp': time.time()
        }
        
        self.p2p_network.broadcast_message(MessageType.NEW_TRANSACTION, message_data)
        self.stats['messages_sent'] += 1
    
    def broadcast_block(self, block: Dict, exclude_peer: str = None):
        """Broadcast block to all peers"""
        message_data = {
            'block': block,
            'sender': self.p2p_network.node_id,
            'timestamp': time.time()
        }
        
        self.p2p_network.broadcast_message(MessageType.NEW_BLOCK, message_data)
        self.stats['messages_sent'] += 1
    
    def send_message_to_peer(self, peer_id: str, message_type: MessageType, data: Dict):
        """Send message to specific peer"""
        success = self.p2p_network._send_message_to_peer(peer_id, message_type, data)
        if success:
            self.stats['messages_sent'] += 1
        return success
    
    def get_peer_list(self) -> List[Dict]:
        """Get list of connected peers"""
        return self.p2p_network.get_peer_list()
    
    def get_peer_count(self) -> int:
        """Get number of connected peers"""
        return self.p2p_network.get_peer_count()
    
    def connect_to_peer(self, address: str) -> bool:
        """Connect to a specific peer"""
        success = self.p2p_network._connect_to_peer(address)
        if success:
            self.stats['peer_connections'] += 1
        return success
    
    def disconnect_peer(self, peer_id: str):
        """Disconnect from a peer"""
        self.p2p_network.remove_peer(peer_id)
        self.stats['peer_disconnections'] += 1
    
    def get_sync_status(self) -> Dict:
        """Get synchronization status"""
        return self.block_sync.get_sync_status()
    
    def is_synced(self) -> bool:
        """Check if node is synchronized"""
        return self.block_sync.is_synced()
    
    def force_sync(self):
        """Force full synchronization"""
        self.block_sync.force_sync()
        self.stats['sync_operations'] += 1
    
    def get_network_stats(self) -> Dict:
        """Get comprehensive network statistics"""
        p2p_stats = self.p2p_network.get_network_stats()
        sync_stats = self.block_sync.get_sync_status()
        
        return {
            'node_id': self.config.node_id,
            'port': self.config.port,
            'is_running': self.is_running,
            'uptime': time.time() - self.start_time if self.start_time else 0,
            'peer_count': p2p_stats.get('connected_peers', 0),
            'total_peers': p2p_stats.get('total_peers', 0),
            'sync_status': sync_stats.get('status', 'unknown'),
            'sync_height': sync_stats.get('current_height', 0),
            'pending_sync_requests': sync_stats.get('pending_requests', 0),
            'messages_sent': self.stats['messages_sent'],
            'messages_received': self.stats['messages_received'],
            'sync_operations': self.stats['sync_operations'],
            'peer_connections': self.stats['peer_connections'],
            'peer_disconnections': self.stats['peer_disconnections']
        }
    
    def get_peer_info(self, peer_id: str) -> Optional[Dict]:
        """Get information about a specific peer"""
        peer_list = self.get_peer_list()
        for peer in peer_list:
            if peer['id'] == peer_id:
                return peer
        return None
    
    def ban_peer(self, peer_id: str, reason: str = "Unknown"):
        """Ban a peer from the network"""
        print(f"Banning peer {peer_id}: {reason}")
        self.disconnect_peer(peer_id)
        # In a real implementation, this would add the peer to a ban list
    
    def unban_peer(self, peer_id: str):
        """Unban a peer from the network"""
        print(f"Unbanning peer {peer_id}")
        # In a real implementation, this would remove the peer from the ban list
    
    def get_network_health(self) -> Dict:
        """Get network health metrics"""
        peer_count = self.get_peer_count()
        sync_status = self.get_sync_status()
        
        health_score = 100
        
        # Deduct points for low peer count
        if peer_count < 5:
            health_score -= 20
        elif peer_count < 10:
            health_score -= 10
        
        # Deduct points for sync issues
        if sync_status['status'] == 'error':
            health_score -= 30
        elif sync_status['status'] == 'behind':
            health_score -= 15
        elif sync_status['status'] == 'syncing':
            health_score -= 5
        
        # Deduct points for no peers
        if peer_count == 0:
            health_score = 0
        
        return {
            'health_score': max(0, health_score),
            'peer_count': peer_count,
            'sync_status': sync_status['status'],
            'is_healthy': health_score >= 70,
            'recommendations': self._get_health_recommendations(peer_count, sync_status)
        }
    
    def _get_health_recommendations(self, peer_count: int, sync_status: Dict) -> List[str]:
        """Get health improvement recommendations"""
        recommendations = []
        
        if peer_count < 5:
            recommendations.append("Connect to more peers for better network resilience")
        
        if sync_status['status'] == 'error':
            recommendations.append("Check network connectivity and peer reliability")
        
        if sync_status['status'] == 'behind':
            recommendations.append("Force synchronization to catch up with network")
        
        if peer_count == 0:
            recommendations.append("Check bootstrap peer configuration and network connectivity")
        
        return recommendations
