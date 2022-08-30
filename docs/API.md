# L1 Blockchain API Documentation

## Overview

This document describes the REST API for the L1 blockchain.

## Endpoints

### Wallet API

#### Create Wallet
- **POST** `/api/wallets`
- **Body**: `{"name": "wallet_name", "password": "password"}`
- **Response**: `{"success": true, "data": {...}}`

#### List Wallets
- **GET** `/api/wallets`
- **Response**: `{"success": true, "data": {"wallets": [...]}}`

#### Create Account
- **POST** `/api/accounts`
- **Body**: `{"account_type": "external"}`
- **Response**: `{"success": true, "data": {...}}`

### Transaction API

#### Create Transaction
- **POST** `/api/transactions`
- **Body**: `{"from_address": "0x...", "to_address": "0x...", "value": 1000}`
- **Response**: `{"success": true, "data": {...}}`

#### Transfer Tokens
- **POST** `/api/transactions/transfer`
- **Body**: `{"from_address": "0x...", "to_address": "0x...", "amount": 1000}`
- **Response**: `{"success": true, "data": {...}}`

## Error Handling

All API responses follow this format:

```json
{
  "success": true/false,
  "data": {...},
  "error": "error_message",
  "timestamp": 1234567890
}
```
