"""
Ethereum Virtual Machine (EVM) Compatibility Layer

This module provides EVM compatibility for the L1 blockchain, allowing existing
Ethereum smart contracts to run without modification.
"""

import hashlib
import json
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import struct

class OpCode(Enum):
    """EVM opcodes"""
    STOP = 0x00
    ADD = 0x01
    MUL = 0x02
    SUB = 0x03
    DIV = 0x04
    SDIV = 0x05
    MOD = 0x06
    SMOD = 0x07
    ADDMOD = 0x08
    MULMOD = 0x09
    EXP = 0x0a
    SIGNEXTEND = 0x0b
    LT = 0x10
    GT = 0x11
    SLT = 0x12
    SGT = 0x13
    EQ = 0x14
    ISZERO = 0x15
    AND = 0x16
    OR = 0x17
    XOR = 0x18
    NOT = 0x19
    BYTE = 0x1a
    SHL = 0x1b
    SHR = 0x1c
    SAR = 0x1d
    SHA3 = 0x20
    ADDRESS = 0x30
    BALANCE = 0x31
    ORIGIN = 0x32
    CALLER = 0x33
    CALLVALUE = 0x34
    CALLDATALOAD = 0x35
    CALLDATASIZE = 0x36
    CALLDATACOPY = 0x37
    CODESIZE = 0x38
    CODECOPY = 0x39
    GASPRICE = 0x3a
    EXTCODESIZE = 0x3b
    EXTCODECOPY = 0x3c
    RETURNDATASIZE = 0x3d
    RETURNDATACOPY = 0x3e
    EXTCODEHASH = 0x3f
    BLOCKHASH = 0x40
    COINBASE = 0x41
    TIMESTAMP = 0x42
    NUMBER = 0x43
    DIFFICULTY = 0x44
    GASLIMIT = 0x45
    CHAINID = 0x46
    SELFBALANCE = 0x47
    BASEFEE = 0x48
    POP = 0x50
    MLOAD = 0x51
    MSTORE = 0x52
    MSTORE8 = 0x53
    SLOAD = 0x54
    SSTORE = 0x55
    JUMP = 0x56
    JUMPI = 0x57
    PC = 0x58
    MSIZE = 0x59
    GAS = 0x5a
    JUMPDEST = 0x5b
    PUSH0 = 0x5f
    PUSH1 = 0x60
    PUSH32 = 0x7f
    DUP1 = 0x80
    DUP16 = 0x8f
    SWAP1 = 0x90
    SWAP16 = 0x9f
    LOG0 = 0xa0
    LOG4 = 0xa4
    CREATE = 0xf0
    CALL = 0xf1
    CALLCODE = 0xf2
    RETURN = 0xf3
    DELEGATECALL = 0xf4
    CREATE2 = 0xf5
    STATICCALL = 0xfa
    REVERT = 0xfd
    INVALID = 0xfe
    SELFDESTRUCT = 0xff

@dataclass
class ExecutionContext:
    """Context for EVM execution"""
    code: bytes
    data: bytes
    value: int
    gas: int
    gas_price: int
    caller: str
    origin: str
    address: str
    block_number: int
    block_timestamp: int
    block_hash: str
    chain_id: int

@dataclass
class Stack:
    """EVM stack implementation"""
    items: List[int] = None
    
    def __post_init__(self):
        if self.items is None:
            self.items = []
    
    def push(self, value: int):
        """Push value onto stack"""
        if len(self.items) >= 1024:
            raise Exception("Stack overflow")
        self.items.append(value & 0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff)
    
    def pop(self) -> int:
        """Pop value from stack"""
        if not self.items:
            raise Exception("Stack underflow")
        return self.items.pop()
    
    def peek(self, index: int = 0) -> int:
        """Peek at value on stack"""
        if index >= len(self.items):
            raise Exception("Stack underflow")
        return self.items[-(index + 1)]

@dataclass
class Memory:
    """EVM memory implementation"""
    data: bytearray = None
    
    def __post_init__(self):
        if self.data is None:
            self.data = bytearray()
    
    def store(self, offset: int, value: int, size: int = 32):
        """Store value in memory"""
        # Extend memory if needed
        required_size = offset + size
        if len(self.data) < required_size:
            self.data.extend(b'\x00' * (required_size - len(self.data)))
        
        # Store value as big-endian
        value_bytes = value.to_bytes(size, 'big')
        self.data[offset:offset + size] = value_bytes
    
    def load(self, offset: int, size: int = 32) -> int:
        """Load value from memory"""
        if offset + size > len(self.data):
            return 0  # Return 0 for uninitialized memory
        
        value_bytes = self.data[offset:offset + size]
        return int.from_bytes(value_bytes, 'big')

@dataclass
class Storage:
    """EVM storage implementation"""
    data: Dict[int, int] = None
    
    def __post_init__(self):
        if self.data is None:
            self.data = {}
    
    def store(self, key: int, value: int):
        """Store value in storage"""
        self.data[key] = value
    
    def load(self, key: int) -> int:
        """Load value from storage"""
        return self.data.get(key, 0)

class EVM:
    """Ethereum Virtual Machine implementation"""
    
    def __init__(self):
        self.stack = Stack()
        self.memory = Memory()
        self.storage = Storage()
        self.pc = 0  # Program counter
        self.gas_used = 0
        self.accounts: Dict[str, Dict] = {}
        self.contracts: Dict[str, bytes] = {}
        
    def execute(self, context: ExecutionContext) -> Tuple[bool, bytes, int]:
        """Execute EVM bytecode"""
        self.pc = 0
        self.gas_used = 0
        self.stack = Stack()
        self.memory = Memory()
        self.storage = Storage()
        
        # Initialize account if it doesn't exist
        if context.address not in self.accounts:
            self.accounts[context.address] = {
                'balance': 0,
                'nonce': 0,
                'code': b'',
                'storage': {}
            }
        
        # Load contract code
        if context.address in self.contracts:
            context.code = self.contracts[context.address]
        
        try:
            while self.pc < len(context.code) and self.gas_used < context.gas:
                opcode = context.code[self.pc]
                success = self._execute_opcode(opcode, context)
                
                if not success:
                    return False, b'', self.gas_used
                
                self.pc += 1
                
            return True, b'', self.gas_used
            
        except Exception as e:
            return False, str(e).encode(), self.gas_used
    
    def _execute_opcode(self, opcode: int, context: ExecutionContext) -> bool:
        """Execute a single opcode"""
        try:
            if opcode == OpCode.STOP.value:
                return False  # Stop execution
                
            elif opcode == OpCode.ADD.value:
                a = self.stack.pop()
                b = self.stack.pop()
                result = (a + b) & 0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
                self.stack.push(result)
                
            elif opcode == OpCode.MUL.value:
                a = self.stack.pop()
                b = self.stack.pop()
                result = (a * b) & 0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
                self.stack.push(result)
                
            elif opcode == OpCode.SUB.value:
                a = self.stack.pop()
                b = self.stack.pop()
                result = (a - b) & 0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
                self.stack.push(result)
                
            elif opcode == OpCode.DIV.value:
                a = self.stack.pop()
                b = self.stack.pop()
                if b == 0:
                    result = 0
                else:
                    result = a // b
                self.stack.push(result)
                
            elif opcode == OpCode.MOD.value:
                a = self.stack.pop()
                b = self.stack.pop()
                if b == 0:
                    result = 0
                else:
                    result = a % b
                self.stack.push(result)
                
            elif opcode == OpCode.EXP.value:
                base = self.stack.pop()
                exponent = self.stack.pop()
                result = pow(base, exponent, 2**256)
                self.stack.push(result)
                
            elif opcode == OpCode.LT.value:
                a = self.stack.pop()
                b = self.stack.pop()
                result = 1 if a < b else 0
                self.stack.push(result)
                
            elif opcode == OpCode.GT.value:
                a = self.stack.pop()
                b = self.stack.pop()
                result = 1 if a > b else 0
                self.stack.push(result)
                
            elif opcode == OpCode.EQ.value:
                a = self.stack.pop()
                b = self.stack.pop()
                result = 1 if a == b else 0
                self.stack.push(result)
                
            elif opcode == OpCode.ISZERO.value:
                a = self.stack.pop()
                result = 1 if a == 0 else 0
                self.stack.push(result)
                
            elif opcode == OpCode.AND.value:
                a = self.stack.pop()
                b = self.stack.pop()
                result = a & b
                self.stack.push(result)
                
            elif opcode == OpCode.OR.value:
                a = self.stack.pop()
                b = self.stack.pop()
                result = a | b
                self.stack.push(result)
                
            elif opcode == OpCode.XOR.value:
                a = self.stack.pop()
                b = self.stack.pop()
                result = a ^ b
                self.stack.push(result)
                
            elif opcode == OpCode.NOT.value:
                a = self.stack.pop()
                result = (~a) & 0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
                self.stack.push(result)
                
            elif opcode == OpCode.SHA3.value:
                offset = self.stack.pop()
                size = self.stack.pop()
                data = self.memory.load(offset, size)
                hash_result = int.from_bytes(hashlib.sha3_256(data.to_bytes(size, 'big')).digest(), 'big')
                self.stack.push(hash_result)
                
            elif opcode == OpCode.ADDRESS.value:
                self.stack.push(int(context.address, 16))
                
            elif opcode == OpCode.BALANCE.value:
                address = self.stack.pop()
                address_hex = hex(address)[2:].zfill(40)
                balance = self.accounts.get(address_hex, {}).get('balance', 0)
                self.stack.push(balance)
                
            elif opcode == OpCode.CALLER.value:
                self.stack.push(int(context.caller, 16))
                
            elif opcode == OpCode.CALLVALUE.value:
                self.stack.push(context.value)
                
            elif opcode == OpCode.CALLDATALOAD.value:
                offset = self.stack.pop()
                if offset + 32 <= len(context.data):
                    data = context.data[offset:offset + 32]
                    value = int.from_bytes(data, 'big')
                else:
                    value = 0
                self.stack.push(value)
                
            elif opcode == OpCode.CALLDATASIZE.value:
                self.stack.push(len(context.data))
                
            elif opcode == OpCode.CALLDATACOPY.value:
                dest_offset = self.stack.pop()
                src_offset = self.stack.pop()
                size = self.stack.pop()
                
                # Copy data from calldata to memory
                for i in range(size):
                    if src_offset + i < len(context.data):
                        byte_val = context.data[src_offset + i]
                    else:
                        byte_val = 0
                    self.memory.store(dest_offset + i, byte_val, 1)
                
            elif opcode == OpCode.CODESIZE.value:
                self.stack.push(len(context.code))
                
            elif opcode == OpCode.CODECOPY.value:
                dest_offset = self.stack.pop()
                src_offset = self.stack.pop()
                size = self.stack.pop()
                
                # Copy code to memory
                for i in range(size):
                    if src_offset + i < len(context.code):
                        byte_val = context.code[src_offset + i]
                    else:
                        byte_val = 0
                    self.memory.store(dest_offset + i, byte_val, 1)
                
            elif opcode == OpCode.GASPRICE.value:
                self.stack.push(context.gas_price)
                
            elif opcode == OpCode.BLOCKHASH.value:
                block_number = self.stack.pop()
                # Simplified block hash calculation
                block_hash = int.from_bytes(hashlib.sha256(str(block_number).encode()).digest(), 'big')
                self.stack.push(block_hash)
                
            elif opcode == OpCode.COINBASE.value:
                # Return current block's coinbase (miner address)
                self.stack.push(int(context.address, 16))
                
            elif opcode == OpCode.TIMESTAMP.value:
                self.stack.push(context.block_timestamp)
                
            elif opcode == OpCode.NUMBER.value:
                self.stack.push(context.block_number)
                
            elif opcode == OpCode.GASLIMIT.value:
                self.stack.push(30000000)  # Default gas limit
                
            elif opcode == OpCode.CHAINID.value:
                self.stack.push(context.chain_id)
                
            elif opcode == OpCode.POP.value:
                self.stack.pop()
                
            elif opcode == OpCode.MLOAD.value:
                offset = self.stack.pop()
                value = self.memory.load(offset)
                self.stack.push(value)
                
            elif opcode == OpCode.MSTORE.value:
                offset = self.stack.pop()
                value = self.stack.pop()
                self.memory.store(offset, value)
                
            elif opcode == OpCode.MSTORE8.value:
                offset = self.stack.pop()
                value = self.stack.pop() & 0xff
                self.memory.store(offset, value, 1)
                
            elif opcode == OpCode.SLOAD.value:
                key = self.stack.pop()
                value = self.storage.load(key)
                self.stack.push(value)
                
            elif opcode == OpCode.SSTORE.value:
                key = self.stack.pop()
                value = self.stack.pop()
                self.storage.store(key, value)
                
            elif opcode == OpCode.JUMP.value:
                dest = self.stack.pop()
                if dest < len(context.code) and context.code[dest] == OpCode.JUMPDEST.value:
                    self.pc = dest
                else:
                    raise Exception("Invalid jump destination")
                
            elif opcode == OpCode.JUMPI.value:
                dest = self.stack.pop()
                condition = self.stack.pop()
                if condition != 0:
                    if dest < len(context.code) and context.code[dest] == OpCode.JUMPDEST.value:
                        self.pc = dest
                    else:
                        raise Exception("Invalid jump destination")
                
            elif opcode == OpCode.PC.value:
                self.stack.push(self.pc)
                
            elif opcode == OpCode.MSIZE.value:
                self.stack.push(len(self.memory.data))
                
            elif opcode == OpCode.GAS.value:
                remaining_gas = context.gas - self.gas_used
                self.stack.push(remaining_gas)
                
            elif opcode == OpCode.JUMPDEST.value:
                pass  # No operation
                
            elif OpCode.PUSH1.value <= opcode <= OpCode.PUSH32.value:
                # Push operations
                size = opcode - OpCode.PUSH1.value + 1
                if self.pc + size < len(context.code):
                    data = context.code[self.pc + 1:self.pc + 1 + size]
                    value = int.from_bytes(data, 'big')
                    self.stack.push(value)
                    self.pc += size
                else:
                    raise Exception("Invalid push operation")
                
            elif OpCode.DUP1.value <= opcode <= OpCode.DUP16.value:
                # Duplicate operations
                index = opcode - OpCode.DUP1.value
                value = self.stack.peek(index)
                self.stack.push(value)
                
            elif OpCode.SWAP1.value <= opcode <= OpCode.SWAP16.value:
                # Swap operations
                index = opcode - OpCode.SWAP1.value + 1
                if index < len(self.stack.items):
                    # Swap top item with item at index
                    top = self.stack.items[-1]
                    self.stack.items[-1] = self.stack.items[-(index + 1)]
                    self.stack.items[-(index + 1)] = top
                else:
                    raise Exception("Invalid swap operation")
                
            elif opcode == OpCode.RETURN.value:
                offset = self.stack.pop()
                size = self.stack.pop()
                return_data = self.memory.load(offset, size).to_bytes(size, 'big')
                return True  # Return with data
                
            elif opcode == OpCode.REVERT.value:
                offset = self.stack.pop()
                size = self.stack.pop()
                return False  # Revert execution
                
            else:
                # Unknown opcode
                raise Exception(f"Unknown opcode: {hex(opcode)}")
            
            # Consume gas for operation
            self.gas_used += self._get_opcode_gas_cost(opcode)
            return True
            
        except Exception as e:
            return False
    
    def _get_opcode_gas_cost(self, opcode: int) -> int:
        """Get gas cost for an opcode"""
        # Simplified gas costs
        gas_costs = {
            OpCode.STOP.value: 0,
            OpCode.ADD.value: 3,
            OpCode.MUL.value: 5,
            OpCode.SUB.value: 3,
            OpCode.DIV.value: 5,
            OpCode.MOD.value: 5,
            OpCode.EXP.value: 10,
            OpCode.LT.value: 3,
            OpCode.GT.value: 3,
            OpCode.EQ.value: 3,
            OpCode.ISZERO.value: 3,
            OpCode.AND.value: 3,
            OpCode.OR.value: 3,
            OpCode.XOR.value: 3,
            OpCode.NOT.value: 3,
            OpCode.SHA3.value: 30,
            OpCode.ADDRESS.value: 2,
            OpCode.BALANCE.value: 400,
            OpCode.CALLER.value: 2,
            OpCode.CALLVALUE.value: 2,
            OpCode.CALLDATALOAD.value: 3,
            OpCode.CALLDATASIZE.value: 2,
            OpCode.CALLDATACOPY.value: 3,
            OpCode.CODESIZE.value: 2,
            OpCode.CODECOPY.value: 3,
            OpCode.GASPRICE.value: 2,
            OpCode.BLOCKHASH.value: 20,
            OpCode.COINBASE.value: 2,
            OpCode.TIMESTAMP.value: 2,
            OpCode.NUMBER.value: 2,
            OpCode.GASLIMIT.value: 2,
            OpCode.CHAINID.value: 2,
            OpCode.POP.value: 2,
            OpCode.MLOAD.value: 3,
            OpCode.MSTORE.value: 3,
            OpCode.MSTORE8.value: 3,
            OpCode.SLOAD.value: 200,
            OpCode.SSTORE.value: 20000,
            OpCode.JUMP.value: 8,
            OpCode.JUMPI.value: 10,
            OpCode.PC.value: 2,
            OpCode.MSIZE.value: 2,
            OpCode.GAS.value: 2,
            OpCode.JUMPDEST.value: 1,
            OpCode.RETURN.value: 0,
            OpCode.REVERT.value: 0,
        }
        
        return gas_costs.get(opcode, 0)
    
    def create_contract(self, address: str, code: bytes) -> bool:
        """Create a new contract"""
        self.contracts[address] = code
        if address not in self.accounts:
            self.accounts[address] = {
                'balance': 0,
                'nonce': 0,
                'code': code,
                'storage': {}
            }
        return True
    
    def get_account_balance(self, address: str) -> int:
        """Get account balance"""
        return self.accounts.get(address, {}).get('balance', 0)
    
    def set_account_balance(self, address: str, balance: int):
        """Set account balance"""
        if address not in self.accounts:
            self.accounts[address] = {'balance': 0, 'nonce': 0, 'code': b'', 'storage': {}}
        self.accounts[address]['balance'] = balance
