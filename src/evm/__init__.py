"""
EVM Compatibility Module for L1 Blockchain

This module provides Ethereum Virtual Machine compatibility for the L1 blockchain,
enabling seamless migration of existing Ethereum smart contracts.
"""

from .evm_vm import EVM, ExecutionContext, Stack, Memory, Storage, OpCode
from .solidity_compiler import SolidityCompiler, CompilationResult
from .contract_engine import ContractEngine, Contract, Transaction, ExecutionResult, ContractStatus

__all__ = [
    'EVM',
    'ExecutionContext',
    'Stack',
    'Memory', 
    'Storage',
    'OpCode',
    'SolidityCompiler',
    'CompilationResult',
    'ContractEngine',
    'Contract',
    'Transaction',
    'ExecutionResult',
    'ContractStatus'
]
