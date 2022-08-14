"""
DAO Governance Implementation

This module implements decentralized autonomous organization (DAO) governance
for the L1 blockchain, enabling community-driven decision making.
"""

import time
import hashlib
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass
from enum import Enum

class ProposalStatus(Enum):
    PENDING = "pending"
    ACTIVE = "active"
    PASSED = "passed"
    REJECTED = "rejected"
    EXECUTED = "executed"
    EXPIRED = "expired"

class ProposalType(Enum):
    PARAMETER_CHANGE = "parameter_change"
    PROTOCOL_UPGRADE = "protocol_upgrade"
    TREASURY_SPENDING = "treasury_spending"
    VALIDATOR_SLASHING = "validator_slashing"
    EMERGENCY_PAUSE = "emergency_pause"

class VoteOption(Enum):
    YES = "yes"
    NO = "no"
    ABSTAIN = "abstain"

@dataclass
class Proposal:
    """Governance proposal"""
    id: str
    proposer: str
    title: str
    description: str
    proposal_type: ProposalType
    parameters: Dict[str, any]
    start_time: float
    end_time: float
    status: ProposalStatus
    total_votes: int = 0
    yes_votes: int = 0
    no_votes: int = 0
    abstain_votes: int = 0
    execution_time: Optional[float] = None
    execution_tx: Optional[str] = None

@dataclass
class Vote:
    """Governance vote"""
    proposal_id: str
    voter: str
    option: VoteOption
    voting_power: int
    timestamp: float
    signature: str

@dataclass
class GovernanceParams:
    """Governance parameters"""
    proposal_deposit: int  # Required deposit to create proposal
    voting_period: int  # Voting period in seconds
    execution_delay: int  # Delay before execution in seconds
    quorum_threshold: float  # Minimum participation threshold
    majority_threshold: float  # Required majority for passage
    emergency_threshold: float  # Threshold for emergency proposals
    max_proposal_length: int  # Maximum proposal description length

class DAOGovernance:
    """DAO governance system"""
    
    def __init__(self, governance_params: GovernanceParams = None):
        self.params = governance_params or GovernanceParams(
            proposal_deposit=1000000,  # 1M tokens
            voting_period=7 * 24 * 3600,  # 7 days
            execution_delay=24 * 3600,  # 1 day
            quorum_threshold=0.20,  # 20%
            majority_threshold=0.50,  # 50%
            emergency_threshold=0.75,  # 75%
            max_proposal_length=10000  # 10K characters
        )
        
        self.proposals: Dict[str, Proposal] = {}
        self.votes: Dict[str, List[Vote]] = {}  # proposal_id -> votes
        self.voter_power: Dict[str, int] = {}  # voter -> voting power
        self.deposits: Dict[str, int] = {}  # proposal_id -> deposit amount
        self.treasury_balance: int = 0
        
        # Governance events
        self.governance_events: List[Dict] = []
    
    def create_proposal(self, proposer: str, title: str, description: str,
                       proposal_type: ProposalType, parameters: Dict[str, any],
                       deposit: int) -> Optional[str]:
        """Create a new governance proposal"""
        # Validate proposal
        if not self._validate_proposal(proposer, title, description, deposit):
            return None
        
        # Generate proposal ID
        proposal_id = self._generate_proposal_id(proposer, title, time.time())
        
        # Create proposal
        proposal = Proposal(
            id=proposal_id,
            proposer=proposer,
            title=title,
            description=description,
            proposal_type=proposal_type,
            parameters=parameters,
            start_time=time.time(),
            end_time=time.time() + self.params.voting_period,
            status=ProposalStatus.PENDING
        )
        
        # Store proposal
        self.proposals[proposal_id] = proposal
        self.votes[proposal_id] = []
        self.deposits[proposal_id] = deposit
        
        # Add to treasury
        self.treasury_balance += deposit
        
        # Record event
        self._record_event("proposal_created", {
            "proposal_id": proposal_id,
            "proposer": proposer,
            "proposal_type": proposal_type.value,
            "deposit": deposit
        })
        
        return proposal_id
    
    def activate_proposal(self, proposal_id: str) -> bool:
        """Activate a proposal for voting"""
        if proposal_id not in self.proposals:
            return False
        
        proposal = self.proposals[proposal_id]
        
        if proposal.status != ProposalStatus.PENDING:
            return False
        
        # Check if enough time has passed
        if time.time() < proposal.start_time + 3600:  # 1 hour delay
            return False
        
        # Activate proposal
        proposal.status = ProposalStatus.ACTIVE
        
        # Record event
        self._record_event("proposal_activated", {
            "proposal_id": proposal_id,
            "start_time": proposal.start_time,
            "end_time": proposal.end_time
        })
        
        return True
    
    def cast_vote(self, proposal_id: str, voter: str, option: VoteOption,
                  voting_power: int, signature: str) -> bool:
        """Cast a vote on a proposal"""
        if proposal_id not in self.proposals:
            return False
        
        proposal = self.proposals[proposal_id]
        
        # Check if proposal is active
        if proposal.status != ProposalStatus.ACTIVE:
            return False
        
        # Check if voting period has ended
        if time.time() > proposal.end_time:
            return False
        
        # Check if voter has already voted
        if self._has_voted(proposal_id, voter):
            return False
        
        # Validate voting power
        if voting_power <= 0:
            return False
        
        # Create vote
        vote = Vote(
            proposal_id=proposal_id,
            voter=voter,
            option=option,
            voting_power=voting_power,
            timestamp=time.time(),
            signature=signature
        )
        
        # Store vote
        self.votes[proposal_id].append(vote)
        
        # Update proposal vote counts
        if option == VoteOption.YES:
            proposal.yes_votes += voting_power
        elif option == VoteOption.NO:
            proposal.no_votes += voting_power
        elif option == VoteOption.ABSTAIN:
            proposal.abstain_votes += voting_power
        
        proposal.total_votes += voting_power
        
        # Record event
        self._record_event("vote_cast", {
            "proposal_id": proposal_id,
            "voter": voter,
            "option": option.value,
            "voting_power": voting_power
        })
        
        return True
    
    def tally_votes(self, proposal_id: str) -> bool:
        """Tally votes and determine proposal outcome"""
        if proposal_id not in self.proposals:
            return False
        
        proposal = self.proposals[proposal_id]
        
        # Check if voting period has ended
        if time.time() <= proposal.end_time:
            return False
        
        # Calculate participation and majority
        total_stake = sum(self.voter_power.values())
        participation = proposal.total_votes / total_stake if total_stake > 0 else 0
        majority = proposal.yes_votes / (proposal.yes_votes + proposal.no_votes) if (proposal.yes_votes + proposal.no_votes) > 0 else 0
        
        # Determine outcome
        if participation >= self.params.quorum_threshold and majority >= self.params.majority_threshold:
            proposal.status = ProposalStatus.PASSED
        else:
            proposal.status = ProposalStatus.REJECTED
        
        # Record event
        self._record_event("proposal_tallied", {
            "proposal_id": proposal_id,
            "status": proposal.status.value,
            "participation": participation,
            "majority": majority,
            "total_votes": proposal.total_votes
        })
        
        return True
    
    def execute_proposal(self, proposal_id: str, executor: str) -> bool:
        """Execute a passed proposal"""
        if proposal_id not in self.proposals:
            return False
        
        proposal = self.proposals[proposal_id]
        
        # Check if proposal is passed
        if proposal.status != ProposalStatus.PASSED:
            return False
        
        # Check execution delay
        if time.time() < proposal.end_time + self.params.execution_delay:
            return False
        
        # Execute based on proposal type
        success = self._execute_proposal_logic(proposal)
        
        if success:
            proposal.status = ProposalStatus.EXECUTED
            proposal.execution_time = time.time()
            proposal.execution_tx = f"exec_{proposal_id}_{int(time.time())}"
            
            # Record event
            self._record_event("proposal_executed", {
                "proposal_id": proposal_id,
                "executor": executor,
                "execution_time": proposal.execution_time,
                "execution_tx": proposal.execution_tx
            })
        
        return success
    
    def get_proposal(self, proposal_id: str) -> Optional[Proposal]:
        """Get proposal by ID"""
        return self.proposals.get(proposal_id)
    
    def get_proposals(self, status: ProposalStatus = None) -> List[Proposal]:
        """Get proposals by status"""
        if status:
            return [p for p in self.proposals.values() if p.status == status]
        return list(self.proposals.values())
    
    def get_votes(self, proposal_id: str) -> List[Vote]:
        """Get votes for a proposal"""
        return self.votes.get(proposal_id, [])
    
    def get_voter_power(self, voter: str) -> int:
        """Get voting power for a voter"""
        return self.voter_power.get(voter, 0)
    
    def set_voter_power(self, voter: str, power: int):
        """Set voting power for a voter"""
        self.voter_power[voter] = power
    
    def get_governance_stats(self) -> Dict[str, any]:
        """Get governance statistics"""
        total_proposals = len(self.proposals)
        active_proposals = len([p for p in self.proposals.values() if p.status == ProposalStatus.ACTIVE])
        passed_proposals = len([p for p in self.proposals.values() if p.status == ProposalStatus.PASSED])
        executed_proposals = len([p for p in self.proposals.values() if p.status == ProposalStatus.EXECUTED])
        
        total_votes = sum(len(votes) for votes in self.votes.values())
        total_voting_power = sum(self.voter_power.values())
        
        return {
            "total_proposals": total_proposals,
            "active_proposals": active_proposals,
            "passed_proposals": passed_proposals,
            "executed_proposals": executed_proposals,
            "total_votes": total_votes,
            "total_voting_power": total_voting_power,
            "treasury_balance": self.treasury_balance,
            "governance_params": {
                "proposal_deposit": self.params.proposal_deposit,
                "voting_period": self.params.voting_period,
                "execution_delay": self.params.execution_delay,
                "quorum_threshold": self.params.quorum_threshold,
                "majority_threshold": self.params.majority_threshold
            }
        }
    
    def _validate_proposal(self, proposer: str, title: str, description: str, deposit: int) -> bool:
        """Validate proposal creation"""
        # Check deposit amount
        if deposit < self.params.proposal_deposit:
            return False
        
        # Check description length
        if len(description) > self.params.max_proposal_length:
            return False
        
        # Check if proposer has enough voting power
        if self.get_voter_power(proposer) < self.params.proposal_deposit:
            return False
        
        return True
    
    def _generate_proposal_id(self, proposer: str, title: str, timestamp: float) -> str:
        """Generate unique proposal ID"""
        data = f"{proposer}{title}{timestamp}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _has_voted(self, proposal_id: str, voter: str) -> bool:
        """Check if voter has already voted on proposal"""
        votes = self.votes.get(proposal_id, [])
        return any(vote.voter == voter for vote in votes)
    
    def _execute_proposal_logic(self, proposal: Proposal) -> bool:
        """Execute proposal logic based on type"""
        try:
            if proposal.proposal_type == ProposalType.PARAMETER_CHANGE:
                return self._execute_parameter_change(proposal)
            elif proposal.proposal_type == ProposalType.PROTOCOL_UPGRADE:
                return self._execute_protocol_upgrade(proposal)
            elif proposal.proposal_type == ProposalType.TREASURY_SPENDING:
                return self._execute_treasury_spending(proposal)
            elif proposal.proposal_type == ProposalType.VALIDATOR_SLASHING:
                return self._execute_validator_slashing(proposal)
            elif proposal.proposal_type == ProposalType.EMERGENCY_PAUSE:
                return self._execute_emergency_pause(proposal)
            else:
                return False
        except Exception as e:
            print(f"Error executing proposal {proposal.id}: {e}")
            return False
    
    def _execute_parameter_change(self, proposal: Proposal) -> bool:
        """Execute parameter change proposal"""
        parameters = proposal.parameters
        
        # Update governance parameters
        if "proposal_deposit" in parameters:
            self.params.proposal_deposit = parameters["proposal_deposit"]
        if "voting_period" in parameters:
            self.params.voting_period = parameters["voting_period"]
        if "quorum_threshold" in parameters:
            self.params.quorum_threshold = parameters["quorum_threshold"]
        if "majority_threshold" in parameters:
            self.params.majority_threshold = parameters["majority_threshold"]
        
        return True
    
    def _execute_protocol_upgrade(self, proposal: Proposal) -> bool:
        """Execute protocol upgrade proposal"""
        # In a real implementation, this would trigger a protocol upgrade
        # For now, just record the event
        self._record_event("protocol_upgrade_executed", {
            "proposal_id": proposal.id,
            "upgrade_version": proposal.parameters.get("version", "unknown")
        })
        
        return True
    
    def _execute_treasury_spending(self, proposal: Proposal) -> bool:
        """Execute treasury spending proposal"""
        amount = proposal.parameters.get("amount", 0)
        recipient = proposal.parameters.get("recipient", "")
        
        if amount <= 0 or amount > self.treasury_balance:
            return False
        
        # Transfer from treasury
        self.treasury_balance -= amount
        
        # Record event
        self._record_event("treasury_spending_executed", {
            "proposal_id": proposal.id,
            "amount": amount,
            "recipient": recipient
        })
        
        return True
    
    def _execute_validator_slashing(self, proposal: Proposal) -> bool:
        """Execute validator slashing proposal"""
        validator = proposal.parameters.get("validator", "")
        slash_amount = proposal.parameters.get("slash_amount", 0)
        
        if not validator or slash_amount <= 0:
            return False
        
        # In a real implementation, this would slash the validator
        # For now, just record the event
        self._record_event("validator_slashing_executed", {
            "proposal_id": proposal.id,
            "validator": validator,
            "slash_amount": slash_amount
        })
        
        return True
    
    def _execute_emergency_pause(self, proposal: Proposal) -> bool:
        """Execute emergency pause proposal"""
        # In a real implementation, this would pause the protocol
        # For now, just record the event
        self._record_event("emergency_pause_executed", {
            "proposal_id": proposal.id,
            "pause_duration": proposal.parameters.get("duration", 0)
        })
        
        return True
    
    def _record_event(self, event_type: str, data: Dict):
        """Record governance event"""
        event = {
            "type": event_type,
            "timestamp": time.time(),
            "data": data
        }
        self.governance_events.append(event)
        
        # Keep only last 1000 events
        if len(self.governance_events) > 1000:
            self.governance_events = self.governance_events[-1000:]
    
    def get_governance_events(self, limit: int = 100) -> List[Dict]:
        """Get recent governance events"""
        return self.governance_events[-limit:] if self.governance_events else []
