"""
Transaction Builder

This module provides utilities for building and managing transactions.
"""

import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from .wallet_core import Transaction, Account

@dataclass
class TransactionTemplate:
    """Template for building transactions"""
    to_address: str
    value: int
    gas_limit: int
    gas_price: int
    data: bytes = b''
    nonce: Optional[int] = None

class TransactionBuilder:
    """Builder for blockchain transactions"""
    
    def __init__(self):
        self.templates: Dict[str, TransactionTemplate] = {}
    
    def create_template(self, name: str, template: TransactionTemplate) -> bool:
        """Create a transaction template"""
        if name in self.templates:
            return False
        
        self.templates[name] = template
        return True
    
    def build_from_template(self, template_name: str, from_address: str, 
                          account: Account) -> Optional[Transaction]:
        """Build transaction from template"""
        if template_name not in self.templates:
            return None
        
        template = self.templates[template_name]
        
        # Use template nonce or account nonce
        nonce = template.nonce if template.nonce is not None else account.nonce
        
        transaction = Transaction(
            from_address=from_address,
            to_address=template.to_address,
            value=template.value,
            gas_limit=template.gas_limit,
            gas_price=template.gas_price,
            nonce=nonce,
            data=template.data
        )
        
        return transaction
    
    def build_transfer(self, from_address: str, to_address: str, 
                      amount: int, gas_limit: int = 21000, 
                      gas_price: int = 20000000000) -> Transaction:
        """Build a simple transfer transaction"""
        return Transaction(
            from_address=from_address,
            to_address=to_address,
            value=amount,
            gas_limit=gas_limit,
            gas_price=gas_price,
            nonce=0,  # Will be set by wallet
            data=b''
        )
    
    def build_contract_call(self, from_address: str, contract_address: str,
                           function_data: bytes, value: int = 0,
                           gas_limit: int = 100000, 
                           gas_price: int = 20000000000) -> Transaction:
        """Build a contract call transaction"""
        return Transaction(
            from_address=from_address,
            to_address=contract_address,
            value=value,
            gas_limit=gas_limit,
            gas_price=gas_price,
            nonce=0,  # Will be set by wallet
            data=function_data
        )
    
    def build_contract_deployment(self, from_address: str, bytecode: bytes,
                                 constructor_data: bytes = b'',
                                 gas_limit: int = 1000000,
                                 gas_price: int = 20000000000) -> Transaction:
        """Build a contract deployment transaction"""
        return Transaction(
            from_address=from_address,
            to_address="",  # Empty for contract deployment
            value=0,
            gas_limit=gas_limit,
            gas_price=gas_price,
            nonce=0,  # Will be set by wallet
            data=bytecode + constructor_data
        )
    
    def estimate_gas(self, transaction: Transaction) -> int:
        """Estimate gas for a transaction"""
        base_gas = 21000
        
        # Add gas for data
        if transaction.data:
            data_gas = len(transaction.data) * 16  # 16 gas per byte
            base_gas += data_gas
        
        # Add gas for value transfer
        if transaction.value > 0:
            base_gas += 9000
        
        return base_gas
    
    def validate_transaction(self, transaction: Transaction) -> List[str]:
        """Validate transaction and return list of errors"""
        errors = []
        
        # Check required fields
        if not transaction.from_address:
            errors.append("Missing from_address")
        
        if not transaction.to_address and not transaction.data:
            errors.append("Missing to_address or data")
        
        if transaction.value < 0:
            errors.append("Value cannot be negative")
        
        if transaction.gas_limit <= 0:
            errors.append("Gas limit must be positive")
        
        if transaction.gas_price <= 0:
            errors.append("Gas price must be positive")
        
        if transaction.nonce < 0:
            errors.append("Nonce cannot be negative")
        
        return errors
    
    def get_templates(self) -> Dict[str, TransactionTemplate]:
        """Get all transaction templates"""
        return self.templates.copy()
    
    def delete_template(self, name: str) -> bool:
        """Delete a transaction template"""
        if name not in self.templates:
            return False
        
        del self.templates[name]
        return True
