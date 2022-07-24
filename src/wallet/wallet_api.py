"""
Wallet API Interface

This module provides a REST API interface for wallet operations,
enabling external applications to interact with the wallet system.
"""

import json
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from flask import Flask, request, jsonify, Response
from .wallet_manager import WalletManager, WalletInfo
from .wallet_core import Account, Transaction, AccountType, WalletConfig

@dataclass
class APIResponse:
    """Standard API response format"""
    success: bool
    data: Any = None
    error: str = None
    timestamp: float = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()

class WalletAPI:
    """Wallet REST API"""
    
    def __init__(self, wallet_manager: WalletManager, host: str = "0.0.0.0", port: int = 5000):
        self.wallet_manager = wallet_manager
        self.host = host
        self.port = port
        self.app = Flask(__name__)
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup API routes"""
        
        # Wallet management routes
        self.app.route('/api/wallets', methods=['GET'])(self.list_wallets)
        self.app.route('/api/wallets', methods=['POST'])(self.create_wallet)
        self.app.route('/api/wallets/<name>', methods=['GET'])(self.get_wallet)
        self.app.route('/api/wallets/<name>', methods=['DELETE'])(self.delete_wallet)
        self.app.route('/api/wallets/<name>/load', methods=['POST'])(self.load_wallet)
        self.app.route('/api/wallets/<name>/export', methods=['GET'])(self.export_wallet)
        self.app.route('/api/wallets/import', methods=['POST'])(self.import_wallet)
        
        # Account management routes
        self.app.route('/api/accounts', methods=['GET'])(self.list_accounts)
        self.app.route('/api/accounts', methods=['POST'])(self.create_account)
        self.app.route('/api/accounts/<address>', methods=['GET'])(self.get_account)
        self.app.route('/api/accounts/<address>', methods=['DELETE'])(self.delete_account)
        self.app.route('/api/accounts/import', methods=['POST'])(self.import_account)
        self.app.route('/api/accounts/<address>/export', methods=['GET'])(self.export_account)
        
        # Transaction routes
        self.app.route('/api/transactions', methods=['GET'])(self.list_transactions)
        self.app.route('/api/transactions', methods=['POST'])(self.create_transaction)
        self.app.route('/api/transactions/<tx_hash>/sign', methods=['POST'])(self.sign_transaction)
        self.app.route('/api/transactions/transfer', methods=['POST'])(self.transfer)
        
        # Wallet operations routes
        self.app.route('/api/wallet/switch', methods=['POST'])(self.switch_wallet)
        self.app.route('/api/wallet/stats', methods=['GET'])(self.get_wallet_stats)
        self.app.route('/api/wallet/balance/<address>', methods=['GET'])(self.get_balance)
        self.app.route('/api/wallet/balance/<address>', methods=['POST'])(self.set_balance)
        
        # Health check
        self.app.route('/api/health', methods=['GET'])(self.health_check)
    
    def run(self, debug: bool = False):
        """Run the API server"""
        self.app.run(host=self.host, port=self.port, debug=debug)
    
    def _create_response(self, success: bool, data: Any = None, error: str = None) -> Response:
        """Create standardized API response"""
        response = APIResponse(success=success, data=data, error=error)
        return jsonify(response.__dict__)
    
    def _get_request_data(self) -> Dict[str, Any]:
        """Get request data from JSON body"""
        try:
            return request.get_json() or {}
        except Exception:
            return {}
    
    def list_wallets(self):
        """List all wallets"""
        try:
            wallets = self.wallet_manager.list_wallets()
            wallet_data = []
            for wallet in wallets:
                wallet_data.append({
                    'name': wallet.name,
                    'version': wallet.version,
                    'created_at': wallet.created_at,
                    'last_modified': wallet.last_modified,
                    'account_count': wallet.account_count,
                    'encrypted': wallet.encrypted
                })
            
            return self._create_response(True, {'wallets': wallet_data})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def create_wallet(self):
        """Create a new wallet"""
        try:
            data = self._get_request_data()
            name = data.get('name')
            password = data.get('password')
            
            if not name:
                return self._create_response(False, error="Wallet name is required")
            
            wallet = self.wallet_manager.create_wallet(name, password)
            
            return self._create_response(True, {'message': f'Wallet {name} created successfully'})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def get_wallet(self, name: str):
        """Get wallet information"""
        try:
            if name not in self.wallet_manager.wallets:
                return self._create_response(False, error="Wallet not found")
            
            wallet_info = next(w for w in self.wallet_manager.list_wallets() if w.name == name)
            
            return self._create_response(True, {
                'name': wallet_info.name,
                'version': wallet_info.version,
                'created_at': wallet_info.created_at,
                'last_modified': wallet_info.last_modified,
                'account_count': wallet_info.account_count,
                'encrypted': wallet_info.encrypted
            })
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def delete_wallet(self, name: str):
        """Delete a wallet"""
        try:
            data = self._get_request_data()
            password = data.get('password')
            
            success = self.wallet_manager.delete_wallet(name, password)
            
            if success:
                return self._create_response(True, {'message': f'Wallet {name} deleted successfully'})
            else:
                return self._create_response(False, error="Failed to delete wallet")
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def load_wallet(self, name: str):
        """Load a wallet"""
        try:
            data = self._get_request_data()
            password = data.get('password')
            
            wallet = self.wallet_manager.load_wallet(name, password)
            
            return self._create_response(True, {'message': f'Wallet {name} loaded successfully'})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def export_wallet(self, name: str):
        """Export wallet data"""
        try:
            data = self._get_request_data()
            password = data.get('password')
            
            wallet_data = self.wallet_manager.export_wallet(name, password)
            
            return self._create_response(True, {'wallet_data': wallet_data})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def import_wallet(self):
        """Import wallet data"""
        try:
            data = self._get_request_data()
            wallet_data = data.get('wallet_data')
            password = data.get('password')
            
            if not wallet_data:
                return self._create_response(False, error="Wallet data is required")
            
            wallet = self.wallet_manager.import_wallet(wallet_data, password)
            
            return self._create_response(True, {'message': f'Wallet {wallet_data["name"]} imported successfully'})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def list_accounts(self):
        """List accounts in current wallet"""
        try:
            accounts = self.wallet_manager.get_all_accounts()
            account_data = []
            
            for account in accounts:
                account_data.append({
                    'address': account.address,
                    'public_key': account.public_key,
                    'account_type': account.account_type.value,
                    'balance': account.balance,
                    'nonce': account.nonce,
                    'created_at': account.created_at,
                    'last_used': account.last_used
                })
            
            return self._create_response(True, {'accounts': account_data})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def create_account(self):
        """Create a new account"""
        try:
            data = self._get_request_data()
            account_type = AccountType(data.get('account_type', 'external'))
            
            account = self.wallet_manager.create_account(account_type)
            
            return self._create_response(True, {
                'address': account.address,
                'public_key': account.public_key,
                'account_type': account.account_type.value,
                'created_at': account.created_at
            })
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def get_account(self, address: str):
        """Get account information"""
        try:
            account = self.wallet_manager.get_account(address)
            
            if not account:
                return self._create_response(False, error="Account not found")
            
            return self._create_response(True, {
                'address': account.address,
                'public_key': account.public_key,
                'account_type': account.account_type.value,
                'balance': account.balance,
                'nonce': account.nonce,
                'created_at': account.created_at,
                'last_used': account.last_used
            })
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def delete_account(self, address: str):
        """Delete an account"""
        try:
            data = self._get_request_data()
            password = data.get('password')
            
            success = self.wallet_manager.delete_account(address, password)
            
            if success:
                return self._create_response(True, {'message': f'Account {address} deleted successfully'})
            else:
                return self._create_response(False, error="Failed to delete account")
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def import_account(self):
        """Import an account"""
        try:
            data = self._get_request_data()
            private_key = data.get('private_key')
            account_type = AccountType(data.get('account_type', 'external'))
            
            if not private_key:
                return self._create_response(False, error="Private key is required")
            
            account = self.wallet_manager.import_account(private_key, account_type)
            
            return self._create_response(True, {
                'address': account.address,
                'public_key': account.public_key,
                'account_type': account.account_type.value,
                'created_at': account.created_at
            })
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def export_account(self, address: str):
        """Export account data"""
        try:
            data = self._get_request_data()
            password = data.get('password')
            
            wallet = self.wallet_manager.get_current_wallet()
            if not wallet:
                return self._create_response(False, error="No wallet selected")
            
            account_data = wallet.export_account(address, password)
            
            return self._create_response(True, {'account_data': account_data})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def list_transactions(self):
        """List transaction history"""
        try:
            data = self._get_request_data()
            address = data.get('address')
            
            transactions = self.wallet_manager.get_transaction_history(address)
            transaction_data = []
            
            for tx_history in transactions:
                transaction_data.append({
                    'hash': tx_history.transaction.hash,
                    'from_address': tx_history.transaction.from_address,
                    'to_address': tx_history.transaction.to_address,
                    'value': tx_history.transaction.value,
                    'gas_limit': tx_history.transaction.gas_limit,
                    'gas_price': tx_history.transaction.gas_price,
                    'nonce': tx_history.transaction.nonce,
                    'data': tx_history.transaction.data.hex(),
                    'signature': tx_history.transaction.signature,
                    'block_height': tx_history.block_height,
                    'status': tx_history.status,
                    'timestamp': tx_history.timestamp,
                    'gas_used': tx_history.gas_used
                })
            
            return self._create_response(True, {'transactions': transaction_data})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def create_transaction(self):
        """Create a new transaction"""
        try:
            data = self._get_request_data()
            from_address = data.get('from_address')
            to_address = data.get('to_address')
            value = data.get('value')
            gas_limit = data.get('gas_limit')
            gas_price = data.get('gas_price')
            tx_data = data.get('data', '')
            
            if not all([from_address, to_address, value is not None]):
                return self._create_response(False, error="Missing required fields")
            
            # Convert hex data to bytes
            if tx_data:
                tx_data = bytes.fromhex(tx_data)
            else:
                tx_data = b''
            
            transaction = self.wallet_manager.create_transaction(
                from_address, to_address, value, gas_limit, gas_price, tx_data
            )
            
            return self._create_response(True, {
                'hash': transaction.hash,
                'from_address': transaction.from_address,
                'to_address': transaction.to_address,
                'value': transaction.value,
                'gas_limit': transaction.gas_limit,
                'gas_price': transaction.gas_price,
                'nonce': transaction.nonce,
                'data': transaction.data.hex(),
                'signature': transaction.signature
            })
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def sign_transaction(self, tx_hash: str):
        """Sign a transaction"""
        try:
            data = self._get_request_data()
            from_address = data.get('from_address')
            
            if not from_address:
                return self._create_response(False, error="From address is required")
            
            # Find transaction by hash
            transaction = None
            for tx_history in self.wallet_manager.transaction_history:
                if tx_history.transaction.hash == tx_hash:
                    transaction = tx_history.transaction
                    break
            
            if not transaction:
                return self._create_response(False, error="Transaction not found")
            
            success = self.wallet_manager.sign_transaction(transaction, from_address)
            
            if success:
                return self._create_response(True, {'message': 'Transaction signed successfully'})
            else:
                return self._create_response(False, error="Failed to sign transaction")
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def transfer(self):
        """Transfer tokens"""
        try:
            data = self._get_request_data()
            from_address = data.get('from_address')
            to_address = data.get('to_address')
            amount = data.get('amount')
            gas_limit = data.get('gas_limit')
            gas_price = data.get('gas_price')
            
            if not all([from_address, to_address, amount is not None]):
                return self._create_response(False, error="Missing required fields")
            
            transaction = self.wallet_manager.transfer(
                from_address, to_address, amount, gas_limit, gas_price
            )
            
            return self._create_response(True, {
                'hash': transaction.hash,
                'from_address': transaction.from_address,
                'to_address': transaction.to_address,
                'value': transaction.value,
                'gas_limit': transaction.gas_limit,
                'gas_price': transaction.gas_price,
                'nonce': transaction.nonce,
                'signature': transaction.signature
            })
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def switch_wallet(self):
        """Switch current wallet"""
        try:
            data = self._get_request_data()
            name = data.get('name')
            
            if not name:
                return self._create_response(False, error="Wallet name is required")
            
            success = self.wallet_manager.switch_wallet(name)
            
            if success:
                return self._create_response(True, {'message': f'Switched to wallet {name}'})
            else:
                return self._create_response(False, error="Failed to switch wallet")
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def get_wallet_stats(self):
        """Get wallet statistics"""
        try:
            stats = self.wallet_manager.get_wallet_stats()
            return self._create_response(True, {'stats': stats})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def get_balance(self, address: str):
        """Get account balance"""
        try:
            wallet = self.wallet_manager.get_current_wallet()
            if not wallet:
                return self._create_response(False, error="No wallet selected")
            
            balance = wallet.get_account_balance(address)
            
            return self._create_response(True, {'balance': balance})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def set_balance(self, address: str):
        """Set account balance"""
        try:
            data = self._get_request_data()
            balance = data.get('balance')
            
            if balance is None:
                return self._create_response(False, error="Balance is required")
            
            wallet = self.wallet_manager.get_current_wallet()
            if not wallet:
                return self._create_response(False, error="No wallet selected")
            
            wallet.set_account_balance(address, balance)
            
            return self._create_response(True, {'message': f'Balance set to {balance}'})
        except Exception as e:
            return self._create_response(False, error=str(e))
    
    def health_check(self):
        """Health check endpoint"""
        try:
            current_wallet = self.wallet_manager.get_current_wallet()
            wallet_count = len(self.wallet_manager.wallets)
            
            return self._create_response(True, {
                'status': 'healthy',
                'wallet_count': wallet_count,
                'current_wallet': current_wallet is not None,
                'timestamp': time.time()
            })
        except Exception as e:
            return self._create_response(False, error=str(e))
