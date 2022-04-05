"""
Hybrid PoS + BFT Consensus Implementation

This module combines Proof of Stake (PoS) and Byzantine Fault Tolerant (BFT) consensus
to provide both efficiency and finality for the L1 blockchain.
"""

import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from .pos_consensus import PoSConsensus, Validator, Block
from .bft_consensus import BFTConsensus, VoteType, Proposal

@dataclass
class ConsensusConfig:
    """Configuration for hybrid consensus"""
    block_time: float = 2.0
    finality_rounds: int = 3
    max_validators: int = 100
    min_stake: int = 1000000
    slashing_penalty: float = 0.05

class HybridConsensus:
    """Hybrid PoS + BFT consensus implementation"""
    
    def __init__(self, config: ConsensusConfig):
        self.config = config
        self.pos_consensus = PoSConsensus(
            min_stake=config.min_stake,
            block_time=config.block_time
        )
        self.bft_consensus = BFTConsensus(config.max_validators)
        self.current_epoch = 0
        self.epoch_blocks = []
        self.finalized_blocks = []
        
    def register_validator(self, address: str, public_key: str, stake_amount: int, 
                          commission_rate: float = 0.1) -> bool:
        """Register a new validator in both PoS and BFT systems"""
        return self.pos_consensus.register_validator(
            address, public_key, stake_amount, commission_rate
        )
    
    def delegate_stake(self, delegator: str, validator_address: str, amount: int) -> bool:
        """Delegate stake to a validator"""
        return self.pos_consensus.delegate_stake(delegator, validator_address, amount)
    
    def start_consensus_round(self) -> Optional[Tuple[Block, Proposal]]:
        """Start a new consensus round"""
        # Select proposer using PoS
        proposer = self.pos_consensus.select_proposer()
        if not proposer:
            return None
            
        # Get pending transactions
        transactions = self._get_pending_transactions()
        
        # Propose block using PoS
        block = self.pos_consensus.propose_block(proposer, transactions)
        if not block:
            return None
            
        # Create BFT proposal
        proposal = self.bft_consensus.propose_block(
            proposer, block.hash, block.height, self.bft_consensus.current_round
        )
        
        return block, proposal
    
    def process_vote(self, validator: str, vote_type: VoteType, block_hash: str, 
                    height: int, round: int) -> bool:
        """Process a vote in the consensus"""
        # Cast vote in BFT system
        vote = self.bft_consensus.cast_vote(validator, vote_type, block_hash, height, round)
        
        # Check if we have quorum for finality
        if vote_type == VoteType.PRECOMMIT:
            if self.bft_consensus.has_quorum(block_hash, height, round, vote_type):
                return self._finalize_block(block_hash, height)
                
        return True
    
    def _finalize_block(self, block_hash: str, height: int) -> bool:
        """Finalize a block that has achieved BFT consensus"""
        # Find the block in our current epoch
        block = None
        for b in self.epoch_blocks:
            if b.hash == block_hash and b.height == height:
                block = b
                break
                
        if not block:
            return False
            
        # Finalize in PoS system
        if not self.pos_consensus.finalize_block(block):
            return False
            
        # Add to finalized blocks
        self.finalized_blocks.append(block)
        
        # Update BFT consensus state
        self.bft_consensus.advance_height()
        
        # Check if we should start a new epoch
        if len(self.epoch_blocks) >= self.config.finality_rounds:
            self._start_new_epoch()
            
        return True
    
    def _start_new_epoch(self):
        """Start a new consensus epoch"""
        self.current_epoch += 1
        self.epoch_blocks = []
        
        # Update validator set based on stake changes
        self._update_validator_set()
        
        # Clean up old BFT data
        self.bft_consensus.cleanup_old_data()
    
    def _update_validator_set(self):
        """Update the validator set based on current stakes"""
        validators = self.pos_consensus.get_validator_set()
        
        # Sort by stake amount and select top validators
        sorted_validators = sorted(validators, key=lambda v: v.stake_amount, reverse=True)
        top_validators = sorted_validators[:self.config.max_validators]
        
        # Update BFT consensus with new validator set
        self.bft_consensus.total_validators = len(top_validators)
        self.bft_consensus.required_votes = (2 * len(top_validators) // 3) + 1
    
    def _get_pending_transactions(self) -> List[Dict]:
        """Get pending transactions from the mempool"""
        # This would typically interface with a transaction pool
        # For now, return empty list
        return []
    
    def validate_transaction(self, transaction: Dict) -> bool:
        """Validate a transaction before including it in a block"""
        # Basic transaction validation
        required_fields = ['from', 'to', 'amount', 'nonce', 'signature']
        
        for field in required_fields:
            if field not in transaction:
                return False
                
        # Validate signature (simplified)
        if not self._verify_signature(transaction):
            return False
            
        # Check nonce and balance (simplified)
        if not self._check_account_state(transaction):
            return False
            
        return True
    
    def _verify_signature(self, transaction: Dict) -> bool:
        """Verify transaction signature"""
        # Simplified signature verification
        # In a real implementation, this would use cryptographic verification
        return len(transaction.get('signature', '')) > 0
    
    def _check_account_state(self, transaction: Dict) -> bool:
        """Check if the transaction is valid given current account state"""
        # Simplified account state checking
        # In a real implementation, this would check balances, nonces, etc.
        return True
    
    def get_consensus_state(self) -> Dict:
        """Get current consensus state"""
        pos_state = self.pos_consensus.get_consensus_state()
        bft_state = self.bft_consensus.get_consensus_state()
        
        return {
            "epoch": self.current_epoch,
            "pos": pos_state,
            "bft": bft_state,
            "finalized_blocks": len(self.finalized_blocks),
            "epoch_blocks": len(self.epoch_blocks)
        }
    
    def get_finalized_blocks(self) -> List[Block]:
        """Get all finalized blocks"""
        return self.finalized_blocks.copy()
    
    def get_validator_performance(self) -> Dict[str, Dict]:
        """Get validator performance metrics"""
        performance = {}
        
        for address, validator in self.pos_consensus.validators.items():
            performance[address] = {
                "stake_amount": validator.stake_amount,
                "status": validator.status.value,
                "total_rewards": validator.total_rewards,
                "delegations_count": len(validator.delegations),
                "last_heartbeat": validator.last_heartbeat
            }
            
        return performance
    
    def slash_validator(self, validator_address: str, reason: str) -> bool:
        """Slash a validator for misbehavior"""
        return self.pos_consensus.slash_validator(validator_address, reason)
    
    def distribute_rewards(self, block: Block) -> Dict[str, int]:
        """Distribute rewards for block production"""
        rewards = {}
        
        # Calculate total rewards for this block
        base_reward = 1000  # Base reward per block
        validator = self.pos_consensus.validators.get(block.validator)
        
        if validator:
            # Validator gets commission
            commission = int(base_reward * validator.commission_rate)
            validator_reward = base_reward - commission
            validator.total_rewards += validator_reward
            rewards[block.validator] = validator_reward
            
            # Distribute commission to delegators
            total_delegations = sum(validator.delegations.values())
            if total_delegations > 0:
                for delegator, stake in validator.delegations.items():
                    delegator_share = (stake / total_delegations) * commission
                    rewards[delegator] = int(delegator_share)
                    
        return rewards
    
    def handle_byzantine_behavior(self, validator_address: str, evidence: Dict) -> bool:
        """Handle detected byzantine behavior"""
        # Analyze evidence and determine slashing amount
        slashing_percentage = 0.05  # Default 5%
        
        if evidence.get('double_sign', False):
            slashing_percentage = 0.1  # 10% for double signing
        elif evidence.get('liveness_failure', False):
            slashing_percentage = 0.02  # 2% for liveness failure
            
        # Apply slashing
        return self.slash_validator(validator_address, str(evidence))
    
    def get_network_health(self) -> Dict:
        """Get overall network health metrics"""
        validators = self.pos_consensus.get_validator_set()
        total_stake = sum(v.stake_amount for v in validators)
        
        return {
            "active_validators": len(validators),
            "total_stake": total_stake,
            "average_stake": total_stake / len(validators) if validators else 0,
            "consensus_participation": self._calculate_participation_rate(),
            "finality_rate": self._calculate_finality_rate(),
            "network_uptime": self._calculate_network_uptime()
        }
    
    def _calculate_participation_rate(self) -> float:
        """Calculate validator participation rate"""
        # Simplified calculation
        return 0.95  # 95% participation rate
    
    def _calculate_finality_rate(self) -> float:
        """Calculate block finality rate"""
        # Simplified calculation
        return 0.99  # 99% finality rate
    
    def _calculate_network_uptime(self) -> float:
        """Calculate network uptime percentage"""
        # Simplified calculation
        return 0.999  # 99.9% uptime
