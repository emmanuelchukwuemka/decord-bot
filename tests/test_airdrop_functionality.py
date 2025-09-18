import json
from web3 import Web3
from eth_account import Account

def test_airdrop_functionality():
    """Test the CrosuiteAirdropTip contract functionality"""
    
    # Load deployed addresses
    with open('deployed-addresses.json', 'r') as f:
        addresses = json.load(f)
    
    # Connect to local Hardhat node
    w3 = Web3(Web3.HTTPProvider('http://127.0.0.1:8545'))
    
    if not w3.is_connected():
        print("❌ Failed to connect to Hardhat node")
        return False
    
    print("✅ Connected to Hardhat node")
    
    # Load contract ABIs
    with open('artifacts/contracts/CrosuiteAirdropTip.sol/CrosuiteAirdropTip.json', 'r') as f:
        airdrop_abi = json.load(f)['abi']
    
    with open('artifacts/contracts/MockERC20.sol/MockERC20.json', 'r') as f:
        mock_erc20_abi = json.load(f)['abi']
    
    # Get accounts (using Hardhat's default private keys for testing)
    # Hardhat default private keys for accounts[0], [1], [2]
    private_keys = [
        "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80",
        "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d", 
        "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a"
    ]
    
    accounts = [Account.from_key(pk).address for pk in private_keys]
    owner = accounts[0]
    user1 = accounts[1]
    user2 = accounts[2]
    
    print(f"Owner: {owner}")
    print(f"User1: {user1}")
    print(f"User2: {user2}")
    
    # Initialize contracts
    airdrop_contract = w3.eth.contract(
        address=addresses['CrosuiteAirdropTip'],
        abi=airdrop_abi
    )
    
    mock_erc20 = w3.eth.contract(
        address=addresses['MockERC20'],
        abi=mock_erc20_abi
    )
    
    # Test 1: Check initial token balances
    print("\n=== Initial Balances ===")
    owner_balance = mock_erc20.functions.balanceOf(owner).call() / 10**18
    user1_balance = mock_erc20.functions.balanceOf(user1).call() / 10**18
    user2_balance = mock_erc20.functions.balanceOf(user2).call() / 10**18
    contract_balance = mock_erc20.functions.balanceOf(addresses['CrosuiteAirdropTip']).call() / 10**18
    
    print(f"Owner balance: {owner_balance} TEST")
    print(f"User1 balance: {user1_balance} TEST")
    print(f"User2 balance: {user2_balance} TEST")
    print(f"Contract balance: {contract_balance} TEST")
    
    # Test 2: Deposit tokens to airdrop contract
    print("\n=== Testing Deposit ===")
    deposit_amount = 100  # 100 TEST tokens
    
    # Approve the airdrop contract to spend tokens
    approve_tx = mock_erc20.functions.approve(
        addresses['CrosuiteAirdropTip'],
        int(deposit_amount * 10**18)
    ).build_transaction({
        'from': owner,
        'nonce': w3.eth.get_transaction_count(owner)
    })
    
    signed_approve = w3.eth.account.sign_transaction(approve_tx, private_key=private_keys[0])
    approve_hash = w3.eth.send_raw_transaction(signed_approve.raw_transaction)
    w3.eth.wait_for_transaction_receipt(approve_hash)
    print(f"✅ Approval transaction: {approve_hash.hex()}")
    
    # Deposit tokens
    deposit_tx = airdrop_contract.functions.deposit(
        int(deposit_amount * 10**18)
    ).build_transaction({
        'from': owner,
        'nonce': w3.eth.get_transaction_count(owner)
    })
    
    signed_deposit = w3.eth.account.sign_transaction(deposit_tx, private_key=private_keys[0])
    deposit_hash = w3.eth.send_raw_transaction(signed_deposit.raw_transaction)
    w3.eth.wait_for_transaction_receipt(deposit_hash)
    print(f"✅ Deposit transaction: {deposit_hash.hex()}")
    
    # Check balances after deposit
    contract_balance_after = mock_erc20.functions.balanceOf(addresses['CrosuiteAirdropTip']).call() / 10**18
    print(f"Contract balance after deposit: {contract_balance_after} TEST")
    
    # Test 3: Airdrop tokens to multiple users
    print("\n=== Testing Airdrop ===")
    recipients = [user1, user2]
    amounts = [10 * 10**18, 20 * 10**18]  # 10 and 20 TEST tokens
    
    airdrop_tx = airdrop_contract.functions.airdrop(
        recipients,
        amounts
    ).build_transaction({
        'from': owner,
        'nonce': w3.eth.get_transaction_count(owner)
    })
    
    signed_airdrop = w3.eth.account.sign_transaction(airdrop_tx, private_key=private_keys[0])
    airdrop_hash = w3.eth.send_raw_transaction(signed_airdrop.raw_transaction)
    w3.eth.wait_for_transaction_receipt(airdrop_hash)
    print(f"✅ Airdrop transaction: {airdrop_hash.hex()}")
    
    # Check balances after airdrop
    user1_balance_after = mock_erc20.functions.balanceOf(user1).call() / 10**18
    user2_balance_after = mock_erc20.functions.balanceOf(user2).call() / 10**18
    contract_balance_final = mock_erc20.functions.balanceOf(addresses['CrosuiteAirdropTip']).call() / 10**18
    
    print(f"User1 balance after airdrop: {user1_balance_after} TEST")
    print(f"User2 balance after airdrop: {user2_balance_after} TEST")
    print(f"Contract balance after airdrop: {contract_balance_final} TEST")
    
    # Verify the airdrop worked
    if user1_balance_after == user1_balance + 10 and user2_balance_after == user2_balance + 20:
        print("✅ Airdrop successful! Users received correct amounts")
    else:
        print("❌ Airdrop failed! Users did not receive correct amounts")
        return False
    
    # Test 4: Tip functionality
    print("\n=== Testing Tip ===")
    tip_amount = 5 * 10**18  # 5 TEST tokens
    
    tip_tx = airdrop_contract.functions.tip(
        user1,
        tip_amount
    ).build_transaction({
        'from': owner,
        'nonce': w3.eth.get_transaction_count(owner)
    })
    
    signed_tip = w3.eth.account.sign_transaction(tip_tx, private_key=private_keys[0])
    tip_hash = w3.eth.send_raw_transaction(signed_tip.raw_transaction)
    w3.eth.wait_for_transaction_receipt(tip_hash)
    print(f"✅ Tip transaction: {tip_hash.hex()}")
    
    # Check balances after tip
    user1_balance_final = mock_erc20.functions.balanceOf(user1).call() / 10**18
    print(f"User1 balance after tip: {user1_balance_final} TEST")
    
    if user1_balance_final == user1_balance_after + 5:
        print("✅ Tip successful! User received correct amount")
    else:
        print("❌ Tip failed! User did not receive correct amount")
        return False
    
    print("\n🎉 All CrosuiteAirdropTip functionality tests passed!")
    return True

if __name__ == "__main__":
    test_airdrop_functionality()
