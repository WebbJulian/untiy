"""
Consensus Example

This example demonstrates the consensus mechanism.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from consensus import HybridConsensus, ConsensusConfig

def main():
    """Main example function"""
    print("L1 Blockchain - Consensus Example")
    print("=" * 40)
    
    # Initialize consensus
    config = ConsensusConfig(
        block_time=2.0,
        finality_rounds=3,
        max_validators=10,
        min_stake=1000000
    )
    consensus = HybridConsensus(config)
    
    print("Consensus initialized")
    
    # Register validators
    print("\nRegistering validators...")
    validators = [
        ("validator1", "pubkey1", 2000000, 0.1),
        ("validator2", "pubkey2", 1500000, 0.15),
        ("validator3", "pubkey3", 1800000, 0.12)
    ]
    
    for validator_id, pubkey, stake, commission in validators:
        success = consensus.register_validator(validator_id, pubkey, stake, commission)
        if success:
            print(f"✓ Registered {validator_id} with stake {stake}")
        else:
            print(f"✗ Failed to register {validator_id}")
    
    # Start consensus
    print("\nStarting consensus...")
    consensus.start()
    print("✓ Consensus started")
    
    # Get consensus state
    print("\nConsensus state:")
    state = consensus.get_consensus_state()
    for key, value in state.items():
        print(f"  {key}: {value}")
    
    # Simulate block production
    print("\nSimulating block production...")
    for i in range(3):
        result = consensus.start_consensus_round()
        if result:
            block, proposal = result
            print(f"✓ Block {i+1} proposed by {block.validator}")
        else:
            print(f"✗ Failed to propose block {i+1}")
    
    print("\nExample completed successfully!")

if __name__ == '__main__':
    main()
