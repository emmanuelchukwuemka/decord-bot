"""
Airdrop views module for Crosuite Bot
Contains Discord UI views and modals for airdrop functionality
"""

import discord
import uuid
from datetime import datetime, timedelta
from pytz import timezone

from ..core.config import (
    logger, airdrop_campaigns, user_wallets, ALERTS_CHANNEL_ID,
    NATIVE_CRO_ADDRESS, PRIVATE_KEY, ERC20_ABI
)
from ..core.blockchain import get_web3, create_token_contract

class ClaimView(discord.ui.View):
    """View for claiming airdrops with a button"""
    
    def __init__(self, campaign_id):
        super().__init__(timeout=None)
        self.campaign_id = campaign_id

    @discord.ui.button(label="Claim Airdrop", style=discord.ButtonStyle.green)
    async def claim(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        user_id = interaction.user.id
        
        if self.campaign_id not in airdrop_campaigns:
            await interaction.followup.send("❌ Invalid or ended campaign.", ephemeral=True)
            return
            
        campaign = airdrop_campaigns[self.campaign_id]
        
        # Check if user already claimed
        if 'claimed_users' not in campaign:
            campaign['claimed_users'] = set()
            
        if user_id in campaign['claimed_users']:
            await interaction.followup.send("❌ You have already claimed this airdrop.", ephemeral=True)
            return
            
        # Check if user has linked wallets
        wallets = user_wallets.get(user_id, [])
        if not wallets:
            await interaction.followup.send("❌ Please link your wallet first using `/linkwallet`!", ephemeral=True)
            return
            
        # Check wallet eligibility
        eligible_wallet = None
        w3 = get_web3()
        
        if not w3:
            await interaction.followup.send("❌ Blockchain connection not available.", ephemeral=True)
            return
        
        for wallet in wallets:
            wallet = w3.to_checksum_address(wallet)
            if campaign['include_list'] and wallet not in campaign['include_list']:
                continue
            if wallet in campaign['exclude_list']:
                continue
            eligible_wallet = wallet
            break
            
        if not eligible_wallet:
            await interaction.followup.send("❌ Your wallet is not eligible for this airdrop.", ephemeral=True)
            return
            
        # Check campaign limits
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
            await self._process_claim(interaction, campaign, eligible_wallet, user_id, button)
        except Exception as e:
            await interaction.followup.send(f"❌ Error claiming airdrop: {str(e)}", ephemeral=True)
            logger.error(f"[DEBUG] Error in claim button: {e}")

    async def _process_claim(self, interaction, campaign, eligible_wallet, user_id, button):
        """Process the actual airdrop claim transaction"""
        w3 = get_web3()
        if not w3:
            await interaction.followup.send("❌ Blockchain connection not available.", ephemeral=True)
            return
            
        token_address = w3.to_checksum_address(campaign['token_address'])
        bot_address = w3.eth.default_account
        
        if not bot_address:
            await interaction.followup.send("❌ Bot wallet not configured.", ephemeral=True)
            return
        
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
        base_fee = latest_block.get('baseFeePerGas', 0)  # Safe access
        max_fee = base_fee * 2 + max_priority_fee
        nonce = w3.eth.get_transaction_count(bot_address)
        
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
            del airdrop_campaigns[self.campaign_id]
            button.disabled = True
            await interaction.message.edit(view=self)
            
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

class AirdropSetupView(discord.ui.View):
    """Main view for setting up airdrop campaigns"""
    
    def __init__(self, user_id, wallet, tokens):
        super().__init__(timeout=600)
        self.user_id = user_id
        self.wallet = wallet
        self.tokens = tokens
        self.selected_token = None
        self.amount = None
        self.max_claimants = None
        self.duration_hours = None
        self.include_list = []
        self.exclude_list = []

        # Add token selection dropdown
        options = [
            discord.SelectOption(
                label=token['symbol'],
                value=token['address'],
                description=f"Balance: {token['balance']:.2f}"
            ) for token in tokens if token['balance'] > 0
        ]
        
        if not options:
            options.append(discord.SelectOption(label="No tokens available", value="none", description="No tokens with balance"))
            
        self.token_select = discord.ui.Select(
            placeholder="Select a token for the airdrop",
            options=options,
            custom_id=f"token_select_{uuid.uuid4().hex}",
            disabled=len(options) == 1 and options[0].value == "none"
        )
        self.token_select.callback = self.token_select_callback
        self.add_item(self.token_select)

        # Add setup buttons
        self._add_setup_buttons()

    def _add_setup_buttons(self):
        """Add all setup buttons to the view"""
        self.enter_amount_button = discord.ui.Button(
            label="Enter Amount",
            style=discord.ButtonStyle.primary,
            custom_id=f"enter_amount_{uuid.uuid4().hex}",
            disabled=True
        )
        self.enter_amount_button.callback = self.enter_amount
        self.add_item(self.enter_amount_button)

        self.set_params_button = discord.ui.Button(
            label="Set Claimants & Duration",
            style=discord.ButtonStyle.primary,
            custom_id=f"set_params_{uuid.uuid4().hex}",
            disabled=True
        )
        self.set_params_button.callback = self.set_params
        self.add_item(self.set_params_button)

        self.set_lists_button = discord.ui.Button(
            label="Set Include/Exclude Lists",
            style=discord.ButtonStyle.secondary,
            custom_id=f"set_lists_{uuid.uuid4().hex}",
            disabled=True
        )
        self.set_lists_button.callback = self.set_lists
        self.add_item(self.set_lists_button)

        self.confirm_airdrop_button = discord.ui.Button(
            label="Confirm Airdrop",
            style=discord.ButtonStyle.green,
            custom_id=f"confirm_airdrop_{uuid.uuid4().hex}",
            disabled=True
        )
        self.confirm_airdrop_button.callback = self.confirm_airdrop
        self.add_item(self.confirm_airdrop_button)

    async def token_select_callback(self, interaction: discord.Interaction):
        """Handle token selection"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ You are not authorized to use this.", ephemeral=True)
            return
        
        await interaction.response.defer(ephemeral=True)
        
        if self.token_select.values[0] == "none":
            await interaction.followup.send("❌ No tokens available for airdrop.", ephemeral=True)
            return
            
        self.selected_token = next(
            (token for token in self.tokens if token['address'] == self.token_select.values[0]),
            None
        )
        
        if not self.selected_token:
            await interaction.followup.send("❌ Error selecting token.", ephemeral=True)
            return
            
        self.token_select.disabled = True
        self.enter_amount_button.disabled = False
        logger.info(f"[DEBUG] Token selected: {self.selected_token['symbol']} for user {self.user_id}")
        
        new_content = f"Selected token: {self.selected_token['symbol']} ({self.selected_token['balance']:.2f} available). Please enter the airdrop amount."
        try:
            await interaction.edit_original_response(content=new_content, view=self)
        except Exception as e:
            logger.error(f"[DEBUG] Error updating message in token_select_callback: {str(e)}")
            await interaction.followup.send(f"{new_content} (Could not update view; continue manually.)", view=self, ephemeral=True)

    async def enter_amount(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ You are not authorized to use this.", ephemeral=True)
            return
        await interaction.response.send_modal(AirdropAmountModal(self))

    async def set_params(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ You are not authorized to use this.", ephemeral=True)
            return
        await interaction.response.send_modal(AirdropParamsModal(self))

    async def set_lists(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ You are not authorized to use this.", ephemeral=True)
            return
        await interaction.response.send_modal(AirdropListsModal(self))

    async def confirm_airdrop(self, interaction: discord.Interaction):
        """Confirm and create the airdrop campaign"""
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ You are not authorized to use this.", ephemeral=True)
            return
            
        if not all([self.selected_token, self.amount, self.max_claimants, self.duration_hours]):
            await interaction.response.send_message("❌ Please complete all steps before confirming.", ephemeral=True)
            return

        try:
            await self._create_campaign(interaction)
        except Exception as e:
            logger.error(f"[DEBUG] Error in confirm_airdrop: {str(e)}")
            await interaction.followup.send("❌ An error occurred while confirming the airdrop. Please try again.", ephemeral=True)

    async def _create_campaign(self, interaction):
        """Create the airdrop campaign"""
        w3 = get_web3()
        campaign_id = str(uuid.uuid4())
        end_time = datetime.now(timezone('Africa/Lagos')) + timedelta(hours=self.duration_hours)
        total_amount = self.amount * self.max_claimants
        
        airdrop_campaigns[campaign_id] = {
            'creator': self.user_id,
            'token_address': self.selected_token['address'],
            'token_symbol': self.selected_token['symbol'],
            'amount': int(self.amount * (10 ** self.selected_token['decimals'])),
            'max_claimants': self.max_claimants,
            'claimants': 0,
            'end_time': end_time,
            'include_list': [w3.to_checksum_address(w) for w in self.include_list if w3.is_address(w)],
            'exclude_list': [w3.to_checksum_address(w) for w in self.exclude_list if w3.is_address(w)],
            'decimals': self.selected_token['decimals'],
            'claimed_users': set()
        }
        
        # Create response embed
        embed = discord.Embed(
            title="🎉 Airdrop Campaign Created",
            description=f"**Campaign ID:** {campaign_id}\n"
                        f"**Token:** {self.selected_token['symbol']}\n"
                        f"**Amount per Claim:** {self.amount:,.2f}\n"
                        f"**Max Claimants:** {self.max_claimants}\n"
                        f"**Ends:** {end_time.strftime('%Y-%m-%d %H:%M:%S %p WAT')}\n"
                        f"**Includes:** {len(self.include_list)} wallets\n"
                        f"**Excludes:** {len(self.exclude_list)} wallets",
            color=0x00ff00
        )
        
        embed.add_field(
            name="Fund the Campaign",
            value=f"To fund the airdrop, transfer the total amount to the bot's wallet address: `{w3.eth.default_account}`\n"
                  f"Total amount to transfer: {total_amount:,.2f} {self.selected_token['symbol']}",
            inline=False
        )
        
        # Post announcement to channel
        # Note: bot instance will be passed from the calling context
        try:
            from basic_commands import bot  # Import here to avoid circular import
            channel = bot.get_channel(int(ALERTS_CHANNEL_ID)) if ALERTS_CHANNEL_ID else interaction.channel
        except ImportError:
            # Fallback if bot not available
            channel = interaction.channel
        announce_embed = discord.Embed(
            title="🎉 New Airdrop Campaign!",
            description=f"**Token:** {self.selected_token['symbol']}\n"
                        f"**Amount per Claim:** {self.amount:,.2f}\n"
                        f"**Max Claimants:** {self.max_claimants}\n"
                        f"**Ends:** {end_time.strftime('%Y-%m-%d %H:%M:%S %p WAT')}",
            color=0x00ff00
        )
        await channel.send(embed=announce_embed, view=ClaimView(campaign_id))
        embed.add_field(name="Announcement", value=f"Posted in {channel.mention}", inline=False)
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        try:
            await interaction.message.edit(view=None)
        except:
            pass

class AirdropAmountModal(discord.ui.Modal, title="Enter Airdrop Amount"):
    """Modal for entering airdrop amount"""
    
    def __init__(self, view):
        super().__init__()
        self.view = view
        self.amount = discord.ui.TextInput(
            label="Amount per Claimant",
            placeholder="Enter the amount of tokens per claimant",
            style=discord.TextStyle.short
        )
        self.add_item(self.amount)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            amount = float(self.amount.value)
            if amount <= 0 or amount > self.view.selected_token['balance']:
                await interaction.response.send_message(
                    f"❌ Invalid amount. Must be between 0 and {self.view.selected_token['balance']:.2f}.",
                    ephemeral=True
                )
                return
                
            self.view.amount = amount
            self._enable_next_buttons()
            
            await interaction.response.send_message(
                f"✅ Amount set to {amount:,.2f} {self.view.selected_token['symbol']}. Set claimants and duration next.",
                ephemeral=True
            )
            
        except ValueError:
            await interaction.response.send_message("❌ Please enter a valid number.", ephemeral=True)

    def _enable_next_buttons(self):
        """Enable the next set of buttons"""
        for item in self.view.children:
            if hasattr(item, 'custom_id') and (
                item.custom_id.startswith("set_params") or
                item.custom_id.startswith("set_lists") or
                item.custom_id.startswith("confirm_airdrop")
            ):
                item.disabled = False

class AirdropParamsModal(discord.ui.Modal, title="Set Claimants and Duration"):
    """Modal for setting airdrop parameters"""
    
    def __init__(self, view):
        super().__init__()
        self.view = view
        self.max_claimants = discord.ui.TextInput(
            label="Max Number of Claimants",
            placeholder="Enter the maximum number of claimants",
            style=discord.TextStyle.short
        )
        self.duration_hours = discord.ui.TextInput(
            label="Duration (Hours)",
            placeholder="Enter the duration of the airdrop in hours",
            style=discord.TextStyle.short
        )
        self.add_item(self.max_claimants)
        self.add_item(self.duration_hours)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            max_claimants = int(self.max_claimants.value)
            duration_hours = float(self.duration_hours.value)
            
            if max_claimants <= 0 or duration_hours <= 0:
                await interaction.response.send_message("❌ Claimants and duration must be positive numbers.", ephemeral=True)
                return
                
            self.view.max_claimants = max_claimants
            self.view.duration_hours = duration_hours
            
            if all([self.view.selected_token, self.view.amount, self.view.max_claimants, self.view.duration_hours]):
                for item in self.view.children:
                    if hasattr(item, 'custom_id') and item.custom_id.startswith("confirm_airdrop"):
                        item.disabled = False
                        
            await interaction.response.send_message(
                f"✅ Set max claimants to {max_claimants} and duration to {duration_hours} hours.",
                ephemeral=True
            )
            
        except ValueError:
            await interaction.response.send_message("❌ Please enter valid numbers.", ephemeral=True)

class AirdropListsModal(discord.ui.Modal, title="Set Include/Exclude Lists"):
    """Modal for setting include/exclude wallet lists"""
    
    def __init__(self, view):
        super().__init__()
        self.view = view
        self.include_list = discord.ui.TextInput(
            label="Include Wallets (comma-separated)",
            placeholder="Enter wallet addresses to include (optional)",
            style=discord.TextStyle.paragraph,
            required=False
        )
        self.exclude_list = discord.ui.TextInput(
            label="Exclude Wallets (comma-separated)",
            placeholder="Enter wallet addresses to exclude (optional)",
            style=discord.TextStyle.paragraph,
            required=False
        )
        self.add_item(self.include_list)
        self.add_item(self.exclude_list)

    async def on_submit(self, interaction: discord.Interaction):
        self.view.include_list = [addr.strip() for addr in self.include_list.value.split(',') if addr.strip()]
        self.view.exclude_list = [addr.strip() for addr in self.exclude_list.value.split(',') if addr.strip()]
        
        if all([self.view.selected_token, self.view.amount, self.view.max_claimants, self.view.duration_hours]):
            for item in self.view.children:
                if hasattr(item, 'custom_id') and item.custom_id.startswith("confirm_airdrop"):
                    item.disabled = False
                    
        await interaction.response.send_message(
            f"✅ Set {len(self.view.include_list)} wallets to include and {len(self.view.exclude_list)} to exclude.",
            ephemeral=True
        )