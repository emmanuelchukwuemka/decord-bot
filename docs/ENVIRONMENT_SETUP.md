# Environment Setup Guide

This guide will help you configure your `.env` file for the Crosuite Discord Bot.

## 🚨 Security First

**NEVER commit your actual `.env` file to Git!** It contains sensitive information like:
- Private keys
- API tokens  
- Discord bot tokens

## 📋 Setup Steps

### 1. Create Your Environment File
```bash
cp .env.example .env
```

### 2. Configure Required Settings

#### Discord Configuration (REQUIRED)
Get these from [Discord Developer Portal](https://discord.com/developers/applications):

```env
DISCORD_TOKEN=your_actual_discord_bot_token
STATS_CHANNEL_ID=your_stats_channel_id  
ALERTS_CHANNEL_ID=your_alerts_channel_id
```

**How to get Discord Token:**
1. Go to Discord Developer Portal
2. Create a new application or select existing one
3. Go to "Bot" section
4. Copy the token

**How to get Channel IDs:**
1. Enable Developer Mode in Discord
2. Right-click on channel
3. Select "Copy ID"

#### Blockchain Configuration
```env
# Your deployed token contract address
CONTRACT_ADDRESS=0x[your_contract_address]

# RPC endpoint
CRONOS_RPC=https://evm.cronos.org  # For mainnet
# CRONOS_RPC=http://127.0.0.1:8545  # For local development
```

### 3. Optional Configuration

#### Airdrop System
```env
# Your deployed airdrop contract
CROSUITE_AIRDROP_ADDRESS=0x[your_airdrop_contract]

# Private key for airdrop transactions (KEEP SECURE!)
PRIVATE_KEY=0x[your_private_key]
```

#### Price Tracking
```env
# Get from CoinGecko API
COINGECKO_TOKEN_ID=your_token_id
```

#### Trading Alerts
```env
# DEX pair contract for monitoring trades
DEX_PAIR_ADDRESS=0x[your_dex_pair_address]
```

#### Blockchain Analytics
```env
# Get from Covalent HQ
COVALENT_API_KEY=ckey_[your_api_key]
```

## 🔧 Development vs Production

### Local Development
Use local Hardhat node for testing:
```env
CRONOS_RPC=http://127.0.0.1:8545
CONTRACT_ADDRESS=0x5FbDB2315678afecb367f032d93F642f64180aa3
```

### Production (Cronos Mainnet)
Use real network and contracts:
```env
CRONOS_RPC=https://evm.cronos.org
CONTRACT_ADDRESS=[your_deployed_contract_address]
```

## 🛡️ Security Best Practices

### Private Key Security
- **Never share your private key**
- **Use a dedicated wallet for the bot**
- **Fund only what's needed for airdrops**
- **Consider using hardware wallets for large amounts**

### Environment File Protection
```bash
# Make sure .env is in .gitignore
echo ".env" >> .gitignore

# Set proper file permissions (Linux/Mac)
chmod 600 .env
```

### API Key Management
- **Rotate keys regularly**
- **Use API key restrictions when available**
- **Monitor API usage for unusual activity**

## ✅ Verification

Test your configuration:
```bash
python tests/test_bot_connection.py
```

## 🆘 Troubleshooting

### Common Issues

1. **Invalid Discord Token**
   - Check token is correct
   - Ensure bot has proper permissions
   - Verify bot is invited to server

2. **RPC Connection Failed**
   - Check RPC URL is correct
   - Verify network is accessible
   - Try alternative RPC endpoints

3. **Contract Address Invalid**
   - Ensure address is checksummed
   - Verify contract is deployed
   - Check network matches RPC

### Getting Help

If you encounter issues:
1. Check the troubleshooting section above
2. Review bot logs for error messages
3. Open an issue on GitHub with details

---

**Remember: Security first! Never commit sensitive information to version control.**