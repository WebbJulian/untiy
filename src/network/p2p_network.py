"""
P2P Network Layer Implementation

This module provides a peer-to-peer network implementation for the L1 blockchain,
enabling decentralized communication between nodes.
"""

import asyncio
import json
import time
import hashlib
import random
from typing import Dict, List, Optional, Set, Callable, Any
from dataclasses import dataclass, asdict
from enum import Enum
import socket
import threading
from concurrent.futures import ThreadPoolExecutor

class MessageType(Enum):
    HANDSHAKE = "handshake"
    PING = "ping"
    PONG = "pong"
    GET_PEERS = "get_peers"
    PEERS = "peers"
    NEW_BLOCK = "new_block"
    NEW_TRANSACTION = "new_transaction"
    REQUEST_BLOCK = "request_block"
    BLOCK_RESPONSE = "block_response"
    REQUEST_CHAIN = "request_chain"
    CHAIN_RESPONSE = "chain_response"

@dataclass
class Peer:
    """Represents a network peer"""
    id: str
    address: str
    port: int
    public_key: str
    last_seen: float
    is_connected: bool = False
    connection_count: int = 0
    reputation: float = 1.0

@dataclass
class Message:
    """Represents a network message"""
    type: MessageType
    data: Dict[str, Any]
    sender: str
    timestamp: float
    signature: str = ""

class P2PNetwork:
    """P2P network implementation"""
    
    def __init__(self, node_id: str, port: int, bootstrap_peers: List[str] = None):
        self.node_id = node_id
        self.port = port
        self.bootstrap_peers = bootstrap_peers or []
        self.peers: Dict[str, Peer] = {}
        self.connections: Dict[str, socket.socket] = {}
        self.message_handlers: Dict[MessageType, Callable] = {}
        self.running = False
        self.server_socket = None
        self.executor = ThreadPoolExecutor(max_workers=10)
        self.max_peers = 50
        self.ping_interval = 30
        self.peer_discovery_interval = 60
        
    def start(self):
        """Start the P2P network"""
        self.running = True
        self._start_server()
        self._start_peer_discovery()
        self._start_ping_loop()
        
    def stop(self):
        """Stop the P2P network"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        
        # Close all connections
        for connection in self.connections.values():
            connection.close()
        self.connections.clear()
        
        self.executor.shutdown(wait=True)
    
    def _start_server(self):
        """Start the network server"""
        def server_loop():
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(('0.0.0.0', self.port))
            self.server_socket.listen(10)
            
            while self.running:
                try:
                    client_socket, address = self.server_socket.accept()
                    self.executor.submit(self._handle_incoming_connection, client_socket, address)
                except Exception as e:
                    if self.running:
                        print(f"Server error: {e}")
        
        threading.Thread(target=server_loop, daemon=True).start()
    
    def _handle_incoming_connection(self, client_socket: socket.socket, address):
        """Handle incoming connection"""
        try:
            # Perform handshake
            handshake_data = self._receive_message(client_socket)
            if not handshake_data:
                client_socket.close()
                return
            
            peer_id = handshake_data.get('node_id')
            if not peer_id or peer_id == self.node_id:
                client_socket.close()
                return
            
            # Send our handshake response
            our_handshake = {
                'node_id': self.node_id,
                'port': self.port,
                'public_key': 'our_public_key',  # Simplified
                'timestamp': time.time()
            }
            self._send_message(client_socket, MessageType.HANDSHAKE, our_handshake)
            
            # Add peer
            peer = Peer(
                id=peer_id,
                address=address[0],
                port=handshake_data.get('port', 0),
                public_key=handshake_data.get('public_key', ''),
                last_seen=time.time(),
                is_connected=True
            )
            self.peers[peer_id] = peer
            self.connections[peer_id] = client_socket
            
            # Handle messages from this peer
            self._handle_peer_messages(peer_id, client_socket)
            
        except Exception as e:
            print(f"Error handling connection from {address}: {e}")
            client_socket.close()
    
    def _handle_peer_messages(self, peer_id: str, client_socket: socket.socket):
        """Handle messages from a peer"""
        while self.running and peer_id in self.connections:
            try:
                message_data = self._receive_message(client_socket)
                if not message_data:
                    break
                
                message = Message(
                    type=MessageType(message_data.get('type')),
                    data=message_data.get('data', {}),
                    sender=peer_id,
                    timestamp=message_data.get('timestamp', time.time()),
                    signature=message_data.get('signature', '')
                )
                
                self._process_message(message)
                
            except Exception as e:
                print(f"Error handling message from {peer_id}: {e}")
                break
        
        # Clean up connection
        if peer_id in self.connections:
            del self.connections[peer_id]
        if peer_id in self.peers:
            self.peers[peer_id].is_connected = False
    
    def _start_peer_discovery(self):
        """Start peer discovery process"""
        def discovery_loop():
            while self.running:
                try:
                    self._discover_peers()
                    time.sleep(self.peer_discovery_interval)
                except Exception as e:
                    print(f"Peer discovery error: {e}")
        
        threading.Thread(target=discovery_loop, daemon=True).start()
    
    def _discover_peers(self):
        """Discover new peers"""
        # Connect to bootstrap peers
        for bootstrap_peer in self.bootstrap_peers:
            if len(self.peers) >= self.max_peers:
                break
            
            try:
                self._connect_to_peer(bootstrap_peer)
            except Exception as e:
                print(f"Failed to connect to bootstrap peer {bootstrap_peer}: {e}")
        
        # Ask existing peers for more peers
        if self.peers:
            self._request_peers_from_random_peer()
    
    def _connect_to_peer(self, address: str) -> bool:
        """Connect to a peer"""
        try:
            host, port = address.split(':')
            port = int(port)
            
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.settimeout(10)
            client_socket.connect((host, port))
            
            # Send handshake
            handshake = {
                'node_id': self.node_id,
                'port': self.port,
                'public_key': 'our_public_key',  # Simplified
                'timestamp': time.time()
            }
            self._send_message(client_socket, MessageType.HANDSHAKE, handshake)
            
            # Receive handshake response
            response = self._receive_message(client_socket)
            if not response:
                client_socket.close()
                return False
            
            peer_id = response.get('node_id')
            if not peer_id or peer_id == self.node_id:
                client_socket.close()
                return False
            
            # Add peer
            peer = Peer(
                id=peer_id,
                address=host,
                port=response.get('port', port),
                public_key=response.get('public_key', ''),
                last_seen=time.time(),
                is_connected=True
            )
            self.peers[peer_id] = peer
            self.connections[peer_id] = client_socket
            
            # Start handling messages from this peer
            self.executor.submit(self._handle_peer_messages, peer_id, client_socket)
            
            return True
            
        except Exception as e:
            print(f"Failed to connect to {address}: {e}")
            return False
    
    def _request_peers_from_random_peer(self):
        """Request peer list from a random connected peer"""
        connected_peers = [p for p in self.peers.values() if p.is_connected]
        if not connected_peers:
            return
        
        random_peer = random.choice(connected_peers)
        self._send_message_to_peer(random_peer.id, MessageType.GET_PEERS, {})
    
    def _start_ping_loop(self):
        """Start ping loop to keep connections alive"""
        def ping_loop():
            while self.running:
                try:
                    self._ping_all_peers()
                    time.sleep(self.ping_interval)
                except Exception as e:
                    print(f"Ping loop error: {e}")
        
        threading.Thread(target=ping_loop, daemon=True).start()
    
    def _ping_all_peers(self):
        """Ping all connected peers"""
        for peer_id, peer in self.peers.items():
            if peer.is_connected:
                self._send_message_to_peer(peer_id, MessageType.PING, {
                    'timestamp': time.time()
                })
    
    def _send_message_to_peer(self, peer_id: str, message_type: MessageType, data: Dict[str, Any]):
        """Send message to a specific peer"""
        if peer_id not in self.connections:
            return False
        
        try:
            self._send_message(self.connections[peer_id], message_type, data)
            return True
        except Exception as e:
            print(f"Failed to send message to {peer_id}: {e}")
            return False
    
    def _send_message(self, client_socket: socket.socket, message_type: MessageType, data: Dict[str, Any]):
        """Send a message through socket"""
        message = {
            'type': message_type.value,
            'data': data,
            'sender': self.node_id,
            'timestamp': time.time(),
            'signature': ''  # Simplified
        }
        
        message_json = json.dumps(message)
        message_bytes = message_json.encode('utf-8')
        
        # Send message length first
        length = len(message_bytes)
        client_socket.send(length.to_bytes(4, 'big'))
        
        # Send message
        client_socket.send(message_bytes)
    
    def _receive_message(self, client_socket: socket.socket) -> Optional[Dict]:
        """Receive a message from socket"""
        try:
            # Receive message length
            length_bytes = client_socket.recv(4)
            if len(length_bytes) != 4:
                return None
            
            length = int.from_bytes(length_bytes, 'big')
            
            # Receive message
            message_bytes = b''
            while len(message_bytes) < length:
                chunk = client_socket.recv(min(4096, length - len(message_bytes)))
                if not chunk:
                    return None
                message_bytes += chunk
            
            message_json = message_bytes.decode('utf-8')
            return json.loads(message_json)
            
        except Exception as e:
            print(f"Error receiving message: {e}")
            return None
    
    def _process_message(self, message: Message):
        """Process a received message"""
        # Update peer last seen
        if message.sender in self.peers:
            self.peers[message.sender].last_seen = time.time()
        
        # Handle message based on type
        if message.type in self.message_handlers:
            try:
                self.message_handlers[message.type](message)
            except Exception as e:
                print(f"Error handling {message.type} message: {e}")
        
        # Default handlers
        if message.type == MessageType.PING:
            self._handle_ping(message)
        elif message.type == MessageType.PONG:
            self._handle_pong(message)
        elif message.type == MessageType.GET_PEERS:
            self._handle_get_peers(message)
        elif message.type == MessageType.PEERS:
            self._handle_peers(message)
    
    def _handle_ping(self, message: Message):
        """Handle ping message"""
        self._send_message_to_peer(message.sender, MessageType.PONG, {
            'timestamp': time.time()
        })
    
    def _handle_pong(self, message: Message):
        """Handle pong message"""
        # Update peer reputation
        if message.sender in self.peers:
            self.peers[message.sender].reputation = min(1.0, self.peers[message.sender].reputation + 0.1)
    
    def _handle_get_peers(self, message: Message):
        """Handle get peers request"""
        # Send list of our peers
        peer_list = []
        for peer in self.peers.values():
            if peer.is_connected:
                peer_list.append({
                    'id': peer.id,
                    'address': peer.address,
                    'port': peer.port,
                    'public_key': peer.public_key
                })
        
        self._send_message_to_peer(message.sender, MessageType.PEERS, {
            'peers': peer_list
        })
    
    def _handle_peers(self, message: Message):
        """Handle peers response"""
        peers_data = message.data.get('peers', [])
        for peer_data in peers_data:
            peer_id = peer_data.get('id')
            if peer_id and peer_id != self.node_id and peer_id not in self.peers:
                if len(self.peers) < self.max_peers:
                    address = f"{peer_data['address']}:{peer_data['port']}"
                    self._connect_to_peer(address)
    
    def register_message_handler(self, message_type: MessageType, handler: Callable):
        """Register a message handler"""
        self.message_handlers[message_type] = handler
    
    def broadcast_message(self, message_type: MessageType, data: Dict[str, Any]):
        """Broadcast message to all connected peers"""
        for peer_id in self.connections:
            self._send_message_to_peer(peer_id, message_type, data)
    
    def get_peer_count(self) -> int:
        """Get number of connected peers"""
        return len([p for p in self.peers.values() if p.is_connected])
    
    def get_peer_list(self) -> List[Dict[str, Any]]:
        """Get list of all peers"""
        return [asdict(peer) for peer in self.peers.values()]
    
    def get_network_stats(self) -> Dict[str, Any]:
        """Get network statistics"""
        connected_peers = [p for p in self.peers.values() if p.is_connected]
        total_connections = len(self.connections)
        
        return {
            'node_id': self.node_id,
            'port': self.port,
            'total_peers': len(self.peers),
            'connected_peers': len(connected_peers),
            'total_connections': total_connections,
            'uptime': time.time() - getattr(self, 'start_time', time.time())
        }
    
    def remove_peer(self, peer_id: str):
        """Remove a peer from the network"""
        if peer_id in self.connections:
            self.connections[peer_id].close()
            del self.connections[peer_id]
        
        if peer_id in self.peers:
            del self.peers[peer_id]
