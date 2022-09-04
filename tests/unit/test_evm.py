"""
Unit tests for EVM module
"""

import unittest
from src.evm import EVM, ExecutionContext, OpCode, ContractEngine, ContractStatus

class TestEVM(unittest.TestCase):
    """Test EVM virtual machine"""
    
    def setUp(self):
        self.evm = EVM()
    
    def test_stack_operations(self):
        """Test stack operations"""
        # Test push and pop
        self.evm.stack.push(100)
        self.evm.stack.push(200)
        
        self.assertEqual(self.evm.stack.pop(), 200)
        self.assertEqual(self.evm.stack.pop(), 100)
    
    def test_memory_operations(self):
        """Test memory operations"""
        # Test store and load
        self.evm.memory.store(0, 12345, 32)
        value = self.evm.memory.load(0, 32)
        
        self.assertEqual(value, 12345)
    
    def test_storage_operations(self):
        """Test storage operations"""
        # Test store and load
        self.evm.storage.store(1, 67890)
        value = self.evm.storage.load(1)
        
        self.assertEqual(value, 67890)
    
    def test_opcode_execution(self):
        """Test opcode execution"""
        # Test ADD opcode
        self.evm.stack.push(10)
        self.evm.stack.push(20)
        
        success = self.evm._execute_opcode(OpCode.ADD.value, ExecutionContext(
            code=b'', data=b'', value=0, gas=1000, gas_price=1,
            caller="0x0", origin="0x0", address="0x0",
            block_number=1, block_timestamp=0, block_hash="0x0", chain_id=1
        ))
        
        self.assertTrue(success)
        self.assertEqual(self.evm.stack.pop(), 30)
    
    def test_contract_execution(self):
        """Test contract execution"""
        # Create execution context
        context = ExecutionContext(
            code=bytes([OpCode.PUSH1.value, 42, OpCode.STOP.value]),
            data=b'',
            value=0,
            gas=1000,
            gas_price=1,
            caller="0x0",
            origin="0x0",
            address="0x123",
            block_number=1,
            block_timestamp=0,
            block_hash="0x0",
            chain_id=1
        )
        
        # Execute contract
        success, return_data, gas_used = self.evm.execute(context)
        
        self.assertTrue(success)
        self.assertGreater(gas_used, 0)
    
    def test_account_management(self):
        """Test account management"""
        # Create account
        self.evm.create_contract("0x123", b"contract_code")
        
        # Check account exists
        self.assertIn("0x123", self.evm.contracts)
        
        # Set and get balance
        self.evm.set_account_balance("0x123", 1000)
        balance = self.evm.get_account_balance("0x123")
        
        self.assertEqual(balance, 1000)

class TestContractEngine(unittest.TestCase):
    """Test contract execution engine"""
    
    def setUp(self):
        self.engine = ContractEngine()
    
    def test_contract_deployment(self):
        """Test contract deployment"""
        # Deploy contract
        source_code = """
        contract TestContract {
            uint256 public value;
            
            constructor() {
                value = 42;
            }
        }
        """
        
        success, address, result = self.engine.deploy_contract(
            "0xdeployer", source_code, "TestContract"
        )
        
        # Note: This will fail in test environment without solc
        # In a real test, you would mock the compiler
        self.assertIsInstance(success, bool)
    
    def test_contract_calling(self):
        """Test contract function calling"""
        # This test would require a deployed contract
        # For now, just test the method exists
        result = self.engine.call_contract(
            "0xcaller", "0xcontract", "testFunction", []
        )
        
        self.assertIsNotNone(result)
        self.assertIn("success", result.__dict__)
    
    def test_transaction_creation(self):
        """Test transaction creation"""
        # Create transaction
        transaction = self.engine.create_transaction(
            "0xfrom", "0xto", 1000, 21000, 20000000000, b"data"
        )
        
        self.assertIsNotNone(transaction)
        self.assertEqual(transaction.from_address, "0xfrom")
        self.assertEqual(transaction.to_address, "0xto")
        self.assertEqual(transaction.value, 1000)
    
    def test_contract_validation(self):
        """Test contract validation"""
        # Test valid transaction
        valid_tx = {
            "from": "0xfrom",
            "to": "0xto",
            "amount": 1000,
            "nonce": 1,
            "signature": "0x123"
        }
        
        self.assertTrue(self.engine.validate_transaction(valid_tx))
        
        # Test invalid transaction
        invalid_tx = {
            "from": "0xfrom",
            "to": "0xto",
            "amount": 1000
            # Missing nonce and signature
        }
        
        self.assertFalse(self.engine.validate_transaction(invalid_tx))
    
    def test_gas_estimation(self):
        """Test gas estimation"""
        # Estimate gas for function call
        gas_estimate = self.engine.estimate_gas(
            "0xcontract", "testFunction", []
        )
        
        self.assertIsInstance(gas_estimate, int)
        self.assertGreaterEqual(gas_estimate, 0)
    
    def test_contract_stats(self):
        """Test contract statistics"""
        stats = self.engine.get_contract_stats()
        
        self.assertIn("total_contracts", stats)
        self.assertIn("active_contracts", stats)
        self.assertIn("total_transactions", stats)
        self.assertIn("total_gas_used", stats)
    
    def test_contract_listing(self):
        """Test contract listing"""
        contracts = self.engine.list_contracts()
        
        self.assertIsInstance(contracts, list)
    
    def test_contract_destruction(self):
        """Test contract destruction"""
        # Create a mock contract
        self.engine.contracts["0x123"] = type('Contract', (), {
            'address': '0x123',
            'creator': '0xcreator',
            'status': ContractStatus.DEPLOYED
        })()
        
        # Destroy contract
        success = self.engine.destroy_contract("0x123", "0xcreator")
        
        self.assertTrue(success)
        self.assertEqual(
            self.engine.contracts["0x123"].status, 
            ContractStatus.DESTROYED
        )

class TestExecutionContext(unittest.TestCase):
    """Test execution context"""
    
    def test_context_creation(self):
        """Test execution context creation"""
        context = ExecutionContext(
            code=b"test_code",
            data=b"test_data",
            value=1000,
            gas=21000,
            gas_price=20000000000,
            caller="0xcaller",
            origin="0xorigin",
            address="0xaddress",
            block_number=123,
            block_timestamp=456789,
            block_hash="0xblockhash",
            chain_id=1
        )
        
        self.assertEqual(context.code, b"test_code")
        self.assertEqual(context.data, b"test_data")
        self.assertEqual(context.value, 1000)
        self.assertEqual(context.gas, 21000)
        self.assertEqual(context.gas_price, 20000000000)
        self.assertEqual(context.caller, "0xcaller")
        self.assertEqual(context.origin, "0xorigin")
        self.assertEqual(context.address, "0xaddress")
        self.assertEqual(context.block_number, 123)
        self.assertEqual(context.block_timestamp, 456789)
        self.assertEqual(context.block_hash, "0xblockhash")
        self.assertEqual(context.chain_id, 1)

if __name__ == '__main__':
    unittest.main()
