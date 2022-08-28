"""
Unit tests for consensus module
"""

import unittest
import time
from src.consensus import PoSConsensus, BFTConsensus, HybridConsensus, ConsensusConfig, ValidatorStatus

class TestPoSConsensus(unittest.TestCase):
    """Test PoS consensus mechanism"""
    
    def setUp(self):
        self.consensus = PoSConsensus(min_stake=1000000, block_time=2.0)
    
    def test_validator_registration(self):
        """Test validator registration"""
        # Register validators
        self.assertTrue(self.consensus.register_validator(
            "validator1", "pubkey1", 2000000, 0.1
        ))
        self.assertTrue(self.consensus.register_validator(
            "validator2", "pubkey2", 1500000, 0.15
        ))
        
        # Test insufficient stake
        self.assertFalse(self.consensus.register_validator(
            "validator3", "pubkey3", 500000, 0.1
        ))
        
        # Check validator count
        self.assertEqual(len(self.consensus.validators), 2)
    
    def test_delegation(self):
        """Test stake delegation"""
        # Register validator
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        
        # Delegate stake
        self.assertTrue(self.consensus.delegate_stake("delegator1", "validator1", 500000))
        
        # Check delegation
        validator = self.consensus.validators["validator1"]
        self.assertEqual(validator.stake_amount, 2500000)
        self.assertEqual(validator.delegations["delegator1"], 500000)
    
    def test_proposer_selection(self):
        """Test proposer selection"""
        # Register validators with different stakes
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        self.consensus.register_validator("validator2", "pubkey2", 1000000, 0.1)
        
        # Select proposer multiple times
        proposers = []
        for _ in range(100):
            proposer = self.consensus.select_proposer()
            self.assertIsNotNone(proposer)
            proposers.append(proposer)
        
        # Check that both validators can be selected
        self.assertIn("validator1", proposers)
        self.assertIn("validator2", proposers)
    
    def test_block_proposal(self):
        """Test block proposal"""
        # Register validator
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        
        # Propose block
        transactions = [{"from": "addr1", "to": "addr2", "amount": 100}]
        block = self.consensus.propose_block("validator1", transactions)
        
        self.assertIsNotNone(block)
        self.assertEqual(block.height, 1)
        self.assertEqual(block.validator, "validator1")
        self.assertEqual(block.transactions, transactions)
    
    def test_block_validation(self):
        """Test block validation"""
        # Register validator
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        
        # Create valid block
        transactions = [{"from": "addr1", "to": "addr2", "amount": 100}]
        block = self.consensus.propose_block("validator1", transactions)
        
        # Validate block
        self.assertTrue(self.consensus.validate_block(block))
        
        # Create invalid block
        invalid_block = block
        invalid_block.height = 999  # Wrong height
        
        self.assertFalse(self.consensus.validate_block(invalid_block))
    
    def test_block_finalization(self):
        """Test block finalization"""
        # Register validator
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        
        # Create and finalize block
        transactions = [{"from": "addr1", "to": "addr2", "amount": 100}]
        block = self.consensus.propose_block("validator1", transactions)
        
        self.assertTrue(self.consensus.finalize_block(block))
        self.assertEqual(self.consensus.current_height, 1)
        self.assertEqual(len(self.consensus.blocks), 1)
    
    def test_slashing(self):
        """Test validator slashing"""
        # Register validator
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        original_stake = self.consensus.validators["validator1"].stake_amount
        
        # Slash validator
        self.assertTrue(self.consensus.slash_validator("validator1", "double_sign"))
        
        # Check slashing
        validator = self.consensus.validators["validator1"]
        self.assertLess(validator.stake_amount, original_stake)
        self.assertEqual(validator.status, ValidatorStatus.JAILED)

class TestBFTConsensus(unittest.TestCase):
    """Test BFT consensus mechanism"""
    
    def setUp(self):
        self.consensus = BFTConsensus(total_validators=4)
    
    def test_vote_casting(self):
        """Test vote casting"""
        vote = self.consensus.cast_vote("validator1", "prevote", "block_hash", 1, 0)
        
        self.assertIsNotNone(vote)
        self.assertEqual(vote.validator, "validator1")
        self.assertEqual(vote.block_hash, "block_hash")
        self.assertEqual(vote.height, 1)
        self.assertEqual(vote.round, 0)
    
    def test_quorum_detection(self):
        """Test quorum detection"""
        # Cast votes for same block
        for i in range(3):  # 3 out of 4 validators
            self.consensus.cast_vote(f"validator{i}", "prevote", "block_hash", 1, 0)
        
        # Check quorum
        self.assertTrue(self.consensus.has_quorum("block_hash", 1, 0, "prevote"))
        
        # Cast vote for different block
        self.consensus.cast_vote("validator3", "prevote", "other_hash", 1, 0)
        
        # Check no quorum for other block
        self.assertFalse(self.consensus.has_quorum("other_hash", 1, 0, "prevote"))
    
    def test_majority_vote(self):
        """Test majority vote detection"""
        # Cast votes
        self.consensus.cast_vote("validator1", "prevote", "block_hash", 1, 0)
        self.consensus.cast_vote("validator2", "prevote", "block_hash", 1, 0)
        self.consensus.cast_vote("validator3", "prevote", "other_hash", 1, 0)
        
        # Get majority vote
        majority = self.consensus.get_majority_vote(1, 0, "prevote")
        self.assertEqual(majority, "block_hash")
    
    def test_block_finalization(self):
        """Test block finalization"""
        # Cast precommits for block
        for i in range(3):
            self.consensus.cast_vote(f"validator{i}", "precommit", "block_hash", 1, 0)
        
        # Check finalization
        self.assertTrue(self.consensus.is_block_finalized("block_hash", 1))
        
        # Check finalized blocks
        finalized = self.consensus.get_finalized_blocks(1)
        self.assertIn("block_hash", finalized)

class TestHybridConsensus(unittest.TestCase):
    """Test hybrid PoS + BFT consensus"""
    
    def setUp(self):
        config = ConsensusConfig(
            block_time=2.0,
            finality_rounds=3,
            max_validators=10,
            min_stake=1000000
        )
        self.consensus = HybridConsensus(config)
    
    def test_validator_registration(self):
        """Test validator registration in hybrid consensus"""
        self.assertTrue(self.consensus.register_validator(
            "validator1", "pubkey1", 2000000, 0.1
        ))
        
        # Check validator in both PoS and BFT
        self.assertIn("validator1", self.consensus.pos_consensus.validators)
        self.assertEqual(self.consensus.bft_consensus.total_validators, 1)
    
    def test_consensus_round(self):
        """Test consensus round"""
        # Register validator
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        
        # Start consensus round
        result = self.consensus.start_consensus_round()
        
        self.assertIsNotNone(result)
        block, proposal = result
        self.assertIsNotNone(block)
        self.assertIsNotNone(proposal)
    
    def test_vote_processing(self):
        """Test vote processing"""
        # Register validator
        self.consensus.register_validator("validator1", "pubkey1", 2000000, 0.1)
        
        # Process vote
        success = self.consensus.process_vote("validator1", "prevote", "block_hash", 1, 0)
        self.assertTrue(success)
    
    def test_consensus_state(self):
        """Test consensus state"""
        state = self.consensus.get_consensus_state()
        
        self.assertIn("epoch", state)
        self.assertIn("pos", state)
        self.assertIn("bft", state)
        self.assertIn("finalized_blocks", state)

if __name__ == '__main__':
    unittest.main()
