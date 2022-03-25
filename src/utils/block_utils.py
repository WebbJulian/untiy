"""
Block Utilities

This module provides utility functions for block operations.
"""

import hashlib
import time
from typing import List, Dict, Any

def calculate_block_hash(block_data: Dict[str, Any]) -> str:
    """Calculate block hash from block data"""
    block_string = f"{block_data['height']}{block_data['timestamp']}{block_data['prev_hash']}{block_data['validator']}"
    return hashlib.sha256(block_string.encode()).hexdigest()

def validate_block_structure(block: Dict[str, Any]) -> bool:
    """Validate block structure"""
    required_fields = ['height', 'timestamp', 'prev_hash', 'validator', 'transactions']
    
    for field in required_fields:
        if field not in block:
            return False
    
    return True

def calculate_merkle_root(transactions: List[Dict[str, Any]]) -> str:
    """Calculate Merkle root for transactions"""
    if not transactions:
        return "0x0"
    
    # Simplified Merkle root calculation
    tx_hashes = []
    for tx in transactions:
        tx_string = f"{tx.get('from', '')}{tx.get('to', '')}{tx.get('value', 0)}{tx.get('nonce', 0)}"
        tx_hash = hashlib.sha256(tx_string.encode()).hexdigest()
        tx_hashes.append(tx_hash)
    
    # Calculate root
    while len(tx_hashes) > 1:
        new_hashes = []
        for i in range(0, len(tx_hashes), 2):
            if i + 1 < len(tx_hashes):
                combined = tx_hashes[i] + tx_hashes[i + 1]
            else:
                combined = tx_hashes[i] + tx_hashes[i]
            new_hash = hashlib.sha256(combined.encode()).hexdigest()
            new_hashes.append(new_hash)
        tx_hashes = new_hashes
    
    return tx_hashes[0] if tx_hashes else "0x0"
