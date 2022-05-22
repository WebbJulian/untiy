"""
Smart Contract Execution Engine

This module provides a high-level interface for executing smart contracts
on the L1 blockchain with EVM compatibility.
"""

import json
import time
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from .evm_vm import EVM, ExecutionContext
from .solidity_compiler import SolidityCompiler, CompilationResult

class ContractStatus(Enum):
    DEPLOYED = "deployed"
    PENDING = "pending"
    FAILED = "failed"
    DESTROYED = "destroyed"

@dataclass
class Contract:
    """Represents a deployed smart contract"""
    address: str
    bytecode: str
    abi: List[Dict]
    creator: str
    creation_time: float
    status: ContractStatus
    gas_used: int = 0
    call_count: int = 0

@dataclass
class Transaction:
    """Represents a contract transaction"""
    from_address: str
    to_address: str
    value: int
    data: bytes
    gas_limit: int
    gas_price: int
    nonce: int
    signature: str
    timestamp: float

@dataclass
class ExecutionResult:
    """Result of contract execution"""
    success: bool
    return_data: bytes
    gas_used: int
    logs: List[Dict]
    error: Optional[str] = None

class ContractEngine:
    """Smart contract execution engine"""
    
    def __init__(self):
        self.evm = EVM()
        self.compiler = SolidityCompiler()
        self.contracts: Dict[str, Contract] = {}
        self.transactions: List[Transaction] = []
        self.nonce_counter: Dict[str, int] = {}
        
    def deploy_contract(self, creator: str, source_code: str, contract_name: str,
                       constructor_args: List = None, gas_limit: int = 1000000) -> Tuple[bool, str, ExecutionResult]:
        """Deploy a smart contract"""
        try:
            # Compile contract
            compilation_result = self.compiler.compile_contract(source_code, contract_name)
            
            # Generate contract address
            contract_address = self._generate_address(creator, self._get_nonce(creator))
            
            # Create execution context
            context = ExecutionContext(
                code=bytes.fromhex(compilation_result.bytecode),
                data=b'',  # No calldata for deployment
                value=0,
                gas=gas_limit,
                gas_price=21000000000,  # 21 gwei
                caller=creator,
                origin=creator,
                address=contract_address,
                block_number=1,  # Simplified
                block_timestamp=int(time.time()),
                block_hash="0x0",
                chain_id=1
            )
            
            # Execute contract deployment
            success, return_data, gas_used = self.evm.execute(context)
            
            if success:
                # Create contract instance
                contract = Contract(
                    address=contract_address,
                    bytecode=compilation_result.bytecode,
                    abi=compilation_result.abi,
                    creator=creator,
                    creation_time=time.time(),
                    status=ContractStatus.DEPLOYED,
                    gas_used=gas_used
                )
                
                self.contracts[contract_address] = contract
                self.evm.create_contract(contract_address, bytes.fromhex(compilation_result.bytecode))
                
                result = ExecutionResult(
                    success=True,
                    return_data=return_data,
                    gas_used=gas_used,
                    logs=[]
                )
                
                return True, contract_address, result
            else:
                result = ExecutionResult(
                    success=False,
                    return_data=return_data,
                    gas_used=gas_used,
                    error="Contract deployment failed"
                )
                return False, "", result
                
        except Exception as e:
            result = ExecutionResult(
                success=False,
                return_data=b'',
                gas_used=0,
                error=str(e)
            )
            return False, "", result
    
    def call_contract(self, from_address: str, contract_address: str, 
                     function_name: str, args: List = None, value: int = 0,
                     gas_limit: int = 100000) -> ExecutionResult:
        """Call a contract function"""
        if contract_address not in self.contracts:
            return ExecutionResult(
                success=False,
                return_data=b'',
                gas_used=0,
                error="Contract not found"
            )
        
        contract = self.contracts[contract_address]
        
        try:
            # Encode function call
            call_data = self._encode_function_call(contract.abi, function_name, args or [])
            
            # Create execution context
            context = ExecutionContext(
                code=bytes.fromhex(contract.bytecode),
                data=call_data,
                value=value,
                gas=gas_limit,
                gas_price=21000000000,
                caller=from_address,
                origin=from_address,
                address=contract_address,
                block_number=1,
                block_timestamp=int(time.time()),
                block_hash="0x0",
                chain_id=1
            )
            
            # Execute function call
            success, return_data, gas_used = self.evm.execute(context)
            
            # Update contract stats
            contract.call_count += 1
            contract.gas_used += gas_used
            
            result = ExecutionResult(
                success=success,
                return_data=return_data,
                gas_used=gas_used,
                logs=[]
            )
            
            return result
            
        except Exception as e:
            return ExecutionResult(
                success=False,
                return_data=b'',
                gas_used=0,
                error=str(e)
            )
    
    def send_transaction(self, transaction: Transaction) -> ExecutionResult:
        """Send a transaction to a contract"""
        if transaction.to_address not in self.contracts:
            return ExecutionResult(
                success=False,
                return_data=b'',
                gas_used=0,
                error="Contract not found"
            )
        
        contract = self.contracts[transaction.to_address]
        
        try:
            # Create execution context
            context = ExecutionContext(
                code=bytes.fromhex(contract.bytecode),
                data=transaction.data,
                value=transaction.value,
                gas=transaction.gas_limit,
                gas_price=transaction.gas_price,
                caller=transaction.from_address,
                origin=transaction.from_address,
                address=transaction.to_address,
                block_number=1,
                block_timestamp=transaction.timestamp,
                block_hash="0x0",
                chain_id=1
            )
            
            # Execute transaction
            success, return_data, gas_used = self.evm.execute(context)
            
            # Update contract stats
            contract.call_count += 1
            contract.gas_used += gas_used
            
            # Store transaction
            self.transactions.append(transaction)
            
            result = ExecutionResult(
                success=success,
                return_data=return_data,
                gas_used=gas_used,
                logs=[]
            )
            
            return result
            
        except Exception as e:
            return ExecutionResult(
                success=False,
                return_data=b'',
                gas_used=0,
                error=str(e)
            )
    
    def get_contract(self, address: str) -> Optional[Contract]:
        """Get contract by address"""
        return self.contracts.get(address)
    
    def get_contract_balance(self, address: str) -> int:
        """Get contract balance"""
        return self.evm.get_account_balance(address)
    
    def set_contract_balance(self, address: str, balance: int):
        """Set contract balance"""
        self.evm.set_account_balance(address, balance)
    
    def destroy_contract(self, address: str, caller: str) -> bool:
        """Destroy a contract (SELFDESTRUCT)"""
        if address not in self.contracts:
            return False
        
        contract = self.contracts[address]
        
        # Check if caller is authorized (simplified)
        if caller != contract.creator:
            return False
        
        # Transfer remaining balance to caller
        balance = self.get_contract_balance(address)
        if balance > 0:
            caller_balance = self.evm.get_account_balance(caller)
            self.evm.set_account_balance(caller, caller_balance + balance)
            self.evm.set_account_balance(address, 0)
        
        # Mark contract as destroyed
        contract.status = ContractStatus.DESTROYED
        
        return True
    
    def _generate_address(self, creator: str, nonce: int) -> str:
        """Generate a contract address"""
        # Simplified address generation
        data = f"{creator}{nonce}{time.time()}"
        hash_result = hash(data) % (2**160)
        return f"0x{hash_result:040x}"
    
    def _get_nonce(self, address: str) -> int:
        """Get nonce for address"""
        if address not in self.nonce_counter:
            self.nonce_counter[address] = 0
        return self.nonce_counter[address]
    
    def _increment_nonce(self, address: str):
        """Increment nonce for address"""
        if address not in self.nonce_counter:
            self.nonce_counter[address] = 0
        self.nonce_counter[address] += 1
    
    def _encode_function_call(self, abi: List[Dict], function_name: str, args: List) -> bytes:
        """Encode function call data"""
        # Find function in ABI
        function_abi = None
        for item in abi:
            if item.get('type') == 'function' and item.get('name') == function_name:
                function_abi = item
                break
        
        if not function_abi:
            raise Exception(f"Function {function_name} not found in ABI")
        
        # Encode function selector (first 4 bytes of keccak256 hash)
        function_signature = f"{function_name}("
        param_types = []
        for input_param in function_abi.get('inputs', []):
            param_types.append(input_param['type'])
        function_signature += ','.join(param_types) + ")"
        
        # Calculate function selector
        selector = hash(function_signature) & 0xffffffff
        call_data = selector.to_bytes(4, 'big')
        
        # Encode arguments (simplified)
        for i, arg in enumerate(args):
            if i < len(function_abi.get('inputs', [])):
                param_type = function_abi['inputs'][i]['type']
                if param_type == 'uint256':
                    call_data += arg.to_bytes(32, 'big')
                elif param_type == 'address':
                    if isinstance(arg, str) and arg.startswith('0x'):
                        address_int = int(arg, 16)
                    else:
                        address_int = int(arg)
                    call_data += address_int.to_bytes(32, 'big')
                elif param_type == 'bool':
                    bool_val = 1 if arg else 0
                    call_data += bool_val.to_bytes(32, 'big')
                else:
                    # Default to 32-byte encoding
                    call_data += int(arg).to_bytes(32, 'big')
        
        return call_data
    
    def get_contract_interface(self, address: str) -> Optional[Dict]:
        """Get contract interface (ABI)"""
        contract = self.get_contract(address)
        if not contract:
            return None
        
        return self.compiler.get_contract_interface(contract.abi)
    
    def estimate_gas(self, contract_address: str, function_name: str, 
                    args: List = None) -> int:
        """Estimate gas for a function call"""
        if contract_address not in self.contracts:
            return 0
        
        contract = self.contracts[contract_address]
        
        try:
            # Encode function call
            call_data = self._encode_function_call(contract.abi, function_name, args or [])
            
            # Create execution context with high gas limit for estimation
            context = ExecutionContext(
                code=bytes.fromhex(contract.bytecode),
                data=call_data,
                value=0,
                gas=10000000,  # High gas limit for estimation
                gas_price=21000000000,
                caller="0x0",
                origin="0x0",
                address=contract_address,
                block_number=1,
                block_timestamp=int(time.time()),
                block_hash="0x0",
                chain_id=1
            )
            
            # Execute and measure gas usage
            success, return_data, gas_used = self.evm.execute(context)
            
            return gas_used if success else 0
            
        except Exception:
            return 0
    
    def get_contract_stats(self) -> Dict[str, Any]:
        """Get contract engine statistics"""
        total_contracts = len(self.contracts)
        active_contracts = sum(1 for c in self.contracts.values() if c.status == ContractStatus.DEPLOYED)
        total_transactions = len(self.transactions)
        total_gas_used = sum(c.gas_used for c in self.contracts.values())
        
        return {
            'total_contracts': total_contracts,
            'active_contracts': active_contracts,
            'destroyed_contracts': total_contracts - active_contracts,
            'total_transactions': total_transactions,
            'total_gas_used': total_gas_used,
            'average_gas_per_contract': total_gas_used / total_contracts if total_contracts > 0 else 0
        }
    
    def list_contracts(self) -> List[Dict[str, Any]]:
        """List all contracts"""
        contracts = []
        for address, contract in self.contracts.items():
            contracts.append({
                'address': address,
                'creator': contract.creator,
                'status': contract.status.value,
                'creation_time': contract.creation_time,
                'gas_used': contract.gas_used,
                'call_count': contract.call_count,
                'balance': self.get_contract_balance(address)
            })
        
        return contracts
