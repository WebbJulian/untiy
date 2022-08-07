"""
Token Economics Implementation

This module implements the token economics for the L1 blockchain,
including token supply, inflation, deflation, and economic mechanisms.
"""

import time
import math
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class TokenType(Enum):
    NATIVE = "native"
    GOVERNANCE = "governance"
    UTILITY = "utility"

@dataclass
class TokenSupply:
    """Token supply information"""
    total_supply: int
    circulating_supply: int
    staked_supply: int
    burned_supply: int
    locked_supply: int

@dataclass
class InflationParams:
    """Inflation parameters"""
    base_inflation_rate: float  # Annual inflation rate
    target_staking_ratio: float  # Target percentage of tokens staked
    max_inflation_rate: float  # Maximum inflation rate
    min_inflation_rate: float  # Minimum inflation rate
    adjustment_speed: float  # Speed of adjustment

@dataclass
class StakingRewards:
    """Staking rewards information"""
    validator_rewards: int
    delegator_rewards: int
    total_rewards: int
    reward_rate: float  # Annual reward rate

class TokenEconomics:
    """Token economics management"""
    
    def __init__(self, initial_supply: int = 1000000000,  # 1 billion tokens
                 inflation_params: InflationParams = None):
        self.initial_supply = initial_supply
        self.inflation_params = inflation_params or InflationParams(
            base_inflation_rate=0.05,  # 5% annual
            target_staking_ratio=0.67,  # 67% target staking
            max_inflation_rate=0.20,  # 20% max
            min_inflation_rate=0.01,  # 1% min
            adjustment_speed=0.1  # 10% adjustment speed
        )
        
        # Token supply tracking
        self.total_supply = initial_supply
        self.circulating_supply = initial_supply
        self.staked_supply = 0
        self.burned_supply = 0
        self.locked_supply = 0
        
        # Economic parameters
        self.current_inflation_rate = self.inflation_params.base_inflation_rate
        self.annual_inflation = 0
        self.daily_inflation = 0
        
        # Staking rewards
        self.total_staking_rewards = 0
        self.validator_rewards = 0
        self.delegator_rewards = 0
        
        # Economic events
        self.economic_events: List[Dict] = []
        
        # Calculate initial inflation
        self._calculate_inflation()
    
    def get_token_supply(self) -> TokenSupply:
        """Get current token supply information"""
        return TokenSupply(
            total_supply=self.total_supply,
            circulating_supply=self.circulating_supply,
            staked_supply=self.staked_supply,
            burned_supply=self.burned_supply,
            locked_supply=self.locked_supply
        )
    
    def get_inflation_rate(self) -> float:
        """Get current inflation rate"""
        return self.current_inflation_rate
    
    def calculate_annual_inflation(self) -> int:
        """Calculate annual inflation amount"""
        return int(self.total_supply * self.current_inflation_rate)
    
    def calculate_daily_inflation(self) -> int:
        """Calculate daily inflation amount"""
        return int(self.calculate_annual_inflation() / 365)
    
    def update_staking_ratio(self, staked_amount: int):
        """Update staking ratio and adjust inflation"""
        self.staked_supply = staked_amount
        staking_ratio = staked_amount / self.circulating_supply if self.circulating_supply > 0 else 0
        
        # Adjust inflation based on staking ratio
        self._adjust_inflation_rate(staking_ratio)
        
        # Record economic event
        self._record_event("staking_ratio_update", {
            "staked_amount": staked_amount,
            "staking_ratio": staking_ratio,
            "new_inflation_rate": self.current_inflation_rate
        })
    
    def mint_tokens(self, amount: int, reason: str = "inflation") -> bool:
        """Mint new tokens"""
        if amount <= 0:
            return False
        
        # Update supply
        self.total_supply += amount
        self.circulating_supply += amount
        
        # Record event
        self._record_event("token_mint", {
            "amount": amount,
            "reason": reason,
            "new_total_supply": self.total_supply
        })
        
        return True
    
    def burn_tokens(self, amount: int, reason: str = "deflation") -> bool:
        """Burn tokens"""
        if amount <= 0 or amount > self.circulating_supply:
            return False
        
        # Update supply
        self.total_supply -= amount
        self.circulating_supply -= amount
        self.burned_supply += amount
        
        # Record event
        self._record_event("token_burn", {
            "amount": amount,
            "reason": reason,
            "new_total_supply": self.total_supply
        })
        
        return True
    
    def lock_tokens(self, amount: int, reason: str = "governance") -> bool:
        """Lock tokens"""
        if amount <= 0 or amount > self.circulating_supply:
            return False
        
        # Update supply
        self.circulating_supply -= amount
        self.locked_supply += amount
        
        # Record event
        self._record_event("token_lock", {
            "amount": amount,
            "reason": reason,
            "new_locked_supply": self.locked_supply
        })
        
        return True
    
    def unlock_tokens(self, amount: int, reason: str = "governance_unlock") -> bool:
        """Unlock tokens"""
        if amount <= 0 or amount > self.locked_supply:
            return False
        
        # Update supply
        self.circulating_supply += amount
        self.locked_supply -= amount
        
        # Record event
        self._record_event("token_unlock", {
            "amount": amount,
            "reason": reason,
            "new_locked_supply": self.locked_supply
        })
        
        return True
    
    def distribute_staking_rewards(self, validator_rewards: int, delegator_rewards: int) -> bool:
        """Distribute staking rewards"""
        total_rewards = validator_rewards + delegator_rewards
        
        if total_rewards <= 0:
            return False
        
        # Check if we have enough tokens to distribute
        if total_rewards > self.circulating_supply:
            return False
        
        # Update rewards tracking
        self.total_staking_rewards += total_rewards
        self.validator_rewards += validator_rewards
        self.delegator_rewards += delegator_rewards
        
        # Record event
        self._record_event("staking_rewards_distribution", {
            "validator_rewards": validator_rewards,
            "delegator_rewards": delegator_rewards,
            "total_rewards": total_rewards
        })
        
        return True
    
    def calculate_staking_apy(self, staked_amount: int) -> float:
        """Calculate staking APY for given amount"""
        if staked_amount <= 0 or self.staked_supply <= 0:
            return 0.0
        
        # Calculate reward share
        reward_share = staked_amount / self.staked_supply
        
        # Calculate annual rewards
        annual_rewards = self.calculate_annual_inflation() * reward_share
        
        # Calculate APY
        apy = (annual_rewards / staked_amount) * 100 if staked_amount > 0 else 0
        
        return apy
    
    def calculate_validator_rewards(self, validator_stake: int, total_stake: int) -> int:
        """Calculate rewards for a validator"""
        if total_stake <= 0:
            return 0
        
        # Calculate validator's share of total rewards
        validator_share = validator_stake / total_stake
        annual_rewards = self.calculate_annual_inflation()
        
        return int(annual_rewards * validator_share)
    
    def calculate_delegator_rewards(self, delegator_stake: int, validator_stake: int, 
                                   commission_rate: float) -> int:
        """Calculate rewards for a delegator"""
        if validator_stake <= 0:
            return 0
        
        # Calculate delegator's share of validator's rewards
        delegator_share = delegator_stake / validator_stake
        validator_rewards = self.calculate_validator_rewards(validator_stake, self.staked_supply)
        
        # Subtract commission
        net_rewards = validator_rewards * (1 - commission_rate)
        delegator_rewards = int(net_rewards * delegator_share)
        
        return delegator_rewards
    
    def get_economic_metrics(self) -> Dict[str, any]:
        """Get comprehensive economic metrics"""
        staking_ratio = self.staked_supply / self.circulating_supply if self.circulating_supply > 0 else 0
        
        return {
            "total_supply": self.total_supply,
            "circulating_supply": self.circulating_supply,
            "staked_supply": self.staked_supply,
            "burned_supply": self.burned_supply,
            "locked_supply": self.locked_supply,
            "inflation_rate": self.current_inflation_rate,
            "annual_inflation": self.calculate_annual_inflation(),
            "daily_inflation": self.calculate_daily_inflation(),
            "staking_ratio": staking_ratio,
            "target_staking_ratio": self.inflation_params.target_staking_ratio,
            "total_staking_rewards": self.total_staking_rewards,
            "validator_rewards": self.validator_rewards,
            "delegator_rewards": self.delegator_rewards
        }
    
    def _adjust_inflation_rate(self, current_staking_ratio: float):
        """Adjust inflation rate based on staking ratio"""
        target_ratio = self.inflation_params.target_staking_ratio
        
        if current_staking_ratio < target_ratio:
            # Increase inflation to incentivize staking
            adjustment = (target_ratio - current_staking_ratio) * self.inflation_params.adjustment_speed
            new_rate = self.current_inflation_rate + adjustment
        else:
            # Decrease inflation as target is met
            adjustment = (current_staking_ratio - target_ratio) * self.inflation_params.adjustment_speed
            new_rate = self.current_inflation_rate - adjustment
        
        # Clamp to min/max bounds
        new_rate = max(self.inflation_params.min_inflation_rate, 
                      min(self.inflation_params.max_inflation_rate, new_rate))
        
        self.current_inflation_rate = new_rate
        self._calculate_inflation()
    
    def _calculate_inflation(self):
        """Calculate inflation amounts"""
        self.annual_inflation = self.calculate_annual_inflation()
        self.daily_inflation = self.calculate_daily_inflation()
    
    def _record_event(self, event_type: str, data: Dict):
        """Record economic event"""
        event = {
            "type": event_type,
            "timestamp": time.time(),
            "data": data
        }
        self.economic_events.append(event)
        
        # Keep only last 1000 events
        if len(self.economic_events) > 1000:
            self.economic_events = self.economic_events[-1000:]
    
    def get_economic_events(self, limit: int = 100) -> List[Dict]:
        """Get recent economic events"""
        return self.economic_events[-limit:] if self.economic_events else []
    
    def simulate_economic_scenario(self, years: int = 10) -> Dict[str, List]:
        """Simulate economic scenario over time"""
        simulation_data = {
            "years": [],
            "total_supply": [],
            "circulating_supply": [],
            "inflation_rate": [],
            "staking_ratio": []
        }
        
        # Save current state
        original_supply = self.total_supply
        original_circulating = self.circulating_supply
        original_inflation = self.current_inflation_rate
        original_staked = self.staked_supply
        
        # Simulate year by year
        for year in range(1, years + 1):
            # Apply annual inflation
            annual_inflation = self.calculate_annual_inflation()
            self.mint_tokens(annual_inflation, f"simulation_year_{year}")
            
            # Simulate staking ratio changes
            simulated_staking_ratio = min(0.8, 0.3 + (year * 0.05))  # Gradual increase
            simulated_staked = int(self.circulating_supply * simulated_staking_ratio)
            self.update_staking_ratio(simulated_staked)
            
            # Record data
            simulation_data["years"].append(year)
            simulation_data["total_supply"].append(self.total_supply)
            simulation_data["circulating_supply"].append(self.circulating_supply)
            simulation_data["inflation_rate"].append(self.current_inflation_rate)
            simulation_data["staking_ratio"].append(simulated_staking_ratio)
        
        # Restore original state
        self.total_supply = original_supply
        self.circulating_supply = original_circulating
        self.current_inflation_rate = original_inflation
        self.staked_supply = original_staked
        self._calculate_inflation()
        
        return simulation_data
