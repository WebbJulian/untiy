"""
Gas Calculator

This module provides gas calculation utilities for EVM operations.
"""

from typing import Dict, List, Any

class GasCalculator:
    """Gas calculation utilities"""
    
    # Base gas costs for different operations
    BASE_GAS_COSTS = {
        'zero': 0,
        'base': 2,
        'very_low': 3,
        'low': 5,
        'mid': 8,
        'high': 10,
        'extcode': 700,
        'balance': 400,
        'blockhash': 20,
        'sload': 200,
        'sstore': 20000,
        'jumpdest': 1,
        'log0': 375,
        'log1': 750,
        'log2': 1125,
        'log3': 1500,
        'log4': 1875,
        'create': 32000,
        'call': 700,
        'callcode': 700,
        'delegatecall': 700,
        'staticcall': 700,
        'selfdestruct': 5000,
        'return': 0,
        'revert': 0
    }
    
    def __init__(self):
        self.gas_used = 0
    
    def calculate_opcode_gas(self, opcode: str, stack_size: int = 0) -> int:
        """Calculate gas cost for an opcode"""
        base_cost = self.BASE_GAS_COSTS.get(opcode, 0)
        
        # Additional costs for stack operations
        if opcode in ['dup', 'swap']:
            if stack_size < 1:
                return 0
            return base_cost
        
        return base_cost
    
    def calculate_memory_gas(self, memory_size: int) -> int:
        """Calculate gas cost for memory usage"""
        if memory_size <= 0:
            return 0
        
        # Memory gas calculation: 3 gas per 32-byte word
        words = (memory_size + 31) // 32
        return words * 3
    
    def calculate_storage_gas(self, key: str, value: int, original_value: int = 0) -> int:
        """Calculate gas cost for storage operations"""
        if value == original_value:
            return 200  # SLOAD cost
        
        if original_value == 0 and value != 0:
            return 20000  # SSTORE cost for new value
        elif original_value != 0 and value == 0:
            return 15000  # SSTORE cost for clearing value
        else:
            return 5000  # SSTORE cost for changing value
    
    def calculate_call_gas(self, value: int, gas_limit: int) -> int:
        """Calculate gas cost for call operations"""
        base_cost = 700
        
        # Additional cost if value is transferred
        if value > 0:
            base_cost += 9000
        
        # Additional cost for gas limit
        if gas_limit > 0:
            base_cost += gas_limit // 64
        
        return base_cost
    
    def calculate_contract_deployment_gas(self, bytecode_size: int) -> int:
        """Calculate gas cost for contract deployment"""
        base_cost = 32000  # CREATE cost
        data_cost = bytecode_size * 200  # 200 gas per byte
        return base_cost + data_cost
    
    def estimate_transaction_gas(self, transaction: Dict[str, Any]) -> int:
        """Estimate total gas for a transaction"""
        base_gas = 21000  # Base transaction cost
        
        # Add gas for data
        data_size = len(transaction.get('data', b''))
        data_gas = data_size * 16  # 16 gas per non-zero byte
        
        # Add gas for value transfer
        if transaction.get('value', 0) > 0:
            base_gas += 9000
        
        return base_gas + data_gas
    
    def get_gas_price_suggestion(self, network_congestion: float = 0.5) -> int:
        """Get suggested gas price based on network congestion"""
        base_price = 20000000000  # 20 gwei
        
        if network_congestion < 0.3:
            return int(base_price * 0.8)  # Low congestion
        elif network_congestion < 0.7:
            return base_price  # Normal congestion
        else:
            return int(base_price * 1.5)  # High congestion
