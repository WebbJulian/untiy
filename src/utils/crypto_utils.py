"""
Cryptographic Utilities

This module provides cryptographic utility functions for the L1 blockchain.
"""

import hashlib
import secrets
from typing import Tuple, Optional

def generate_key_pair() -> Tuple[str, str]:
    """Generate a new cryptographic key pair"""
    # Generate random private key (32 bytes)
    private_key_bytes = secrets.token_bytes(32)
    private_key = private_key_bytes.hex()
    
    # Generate public key (simplified - in production use proper elliptic curve)
    public_key = hashlib.sha256(private_key_bytes).hexdigest()
    
    return private_key, public_key

def generate_address(public_key: str) -> str:
    """Generate address from public key"""
    public_key_bytes = bytes.fromhex(public_key)
    address_hash = hashlib.sha256(public_key_bytes).digest()
    return "0x" + address_hash[:20].hex()

def hash_data(data: bytes) -> str:
    """Hash data using SHA-256"""
    return hashlib.sha256(data).hexdigest()

def verify_signature(message: str, signature: str, public_key: str) -> bool:
    """Verify a digital signature"""
    # Simplified signature verification
    expected_signature = hashlib.sha256((message + public_key).encode()).hexdigest()
    return signature == expected_signature
