"""
Configuration module for Crosuite Bot
Contains environment variables, constants, and configuration settings
"""

import os
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Discord Configuration
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')

# Blockchain Configuration
CRONOS_RPC = os.getenv('CRONOS_RPC')
CONTRACT_ADDRESS = os.getenv('CONTRACT_ADDRESS', '0x5C7F8A570d578ED84E63fdFA7b1eE72dEae1AE23')  # Default to WCRO token address
PRIVATE_KEY = os.getenv('PRIVATE_KEY')

# API Keys
COVALENT_API_KEY = os.getenv('COVALENT_API_KEY')
COINGECKO_TOKEN_ID = os.getenv('COINGECKO_TOKEN_ID')

# Channel Configuration
STATS_CHANNEL_ID = os.getenv('STATS_CHANNEL_ID')
ALERTS_CHANNEL_ID = os.getenv('ALERTS_CHANNEL_ID')
DEX_PAIR_ADDRESS = os.getenv('DEX_PAIR_ADDRESS')

# Fallback RPC Endpoints
RPC_ENDPOINTS = [
    'https://evm.cronos.org',
    'https://cronos-rpc.publicnode.com',
    'wss://cronos-testnet-3.crypto.org:8546',
]

# Token Addresses to Query
TOKEN_ADDRESSES = [
    '0x5C7F8A570d578ED84E63fdFA7b1eE72dEae1AE23',  # WCRO token
    # Add more token addresses as needed
]

# Native CRO Address Convention
NATIVE_CRO_ADDRESS = '0x0000000000000000000000000000000000000000'

# Default Role Tiers
DEFAULT_ROLE_TIERS = {
    'Tier 1': 1000,
    'Tier 2': 5000,
    'Tier 3': 10000
}

# DEX Pair ABI
PAIR_ABI = [
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "sender", "type": "address"},
            {"indexed": False, "name": "amount0In", "type": "uint256"},
            {"indexed": False, "name": "amount1In", "type": "uint256"},
            {"indexed": False, "name": "amount0Out", "type": "uint256"},
            {"indexed": False, "name": "amount1Out", "type": "uint256"},
            {"indexed": True, "name": "to", "type": "address"}
        ],
        "name": "Swap",
        "type": "event"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "token0",
        "outputs": [{"name": "", "type": "address"}],
        "payable": False,
        "stateMutability": "view",
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "token1",
        "outputs": [{"name": "", "type": "address"}],
        "payable": False,
        "stateMutability": "view",
        "type": "function"
    }
]

# ERC20 ABI
ERC20_ABI = [
    {
        "constant": True,
        "inputs": [],
        "name": "totalSupply",
        "outputs": [{"name": "", "type": "uint256"}],
        "payable": False,
        "stateMutability": "view",
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "payable": False,
        "stateMutability": "view",
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "payable": False,
        "stateMutability": "view",
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "symbol",
        "outputs": [{"name": "", "type": "string"}],
        "payable": False,
        "stateMutability": "view",
        "type": "function"
    },
    {
        "constant": False,
        "inputs": [
            {"name": "_to", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "transfer",
        "outputs": [{"name": "success", "type": "bool"}],
        "payable": False,
        "stateMutability": "nonpayable",
        "type": "function"
    }
]

# Global Data Stores (moved from main bot file)
# These will be populated by the main bot
user_wallets = {}  # user_id -> list of wallet addresses
airdrop_campaigns = {}  # campaign_id -> campaign data
processed_transactions = {}  # tx_hash -> timestamp
recent_trades = []  # list of recent trade data
role_configurations = {}  # guild_id -> role config
token_metadata_cache = {}  # token_address -> metadata
wallet_balance_cache = {}  # user_id:wallet -> cached data
previous_holder_stats = {
    'total_holders': None,
    'top_10': None
}

# Price cache
token_price_cache = {"price": 0, "last_update": 0}
last_processed_block = 0

def validate_config():
    """Validate required configuration variables"""
    required_vars = [DISCORD_TOKEN, CONTRACT_ADDRESS]
    missing_vars = [var for var, value in zip(['DISCORD_TOKEN', 'CONTRACT_ADDRESS'], required_vars) if not value]
    
    if missing_vars:
        logger.error(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        return False
    
    return True