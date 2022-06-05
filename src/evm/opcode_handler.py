"""
OpCode Handler

This module provides handlers for EVM opcodes.
"""

from typing import Dict, Any, List, Tuple
from .evm_vm import OpCode, Stack, Memory, Storage

class OpCodeHandler:
    """Handler for EVM opcodes"""
    
    def __init__(self):
        self.stack = Stack()
        self.memory = Memory()
        self.storage = Storage()
    
    def handle_arithmetic(self, opcode: int, stack: Stack) -> bool:
        """Handle arithmetic opcodes"""
        if opcode == OpCode.ADD.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            result = (a + b) & 0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
            stack.push(result)
            return True
        
        elif opcode == OpCode.SUB.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            result = (a - b) & 0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
            stack.push(result)
            return True
        
        elif opcode == OpCode.MUL.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            result = (a * b) & 0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff
            stack.push(result)
            return True
        
        elif opcode == OpCode.DIV.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            if b == 0:
                result = 0
            else:
                result = a // b
            stack.push(result)
            return True
        
        return False
    
    def handle_comparison(self, opcode: int, stack: Stack) -> bool:
        """Handle comparison opcodes"""
        if opcode == OpCode.LT.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            result = 1 if a < b else 0
            stack.push(result)
            return True
        
        elif opcode == OpCode.GT.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            result = 1 if a > b else 0
            stack.push(result)
            return True
        
        elif opcode == OpCode.EQ.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            result = 1 if a == b else 0
            stack.push(result)
            return True
        
        return False
    
    def handle_bitwise(self, opcode: int, stack: Stack) -> bool:
        """Handle bitwise opcodes"""
        if opcode == OpCode.AND.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            result = a & b
            stack.push(result)
            return True
        
        elif opcode == OpCode.OR.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            result = a | b
            stack.push(result)
            return True
        
        elif opcode == OpCode.XOR.value:
            if len(stack.items) < 2:
                return False
            a = stack.pop()
            b = stack.pop()
            result = a ^ b
            stack.push(result)
            return True
        
        return False
    
    def handle_memory(self, opcode: int, stack: Stack, memory: Memory) -> bool:
        """Handle memory opcodes"""
        if opcode == OpCode.MLOAD.value:
            if len(stack.items) < 1:
                return False
            offset = stack.pop()
            value = memory.load(offset)
            stack.push(value)
            return True
        
        elif opcode == OpCode.MSTORE.value:
            if len(stack.items) < 2:
                return False
            offset = stack.pop()
            value = stack.pop()
            memory.store(offset, value)
            return True
        
        elif opcode == OpCode.MSTORE8.value:
            if len(stack.items) < 2:
                return False
            offset = stack.pop()
            value = stack.pop() & 0xff
            memory.store(offset, value, 1)
            return True
        
        return False
    
    def handle_storage(self, opcode: int, stack: Stack, storage: Storage) -> bool:
        """Handle storage opcodes"""
        if opcode == OpCode.SLOAD.value:
            if len(stack.items) < 1:
                return False
            key = stack.pop()
            value = storage.load(key)
            stack.push(value)
            return True
        
        elif opcode == OpCode.SSTORE.value:
            if len(stack.items) < 2:
                return False
            key = stack.pop()
            value = stack.pop()
            storage.store(key, value)
            return True
        
        return False
    
    def handle_flow_control(self, opcode: int, stack: Stack, pc: int) -> Tuple[bool, int]:
        """Handle flow control opcodes"""
        if opcode == OpCode.JUMP.value:
            if len(stack.items) < 1:
                return False, pc
            dest = stack.pop()
            return True, dest
        
        elif opcode == OpCode.JUMPI.value:
            if len(stack.items) < 2:
                return False, pc
            dest = stack.pop()
            condition = stack.pop()
            if condition != 0:
                return True, dest
            return True, pc + 1
        
        return True, pc + 1
