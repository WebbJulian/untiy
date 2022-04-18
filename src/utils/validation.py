"""
Validation Utilities

This module provides validation functions for various blockchain components.
"""

import re
from typing import Any, Dict, List

def validate_address(address: str) -> bool:
    """Validate blockchain address format"""
    if not address:
        return False
    
    # Check if address starts with 0x and is 42 characters long
    if not re.match(r'^0x[a-fA-F0-9]{40}$', address):
        return False
    
    return True

def validate_transaction(transaction: Dict[str, Any]) -> bool:
    """Validate transaction structure and data"""
    required_fields = ['from', 'to', 'value', 'nonce', 'signature']
    
    # Check required fields
    for field in required_fields:
        if field not in transaction:
            return False
    
    # Validate addresses
    if not validate_address(transaction['from']) or not validate_address(transaction['to']):
        return False
    
    # Validate value
    if not isinstance(transaction['value'], int) or transaction['value'] < 0:
        return False
    
    # Validate nonce
    if not isinstance(transaction['nonce'], int) or transaction['nonce'] < 0:
        return False
    
    return True

def validate_block(block: Dict[str, Any]) -> bool:
    """Validate block structure and data"""
    required_fields = ['height', 'timestamp', 'prev_hash', 'validator', 'transactions']
    
    # Check required fields
    for field in required_fields:
        if field not in block:
            return False
    
    # Validate height
    if not isinstance(block['height'], int) or block['height'] <= 0:
        return False
    
    # Validate timestamp
    if not isinstance(block['timestamp'], (int, float)) or block['timestamp'] <= 0:
        return False
    
    # Validate validator address
    if not validate_address(block['validator']):
        return False
    
    # Validate transactions
    if not isinstance(block['transactions'], list):
        return False
    
    for tx in block['transactions']:
        if not validate_transaction(tx):
            return False
    
    return True
