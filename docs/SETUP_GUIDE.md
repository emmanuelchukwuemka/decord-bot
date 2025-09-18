# Crosuite Bot Setup Guide

## 🚀 Quick Start

### 1. Prerequisites
- Node.js (v16+)
- Python 3.8+
- Hardhat
- Discord Bot Token

### 2. Installation

```bash
# Install Node.js dependencies
npm install

# Install Python dependencies
pip install web3 discord.py python-dotenv aiohttp matplotlib pytz
```

### 3. Deploy Contracts

```bash
# Start Hardhat node (in one terminal)
npx hardhat node

# Deploy contracts (in another terminal)
npx hardhat run scripts/deploy.js --network localhost
```

### 4. Configure Bot

Update the `.env` file with your actual values:

```env
# Contract Addresses (auto-populated from deployment)
CONTRACT_ADDRESS=0x5FbDB2315678afecb367f032d93F642f64180aa3
CROSUITE_AIRDROP_ADDRESS=0xCf7Ed3AccA5a467e9e704C703E8D87F634fB0Fc9
MOCK_ERC20_ADDRESS=0x9fE46736679d2D9a65F0992F2272dE9f3c7fa6e0

# Network Configuration
CRONOS_RPC=http://127.0.0.1:8545

# Discord Configuration (REQUIRED - update these)
DISCORD_TOKEN=your_discord_bot_token_here
STATS_CHANNEL_ID=your_stats_channel_id_here
ALERTS_CHANNEL_ID=your_alerts_channel_id_here

# API Keys (OPTIONAL but recommended)
COVALENT_API_KEY=your_covalent_api_key_here
COINGECKO_TOKEN_ID=your_coingecko_token_id_here

# DEX Configuration (optional)
DEX_PAIR_ADDRESS=your_dex_pair_address_here

# Private Key (for airdrop claims - optional but recommended)
PRIVATE_KEY=your_private_key_here
```

### 5. Run the Bot

```bash
python crosuite_bot.py
```

## 📋 Bot Features

### ✅ Working Features
- **Wallet Linking**: Users can link their wallets with `/linkwallet`
- **Balance Checking**: View token balances with `/mywallet`
- **Airdrop Creation**: Admins can create airdrops with `/createairdrop`
- **Airdrop Claims**: Users can claim airdrops with `/claimairdrop`
- **Role Management**: Auto-assign roles based on token holdings with `/refreshrole`
- **Holder Statistics**: View top holders and distribution with `/holderstats`

### 🔧 Configuration Commands
- `/setroles` - Configure token-based roles (Admin only)
- `!sync` - Sync slash commands (Admin only)
- `!commands` - Show all available commands

## 🎯 Contract Addresses

The following contracts have been deployed and tested:

| Contract | Address |
|----------|---------|
| **MyContract** | `0x5FbDB2315678afecb367f032d93F642f64180aa3` |
| **SimpleStorage** | `0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512` |
| **MockERC20 (TEST)** | `0x9fE46736679d2D9a65F0992F2272dE9f3c7fa6e0` |
| **CrosuiteAirdropTip** | `0xCf7Ed3AccA5a467e9e704C703E8D87F634fB0Fc9` |

## 🧪 Testing

All contracts have been tested and are fully functional:

```bash
# Test contract connections
python test_bot_connection.py

# Test airdrop functionality
python test_airdrop_functionality.py
```

## 🔄 Deployment Script

The deployment script (`scripts/deploy.js`) automatically:
1. Deploys all contracts
2. Saves addresses to `deployed-addresses.json`
3. Configures the CrosuiteAirdropTip with the MockERC20 token

## 📊 Environment Variables

### Required:
- `DISCORD_TOKEN` - Your Discord bot token
- `STATS_CHANNEL_ID` - Channel ID for holder statistics
- `ALERTS_CHANNEL_ID` - Channel ID for trade alerts

### Optional but Recommended:
- `COVALENT_API_KEY` - For holder statistics
- `COINGECKO_TOKEN_ID` - For price data
- `PRIVATE_KEY` - For airdrop claim transactions

## 🚨 Troubleshooting

### Common Issues:

1. **"Invalid wallet address"**
   - Ensure the address is a valid Ethereum address

2. **"No tokens found"**
   - Check that the contract addresses in `.env` match the deployed addresses

3. **"Transaction failed"**
   - Ensure the Hardhat node is running
   - Check that the PRIVATE_KEY has sufficient funds

4. **Discord commands not showing**
   - Run `!sync` command to sync slash commands

### Testing Commands:

```bash
# Check if contracts are deployed correctly
npx hardhat run scripts/deploy.js --network localhost

# Test bot connection to contracts
python test_bot_connection.py

# Test airdrop functionality
python test_airdrop_functionality.py
```

## 📝 Next Steps

1. **Customize Token**: Replace MockERC20 with your actual token contract
2. **Configure DEX**: Set up DEX pair monitoring for trade alerts
3. **Set Up APIs**: Get Covalent and CoinGecko API keys for enhanced features
4. **Deploy to Mainnet**: Update Hardhat config for mainnet deployment
5. **Add More Features**: Extend the bot with additional functionality

## 🆘 Support

If you encounter any issues:
1. Check that all dependencies are installed
2. Verify contract addresses in `.env` match deployed addresses
3. Ensure the Hardhat node is running on port 8545
4. Check Discord bot permissions and channel IDs

Enjoy using Crosuite Bot! 🎉
