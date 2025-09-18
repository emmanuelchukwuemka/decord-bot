import json
from web3 import Web3

def test_contract_connections():
    """Test that the bot can connect to all deployed contracts"""
    
    # Load deployed addresses
    with open('deployed-addresses.json', 'r') as f:
        addresses = json.load(f)
    
    # Connect to local Hardhat node
    w3 = Web3(Web3.HTTPProvider('http://127.0.0.1:8545'))
    
    if not w3.is_connected():
        print("❌ Failed to connect to Hardhat node")
        return False
    
    print("✅ Connected to Hardhat node")
    
    # Test MyContract connection
    try:
        with open('artifacts/contracts/MyContract.sol/MyContract.json', 'r') as f:
            my_contract_abi = json.load(f)['abi']
        
        my_contract = w3.eth.contract(
            address=addresses['MyContract'],
            abi=my_contract_abi
        )
        value = my_contract.functions.getValue().call()
        print(f"✅ MyContract connection successful - Value: {value}")
    except Exception as e:
        print(f"❌ MyContract connection failed: {e}")
        return False
    
    # Test CrosuiteAirdropTip connection
    try:
        with open('artifacts/contracts/CrosuiteAirdropTip.sol/CrosuiteAirdropTip.json', 'r') as f:
            airdrop_contract_abi = json.load(f)['abi']
        
        airdrop_contract = w3.eth.contract(
            address=addresses['CrosuiteAirdropTip'],
            abi=airdrop_contract_abi
        )
        token_address = airdrop_contract.functions.token().call()
        print(f"✅ CrosuiteAirdropTip connection successful - Token: {token_address}")
    except Exception as e:
        print(f"❌ CrosuiteAirdropTip connection failed: {e}")
        return False
    
    # Test MockERC20 connection
    try:
        with open('artifacts/contracts/MockERC20.sol/MockERC20.json', 'r') as f:
            mock_erc20_abi = json.load(f)['abi']
        
        mock_erc20 = w3.eth.contract(
            address=addresses['MockERC20'],
            abi=mock_erc20_abi
        )
        symbol = mock_erc20.functions.symbol().call()
        total_supply = mock_erc20.functions.totalSupply().call() / 10**18
        print(f"✅ MockERC20 connection successful - Symbol: {symbol}, Supply: {total_supply}")
    except Exception as e:
        print(f"❌ MockERC20 connection failed: {e}")
        return False
    
    print("🎉 All contract connections successful!")
    return True

if __name__ == "__main__":
    test_contract_connections()
