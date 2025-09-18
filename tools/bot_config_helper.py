import json
import os

def load_deployed_addresses():
    """Load deployed contract addresses from the JSON file"""
    try:
        with open('deployed-addresses.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print("deployed-addresses.json not found. Using default addresses.")
        return {
            "MyContract": "0x5FbDB2315678afecb367f032d93F642f64180aa3",
            "SimpleStorage": "0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512", 
            "MockERC20": "0x9fE46736679d2D9a65F0992F2272dE9f3c7fa6e0",
            "CrosuiteAirdropTip": "0xCf7Ed3AccA5a467e9e704C703E8D87F634fB0Fc9"
        }

def update_bot_config():
    """Update the bot configuration with deployed addresses"""
    addresses = load_deployed_addresses()
    
    # Create environment file for the bot
    env_content = f"""# Contract Addresses
CONTRACT_ADDRESS={addresses['MyContract']}
CROSUITE_AIRDROP_ADDRESS={addresses['CrosuiteAirdropTip']}
MOCK_ERC20_ADDRESS={addresses['MockERC20']}

# Network Configuration
CRONOS_RPC=http://127.0.0.1:8545

# Discord Configuration (update these with your actual values)
DISCORD_TOKEN=your_discord_bot_token_here
STATS_CHANNEL_ID=your_stats_channel_id_here
ALERTS_CHANNEL_ID=your_alerts_channel_id_here

# API Keys (update these with your actual values)
COVALENT_API_KEY=your_covalent_api_key_here
COINGECKO_TOKEN_ID=your_coingecko_token_id_here

# DEX Configuration (optional)
DEX_PAIR_ADDRESS=your_dex_pair_address_here

# Private Key (for airdrop claims - optional but recommended)
PRIVATE_KEY=your_private_key_here
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("✅ .env file created with deployed contract addresses")
    print("📋 Please update the following values in the .env file:")
    print("   - DISCORD_TOKEN: Your Discord bot token")
    print("   - STATS_CHANNEL_ID: Your stats channel ID")
    print("   - ALERTS_CHANNEL_ID: Your alerts channel ID") 
    print("   - COVALENT_API_KEY: Your Covalent API key")
    print("   - COINGECKO_TOKEN_ID: Your CoinGecko token ID")
    print("   - PRIVATE_KEY: Your wallet private key (for airdrop claims)")
    
    return addresses

if __name__ == "__main__":
    update_bot_config()
