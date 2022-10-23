"""
Simple Wallet Example

This example demonstrates basic wallet operations including
account creation, transaction creation, and balance management.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from wallet import WalletManager, WalletConfig, AccountType

def main():
    """Main example function"""
    print("L1 Blockchain - Simple Wallet Example")
    print("=" * 40)
    
    # Create wallet manager
    wallet_manager = WalletManager()
    
    # Create a new wallet
    print("Creating wallet...")
    wallet = wallet_manager.create_wallet("example_wallet", "password123")
    print(f"✓ Wallet created: {wallet}")
    
    # Create accounts
    print("\nCreating accounts...")
    account1 = wallet_manager.create_account(AccountType.EXTERNAL)
    account2 = wallet_manager.create_account(AccountType.EXTERNAL)
    
    print(f"✓ Account 1: {account1.address}")
    print(f"✓ Account 2: {account2.address}")
    
    # Set initial balances
    print("\nSetting initial balances...")
    wallet_manager.get_current_wallet().set_account_balance(account1.address, 1000000)
    wallet_manager.get_current_wallet().set_account_balance(account2.address, 500000)
    
    print(f"✓ Account 1 balance: {wallet_manager.get_current_wallet().get_account_balance(account1.address)}")
    print(f"✓ Account 2 balance: {wallet_manager.get_current_wallet().get_account_balance(account2.address)}")
    
    # Create a transaction
    print("\nCreating transaction...")
    try:
        transaction = wallet_manager.create_transaction(
            account1.address,
            account2.address,
            100000,  # 100k tokens
            21000,   # Gas limit
            20000000000  # Gas price
        )
        print(f"✓ Transaction created: {transaction.hash}")
        print(f"  From: {transaction.from_address}")
        print(f"  To: {transaction.to_address}")
        print(f"  Value: {transaction.value}")
        print(f"  Gas: {transaction.gas_limit}")
    except Exception as e:
        print(f"✗ Error creating transaction: {e}")
    
    # Transfer tokens
    print("\nTransferring tokens...")
    try:
        transfer_tx = wallet_manager.transfer(
            account1.address,
            account2.address,
            50000  # 50k tokens
        )
        print(f"✓ Transfer completed: {transfer_tx.hash}")
        
        # Check new balances
        balance1 = wallet_manager.get_current_wallet().get_account_balance(account1.address)
        balance2 = wallet_manager.get_current_wallet().get_account_balance(account2.address)
        
        print(f"✓ Account 1 new balance: {balance1}")
        print(f"✓ Account 2 new balance: {balance2}")
    except Exception as e:
        print(f"✗ Error transferring tokens: {e}")
    
    # List all accounts
    print("\nAll accounts:")
    accounts = wallet_manager.get_all_accounts()
    for i, account in enumerate(accounts, 1):
        balance = wallet_manager.get_current_wallet().get_account_balance(account.address)
        print(f"  {i}. {account.address} - Balance: {balance}")
    
    # Get wallet statistics
    print("\nWallet statistics:")
    stats = wallet_manager.get_wallet_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\nExample completed successfully!")

if __name__ == '__main__':
    main()
