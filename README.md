# Crosuite Discord Bot

A comprehensive Discord bot for token-based community management on blockchain networks. This bot integrates smart contracts with Discord functionality to automate community engagement, airdrops, role management, and holder analytics.

## 🚀 Features

### Core Functionality
- **Wallet Integration**: Link Ethereum wallets to Discord accounts
- **Token Balance Checking**: Real-time balance verification
- **Automated Role Management**: Assign Discord roles based on token holdings
- **Airdrop System**: Create and manage token airdrops
- **Holder Analytics**: Real-time holder distribution statistics
- **Trade Monitoring**: Track buy/sell transactions with alerts

### Commands Overview
- `/linkwallet` - Link your wallet to Discord
- `/mywallet` - View linked wallets and token balances
- `/createairdrop` - Create airdrop campaigns (Admin)
- `/claimairdrop` - Claim eligible airdrops
- `/refreshrole` - Update roles based on current holdings
- `/setroles` - Configure role tiers (Admin)
- `!holderstats` - View token holder statistics
- `!startalerts` - Start trade monitoring (Admin)

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│     Discord     │◄──►│   Python Bot    │◄──►│   Blockchain    │
│   (Frontend)    │    │   (Backend)     │    │  (Smart Contracts)│
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Project Structure
```
smart/
├── bot_modules/           # Core bot functionality
│   ├── core/             # Core utilities (config, blockchain)
│   ├── commands/         # Discord command handlers
│   ├── ui/               # User interface components
│   └── monitors/         # Monitoring and alerting
├── blockchain/           # Smart contracts and deployment
├── config/              # Configuration files
├── docs/                # Documentation
├── tests/               # Test files
├── tools/               # Utility scripts
└── main.py              # Bot entry point
```

## 🛠️ Technology Stack

- **Backend**: Python 3.7+
- **Discord Framework**: discord.py v2+
- **Blockchain**: web3.py, Solidity
- **Development**: Hardhat, Node.js
- **APIs**: CoinGecko, Covalent (optional)

## 📦 Installation

### Prerequisites
- Python 3.7 or higher
- Node.js 16 or higher
- Git

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone https://github.com/emmanuelchukwuemka/decord-bot.git
   cd decord-bot
   ```

2. **Install Python dependencies**
   ```bash
   pip install web3 discord.py python-dotenv aiohttp matplotlib pytz
   ```

3. **Install Node.js dependencies**
   ```bash
   npm install
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration - see docs/ENVIRONMENT_SETUP.md for detailed guide
   ```

5. **Deploy smart contracts (for development)**
   ```bash
   npx hardhat node
   npx hardhat run scripts/deploy.js --network localhost
   ```

6. **Run the bot**
   ```bash
   python main.py
   ```

## ⚙️ Configuration

### Required Environment Variables
```env
DISCORD_TOKEN=your_discord_bot_token
CONTRACT_ADDRESS=your_token_contract_address
CRONOS_RPC=your_rpc_endpoint
PRIVATE_KEY=your_wallet_private_key
ALERTS_CHANNEL_ID=discord_channel_id
STATS_CHANNEL_ID=discord_channel_id
```

### Optional Configuration
```env
COINGECKO_TOKEN_ID=your_token_id
DEX_PAIR_ADDRESS=dex_pair_contract_address
COVALENT_API_KEY=your_api_key
```

## 🧪 Testing

Run the test suite:
```bash
# Test blockchain connection
python tests/test_bot_connection.py

# Test airdrop functionality
python tests/test_airdrop_functionality.py

# Full integration test
python tests/final_integration_test.py
```

## 📚 Documentation

- [Environment Setup](docs/ENVIRONMENT_SETUP.md) - **Complete .env configuration guide**
- [Project Structure](docs/PROJECT_STRUCTURE.md) - Detailed project organization
- [API Documentation](docs/API.md) - Command and function reference
- [Setup Guide](docs/SETUP.md) - Detailed setup instructions
- [Smart Contracts](docs/CONTRACTS.md) - Contract documentation

## 🚨 Security

- Store private keys securely using environment variables
- Never commit `.env` files to version control
- Use proper Discord permissions for admin commands
- Validate all wallet addresses and inputs

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

If you encounter any issues:
1. Check the [documentation](docs/)
2. Review existing [issues](https://github.com/emmanuelchukwuemka/decord-bot/issues)
3. Create a new issue with detailed information

## 🚀 Roadmap

- [ ] Multi-chain support
- [ ] Advanced analytics dashboard
- [ ] NFT integration
- [ ] Governance features
- [ ] Mobile app companion

---

**Built with ❤️ for the blockchain community**