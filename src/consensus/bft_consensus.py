"""
Byzantine Fault Tolerant (BFT) Consensus Implementation

This module implements a BFT consensus mechanism that works in conjunction with PoS
to provide finality and prevent double-spending attacks.
"""

import hashlib
import time
from typing import List, Dict, Optional, Set
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict

class VoteType(Enum):
    PREVOTE = "prevote"
    PRECOMMIT = "precommit"

@dataclass
class Vote:
    """Represents a vote in the BFT consensus"""
    validator: str
    vote_type: VoteType
    block_hash: str
    height: int
    round: int
    signature: str
    timestamp: float

@dataclass
class Proposal:
    """Represents a block proposal in BFT consensus"""
    proposer: str
    block_hash: str
    height: int
    round: int
    timestamp: float
    signature: str

class BFTConsensus:
    """BFT consensus implementation for finality"""
    
    def __init__(self, total_validators: int):
        self.total_validators = total_validators
        self.required_votes = (2 * total_validators // 3) + 1  # 2/3 + 1
        self.current_height = 0
        self.current_round = 0
        self.votes: Dict[str, List[Vote]] = defaultdict(list)
        self.proposals: Dict[str, Proposal] = {}
        self.locked_value: Optional[str] = None
        self.valid_value: Optional[str] = None
        self.locked_round = -1
        self.valid_round = -1
        
    def propose_block(self, proposer: str, block_hash: str, height: int, round: int) -> Proposal:
        """Create a new block proposal"""
        proposal = Proposal(
            proposer=proposer,
            block_hash=block_hash,
            height=height,
            round=round,
            timestamp=time.time(),
            signature=""  # Will be signed by proposer
        )
        
        proposal_key = f"{height}_{round}_{block_hash}"
        self.proposals[proposal_key] = proposal
        return proposal
    
    def cast_vote(self, validator: str, vote_type: VoteType, block_hash: str, 
                  height: int, round: int) -> Vote:
        """Cast a vote for a block proposal"""
        vote = Vote(
            validator=validator,
            vote_type=vote_type,
            block_hash=block_hash,
            height=height,
            round=round,
            signature="",  # Will be signed by validator
            timestamp=time.time()
        )
        
        vote_key = f"{height}_{round}_{vote_type.value}"
        self.votes[vote_key].append(vote)
        return vote
    
    def count_votes(self, block_hash: str, height: int, round: int, vote_type: VoteType) -> int:
        """Count votes for a specific block at a given height and round"""
        vote_key = f"{height}_{round}_{vote_type.value}"
        votes = self.votes.get(vote_key, [])
        
        return sum(1 for vote in votes if vote.block_hash == block_hash)
    
    def has_quorum(self, block_hash: str, height: int, round: int, vote_type: VoteType) -> bool:
        """Check if there's a quorum of votes for a block"""
        vote_count = self.count_votes(block_hash, height, round, vote_type)
        return vote_count >= self.required_votes
    
    def get_majority_vote(self, height: int, round: int, vote_type: VoteType) -> Optional[str]:
        """Get the block hash that received majority votes"""
        vote_key = f"{height}_{round}_{vote_type.value}"
        votes = self.votes.get(vote_key, [])
        
        if not votes:
            return None
            
        # Count votes per block hash
        vote_counts = defaultdict(int)
        for vote in votes:
            vote_counts[vote.block_hash] += 1
            
        # Find the block with majority votes
        for block_hash, count in vote_counts.items():
            if count >= self.required_votes:
                return block_hash
                
        return None
    
    def can_propose(self, proposer: str, height: int, round: int) -> bool:
        """Check if a validator can propose in the current round"""
        # Simple round-robin proposer selection
        proposer_index = hash(proposer) % self.total_validators
        round_proposer = (height + round) % self.total_validators
        return proposer_index == round_proposer
    
    def should_prevote(self, validator: str, height: int, round: int) -> Optional[str]:
        """Determine what to prevote for"""
        # If we have a valid value from a previous round, prevote for it
        if self.valid_round >= 0 and self.valid_value:
            return self.valid_value
            
        # If we have a locked value and it's still valid, prevote for it
        if self.locked_round >= 0 and self.locked_value:
            return self.locked_value
            
        # Otherwise, prevote for the current proposal if it exists
        proposal_key = f"{height}_{round}"
        for key, proposal in self.proposals.items():
            if key.startswith(proposal_key):
                return proposal.block_hash
                
        return None
    
    def should_precommit(self, validator: str, height: int, round: int) -> Optional[str]:
        """Determine what to precommit for"""
        # Check if we have a quorum of prevotes for any block
        majority_block = self.get_majority_vote(height, round, VoteType.PREVOTE)
        
        if majority_block:
            # Update locked value and round
            self.locked_value = majority_block
            self.locked_round = round
            
            # Update valid value and round
            self.valid_value = majority_block
            self.valid_round = round
            
            return majority_block
            
        return None
    
    def is_block_finalized(self, block_hash: str, height: int) -> bool:
        """Check if a block is finalized (has quorum of precommits)"""
        # Check all rounds for this height
        for round_num in range(self.current_round + 1):
            if self.has_quorum(block_hash, height, round_num, VoteType.PRECOMMIT):
                return True
        return False
    
    def get_finalized_blocks(self, height: int) -> List[str]:
        """Get all finalized blocks at a given height"""
        finalized = []
        
        for round_num in range(self.current_round + 1):
            vote_key = f"{height}_{round_num}_{VoteType.PRECOMMIT.value}"
            votes = self.votes.get(vote_key, [])
            
            # Count votes per block
            vote_counts = defaultdict(int)
            for vote in votes:
                vote_counts[vote.block_hash] += 1
                
            # Find finalized blocks
            for block_hash, count in vote_counts.items():
                if count >= self.required_votes and block_hash not in finalized:
                    finalized.append(block_hash)
                    
        return finalized
    
    def advance_round(self):
        """Advance to the next round"""
        self.current_round += 1
    
    def advance_height(self):
        """Advance to the next height"""
        self.current_height += 1
        self.current_round = 0
        self.locked_value = None
        self.valid_value = None
        self.locked_round = -1
        self.valid_round = -1
    
    def get_consensus_state(self) -> Dict:
        """Get current BFT consensus state"""
        return {
            "current_height": self.current_height,
            "current_round": self.current_round,
            "required_votes": self.required_votes,
            "total_validators": self.total_validators,
            "locked_value": self.locked_value,
            "valid_value": self.valid_value,
            "locked_round": self.locked_round,
            "valid_round": self.valid_round
        }
    
    def cleanup_old_data(self, keep_heights: int = 10):
        """Clean up old consensus data to prevent memory leaks"""
        current_height = self.current_height
        heights_to_remove = []
        
        for vote_key in list(self.votes.keys()):
            parts = vote_key.split('_')
            if len(parts) >= 2:
                height = int(parts[0])
                if height < current_height - keep_heights:
                    heights_to_remove.append(vote_key)
        
        for key in heights_to_remove:
            del self.votes[key]
            
        # Clean up old proposals
        proposals_to_remove = []
        for proposal_key, proposal in self.proposals.items():
            if proposal.height < current_height - keep_heights:
                proposals_to_remove.append(proposal_key)
                
        for key in proposals_to_remove:
            del self.proposals[key]
