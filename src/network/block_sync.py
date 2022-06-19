"""
Block Synchronization Module

This module handles synchronization of blockchain data between nodes,
ensuring all nodes maintain a consistent view of the blockchain state.
"""

import time
import hashlib
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass
from enum import Enum
from .p2p_network import P2PNetwork, MessageType, Message

class SyncStatus(Enum):
    SYNCING = "syncing"
    SYNCED = "synced"
    BEHIND = "behind"
    ERROR = "error"

@dataclass
class BlockHeader:
    """Block header for synchronization"""
    height: int
    hash: str
    prev_hash: str
    timestamp: float
    validator: str
    merkle_root: str

@dataclass
class SyncRequest:
    """Block synchronization request"""
    start_height: int
    end_height: int
    requester: str
    timestamp: float

class BlockSync:
    """Block synchronization manager"""
    
    def __init__(self, p2p_network: P2PNetwork, blockchain_manager):
        self.p2p_network = p2p_network
        self.blockchain_manager = blockchain_manager
        self.sync_status = SyncStatus.SYNCED
        self.sync_peers: Set[str] = set()
        self.pending_requests: Dict[str, SyncRequest] = {}
        self.sync_timeout = 30
        self.max_blocks_per_request = 100
        self.sync_interval = 10
        
        # Register message handlers
        self.p2p_network.register_message_handler(MessageType.REQUEST_BLOCK, self._handle_block_request)
        self.p2p_network.register_message_handler(MessageType.BLOCK_RESPONSE, self._handle_block_response)
        self.p2p_network.register_message_handler(MessageType.REQUEST_CHAIN, self._handle_chain_request)
        self.p2p_network.register_message_handler(MessageType.CHAIN_RESPONSE, self._handle_chain_response)
        self.p2p_network.register_message_handler(MessageType.NEW_BLOCK, self._handle_new_block)
        
    def start_sync(self):
        """Start block synchronization process"""
        self.sync_status = SyncStatus.SYNCING
        self._sync_with_peers()
    
    def stop_sync(self):
        """Stop block synchronization"""
        self.sync_status = SyncStatus.SYNCED
        self.sync_peers.clear()
        self.pending_requests.clear()
    
    def _sync_with_peers(self):
        """Synchronize with available peers"""
        if not self.p2p_network.get_peer_count():
            self.sync_status = SyncStatus.ERROR
            return
        
        # Get our current height
        our_height = self.blockchain_manager.get_current_height()
        
        # Request chain info from peers
        self.p2p_network.broadcast_message(MessageType.REQUEST_CHAIN, {
            'requester': self.p2p_network.node_id,
            'our_height': our_height,
            'timestamp': time.time()
        })
    
    def _handle_chain_request(self, message: Message):
        """Handle chain request from peer"""
        requester = message.data.get('requester')
        their_height = message.data.get('our_height', 0)
        our_height = self.blockchain_manager.get_current_height()
        
        if our_height > their_height:
            # We have more blocks, send chain info
            chain_info = self._get_chain_info(their_height + 1, our_height)
            self.p2p_network._send_message_to_peer(requester, MessageType.CHAIN_RESPONSE, {
                'chain_info': chain_info,
                'responder': self.p2p_network.node_id,
                'timestamp': time.time()
            })
        elif their_height > our_height:
            # They have more blocks, request missing blocks
            self._request_missing_blocks(requester, our_height + 1, their_height)
    
    def _handle_chain_response(self, message: Message):
        """Handle chain response from peer"""
        chain_info = message.data.get('chain_info', [])
        responder = message.data.get('responder')
        
        if not chain_info:
            return
        
        # Validate chain info
        if self._validate_chain_info(chain_info):
            # Request actual blocks
            start_height = min(block['height'] for block in chain_info)
            end_height = max(block['height'] for block in chain_info)
            self._request_blocks(responder, start_height, end_height)
        else:
            print(f"Invalid chain info from {responder}")
    
    def _handle_block_request(self, message: Message):
        """Handle block request from peer"""
        requester = message.data.get('requester')
        start_height = message.data.get('start_height', 0)
        end_height = message.data.get('end_height', 0)
        
        # Limit number of blocks per request
        if end_height - start_height > self.max_blocks_per_request:
            end_height = start_height + self.max_blocks_per_request
        
        # Get blocks from blockchain
        blocks = self.blockchain_manager.get_blocks(start_height, end_height)
        
        if blocks:
            self.p2p_network._send_message_to_peer(requester, MessageType.BLOCK_RESPONSE, {
                'blocks': [self._serialize_block(block) for block in blocks],
                'responder': self.p2p_network.node_id,
                'timestamp': time.time()
            })
    
    def _handle_block_response(self, message: Message):
        """Handle block response from peer"""
        blocks_data = message.data.get('blocks', [])
        responder = message.data.get('responder')
        
        if not blocks_data:
            return
        
        # Process received blocks
        for block_data in blocks_data:
            block = self._deserialize_block(block_data)
            if self._validate_block(block):
                self.blockchain_manager.add_block(block)
            else:
                print(f"Invalid block from {responder}")
                break
        
        # Update sync status
        self._update_sync_status()
    
    def _handle_new_block(self, message: Message):
        """Handle new block announcement"""
        block_data = message.data.get('block')
        if not block_data:
            return
        
        block = self._deserialize_block(block_data)
        
        # Validate block
        if self._validate_block(block):
            # Check if we already have this block
            if not self.blockchain_manager.has_block(block.hash):
                self.blockchain_manager.add_block(block)
                # Forward to other peers
                self._forward_new_block(block, message.sender)
        else:
            print(f"Invalid new block from {message.sender}")
    
    def _request_missing_blocks(self, peer: str, start_height: int, end_height: int):
        """Request missing blocks from a peer"""
        # Split large requests into smaller chunks
        while start_height <= end_height:
            chunk_end = min(start_height + self.max_blocks_per_request - 1, end_height)
            
            request_id = f"{peer}_{start_height}_{chunk_end}_{time.time()}"
            self.pending_requests[request_id] = SyncRequest(
                start_height=start_height,
                end_height=chunk_end,
                requester=self.p2p_network.node_id,
                timestamp=time.time()
            )
            
            self.p2p_network._send_message_to_peer(peer, MessageType.REQUEST_BLOCK, {
                'requester': self.p2p_network.node_id,
                'start_height': start_height,
                'end_height': chunk_end,
                'request_id': request_id,
                'timestamp': time.time()
            })
            
            start_height = chunk_end + 1
    
    def _request_blocks(self, peer: str, start_height: int, end_height: int):
        """Request blocks from a peer"""
        self._request_missing_blocks(peer, start_height, end_height)
    
    def _get_chain_info(self, start_height: int, end_height: int) -> List[Dict]:
        """Get chain information for a height range"""
        chain_info = []
        
        for height in range(start_height, end_height + 1):
            block = self.blockchain_manager.get_block_by_height(height)
            if block:
                chain_info.append({
                    'height': block.height,
                    'hash': block.hash,
                    'prev_hash': block.prev_hash,
                    'timestamp': block.timestamp,
                    'validator': block.validator
                })
        
        return chain_info
    
    def _validate_chain_info(self, chain_info: List[Dict]) -> bool:
        """Validate chain information"""
        if not chain_info:
            return False
        
        # Check height sequence
        heights = [block['height'] for block in chain_info]
        if heights != list(range(min(heights), max(heights) + 1)):
            return False
        
        # Check hash chain
        for i in range(1, len(chain_info)):
            if chain_info[i]['prev_hash'] != chain_info[i-1]['hash']:
                return False
        
        return True
    
    def _validate_block(self, block) -> bool:
        """Validate a block"""
        # Check block structure
        if not hasattr(block, 'height') or not hasattr(block, 'hash'):
            return False
        
        # Check hash
        if block.hash != self._calculate_block_hash(block):
            return False
        
        # Check height
        if block.height <= 0:
            return False
        
        # Check timestamp
        current_time = time.time()
        if block.timestamp > current_time + 300:  # 5 minutes in future
            return False
        
        return True
    
    def _calculate_block_hash(self, block) -> str:
        """Calculate block hash"""
        block_data = f"{block.height}{block.timestamp}{block.prev_hash}{block.validator}"
        return hashlib.sha256(block_data.encode()).hexdigest()
    
    def _serialize_block(self, block) -> Dict:
        """Serialize block for network transmission"""
        return {
            'height': block.height,
            'hash': block.hash,
            'prev_hash': block.prev_hash,
            'timestamp': block.timestamp,
            'validator': block.validator,
            'transactions': getattr(block, 'transactions', []),
            'signature': getattr(block, 'signature', '')
        }
    
    def _deserialize_block(self, block_data: Dict):
        """Deserialize block from network data"""
        # This would create a Block object from the data
        # For now, return the data as-is
        return block_data
    
    def _forward_new_block(self, block, sender: str):
        """Forward new block to other peers"""
        block_data = self._serialize_block(block)
        
        for peer_id in self.p2p_network.connections:
            if peer_id != sender:  # Don't send back to sender
                self.p2p_network._send_message_to_peer(peer_id, MessageType.NEW_BLOCK, {
                    'block': block_data,
                    'sender': self.p2p_network.node_id,
                    'timestamp': time.time()
                })
    
    def _update_sync_status(self):
        """Update synchronization status"""
        our_height = self.blockchain_manager.get_current_height()
        
        # Check if we have any pending requests
        if self.pending_requests:
            # Check for timeout
            current_time = time.time()
            timed_out_requests = []
            
            for request_id, request in self.pending_requests.items():
                if current_time - request.timestamp > self.sync_timeout:
                    timed_out_requests.append(request_id)
            
            # Remove timed out requests
            for request_id in timed_out_requests:
                del self.pending_requests[request_id]
            
            if self.pending_requests:
                self.sync_status = SyncStatus.SYNCING
            else:
                self.sync_status = SyncStatus.SYNCED
        else:
            self.sync_status = SyncStatus.SYNCED
    
    def announce_new_block(self, block):
        """Announce a new block to the network"""
        block_data = self._serialize_block(block)
        
        self.p2p_network.broadcast_message(MessageType.NEW_BLOCK, {
            'block': block_data,
            'sender': self.p2p_network.node_id,
            'timestamp': time.time()
        })
    
    def get_sync_status(self) -> Dict:
        """Get current synchronization status"""
        return {
            'status': self.sync_status.value,
            'pending_requests': len(self.pending_requests),
            'sync_peers': len(self.sync_peers),
            'current_height': self.blockchain_manager.get_current_height()
        }
    
    def force_sync(self):
        """Force a full synchronization"""
        self.sync_status = SyncStatus.SYNCING
        self.pending_requests.clear()
        self._sync_with_peers()
    
    def is_synced(self) -> bool:
        """Check if node is fully synchronized"""
        return self.sync_status == SyncStatus.SYNCED and not self.pending_requests
