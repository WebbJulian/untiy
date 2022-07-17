"""
Wallet Manager

This module provides high-level wallet management functionality including
multi-account support, transaction management, and wallet persistence.
"""

import json
import os
import time
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from .wallet_core import WalletCore, Account, Transaction, WalletConfig, AccountType

@dataclass
class WalletInfo:
    """Wallet information"""
    name: str
    version: str
    created_at: float
    last_modified: float
    account_count: int
    encrypted: bool

@dataclass
class TransactionHistory:
    """Transaction history entry"""
    transaction: Transaction
    block_height: int
    status: str
    timestamp: float
    gas_used: int = 0

class WalletManager:
    """High-level wallet manager"""
    
    def __init__(self, wallet_dir: str = "wallets", config: WalletConfig = None):
        self.wallet_dir = wallet_dir
        self.config = config or WalletConfig()
        self.wallets: Dict[str, WalletCore] = {}
        self.current_wallet: Optional[str] = None
        self.transaction_history: List[TransactionHistory] = []
        self.wallet_callbacks: Dict[str, List[Callable]] = {}
        
        # Create wallet directory if it doesn't exist
        os.makedirs(wallet_dir, exist_ok=True)
        
        # Load existing wallets
        self._load_wallets()
    
    def create_wallet(self, name: str, password: str = None) -> WalletCore:
        """Create a new wallet"""
        if name in self.wallets:
            raise Exception("Wallet already exists")
        
        # Create wallet core
        wallet = WalletCore(self.config)
        
        # Set password if provided
        if password:
            wallet.set_master_password(password)
        
        # Store wallet
        self.wallets[name] = wallet
        
        # Save wallet
        self._save_wallet(name, wallet)
        
        # Set as current wallet if none selected
        if not self.current_wallet:
            self.current_wallet = name
        
        # Trigger callbacks
        self._trigger_callbacks('wallet_created', {'name': name})
        
        return wallet
    
    def load_wallet(self, name: str, password: str = None) -> WalletCore:
        """Load an existing wallet"""
        if name not in self.wallets:
            raise Exception("Wallet not found")
        
        wallet = self.wallets[name]
        
        # Unlock wallet if password provided
        if password and wallet.master_password:
            if not wallet.unlock_wallet(password):
                raise Exception("Invalid password")
        
        # Set as current wallet
        self.current_wallet = name
        
        # Trigger callbacks
        self._trigger_callbacks('wallet_loaded', {'name': name})
        
        return wallet
    
    def delete_wallet(self, name: str, password: str = None) -> bool:
        """Delete a wallet"""
        if name not in self.wallets:
            return False
        
        wallet = self.wallets[name]
        
        # Verify password if wallet is encrypted
        if wallet.master_password and not wallet.unlock_wallet(password):
            return False
        
        # Remove wallet file
        wallet_file = os.path.join(self.wallet_dir, f"{name}.json")
        if os.path.exists(wallet_file):
            os.remove(wallet_file)
        
        # Remove from memory
        del self.wallets[name]
        
        # Clear current wallet if it was deleted
        if self.current_wallet == name:
            self.current_wallet = None
        
        # Trigger callbacks
        self._trigger_callbacks('wallet_deleted', {'name': name})
        
        return True
    
    def get_current_wallet(self) -> Optional[WalletCore]:
        """Get current wallet"""
        if not self.current_wallet or self.current_wallet not in self.wallets:
            return None
        return self.wallets[self.current_wallet]
    
    def switch_wallet(self, name: str) -> bool:
        """Switch to a different wallet"""
        if name not in self.wallets:
            return False
        
        self.current_wallet = name
        self._trigger_callbacks('wallet_switched', {'name': name})
        return True
    
    def list_wallets(self) -> List[WalletInfo]:
        """List all available wallets"""
        wallet_info_list = []
        
        for name, wallet in self.wallets.items():
            accounts = wallet.get_all_accounts()
            wallet_info = WalletInfo(
                name=name,
                version="1.0.0",
                created_at=min(account.created_at for account in accounts) if accounts else time.time(),
                last_modified=time.time(),
                account_count=len(accounts),
                encrypted=bool(wallet.master_password)
            )
            wallet_info_list.append(wallet_info)
        
        return wallet_info_list
    
    def create_account(self, account_type: AccountType = AccountType.EXTERNAL) -> Account:
        """Create account in current wallet"""
        wallet = self.get_current_wallet()
        if not wallet:
            raise Exception("No wallet selected")
        
        account = wallet.create_account(account_type)
        
        # Save wallet
        self._save_wallet(self.current_wallet, wallet)
        
        # Trigger callbacks
        self._trigger_callbacks('account_created', {'account': account})
        
        return account
    
    def import_account(self, private_key: str, account_type: AccountType = AccountType.EXTERNAL) -> Account:
        """Import account to current wallet"""
        wallet = self.get_current_wallet()
        if not wallet:
            raise Exception("No wallet selected")
        
        account = wallet.import_account(private_key, account_type)
        
        # Save wallet
        self._save_wallet(self.current_wallet, wallet)
        
        # Trigger callbacks
        self._trigger_callbacks('account_imported', {'account': account})
        
        return account
    
    def get_account(self, address: str) -> Optional[Account]:
        """Get account from current wallet"""
        wallet = self.get_current_wallet()
        if not wallet:
            return None
        return wallet.get_account(address)
    
    def get_all_accounts(self) -> List[Account]:
        """Get all accounts from current wallet"""
        wallet = self.get_current_wallet()
        if not wallet:
            return []
        return wallet.get_all_accounts()
    
    def delete_account(self, address: str, password: str = None) -> bool:
        """Delete account from current wallet"""
        wallet = self.get_current_wallet()
        if not wallet:
            return False
        
        success = wallet.delete_account(address, password)
        
        if success:
            # Save wallet
            self._save_wallet(self.current_wallet, wallet)
            
            # Trigger callbacks
            self._trigger_callbacks('account_deleted', {'address': address})
        
        return success
    
    def create_transaction(self, from_address: str, to_address: str, value: int,
                          gas_limit: int = None, gas_price: int = None, 
                          data: bytes = b'') -> Transaction:
        """Create transaction in current wallet"""
        wallet = self.get_current_wallet()
        if not wallet:
            raise Exception("No wallet selected")
        
        transaction = wallet.create_transaction(
            from_address, to_address, value, gas_limit, gas_price, data
        )
        
        # Add to transaction history
        self._add_transaction_history(transaction, "pending")
        
        # Trigger callbacks
        self._trigger_callbacks('transaction_created', {'transaction': transaction})
        
        return transaction
    
    def sign_transaction(self, transaction: Transaction, from_address: str) -> bool:
        """Sign transaction in current wallet"""
        wallet = self.get_current_wallet()
        if not wallet:
            return False
        
        success = wallet.sign_transaction(transaction, from_address)
        
        if success:
            # Update transaction history
            self._update_transaction_history(transaction.hash, "signed")
            
            # Trigger callbacks
            self._trigger_callbacks('transaction_signed', {'transaction': transaction})
        
        return success
    
    def transfer(self, from_address: str, to_address: str, amount: int,
                gas_limit: int = None, gas_price: int = None) -> Transaction:
        """Transfer tokens in current wallet"""
        wallet = self.get_current_wallet()
        if not wallet:
            raise Exception("No wallet selected")
        
        transaction = wallet.transfer(
            from_address, to_address, amount, gas_limit, gas_price
        )
        
        # Add to transaction history
        self._add_transaction_history(transaction, "pending")
        
        # Save wallet
        self._save_wallet(self.current_wallet, wallet)
        
        # Trigger callbacks
        self._trigger_callbacks('transfer_created', {'transaction': transaction})
        
        return transaction
    
    def get_transaction_history(self, address: str = None) -> List[TransactionHistory]:
        """Get transaction history"""
        if address:
            return [th for th in self.transaction_history 
                   if th.transaction.from_address == address or th.transaction.to_address == address]
        return self.transaction_history.copy()
    
    def update_transaction_status(self, tx_hash: str, status: str, block_height: int = None, gas_used: int = None):
        """Update transaction status"""
        self._update_transaction_history(tx_hash, status, block_height, gas_used)
        
        # Trigger callbacks
        self._trigger_callbacks('transaction_updated', {
            'tx_hash': tx_hash,
            'status': status,
            'block_height': block_height
        })
    
    def export_wallet(self, name: str, password: str = None) -> Dict[str, Any]:
        """Export wallet data"""
        if name not in self.wallets:
            raise Exception("Wallet not found")
        
        wallet = self.wallets[name]
        
        # Verify password if wallet is encrypted
        if wallet.master_password and not wallet.unlock_wallet(password):
            raise Exception("Invalid password")
        
        # Export all accounts
        accounts_data = []
        for account in wallet.get_all_accounts():
            account_data = wallet.export_account(account.address, password)
            accounts_data.append(account_data)
        
        return {
            'name': name,
            'version': '1.0.0',
            'created_at': time.time(),
            'accounts': accounts_data,
            'encrypted': bool(wallet.master_password)
        }
    
    def import_wallet(self, wallet_data: Dict[str, Any], password: str = None) -> WalletCore:
        """Import wallet from data"""
        name = wallet_data['name']
        
        if name in self.wallets:
            raise Exception("Wallet already exists")
        
        # Create new wallet
        wallet = WalletCore(self.config)
        
        # Set password if provided
        if password:
            wallet.set_master_password(password)
        
        # Import accounts
        for account_data in wallet_data.get('accounts', []):
            wallet.import_account_data(account_data)
        
        # Store wallet
        self.wallets[name] = wallet
        
        # Save wallet
        self._save_wallet(name, wallet)
        
        # Trigger callbacks
        self._trigger_callbacks('wallet_imported', {'name': name})
        
        return wallet
    
    def register_callback(self, event: str, callback: Callable):
        """Register event callback"""
        if event not in self.wallet_callbacks:
            self.wallet_callbacks[event] = []
        self.wallet_callbacks[event].append(callback)
    
    def unregister_callback(self, event: str, callback: Callable):
        """Unregister event callback"""
        if event in self.wallet_callbacks:
            try:
                self.wallet_callbacks[event].remove(callback)
            except ValueError:
                pass
    
    def get_wallet_stats(self) -> Dict[str, Any]:
        """Get wallet manager statistics"""
        current_wallet = self.get_current_wallet()
        current_stats = current_wallet.get_wallet_stats() if current_wallet else {}
        
        return {
            'total_wallets': len(self.wallets),
            'current_wallet': self.current_wallet,
            'total_transactions': len(self.transaction_history),
            'wallet_stats': current_stats
        }
    
    def _load_wallets(self):
        """Load wallets from disk"""
        for filename in os.listdir(self.wallet_dir):
            if filename.endswith('.json'):
                name = filename[:-5]  # Remove .json extension
                wallet_file = os.path.join(self.wallet_dir, filename)
                
                try:
                    with open(wallet_file, 'r') as f:
                        wallet_data = json.load(f)
                    
                    # Create wallet
                    wallet = WalletCore(self.config)
                    
                    # Import accounts
                    for account_data in wallet_data.get('accounts', []):
                        wallet.import_account_data(account_data)
                    
                    # Set password if encrypted
                    if wallet_data.get('encrypted', False):
                        wallet.master_password = "encrypted"  # Placeholder
                    
                    self.wallets[name] = wallet
                    
                except Exception as e:
                    print(f"Error loading wallet {name}: {e}")
    
    def _save_wallet(self, name: str, wallet: WalletCore):
        """Save wallet to disk"""
        wallet_file = os.path.join(self.wallet_dir, f"{name}.json")
        
        # Prepare wallet data
        accounts_data = []
        for account in wallet.get_all_accounts():
            account_data = wallet.export_account(account.address)
            accounts_data.append(account_data)
        
        wallet_data = {
            'name': name,
            'version': '1.0.0',
            'created_at': time.time(),
            'accounts': accounts_data,
            'encrypted': bool(wallet.master_password)
        }
        
        # Save to file
        with open(wallet_file, 'w') as f:
            json.dump(wallet_data, f, indent=2)
    
    def _add_transaction_history(self, transaction: Transaction, status: str):
        """Add transaction to history"""
        history_entry = TransactionHistory(
            transaction=transaction,
            block_height=0,
            status=status,
            timestamp=time.time()
        )
        self.transaction_history.append(history_entry)
    
    def _update_transaction_history(self, tx_hash: str, status: str, block_height: int = None, gas_used: int = None):
        """Update transaction in history"""
        for entry in self.transaction_history:
            if entry.transaction.hash == tx_hash:
                entry.status = status
                if block_height is not None:
                    entry.block_height = block_height
                if gas_used is not None:
                    entry.gas_used = gas_used
                break
    
    def _trigger_callbacks(self, event: str, data: Dict[str, Any]):
        """Trigger event callbacks"""
        if event in self.wallet_callbacks:
            for callback in self.wallet_callbacks[event]:
                try:
                    callback(event, data)
                except Exception as e:
                    print(f"Error in callback for {event}: {e}")
