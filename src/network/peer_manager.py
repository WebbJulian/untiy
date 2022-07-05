"""
Peer Manager

This module provides peer management functionality for the P2P network.
"""

import time
import random
from typing import Dict, List, Optional, Set
from dataclasses import dataclass
from .p2p_network import Peer

@dataclass
class PeerMetrics:
    """Peer performance metrics"""
    peer_id: str
    response_time: float
    success_rate: float
    last_seen: float
    connection_count: int
    reputation: float

class PeerManager:
    """Manages peer connections and performance"""
    
    def __init__(self, max_peers: int = 50):
        self.max_peers = max_peers
        self.peers: Dict[str, Peer] = {}
        self.peer_metrics: Dict[str, PeerMetrics] = {}
        self.blacklisted_peers: Set[str] = set()
        self.trusted_peers: Set[str] = set()
    
    def add_peer(self, peer: Peer) -> bool:
        """Add a new peer"""
        if peer.id in self.peers:
            return False
        
        if len(self.peers) >= self.max_peers:
            # Remove worst performing peer
            self._remove_worst_peer()
        
        self.peers[peer.id] = peer
        self.peer_metrics[peer.id] = PeerMetrics(
            peer_id=peer.id,
            response_time=0.0,
            success_rate=1.0,
            last_seen=time.time(),
            connection_count=0,
            reputation=1.0
        )
        
        return True
    
    def remove_peer(self, peer_id: str) -> bool:
        """Remove a peer"""
        if peer_id not in self.peers:
            return False
        
        del self.peers[peer_id]
        if peer_id in self.peer_metrics:
            del self.peer_metrics[peer_id]
        
        return True
    
    def get_peer(self, peer_id: str) -> Optional[Peer]:
        """Get peer by ID"""
        return self.peers.get(peer_id)
    
    def get_best_peers(self, count: int = 10) -> List[Peer]:
        """Get best performing peers"""
        if not self.peer_metrics:
            return []
        
        # Sort by reputation and success rate
        sorted_peers = sorted(
            self.peer_metrics.items(),
            key=lambda x: (x[1].reputation, x[1].success_rate),
            reverse=True
        )
        
        best_peers = []
        for peer_id, metrics in sorted_peers[:count]:
            if peer_id in self.peers:
                best_peers.append(self.peers[peer_id])
        
        return best_peers
    
    def update_peer_metrics(self, peer_id: str, response_time: float, success: bool):
        """Update peer performance metrics"""
        if peer_id not in self.peer_metrics:
            return
        
        metrics = self.peer_metrics[peer_id]
        metrics.last_seen = time.time()
        metrics.connection_count += 1
        
        # Update response time (exponential moving average)
        if metrics.response_time == 0:
            metrics.response_time = response_time
        else:
            metrics.response_time = 0.7 * metrics.response_time + 0.3 * response_time
        
        # Update success rate
        if success:
            metrics.success_rate = min(1.0, metrics.success_rate + 0.01)
        else:
            metrics.success_rate = max(0.0, metrics.success_rate - 0.05)
        
        # Update reputation
        self._update_reputation(peer_id)
    
    def blacklist_peer(self, peer_id: str, reason: str = "misbehavior"):
        """Blacklist a peer"""
        self.blacklisted_peers.add(peer_id)
        if peer_id in self.peers:
            self.remove_peer(peer_id)
    
    def is_blacklisted(self, peer_id: str) -> bool:
        """Check if peer is blacklisted"""
        return peer_id in self.blacklisted_peers
    
    def add_trusted_peer(self, peer_id: str):
        """Add peer to trusted list"""
        self.trusted_peers.add(peer_id)
        if peer_id in self.peer_metrics:
            self.peer_metrics[peer_id].reputation = 1.0
    
    def is_trusted(self, peer_id: str) -> bool:
        """Check if peer is trusted"""
        return peer_id in self.trusted_peers
    
    def get_peer_stats(self) -> Dict[str, any]:
        """Get peer statistics"""
        total_peers = len(self.peers)
        active_peers = len([p for p in self.peers.values() if p.is_connected])
        blacklisted_count = len(self.blacklisted_peers)
        trusted_count = len(self.trusted_peers)
        
        avg_response_time = 0
        avg_success_rate = 0
        
        if self.peer_metrics:
            avg_response_time = sum(m.response_time for m in self.peer_metrics.values()) / len(self.peer_metrics)
            avg_success_rate = sum(m.success_rate for m in self.peer_metrics.values()) / len(self.peer_metrics)
        
        return {
            "total_peers": total_peers,
            "active_peers": active_peers,
            "blacklisted_peers": blacklisted_count,
            "trusted_peers": trusted_count,
            "average_response_time": avg_response_time,
            "average_success_rate": avg_success_rate
        }
    
    def cleanup_old_peers(self, max_age: float = 3600):
        """Remove peers that haven't been seen recently"""
        current_time = time.time()
        peers_to_remove = []
        
        for peer_id, metrics in self.peer_metrics.items():
            if current_time - metrics.last_seen > max_age:
                peers_to_remove.append(peer_id)
        
        for peer_id in peers_to_remove:
            self.remove_peer(peer_id)
    
    def _remove_worst_peer(self):
        """Remove the worst performing peer"""
        if not self.peer_metrics:
            return
        
        worst_peer = min(
            self.peer_metrics.items(),
            key=lambda x: (x[1].reputation, x[1].success_rate)
        )
        
        self.remove_peer(worst_peer[0])
    
    def _update_reputation(self, peer_id: str):
        """Update peer reputation based on performance"""
        if peer_id not in self.peer_metrics:
            return
        
        metrics = self.peer_metrics[peer_id]
        
        # Calculate reputation based on success rate and response time
        success_factor = metrics.success_rate
        response_factor = max(0, 1 - (metrics.response_time / 5.0))  # Normalize to 5 seconds
        
        # Weighted average
        metrics.reputation = 0.7 * success_factor + 0.3 * response_factor
        
        # Trusted peers get bonus
        if peer_id in self.trusted_peers:
            metrics.reputation = min(1.0, metrics.reputation + 0.2)
