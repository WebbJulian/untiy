"""
Governance Example

This example demonstrates how to participate in blockchain governance.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from governance import DAOGovernance, ProposalType, VoteOption

def main():
    """Main example function"""
    print("L1 Blockchain - Governance Example")
    print("=" * 40)
    
    # Initialize governance
    governance = DAOGovernance()
    
    # Set up voting power
    governance.set_voter_power("0xvoter1", 1000000)
    governance.set_voter_power("0xvoter2", 800000)
    governance.set_voter_power("0xvoter3", 600000)
    
    print("Voting power set up for 3 voters")
    
    # Create a proposal
    print("\nCreating proposal...")
    proposal_id = governance.create_proposal(
        "0xvoter1",
        "Increase Block Gas Limit",
        "Proposal to increase block gas limit from 30M to 50M for better throughput",
        ProposalType.PARAMETER_CHANGE,
        {"gas_limit": 50000000},
        100000  # Deposit
    )
    
    if proposal_id:
        print(f"✓ Proposal created: {proposal_id}")
        
        # Activate proposal
        governance.activate_proposal(proposal_id)
        print("✓ Proposal activated for voting")
        
        # Cast votes
        print("\nCasting votes...")
        governance.cast_vote(proposal_id, "0xvoter1", VoteOption.YES, 1000000, "sig1")
        governance.cast_vote(proposal_id, "0xvoter2", VoteOption.YES, 800000, "sig2")
        governance.cast_vote(proposal_id, "0xvoter3", VoteOption.NO, 600000, "sig3")
        
        print("✓ All votes cast")
        
        # Tally votes
        governance.tally_votes(proposal_id)
        print("✓ Votes tallied")
        
        # Check proposal status
        proposal = governance.get_proposal(proposal_id)
        print(f"✓ Proposal status: {proposal.status.value}")
        
        # Execute proposal if passed
        if proposal.status.value == "passed":
            print("\nExecuting proposal...")
            success = governance.execute_proposal(proposal_id, "0xexecutor")
            if success:
                print("✓ Proposal executed successfully")
            else:
                print("✗ Failed to execute proposal")
    
    # Get governance statistics
    print("\nGovernance statistics:")
    stats = governance.get_governance_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\nExample completed successfully!")

if __name__ == '__main__':
    main()
