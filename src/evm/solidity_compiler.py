"""
Solidity Compiler Interface

This module provides an interface for compiling Solidity smart contracts
to EVM bytecode, enabling seamless migration from Ethereum.
"""

import json
import subprocess
import tempfile
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

@dataclass
class CompilationResult:
    """Result of Solidity compilation"""
    bytecode: str
    abi: List[Dict]
    contract_name: str
    source_map: Optional[str] = None
    gas_estimates: Optional[Dict] = None

class SolidityCompiler:
    """Solidity compiler interface"""
    
    def __init__(self, solc_path: str = "solc"):
        self.solc_path = solc_path
        self.compilation_cache: Dict[str, CompilationResult] = {}
    
    def compile_contract(self, source_code: str, contract_name: str, 
                        optimization: bool = True, optimization_runs: int = 200) -> CompilationResult:
        """Compile a Solidity contract to EVM bytecode"""
        
        # Check cache first
        cache_key = f"{source_code}_{contract_name}_{optimization}_{optimization_runs}"
        if cache_key in self.compilation_cache:
            return self.compilation_cache[cache_key]
        
        try:
            # Create temporary files
            with tempfile.NamedTemporaryFile(mode='w', suffix='.sol', delete=False) as source_file:
                source_file.write(source_code)
                source_path = source_file.name
            
            # Prepare solc command
            cmd = [
                self.solc_path,
                '--combined-json', 'bin,abi,srcmap',
                '--optimize' if optimization else '--no-optimize',
                f'--optimize-runs={optimization_runs}' if optimization else '',
                '--allow-paths', '.',
                source_path
            ]
            
            # Remove empty strings from command
            cmd = [arg for arg in cmd if arg]
            
            # Run compilation
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                raise Exception(f"Compilation failed: {result.stderr}")
            
            # Parse output
            compilation_data = json.loads(result.stdout)
            
            # Find our contract
            contract_key = f"{source_path}:{contract_name}"
            if contract_key not in compilation_data['contracts']:
                raise Exception(f"Contract {contract_name} not found in compilation output")
            
            contract_data = compilation_data['contracts'][contract_key]
            
            # Create result
            compilation_result = CompilationResult(
                bytecode=contract_data['bin'],
                abi=json.loads(contract_data['abi']),
                contract_name=contract_name,
                source_map=contract_data.get('srcmap', ''),
                gas_estimates=self._estimate_gas(contract_data['bin'])
            )
            
            # Cache result
            self.compilation_cache[cache_key] = compilation_result
            
            # Clean up
            os.unlink(source_path)
            
            return compilation_result
            
        except subprocess.TimeoutExpired:
            raise Exception("Compilation timeout")
        except json.JSONDecodeError as e:
            raise Exception(f"Failed to parse compilation output: {e}")
        except Exception as e:
            raise Exception(f"Compilation error: {e}")
    
    def compile_file(self, file_path: str, contract_name: str, 
                    optimization: bool = True, optimization_runs: int = 200) -> CompilationResult:
        """Compile a Solidity file to EVM bytecode"""
        with open(file_path, 'r') as f:
            source_code = f.read()
        
        return self.compile_contract(source_code, contract_name, optimization, optimization_runs)
    
    def _estimate_gas(self, bytecode: str) -> Dict[str, int]:
        """Estimate gas costs for contract functions"""
        # Simplified gas estimation based on bytecode analysis
        gas_estimates = {
            'deployment': len(bytecode) // 2 * 200,  # 200 gas per byte
            'constructor': 50000,
            'fallback': 21000,
            'receive': 21000
        }
        
        # Analyze bytecode for function complexity
        if 'PUSH' in bytecode:
            gas_estimates['complexity'] = 1000
        if 'SHA3' in bytecode:
            gas_estimates['hashing'] = 5000
        if 'SSTORE' in bytecode:
            gas_estimates['storage'] = 20000
        
        return gas_estimates
    
    def verify_contract(self, bytecode: str, source_code: str, 
                       contract_name: str) -> bool:
        """Verify that bytecode matches source code"""
        try:
            # Compile source code
            result = self.compile_contract(source_code, contract_name)
            
            # Compare bytecode (remove metadata)
            clean_bytecode = self._clean_bytecode(bytecode)
            clean_result_bytecode = self._clean_bytecode(result.bytecode)
            
            return clean_bytecode == clean_result_bytecode
            
        except Exception:
            return False
    
    def _clean_bytecode(self, bytecode: str) -> str:
        """Remove metadata from bytecode for comparison"""
        # Remove metadata hash (last 68 characters if present)
        if len(bytecode) > 68 and bytecode[-68:].startswith('a165627a7a72305820'):
            return bytecode[:-68]
        return bytecode
    
    def get_contract_interface(self, abi: List[Dict]) -> Dict[str, List[Dict]]:
        """Extract function and event interfaces from ABI"""
        functions = []
        events = []
        constructor = None
        
        for item in abi:
            if item['type'] == 'function':
                functions.append(item)
            elif item['type'] == 'event':
                events.append(item)
            elif item['type'] == 'constructor':
                constructor = item
        
        return {
            'functions': functions,
            'events': events,
            'constructor': constructor
        }
    
    def generate_deployment_script(self, compilation_result: CompilationResult, 
                                 constructor_args: List = None) -> str:
        """Generate a deployment script for the contract"""
        script = f"""
// Deployment script for {compilation_result.contract_name}
const contractBytecode = "{compilation_result.bytecode}";
const contractABI = {json.dumps(compilation_result.abi, indent=2)};

// Deploy contract
async function deployContract() {{
    const contract = new web3.eth.Contract(contractABI);
    
    const deployOptions = {{
        data: contractBytecode,
        arguments: {constructor_args or []}
    }};
    
    const instance = await contract.deploy(deployOptions).send({{
        from: accounts[0],
        gas: {compilation_result.gas_estimates.get('deployment', 1000000)}
    }});
    
    console.log('Contract deployed at:', instance.options.address);
    return instance;
}}
"""
        return script
    
    def analyze_contract(self, bytecode: str) -> Dict[str, any]:
        """Analyze contract bytecode for security and efficiency"""
        analysis = {
            'size': len(bytecode) // 2,  # Size in bytes
            'complexity': 'low',
            'security_issues': [],
            'gas_efficiency': 'good',
            'opcodes': self._analyze_opcodes(bytecode)
        }
        
        # Analyze size
        if analysis['size'] > 24000:  # Ethereum contract size limit
            analysis['security_issues'].append('Contract size exceeds limit')
        
        # Analyze opcodes
        dangerous_opcodes = ['SELFDESTRUCT', 'DELEGATECALL', 'CALLCODE']
        for opcode in dangerous_opcodes:
            if opcode in bytecode:
                analysis['security_issues'].append(f'Contains {opcode} opcode')
        
        # Determine complexity
        opcode_count = len(analysis['opcodes'])
        if opcode_count > 1000:
            analysis['complexity'] = 'high'
        elif opcode_count > 500:
            analysis['complexity'] = 'medium'
        
        return analysis
    
    def _analyze_opcodes(self, bytecode: str) -> List[str]:
        """Analyze opcodes in bytecode"""
        opcodes = []
        i = 0
        while i < len(bytecode):
            if i + 1 < len(bytecode):
                opcode_hex = bytecode[i:i+2]
                opcode_int = int(opcode_hex, 16)
                
                # Map opcode to name (simplified)
                opcode_names = {
                    0x00: 'STOP', 0x01: 'ADD', 0x02: 'MUL', 0x03: 'SUB',
                    0x04: 'DIV', 0x05: 'SDIV', 0x06: 'MOD', 0x07: 'SMOD',
                    0x10: 'LT', 0x11: 'GT', 0x12: 'SLT', 0x13: 'SGT',
                    0x14: 'EQ', 0x15: 'ISZERO', 0x16: 'AND', 0x17: 'OR',
                    0x18: 'XOR', 0x19: 'NOT', 0x20: 'SHA3', 0x30: 'ADDRESS',
                    0x31: 'BALANCE', 0x32: 'ORIGIN', 0x33: 'CALLER',
                    0x34: 'CALLVALUE', 0x35: 'CALLDATALOAD', 0x36: 'CALLDATASIZE',
                    0x37: 'CALLDATACOPY', 0x38: 'CODESIZE', 0x39: 'CODECOPY',
                    0x3a: 'GASPRICE', 0x3b: 'EXTCODESIZE', 0x3c: 'EXTCODECOPY',
                    0x40: 'BLOCKHASH', 0x41: 'COINBASE', 0x42: 'TIMESTAMP',
                    0x43: 'NUMBER', 0x44: 'DIFFICULTY', 0x45: 'GASLIMIT',
                    0x50: 'POP', 0x51: 'MLOAD', 0x52: 'MSTORE', 0x53: 'MSTORE8',
                    0x54: 'SLOAD', 0x55: 'SSTORE', 0x56: 'JUMP', 0x57: 'JUMPI',
                    0x58: 'PC', 0x59: 'MSIZE', 0x5a: 'GAS', 0x5b: 'JUMPDEST',
                    0xf0: 'CREATE', 0xf1: 'CALL', 0xf2: 'CALLCODE',
                    0xf3: 'RETURN', 0xf4: 'DELEGATECALL', 0xf5: 'CREATE2',
                    0xfa: 'STATICCALL', 0xfd: 'REVERT', 0xff: 'SELFDESTRUCT'
                }
                
                if opcode_int in opcode_names:
                    opcodes.append(opcode_names[opcode_int])
                else:
                    opcodes.append(f'UNKNOWN_{opcode_hex}')
                
                i += 2
            else:
                break
        
        return opcodes
    
    def get_compiler_version(self) -> str:
        """Get the version of the Solidity compiler"""
        try:
            result = subprocess.run([self.solc_path, '--version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                return "Unknown"
        except Exception:
            return "Not available"
    
    def clear_cache(self):
        """Clear the compilation cache"""
        self.compilation_cache.clear()
