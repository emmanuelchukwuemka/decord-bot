"""
Blockchain utilities module for Crosuite Bot
Handles Web3 connection, contract initialization, and blockchain interactions
"""

import time
import json
from web3 import Web3
# Import with type ignore to handle version differences
try:
    from web3.providers import HTTPProvider, WebSocketProvider
except ImportError:
    from web3.providers import HTTPProvider
    WebSocketProvider = None
from web3.exceptions import InvalidAddress
from .config import (
    logger, CRONOS_RPC, RPC_ENDPOINTS, CONTRACT_ADDRESS, 
    ERC20_ABI, PRIVATE_KEY
)

# Global variables that will be set by initialize_blockchain()
w3 = None
is_websocket = False
contract = None

def connect_to_rpc():
    """
    Try connecting to available RPC endpoints
    Returns: (Web3 instance, is_websocket_boolean) or (None, False) if all fail
    """
    endpoints = [CRONOS_RPC] if CRONOS_RPC else []
    endpoints.extend([rpc for rpc in RPC_ENDPOINTS if rpc not in endpoints])
    
    for rpc in endpoints:
        is_ws = rpc.startswith(('ws://', 'wss://'))
        try:
            logger.info(f"[DEBUG] Attempting to connect to RPC: {rpc}")
            start_time = time.time()
            
            # Use Web3's auto provider detection for simpler compatibility
            web3_instance = Web3(Web3.HTTPProvider(rpc))
            # Note: WebSocket support can be added later if needed
            
            if web3_instance.is_connected():
                latency = (time.time() - start_time) * 1000  # Latency in milliseconds
                logger.info(f"✅ Connected to RPC: {rpc} (Block: {web3_instance.eth.block_number}, Latency: {latency:.2f}ms)")
                return web3_instance, is_ws
            else:
                logger.error(f"❌ Failed to connect to RPC: {rpc}")
                
        except Exception as e:
            logger.error(f"❌ Error connecting to RPC {rpc}: {str(e)}")
    
    logger.error("❌ All RPC connection attempts failed")
    return None, False

def load_contract_abi():
    """Load contract ABI from blockchain/token_contract_abi.json"""
    try:
        with open('blockchain/token_contract_abi.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error("Error: 'blockchain/token_contract_abi.json' not found.")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"Error: Invalid JSON in 'blockchain/token_contract_abi.json': {e}")
        return None

def initialize_contract(w3_instance, abi):
    """Initialize the main contract"""
    try:
        return w3_instance.eth.contract(
            address=w3_instance.to_checksum_address(CONTRACT_ADDRESS), 
            abi=abi
        )
    except InvalidAddress as e:
        logger.error(f"Error: Invalid contract address: {e}")
        return None
    except Exception as e:
        logger.error(f"Error initializing contract: {e}")
        return None

def setup_default_account(w3_instance):
    """Set up the default account if PRIVATE_KEY is provided"""
    if PRIVATE_KEY:
        try:
            w3_instance.eth.default_account = w3_instance.eth.account.from_key(PRIVATE_KEY).address
            logger.info(f"✅ Web3 default account set: {w3_instance.eth.default_account}")
            return True
        except Exception as e:
            logger.error(f"⚠️ Warning: Could not set Web3 default account: {e}. Airdrop claims will not work.")
            return False
    else:
        logger.info("⚠️ Warning: PRIVATE_KEY not set. Airdrop claims will not work.")
        return False

def initialize_blockchain():
    """Initialize all blockchain-related components"""
    global w3, is_websocket, contract
    
    # Connect to RPC
    w3, is_websocket = connect_to_rpc()
    if not w3:
        logger.error("❌ Error: Could not connect to any Cronos RPC. Exiting.")
        return False
    
    # Load contract ABI
    abi = load_contract_abi()
    if not abi:
        return False
    
    # Initialize contract
    contract = initialize_contract(w3, abi)
    if not contract:
        return False
    
    # Setup default account
    setup_default_account(w3)
    
    logger.info("✅ Blockchain initialization completed successfully")
    return True

def get_web3():
    """Get the Web3 instance"""
    return w3

def get_contract():
    """Get the main contract instance"""
    return contract

def is_websocket_connection():
    """Check if using WebSocket connection"""
    return is_websocket

def create_token_contract(token_address):
    """Create a token contract instance for the given address"""
    if not w3:
        raise Exception("Web3 not initialized")
    
    return w3.eth.contract(
        address=w3.to_checksum_address(token_address), 
        abi=ERC20_ABI
    )

def format_number(num):
    """Format large numbers with K, M, B suffixes"""
    if num >= 1_000_000_000:
        return f"{num/1_000_000_000:.2f}B"
    elif num >= 1_000_000:
        return f"{num/1_000_000:.2f}M"
    elif num >= 1_000:
        return f"{num/1_000:.2f}K"
    else:
        return f"{num:.2f}"

def determine_trade_type(amount0_in, amount1_in, amount0_out, amount1_out, token_is_token0):
    """Determine if a trade is a BUY or SELL and get the token amount"""
    if token_is_token0:
        if amount0_out > 0:
            return "SELL", amount0_out
        elif amount0_in > 0:
            return "BUY", amount0_in
    else:
        if amount1_out > 0:
            return "SELL", amount1_out
        elif amount1_in > 0:
            return "BUY", amount1_in
    return None, 0