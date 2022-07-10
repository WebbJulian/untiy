"""
Wallet Core Implementation

This module provides the core wallet functionality for the L1 blockchain,
including key generation, account management, and transaction signing.
"""

import hashlib
import secrets
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from enum import Enum
import json
import base64

class AccountType(Enum):
    EXTERNAL = "external"  # Externally owned account
    CONTRACT = "contract"  # Smart contract account

@dataclass
class Account:
    """Represents a blockchain account"""
    address: str
    public_key: str
    private_key: str  # In production, this should be encrypted
    account_type: AccountType
    balance: int = 0
    nonce: int = 0
    created_at: float = 0
    last_used: float = 0

@dataclass
class Transaction:
    """Represents a blockchain transaction"""
    from_address: str
    to_address: str
    value: int
    gas_limit: int
    gas_price: int
    nonce: int
    data: bytes
    signature: str = ""
    hash: str = ""

@dataclass
class WalletConfig:
    """Wallet configuration"""
    encryption_enabled: bool = True
    auto_lock_timeout: int = 300  # 5 minutes
    max_accounts: int = 100
    default_gas_limit: int = 21000
    default_gas_price: int = 21000000000  # 21 gwei

class WalletCore:
    """Core wallet functionality"""
    
    def __init__(self, config: WalletConfig = None):
        self.config = config or WalletConfig()
        self.accounts: Dict[str, Account] = {}
        self.encrypted_keys: Dict[str, str] = {}
        self.locked = False
        self.lock_time = None
        self.master_password = None
        
    def create_account(self, account_type: AccountType = AccountType.EXTERNAL) -> Account:
        """Create a new account"""
        if len(self.accounts) >= self.config.max_accounts:
            raise Exception("Maximum number of accounts reached")
        
        # Generate key pair
        private_key, public_key = self._generate_key_pair()
        
        # Generate address
        address = self._generate_address(public_key)
        
        # Create account
        account = Account(
            address=address,
            public_key=public_key,
            private_key=private_key,
            account_type=account_type,
            created_at=time.time(),
            last_used=time.time()
        )
        
        # Store account
        self.accounts[address] = account
        
        # Encrypt private key if encryption is enabled
        if self.config.encryption_enabled and self.master_password:
            self._encrypt_private_key(account)
        
        return account
    
    def import_account(self, private_key: str, account_type: AccountType = AccountType.EXTERNAL) -> Account:
        """Import an existing account"""
        # Validate private key
        if not self._validate_private_key(private_key):
            raise Exception("Invalid private key")
        
        # Generate public key from private key
        public_key = self._derive_public_key(private_key)
        
        # Generate address
        address = self._generate_address(public_key)
        
        # Check if account already exists
        if address in self.accounts:
            raise Exception("Account already exists")
        
        # Create account
        account = Account(
            address=address,
            public_key=public_key,
            private_key=private_key,
            account_type=account_type,
            created_at=time.time(),
            last_used=time.time()
        )
        
        # Store account
        self.accounts[address] = account
        
        # Encrypt private key if encryption is enabled
        if self.config.encryption_enabled and self.master_password:
            self._encrypt_private_key(account)
        
        return account
    
    def get_account(self, address: str) -> Optional[Account]:
        """Get account by address"""
        return self.accounts.get(address)
    
    def get_all_accounts(self) -> List[Account]:
        """Get all accounts"""
        return list(self.accounts.values())
    
    def delete_account(self, address: str, password: str = None) -> bool:
        """Delete an account"""
        if address not in self.accounts:
            return False
        
        # Verify password if encryption is enabled
        if self.config.encryption_enabled and not self._verify_password(password):
            return False
        
        # Remove account
        del self.accounts[address]
        
        # Remove encrypted key if exists
        if address in self.encrypted_keys:
            del self.encrypted_keys[address]
        
        return True
    
    def set_master_password(self, password: str):
        """Set master password for encryption"""
        self.master_password = password
        self.locked = False
        self.lock_time = None
        
        # Encrypt all existing private keys
        if self.config.encryption_enabled:
            for account in self.accounts.values():
                self._encrypt_private_key(account)
    
    def unlock_wallet(self, password: str) -> bool:
        """Unlock wallet with password"""
        if not self.master_password:
            return False
        
        if password != self.master_password:
            return False
        
        self.locked = False
        self.lock_time = None
        
        # Decrypt all private keys
        if self.config.encryption_enabled:
            for account in self.accounts.values():
                self._decrypt_private_key(account)
        
        return True
    
    def lock_wallet(self):
        """Lock wallet"""
        self.locked = True
        self.lock_time = time.time()
        
        # Clear private keys from memory
        for account in self.accounts.values():
            account.private_key = ""
    
    def create_transaction(self, from_address: str, to_address: str, value: int,
                          gas_limit: int = None, gas_price: int = None, 
                          data: bytes = b'') -> Transaction:
        """Create a new transaction"""
        if from_address not in self.accounts:
            raise Exception("Account not found")
        
        account = self.accounts[from_address]
        
        # Check if wallet is locked
        if self.locked:
            raise Exception("Wallet is locked")
        
        # Use default values if not provided
        gas_limit = gas_limit or self.config.default_gas_limit
        gas_price = gas_price or self.config.default_gas_price
        
        # Create transaction
        transaction = Transaction(
            from_address=from_address,
            to_address=to_address,
            value=value,
            gas_limit=gas_limit,
            gas_price=gas_price,
            nonce=account.nonce,
            data=data
        )
        
        # Sign transaction
        self._sign_transaction(transaction, account.private_key)
        
        # Calculate transaction hash
        transaction.hash = self._calculate_transaction_hash(transaction)
        
        # Update account nonce
        account.nonce += 1
        account.last_used = time.time()
        
        return transaction
    
    def sign_transaction(self, transaction: Transaction, from_address: str) -> bool:
        """Sign an existing transaction"""
        if from_address not in self.accounts:
            return False
        
        if self.locked:
            return False
        
        account = self.accounts[from_address]
        self._sign_transaction(transaction, account.private_key)
        transaction.hash = self._calculate_transaction_hash(transaction)
        
        account.last_used = time.time()
        return True
    
    def verify_transaction(self, transaction: Transaction) -> bool:
        """Verify a transaction signature"""
        if not transaction.signature:
            return False
        
        # Get public key from signature
        public_key = self._recover_public_key(transaction)
        if not public_key:
            return False
        
        # Verify signature
        return self._verify_signature(transaction, public_key)
    
    def get_account_balance(self, address: str) -> int:
        """Get account balance"""
        account = self.get_account(address)
        return account.balance if account else 0
    
    def set_account_balance(self, address: str, balance: int):
        """Set account balance"""
        if address in self.accounts:
            self.accounts[address].balance = balance
    
    def transfer(self, from_address: str, to_address: str, amount: int,
                gas_limit: int = None, gas_price: int = None) -> Transaction:
        """Transfer tokens between accounts"""
        # Check if sender account exists
        if from_address not in self.accounts:
            raise Exception("Sender account not found")
        
        sender_account = self.accounts[from_address]
        
        # Check balance
        if sender_account.balance < amount:
            raise Exception("Insufficient balance")
        
        # Create transaction
        transaction = self.create_transaction(
            from_address=from_address,
            to_address=to_address,
            value=amount,
            gas_limit=gas_limit,
            gas_price=gas_price
        )
        
        # Update balances
        sender_account.balance -= amount
        if to_address in self.accounts:
            self.accounts[to_address].balance += amount
        
        return transaction
    
    def export_account(self, address: str, password: str = None) -> Dict[str, Any]:
        """Export account data"""
        if address not in self.accounts:
            raise Exception("Account not found")
        
        if self.config.encryption_enabled and not self._verify_password(password):
            raise Exception("Invalid password")
        
        account = self.accounts[address]
        
        return {
            'address': account.address,
            'public_key': account.public_key,
            'private_key': account.private_key,
            'account_type': account.account_type.value,
            'created_at': account.created_at
        }
    
    def import_account_data(self, account_data: Dict[str, Any]) -> Account:
        """Import account from exported data"""
        required_fields = ['address', 'public_key', 'private_key', 'account_type']
        
        for field in required_fields:
            if field not in account_data:
                raise Exception(f"Missing required field: {field}")
        
        # Validate data
        if not self._validate_private_key(account_data['private_key']):
            raise Exception("Invalid private key")
        
        if account_data['address'] != self._generate_address(account_data['public_key']):
            raise Exception("Address does not match public key")
        
        # Create account
        account = Account(
            address=account_data['address'],
            public_key=account_data['public_key'],
            private_key=account_data['private_key'],
            account_type=AccountType(account_data['account_type']),
            created_at=account_data.get('created_at', time.time()),
            last_used=time.time()
        )
        
        # Store account
        self.accounts[account.address] = account
        
        # Encrypt private key if encryption is enabled
        if self.config.encryption_enabled and self.master_password:
            self._encrypt_private_key(account)
        
        return account
    
    def _generate_key_pair(self) -> Tuple[str, str]:
        """Generate a new key pair"""
        # Generate random private key (32 bytes)
        private_key_bytes = secrets.token_bytes(32)
        private_key = private_key_bytes.hex()
        
        # Generate public key (simplified - in production use proper elliptic curve)
        public_key = hashlib.sha256(private_key_bytes).hexdigest()
        
        return private_key, public_key
    
    def _derive_public_key(self, private_key: str) -> str:
        """Derive public key from private key"""
        private_key_bytes = bytes.fromhex(private_key)
        return hashlib.sha256(private_key_bytes).hexdigest()
    
    def _generate_address(self, public_key: str) -> str:
        """Generate address from public key"""
        public_key_bytes = bytes.fromhex(public_key)
        address_hash = hashlib.sha256(public_key_bytes).digest()
        return "0x" + address_hash[:20].hex()
    
    def _validate_private_key(self, private_key: str) -> bool:
        """Validate private key format"""
        try:
            if len(private_key) != 64:  # 32 bytes in hex
                return False
            bytes.fromhex(private_key)
            return True
        except ValueError:
            return False
    
    def _sign_transaction(self, transaction: Transaction, private_key: str):
        """Sign a transaction"""
        # Create message to sign
        message = self._create_transaction_message(transaction)
        
        # Sign message (simplified - in production use proper cryptographic signing)
        signature = hashlib.sha256((message + private_key).encode()).hexdigest()
        transaction.signature = signature
    
    def _create_transaction_message(self, transaction: Transaction) -> str:
        """Create message for transaction signing"""
        return f"{transaction.from_address}{transaction.to_address}{transaction.value}{transaction.gas_limit}{transaction.gas_price}{transaction.nonce}{transaction.data.hex()}"
    
    def _calculate_transaction_hash(self, transaction: Transaction) -> str:
        """Calculate transaction hash"""
        message = self._create_transaction_message(transaction)
        return hashlib.sha256((message + transaction.signature).encode()).hexdigest()
    
    def _recover_public_key(self, transaction: Transaction) -> Optional[str]:
        """Recover public key from transaction signature"""
        # Simplified - in production use proper signature recovery
        message = self._create_transaction_message(transaction)
        return hashlib.sha256(message.encode()).hexdigest()
    
    def _verify_signature(self, transaction: Transaction, public_key: str) -> bool:
        """Verify transaction signature"""
        message = self._create_transaction_message(transaction)
        expected_signature = hashlib.sha256((message + public_key).encode()).hexdigest()
        return transaction.signature == expected_signature
    
    def _encrypt_private_key(self, account: Account):
        """Encrypt private key"""
        if not self.master_password:
            return
        
        # Simplified encryption - in production use proper encryption
        encrypted = base64.b64encode((account.private_key + self.master_password).encode()).decode()
        self.encrypted_keys[account.address] = encrypted
        account.private_key = ""  # Clear from memory
    
    def _decrypt_private_key(self, account: Account):
        """Decrypt private key"""
        if account.address not in self.encrypted_keys:
            return
        
        # Simplified decryption - in production use proper decryption
        encrypted = self.encrypted_keys[account.address]
        decrypted = base64.b64decode(encrypted).decode()
        account.private_key = decrypted[:-len(self.master_password)]
    
    def _verify_password(self, password: str) -> bool:
        """Verify master password"""
        return password == self.master_password
    
    def get_wallet_stats(self) -> Dict[str, Any]:
        """Get wallet statistics"""
        total_accounts = len(self.accounts)
        external_accounts = sum(1 for a in self.accounts.values() if a.account_type == AccountType.EXTERNAL)
        contract_accounts = sum(1 for a in self.accounts.values() if a.account_type == AccountType.CONTRACT)
        total_balance = sum(a.balance for a in self.accounts.values())
        
        return {
            'total_accounts': total_accounts,
            'external_accounts': external_accounts,
            'contract_accounts': contract_accounts,
            'total_balance': total_balance,
            'locked': self.locked,
            'encryption_enabled': self.config.encryption_enabled,
            'uptime': time.time() - getattr(self, 'start_time', time.time())
        }
