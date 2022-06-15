"""
Configuration Utilities

This module provides configuration management for the L1 blockchain.
"""

import json
import os
from typing import Dict, Any, Optional

class Config:
    """Configuration manager"""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config: Dict[str, Any] = {}
        self.load_config()
    
    def load_config(self):
        """Load configuration from file"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
        else:
            self.config = self.get_default_config()
    
    def save_config(self):
        """Save configuration to file"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        return self.config.get(key, default)
    
    def set(self, key: str, value: Any):
        """Set configuration value"""
        self.config[key] = value
    
    def get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            "node_id": "node_1",
            "port": 8080,
            "block_time": 2.0,
            "max_validators": 100,
            "min_stake": 1000000,
            "bootstrap_peers": [],
            "max_peers": 50,
            "encryption_enabled": True,
            "auto_lock_timeout": 300,
            "max_accounts": 100,
            "initial_supply": 1000000000
        }
