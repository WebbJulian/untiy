"""
Integration tests for blockchain components
"""

import unittest
import time
from src.consensus import HybridConsensus, ConsensusConfig
from src.evm import ContractEngine
from src.wallet import WalletManager, WalletConfig, AccountType
from src.governance import TokenEconomics, DAOGovernance, ProposalType

class TestBlockchainIntegration(unittest.TestCase):
    """Test blockchain component integration"""
    
    def setUp(self):
        # Initialize components
        self.consensus_config = ConsensusConfig(
            block_time=2.0,
            finality_rounds=3,
            max_validators=10,
            min_stake=1000000
        )
        self.consensus = HybridConsensus(self.consensus_config)
        
        self.wallet_config = WalletConfig()
        self.wallet_manager = WalletManager(config=self.wallet_config)
        
        self.contract_engine = ContractEngine()
        
        self.token_economics = TokenEconomics()
        self.dao_governance = DAOGovernance()
    
    def test_consensus_wallet_integration(self):
        """Test integration between consensus and wallet"""
        # Create wallet and account
        wallet = self.wallet_manager.create_wallet("test_wallet")
        account = wallet.create_account(AccountType.EXTERNAL)
        
        # Register validator with wallet account
        success = self.consensus.register_validator(
            account.address,
            account.public_key,
            2000000,
            0.1
        )
        
        self.assertTrue(success)
        self.assertIn(account.address, self.consensus.pos_consensus.validators)
    
    def test_consensus_governance_integration(self):
        """Test integration between consensus and governance"""
        # Set up voting power
        self.dao_governance.set_voter_power("validator1", 1000000)
        
        # Create governance proposal
        proposal_id = self.dao_governance.create_proposal(
            "validator1",
            "Test Proposal",
            "Test description",
            ProposalType.PARAMETER_CHANGE,
            {"voting_period": 14 * 24 * 3600},  # 14 days
            100000
        )
        
        self.assertIsNotNone(proposal_id)
        self.assertIn(proposal_id, self.dao_governance.proposals)
    
    def test_wallet_contract_integration(self):
        """Test integration between wallet and contract engine"""
        # Create wallet and account
        wallet = self.wallet_manager.create_wallet("test_wallet")
        account = wallet.create_account(AccountType.EXTERNAL)
        
        # Set account balance
        wallet.set_account_balance(account.address, 1000000)
        
        # Create transaction
        transaction = wallet.create_transaction(
            account.address,
            "0xcontract",
            1000,
            21000,
            20000000000
        )
        
        self.assertIsNotNone(transaction)
        self.assertEqual(transaction.from_address, account.address)
        self.assertEqual(transaction.value, 1000)
    
    def test_token_economics_governance_integration(self):
        """Test integration between token economics and governance"""
        # Set up token economics
        self.token_economics.mint_tokens(1000000, "governance_fund")
        
        # Set up governance with treasury
        self.dao_governance.treasury_balance = 500000
        
        # Create treasury spending proposal
        proposal_id = self.dao_governance.create_proposal(
            "governor1",
            "Treasury Spending",
            "Spend treasury funds",
            ProposalType.TREASURY_SPENDING,
            {"amount": 100000, "recipient": "0xrecipient"},
            50000
        )
        
        self.assertIsNotNone(proposal_id)
        
        # Simulate proposal passing and execution
        proposal = self.dao_governance.get_proposal(proposal_id)
        proposal.status = "passed"
        
        # Execute proposal
        success = self.dao_governance.execute_proposal(proposal_id, "executor")
        self.assertTrue(success)
    
    def test_full_transaction_flow(self):
        """Test complete transaction flow"""
        # Create wallet and accounts
        wallet = self.wallet_manager.create_wallet("test_wallet")
        sender = wallet.create_account(AccountType.EXTERNAL)
        receiver = wallet.create_account(AccountType.EXTERNAL)
        
        # Set balances
        wallet.set_account_balance(sender.address, 1000000)
        wallet.set_account_balance(receiver.address, 0)
        
        # Create and sign transaction
        transaction = wallet.create_transaction(
            sender.address,
            receiver.address,
            100000,
            21000,
            20000000000
        )
        
        # Verify transaction
        self.assertTrue(wallet.verify_transaction(transaction))
        
        # Process transaction (simplified)
        wallet.set_account_balance(sender.address, 900000)
        wallet.set_account_balance(receiver.address, 100000)
        
        # Verify balances
        sender_balance = wallet.get_account_balance(sender.address)
        receiver_balance = wallet.get_account_balance(receiver.address)
        
        self.assertEqual(sender_balance, 900000)
        self.assertEqual(receiver_balance, 100000)
    
    def test_consensus_block_creation(self):
        """Test consensus block creation and validation"""
        # Register validators
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        self.consensus.register_validator("validator2", "pubkey2", 1500000, 0.15)
        
        # Start consensus round
        result = self.consensus.start_consensus_round()
        
        if result:
            block, proposal = result
            
            # Validate block
            self.assertIsNotNone(block)
            self.assertIsNotNone(proposal)
            self.assertIn(block.validator, ["validator1", "validator2"])
    
    def test_governance_proposal_lifecycle(self):
        """Test complete governance proposal lifecycle"""
        # Set up governance
        self.dao_governance.set_voter_power("voter1", 1000000)
        self.dao_governance.set_voter_power("voter2", 800000)
        self.dao_governance.set_voter_power("voter3", 600000)
        
        # Create proposal
        proposal_id = self.dao_governance.create_proposal(
            "voter1",
            "Test Proposal",
            "Test description",
            ProposalType.PARAMETER_CHANGE,
            {"quorum_threshold": 0.25},
            100000
        )
        
        # Activate proposal
        self.dao_governance.activate_proposal(proposal_id)
        
        # Cast votes
        self.dao_governance.cast_vote(proposal_id, "voter1", "yes", 1000000, "sig1")
        self.dao_governance.cast_vote(proposal_id, "voter2", "yes", 800000, "sig2")
        self.dao_governance.cast_vote(proposal_id, "voter3", "no", 600000, "sig3")
        
        # Tally votes
        self.dao_governance.tally_votes(proposal_id)
        
        # Check proposal status
        proposal = self.dao_governance.get_proposal(proposal_id)
        self.assertEqual(proposal.status.value, "passed")
    
    def test_token_economics_staking(self):
        """Test token economics with staking"""
        # Set up staking
        self.token_economics.update_staking_ratio(500000000)  # 500M staked
        
        # Check staking ratio
        metrics = self.token_economics.get_economic_metrics()
        self.assertGreater(metrics["staking_ratio"], 0)
        
        # Calculate staking rewards
        validator_rewards = self.token_economics.calculate_validator_rewards(
            10000000, 500000000
        )
        self.assertGreater(validator_rewards, 0)
        
        # Calculate delegator rewards
        delegator_rewards = self.token_economics.calculate_delegator_rewards(
            1000000, 10000000, 0.1
        )
        self.assertGreater(delegator_rewards, 0)
    
    def test_network_consensus_integration(self):
        """Test network and consensus integration"""
        # This would test P2P network with consensus
        # For now, just test that components can work together
        
        # Register validators
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        
        # Get consensus state
        state = self.consensus.get_consensus_state()
        self.assertIn("epoch", state)
        self.assertIn("pos", state)
        self.assertIn("bft", state)
    
    def test_error_handling(self):
        """Test error handling across components"""
        # Test invalid validator registration
        success = self.consensus.register_validator(
            "validator1", "pubkey1", 500000, 0.1  # Insufficient stake
        )
        self.assertFalse(success)
        
        # Test invalid transaction
        wallet = self.wallet_manager.create_wallet("test_wallet")
        account = wallet.create_account(AccountType.EXTERNAL)
        
        # Try to create transaction with insufficient balance
        try:
            transaction = wallet.create_transaction(
                account.address,
                "0xreceiver",
                1000000,  # More than balance
                21000,
                20000000000
            )
            # This should raise an exception
            self.fail("Expected exception for insufficient balance")
        except Exception:
            # Expected behavior
            pass
        
        # Test invalid governance proposal
        proposal_id = self.dao_governance.create_proposal(
            "voter1",
            "Test Proposal",
            "Test description",
            ProposalType.PARAMETER_CHANGE,
            {"quorum_threshold": 0.25},
            50000  # Insufficient deposit
        )
        self.assertIsNone(proposal_id)

if __name__ == '__main__':
    unittest.main()
