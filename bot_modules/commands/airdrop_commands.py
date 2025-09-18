"""
Airdrop commands module for Crosuite Bot
Contains slash commands related to airdrop functionality
"""

import discord
from discord import app_commands
from datetime import datetime
from pytz import timezone

from ..core.config import (
    logger, airdrop_campaigns, user_wallets, NATIVE_CRO_ADDRESS, 
    PRIVATE_KEY, ERC20_ABI
)
from ..core.blockchain import get_web3, create_token_contract
from ..core.wallet_utils import get_wallet_tokens, is_wallet_eligible_for_airdrop
from ..ui.airdrop_views import AirdropSetupView

async def setup_airdrop_commands(bot):
    """Setup airdrop-related slash commands"""
    
    @bot.tree.command(name="createairdrop", description="Create a new airdrop campaign (Admin only)")
    async def createairdrop_slash(interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        if not interaction.user.guild_permissions.administrator:
            await interaction.followup.send(
                "❌ You don't have permission to use this command. You need the **Administrator** permission.",
                ephemeral=True
            )
            return
            
        wallets = user_wallets.get(interaction.user.id)
        if not wallets or not isinstance(wallets, list):
            await interaction.followup.send("❌ Please link your wallet first using `/linkwallet`!", ephemeral=True)
            return
            
        wallet = wallets[0]  # Use first wallet
        tokens, error = await get_wallet_tokens(wallet)
        if error:
            await interaction.followup.send(f"❌ {error}", ephemeral=True)
            return
            
        if not tokens:
            await interaction.followup.send("❌ No tokens found in your wallet.", ephemeral=True)
            return
            
        view = AirdropSetupView(interaction.user.id, wallet, tokens)
        await interaction.followup.send(
            "Please select a token to use for the airdrop:",
            view=view,
            ephemeral=True
        )

    @bot.tree.command(name="claimairdrop", description="Claim an airdrop if eligible")
    @app_commands.describe(campaign_id="The ID of the airdrop campaign")
    async def claimairdrop_slash(interaction: discord.Interaction, campaign_id: str):
        await interaction.response.defer(ephemeral=True)
        user_id = interaction.user.id
        
        wallets = user_wallets.get(user_id)
        if not wallets or not isinstance(wallets, list):
            await interaction.followup.send("❌ Please link your wallet first using `/linkwallet`!", ephemeral=True)
            return
            
        if campaign_id not in airdrop_campaigns:
            await interaction.followup.send("❌ Invalid campaign ID.", ephemeral=True)
            return
            
        campaign = airdrop_campaigns[campaign_id]
        
        # Check if user already claimed
        if 'claimed_users' not in campaign:
            campaign['claimed_users'] = set()
            
        if user_id in campaign['claimed_users']:
            await interaction.followup.send("❌ You have already claimed this airdrop.", ephemeral=True)
            return
            
        # Check wallet eligibility
        eligible_wallet = None
        w3 = get_web3()
        
        for wallet in wallets:
            wallet = w3.to_checksum_address(wallet)
            if is_wallet_eligible_for_airdrop(wallet, campaign['include_list'], campaign['exclude_list']):
                eligible_wallet = wallet
                break
                
        if not eligible_wallet:
            await interaction.followup.send("❌ Your wallet is not eligible for this airdrop.", ephemeral=True)
            return
            
        # Check campaign status
        if campaign['claimants'] >= campaign['max_claimants']:
            await interaction.followup.send("❌ Airdrop has reached maximum claimants.", ephemeral=True)
            return
            
        if datetime.now(timezone('Africa/Lagos')) > campaign['end_time']:
            await interaction.followup.send("❌ Airdrop has expired.", ephemeral=True)
            return
            
        if not PRIVATE_KEY:
            await interaction.followup.send("❌ Bot is not configured with a valid PRIVATE_KEY. Airdrop claims are disabled.", ephemeral=True)
            return

        try:
            await process_airdrop_claim(interaction, campaign, eligible_wallet, user_id, campaign_id)
        except Exception as e:
            await interaction.followup.send(f"❌ Error claiming airdrop: {str(e)}", ephemeral=True)
            logger.error(f"[DEBUG] Error in claimairdrop: {e}")

async def process_airdrop_claim(interaction, campaign, eligible_wallet, user_id, campaign_id):
    """Process an airdrop claim transaction"""
    w3 = get_web3()
    token_address = w3.to_checksum_address(campaign['token_address'])
    bot_address = w3.eth.default_account
    
    # Check bot balance
    if token_address == w3.to_checksum_address(NATIVE_CRO_ADDRESS):
        contract_balance = w3.eth.get_balance(bot_address)
    else:
        token_contract = create_token_contract(token_address)
        contract_balance = token_contract.functions.balanceOf(bot_address).call()
        
    if contract_balance < campaign['amount']:
        await interaction.followup.send("❌ Insufficient balance in the bot's wallet for this claim.", ephemeral=True)
        return

    # Prepare transaction
    max_priority_fee = w3.eth.max_priority_fee
    latest_block = w3.eth.get_block('latest')
    base_fee = latest_block['baseFeePerGas']
    max_fee = base_fee * 2 + max_priority_fee
    nonce = w3.eth.get_transaction_count(w3.eth.default_account)
    
    # Send transaction
    if token_address == w3.to_checksum_address(NATIVE_CRO_ADDRESS):
        tx = {
            'to': eligible_wallet,
            'value': campaign['amount'],
            'gas': 21000,
            'maxFeePerGas': max_fee,
            'maxPriorityFeePerGas': max_priority_fee,
            'nonce': nonce,
            'chainId': w3.eth.chain_id
        }
        signed_tx = w3.eth.account.sign_transaction(tx, private_key=PRIVATE_KEY)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    else:
        token_contract = create_token_contract(token_address)
        gas_estimate = token_contract.functions.transfer(eligible_wallet, campaign['amount']).estimate_gas({
            'from': w3.eth.default_account,
        })
        tx = token_contract.functions.transfer(eligible_wallet, campaign['amount']).build_transaction({
            'from': w3.eth.default_account,
            'nonce': nonce,
            'gas': int(gas_estimate * 1.2),
            'maxFeePerGas': max_fee,
            'maxPriorityFeePerGas': max_priority_fee,
            'chainId': w3.eth.chain_id
        })
        signed_tx = w3.eth.account.sign_transaction(tx, private_key=PRIVATE_KEY)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
        
    # Update campaign
    campaign['claimed_users'].add(user_id)
    campaign['claimants'] += 1
    
    if campaign['claimants'] >= campaign['max_claimants']:
        del airdrop_campaigns[campaign_id]
        
    # Send success message
    embed = discord.Embed(
        title="🎉 Airdrop Claimed!",
        description=f"**Tokens Sent:** {campaign['amount'] / (10 ** campaign['decimals']):,.2f} {campaign['token_symbol']}\n"
                    f"**Wallet:** `{eligible_wallet}`\n"
                    f"**TX Hash:** `{tx_hash.hex()}`\n"
                    f"**Status:** ✅ Claimed Successfully",
        color=0x00ff00
    )
    await interaction.followup.send(embed=embed, ephemeral=True)

def get_active_campaigns():
    """Get list of active airdrop campaigns"""
    active_campaigns = []
    current_time = datetime.now(timezone('Africa/Lagos'))
    
    for campaign_id, campaign in airdrop_campaigns.items():
        if (campaign['claimants'] < campaign['max_claimants'] and 
            current_time <= campaign['end_time']):
            active_campaigns.append({
                'id': campaign_id,
                'token_symbol': campaign['token_symbol'],
                'amount': campaign['amount'] / (10 ** campaign['decimals']),
                'claimants': campaign['claimants'],
                'max_claimants': campaign['max_claimants'],
                'end_time': campaign['end_time']
            })
    
    return active_campaigns

def get_campaign_info(campaign_id):
    """Get detailed information about a specific campaign"""
    if campaign_id not in airdrop_campaigns:
        return None
        
    campaign = airdrop_campaigns[campaign_id]
    return {
        'id': campaign_id,
        'creator': campaign['creator'],
        'token_address': campaign['token_address'],
        'token_symbol': campaign['token_symbol'],
        'amount': campaign['amount'] / (10 ** campaign['decimals']),
        'max_claimants': campaign['max_claimants'],
        'claimants': campaign['claimants'],
        'end_time': campaign['end_time'],
        'include_list_count': len(campaign.get('include_list', [])),
        'exclude_list_count': len(campaign.get('exclude_list', [])),
        'claimed_users_count': len(campaign.get('claimed_users', set()))
    }