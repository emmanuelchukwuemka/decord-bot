"""
Wallet utilities module for Crosuite Bot
Handles wallet and token balance operations
"""

import asyncio
from .config import (
    logger, TOKEN_ADDRESSES, NATIVE_CRO_ADDRESS, ERC20_ABI,
    token_metadata_cache, wallet_balance_cache
)
from .blockchain import get_web3, create_token_contract

async def get_wallet_tokens(wallet):
    """
    Get all tokens for a given wallet address
    Returns: (tokens_list, error_message)
    """
    try:
        w3 = get_web3()
        if not w3:
            return [], "Web3 not initialized"
            
        if not w3.is_address(wallet):
            logger.error(f"[DEBUG] Invalid wallet address provided: {wallet}")
            return [], "Invalid wallet address"
            
        wallet = w3.to_checksum_address(wallet)
        logger.info(f"[DEBUG] Querying tokens for wallet: {wallet}")
        max_retries = 3
        tokens = []

        # Query multiple ERC20 tokens
        for token_address in TOKEN_ADDRESSES:
            for attempt in range(max_retries):
                try:
                    if not w3.is_address(token_address):
                        logger.error(f"[DEBUG] Invalid token address: {token_address}")
                        continue
                        
                    token_contract = create_token_contract(token_address)

                    # Check if metadata is cached
                    if token_address not in token_metadata_cache:
                        try:
                            decimals = token_contract.functions.decimals().call()
                        except Exception as e:
                            logger.warning(f"[DEBUG] Failed to fetch decimals for {token_address}, defaulting to 18: {str(e)}")
                            decimals = 18
                            
                        try:
                            symbol = token_contract.functions.symbol().call()
                        except Exception as e:
                            logger.warning(f"[DEBUG] Failed to fetch symbol for {token_address}, defaulting to 'UNKNOWN': {str(e)}")
                            symbol = "UNKNOWN"
                            
                        token_metadata_cache[token_address] = {'decimals': decimals, 'symbol': symbol}
                    else:
                        decimals = token_metadata_cache[token_address]['decimals']
                        symbol = token_metadata_cache[token_address]['symbol']

                    # Query balance
                    balance = token_contract.functions.balanceOf(wallet).call()
                    logger.info(f"[DEBUG] Raw balance for {wallet} on token {token_address}: {balance}")

                    if balance > 0:
                        tokens.append({
                            'address': token_address,
                            'symbol': symbol or 'UNKNOWN',
                            'balance': float(balance) / (10 ** decimals),
                            'decimals': decimals
                        })
                    break
                    
                except Exception as e:
                    logger.error(f"[DEBUG] Error fetching ERC20 token balance for {token_address} (Attempt {attempt + 1}/{max_retries}): {str(e)}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(2 ** attempt)
                    else:
                        logger.info(f"[DEBUG] Failed to fetch balance for token {token_address}")

        # Check native CRO balance
        try:
            cro_balance = w3.eth.get_balance(wallet) / 10**18  # CRO has 18 decimals
            if cro_balance > 0:
                tokens.append({
                    'address': NATIVE_CRO_ADDRESS,
                    'symbol': 'CRO',
                    'balance': cro_balance,
                    'decimals': 18
                })
                logger.info(f"[DEBUG] Fetched native CRO balance for wallet {wallet}: {cro_balance:.2f} CRO")
        except Exception as e:
            logger.error(f"[DEBUG] Error fetching native CRO balance: {str(e)}")

        if not tokens:
            logger.info(f"[DEBUG] No balance found for wallet {wallet}")
            return [], "No tokens found for this wallet"

        logger.info(f"[DEBUG] Found tokens for wallet {wallet}: {[t['symbol'] for t in tokens]}")
        return tokens, None
        
    except Exception as e:
        logger.error(f"[DEBUG] Unexpected error in get_wallet_tokens: {str(e)}")
        return [], f"Unexpected error fetching wallet tokens: {str(e)}"

async def get_token_balance(wallet, token_address):
    """
    Get balance for a specific token in a wallet
    Returns: (balance_float, error_message)
    """
    try:
        w3 = get_web3()
        if not w3:
            return 0, "Web3 not initialized"
            
        if not w3.is_address(wallet) or not w3.is_address(token_address):
            logger.error(f"[DEBUG] Invalid wallet or token address: wallet={wallet}, token={token_address}")
            return 0, "Invalid wallet or token address"
            
        wallet = w3.to_checksum_address(wallet)
        token_address = w3.to_checksum_address(token_address)
        
        if token_address == w3.to_checksum_address(NATIVE_CRO_ADDRESS):
            balance = w3.eth.get_balance(wallet)
            decimals = 18
            return float(balance) / (10 ** decimals), None
        else:
            token_contract = create_token_contract(token_address)
            
            # Query balance
            balance = token_contract.functions.balanceOf(wallet).call()
            
            # Query decimals
            try:
                decimals = token_contract.functions.decimals().call()
            except Exception as e:
                logger.warning(f"[DEBUG] Failed to fetch decimals for {token_address}, defaulting to 18: {str(e)}")
                decimals = 18
                
            balance = float(balance) / (10 ** decimals)
            logger.info(f"[DEBUG] Fetched balance for wallet {wallet} on token {token_address}: {balance:.2f}")
            return balance, None
            
    except Exception as e:
        logger.error(f"[DEBUG] Error fetching token balance for {wallet} on {token_address}: {str(e)}")
        return 0, f"Error fetching balance: {str(e)}"

def get_cached_wallet_tokens(user_id, wallet, current_time, cache_duration=300):
    """
    Get cached wallet tokens if available and not expired
    Returns: (tokens_list, is_cached) where is_cached indicates if data came from cache
    """
    cache_key = f"{user_id}:{wallet}"
    
    if (cache_key in wallet_balance_cache and 
        current_time - wallet_balance_cache[cache_key]['timestamp'] < cache_duration):
        logger.info(f"[DEBUG] Using cached balance for wallet {wallet}")
        return wallet_balance_cache[cache_key]['tokens'], True
    
    return None, False

def cache_wallet_tokens(user_id, wallet, tokens, current_time):
    """Cache wallet tokens for future use"""
    cache_key = f"{user_id}:{wallet}"
    wallet_balance_cache[cache_key] = {'tokens': tokens, 'timestamp': current_time}

def is_wallet_eligible_for_airdrop(wallet, include_list, exclude_list):
    """
    Check if a wallet is eligible for an airdrop based on include/exclude lists
    Returns: boolean
    """
    w3 = get_web3()
    if not w3:
        return False
        
    wallet = w3.to_checksum_address(wallet)
    
    # If include list exists and wallet not in it, not eligible
    if include_list and wallet not in include_list:
        return False
    
    # If wallet is in exclude list, not eligible
    if wallet in exclude_list:
        return False
    
    return True