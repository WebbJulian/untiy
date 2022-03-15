"""
Proof of Stake (PoS) Consensus Mechanism Implementation

This module implements a high-performance PoS consensus mechanism for the L1 blockchain.
It includes validator selection, block proposal, and consensus voting mechanisms.
"""

import hashlib
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import random

class ValidatorStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    JAILED = "jailed"
    UNBONDING = "unbonding"

@dataclass
class Validator:
    """Represents a validator in the PoS system"""
    address: str
    public_key: str
    stake_amount: int
    commission_rate: float
    status: ValidatorStatus
    last_heartbeat: float
    total_rewards: int = 0
    delegations: Dict[str, int] = None
    
    def __post_init__(self):
        if self.delegations is None:
            self.delegations = {}

@dataclass
class Block:
    """Represents a block in the blockchain"""
    height: int
    timestamp: float
    prev_hash: str
    transactions: List[Dict]
    validator: str
    signature: str
    hash: str = ""
    
    def calculate_hash(self) -> str:
        """Calculate the block hash"""
        block_data = f"{self.height}{self.timestamp}{self.prev_hash}{self.validator}"
        return hashlib.sha256(block_data.encode()).hexdigest()

class PoSConsensus:
    """Main PoS consensus implementation"""
    
    def __init__(self, min_stake: int = 1000000, block_time: float = 2.0):
        self.min_stake = min_stake
        self.block_time = block_time
        self.validators: Dict[str, Validator] = {}
        self.current_height = 0
        self.blocks: List[Block] = []
        self.slashing_penalty = 0.05  # 5% slashing penalty
        
    def register_validator(self, address: str, public_key: str, stake_amount: int, 
                          commission_rate: float = 0.1) -> bool:
        """Register a new validator"""
        if stake_amount < self.min_stake:
            return False
            
        validator = Validator(
            address=address,
            public_key=public_key,
            stake_amount=stake_amount,
            commission_rate=commission_rate,
            status=ValidatorStatus.ACTIVE,
            last_heartbeat=time.time()
        )
        
        self.validators[address] = validator
        return True
    
    def delegate_stake(self, delegator: str, validator_address: str, amount: int) -> bool:
        """Delegate stake to a validator"""
        if validator_address not in self.validators:
            return False
            
        validator = self.validators[validator_address]
        if validator.status != ValidatorStatus.ACTIVE:
            return False
            
        validator.delegations[delegator] = validator.delegations.get(delegator, 0) + amount
        validator.stake_amount += amount
        return True
    
    def select_proposer(self) -> Optional[str]:
        """Select the next block proposer based on stake weight"""
        active_validators = [
            v for v in self.validators.values() 
            if v.status == ValidatorStatus.ACTIVE
        ]
        
        if not active_validators:
            return None
            
        total_stake = sum(v.stake_amount for v in active_validators)
        if total_stake == 0:
            return None
            
        # Weighted random selection based on stake
        random_value = random.random() * total_stake
        current_weight = 0
        
        for validator in active_validators:
            current_weight += validator.stake_amount
            if random_value <= current_weight:
                return validator.address
                
        return active_validators[-1].address
    
    def propose_block(self, proposer: str, transactions: List[Dict]) -> Optional[Block]:
        """Propose a new block"""
        if proposer not in self.validators:
            return None
            
        validator = self.validators[proposer]
        if validator.status != ValidatorStatus.ACTIVE:
            return None
            
        prev_hash = self.blocks[-1].hash if self.blocks else "0"
        
        block = Block(
            height=self.current_height + 1,
            timestamp=time.time(),
            prev_hash=prev_hash,
            transactions=transactions,
            validator=proposer,
            signature=""  # Will be signed by validator
        )
        
        block.hash = block.calculate_hash()
        return block
    
    def validate_block(self, block: Block) -> bool:
        """Validate a proposed block"""
        # Check block structure
        if block.height != self.current_height + 1:
            return False
            
        if block.prev_hash != (self.blocks[-1].hash if self.blocks else "0"):
            return False
            
        # Check proposer is valid
        if block.validator not in self.validators:
            return False
            
        validator = self.validators[block.validator]
        if validator.status != ValidatorStatus.ACTIVE:
            return False
            
        # Verify block hash
        if block.hash != block.calculate_hash():
            return False
            
        return True
    
    def finalize_block(self, block: Block) -> bool:
        """Finalize a validated block"""
        if not self.validate_block(block):
            return False
            
        self.blocks.append(block)
        self.current_height = block.height
        
        # Update validator heartbeat
        if block.validator in self.validators:
            self.validators[block.validator].last_heartbeat = time.time()
            
        return True
    
    def slash_validator(self, validator_address: str, reason: str) -> bool:
        """Slash a validator for misbehavior"""
        if validator_address not in self.validators:
            return False
            
        validator = self.validators[validator_address]
        slashed_amount = int(validator.stake_amount * self.slashing_penalty)
        
        validator.stake_amount -= slashed_amount
        validator.status = ValidatorStatus.JAILED
        
        # Distribute slashed tokens to other validators
        self._distribute_slashed_tokens(slashed_amount)
        
        return True
    
    def _distribute_slashed_tokens(self, amount: int):
        """Distribute slashed tokens to active validators"""
        active_validators = [
            v for v in self.validators.values() 
            if v.status == ValidatorStatus.ACTIVE
        ]
        
        if not active_validators:
            return
            
        total_stake = sum(v.stake_amount for v in active_validators)
        if total_stake == 0:
            return
            
        for validator in active_validators:
            share = (validator.stake_amount / total_stake) * amount
            validator.stake_amount += int(share)
    
    def get_validator_set(self) -> List[Validator]:
        """Get the current active validator set"""
        return [v for v in self.validators.values() if v.status == ValidatorStatus.ACTIVE]
    
    def get_consensus_state(self) -> Dict:
        """Get current consensus state"""
        return {
            "current_height": self.current_height,
            "active_validators": len(self.get_validator_set()),
            "total_stake": sum(v.stake_amount for v in self.validators.values()),
            "block_time": self.block_time
        }
