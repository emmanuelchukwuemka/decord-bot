"""
Basic commands module for Crosuite Bot
Contains wallet commands, utility commands, and basic bot functionality
"""

import time
import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime
from pytz import timezone

from ..core.config import (
    logger, user_wallets, DEFAULT_ROLE_TIERS
)
from ..core.blockchain import get_web3, get_contract
from ..core.wallet_utils import get_wallet_tokens, get_cached_wallet_tokens, cache_wallet_tokens

async def setup_basic_commands(bot):
    """Setup basic slash commands"""
    
    @bot.tree.command(name="linkwallet", description="Link your wallet address to your Discord account")
    @app_commands.describe(wallet="Your wallet address")
    @app_commands.checks.cooldown(1, 10.0)
    async def linkwallet_slash(interaction: discord.Interaction, wallet: str):
        try:
            start_time = time.time()
            await interaction.response.defer(ephemeral=True)
            
            w3 = get_web3()
            if not w3.is_address(wallet):
                await interaction.followup.send("❌ Invalid wallet address!", ephemeral=True)
                return
            
            wallet = w3.to_checksum_address(wallet)
            
            if interaction.user.id not in user_wallets:
                user_wallets[interaction.user.id] = []
            
            if wallet not in user_wallets[interaction.user.id]:
                user_wallets[interaction.user.id].append(wallet)
            
            await interaction.followup.send(
                embed=discord.Embed(
                    title="🔗 Wallet Linked",
                    description=f"Your wallet `{wallet}` has been linked to your Discord account.",
                    color=0x00ff00
                ),
                ephemeral=True
            )
            
            logger.info(f"[DEBUG] /linkwallet took {time.time() - start_time:.2f} seconds")
            
        except app_commands.CommandOnCooldown as e:
            await interaction.response.send_message(
                f"⏳ Slow down! This command is on cooldown. Try again in {e.retry_after:.2f} seconds.", 
                ephemeral=True
            )
        except Exception as e:
            await interaction.response.send_message(f"❌ Error linking wallet: {str(e)}", ephemeral=True)
            logger.error(f"[DEBUG] Error in /linkwallet: {str(e)}")

    @bot.tree.command(name="mywallet", description="Show your currently linked wallets and token balances")
    async def mywallet_slash(interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        user_id = interaction.user.id
        
        wallets = user_wallets.get(user_id)
        if not wallets or not isinstance(wallets, list):
            await interaction.followup.send("❌ No wallets linked. Use `/linkwallet` first.", ephemeral=True)
            return
        
        embed = discord.Embed(
            title="👛 Linked Wallets",
            color=0x0099ff
        )
        
        current_time = datetime.now().timestamp()
        
        for wallet in wallets:
            # Try to get cached data first
            tokens, is_cached = get_cached_wallet_tokens(user_id, wallet, current_time)
            
            if not is_cached:
                tokens, error = await get_wallet_tokens(wallet)
                if error:
                    await interaction.followup.send(f"❌ {error} for wallet {wallet}", ephemeral=True)
                    return
                cache_wallet_tokens(user_id, wallet, tokens, current_time)
            
            token_list = "\n".join([f"**{token['symbol']}**: {token['balance']:.2f}" for token in tokens])
            embed.add_field(name=f"Wallet: `{wallet}`", value=token_list or "No tokens found", inline=False)
        
        embed.set_footer(text="Data from Cronos blockchain")
        await interaction.followup.send(embed=embed, ephemeral=True)

def setup_prefix_commands(bot):
    """Setup prefix-based commands"""
    
    @bot.command(name='linkwallet')
    async def linkwallet(ctx, wallet_address: str):
        try:
            w3 = get_web3()
            if not w3.is_address(wallet_address):
                await ctx.send("❌ Invalid wallet address!")
                return
            
            wallet = w3.to_checksum_address(wallet_address)
            
            if ctx.author.id not in user_wallets:
                user_wallets[ctx.author.id] = []
            
            if wallet not in user_wallets[ctx.author.id]:
                user_wallets[ctx.author.id].append(wallet)
            
            await ctx.send(f"✅ Wallet linked successfully!\n`{wallet_address}`")
            
        except Exception as e:
            await ctx.send(f"❌ Error linking wallet: {str(e)}")
            logger.error(f"[DEBUG] Error in linkwallet: {e}")

    @bot.command(name='checkbalance')
    async def checkbalance(ctx, wallet_address: str = None):
        try:
            w3 = get_web3()
            
            if wallet_address:
                if not w3.is_address(wallet_address):
                    await ctx.send("❌ Invalid wallet address!")
                    return
                wallet = w3.to_checksum_address(wallet_address)
            else:
                if ctx.author.id not in user_wallets or not user_wallets[ctx.author.id]:
                    await ctx.send("❌ Please link your wallet first using `!linkwallet <address>` or provide an address!")
                    return
                wallet = user_wallets[ctx.author.id][0]
            
            contract = get_contract()
            balance = contract.functions.balanceOf(wallet).call() / 10**18
            
            embed = discord.Embed(title="Token Balance", color=0x00ff00)
            embed.add_field(name="Wallet", value=f"`{wallet}`", inline=False)
            embed.add_field(name="Balance", value=f"{balance:,.2f} tokens", inline=True)
            
            # Check tier qualification
            qualified_tier = "None"
            for role_name, threshold in sorted(DEFAULT_ROLE_TIERS.items(), key=lambda x: x[1], reverse=True):
                if balance >= threshold:
                    qualified_tier = role_name
                    break
            
            embed.add_field(name="Qualified Tier", value=qualified_tier, inline=True)
            await ctx.send(embed=embed)
            
        except Exception as e:
            await ctx.send(f"❌ Error checking balance: {str(e)}")
            logger.error(f"[DEBUG] Error in checkbalance: {e}")

    @bot.command(name='commandlist')
    async def command_list(ctx):
        embed = discord.Embed(title="🤖 Crosuite Bot Commands", color=0x0099ff)
        
        embed.add_field(
            name="💼 Wallet Commands",
            value="`!linkwallet <address>` - Link your wallet\n"
                  "`!checkbalance [address]` - Check token balance\n"
                  "`/linkwallet <address>` - Link wallet (slash)\n"
                  "`/mywallet` - View linked wallets and tokens",
            inline=False
        )
        
        embed.add_field(
            name="🎁 Airdrop Commands",
            value="`/createairdrop` - Create a new airdrop (Admin)\n"
                  "`/claimairdrop <id>` - Claim an airdrop\n"
                  "`/refreshrole` - Update role based on balance",
            inline=False
        )
        
        embed.add_field(
            name="🎭 Role Management (Admin)",
            value="`/setroles` - Configure roles and token amount ranges (Admin)",
            inline=False
        )
        
        embed.add_field(
            name="📊 Trading Alerts",
            value="`!startalerts` - Start trade monitoring (Admin)\n"
                  "`!stopalerts` - Stop trade monitoring (Admin)\n"
                  "`!alertstatus` - Check alert status\n"
                  "`!lasttrades` - View most recent trade\n"
                  "`!sync` - Sync slash commands (Admin)\n"
                  "`!checkdex` - Verify DEX pair configuration",
            inline=False
        )
        
        embed.add_field(
            name="📈 Holder Stats",
            value="`!holderstats` - View current token holder stats",
            inline=False
        )
        
        embed.add_field(
            name="👑 Admin Commands",
            value="`/createairdrop` - Create a new airdrop campaign\n"
                  "`/setroles` - Set role configurations\n"
                  "`!sync` - Sync slash commands\n"
                  "`!commands` - Show this help message",
            inline=False
        )
        
        embed.add_field(
            name="🏆 Default Role Tiers",
            value="\n".join([f"**{role}:** {threshold:,} tokens" for role, threshold in sorted(DEFAULT_ROLE_TIERS.items(), key=lambda x: x[1])]),
            inline=False
        )
        
        await ctx.send(embed=embed)

    @bot.command(name='sync')
    @commands.has_permissions(administrator=True)
    async def sync_commands(ctx):
        try:
            synced = await bot.tree.sync()
            await ctx.send(f"✅ Command tree synced successfully! Registered {len(synced)} commands.")
            logger.info(f"🔔 Command tree synced successfully: {len(synced)} commands at {datetime.now(timezone('Africa/Lagos'))}")
        except Exception as e:
            await ctx.send(f"❌ Error syncing command tree: {str(e)}")
            logger.error(f"❌ Error syncing command tree: {e}")

def setup_event_handlers(bot):
    """Setup event handlers"""
    
    @bot.event
    async def on_ready():
        logger.info(f'✅ Bot connected as {bot.user}')
        logger.info(f'📊 Bot is in {len(bot.guilds)} guilds')
        
        try:
            synced_commands = await bot.tree.sync()
            logger.info(f"🔔 Command tree synced successfully: {len(synced_commands)} commands registered")
        except Exception as e:
            logger.error(f"❌ Error syncing command tree: {e}")

    @bot.event
    async def on_command_error(ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        elif isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ You don't have permission to use this command!")
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f"❌ Missing required argument. Use `!commands` for command usage.")
        elif isinstance(error, commands.BadArgument):
            await ctx.send(f"❌ Invalid argument provided. Use `!commands` for command usage.")
        else:
            await ctx.send(f"❌ An error occurred: {str(error)}")
            logger.error(f"Command error: {error}")

def get_user_wallets(user_id):
    """Get wallets for a specific user"""
    return user_wallets.get(user_id, [])

def add_user_wallet(user_id, wallet_address):
    """Add a wallet to a user's wallet list"""
    w3 = get_web3()
    if not w3.is_address(wallet_address):
        return False
    
    wallet = w3.to_checksum_address(wallet_address)
    
    if user_id not in user_wallets:
        user_wallets[user_id] = []
    
    if wallet not in user_wallets[user_id]:
        user_wallets[user_id].append(wallet)
        return True
    
    return False

def remove_user_wallet(user_id, wallet_address):
    """Remove a wallet from a user's wallet list"""
    w3 = get_web3()
    if not w3.is_address(wallet_address):
        return False
    
    wallet = w3.to_checksum_address(wallet_address)
    
    if user_id in user_wallets and wallet in user_wallets[user_id]:
        user_wallets[user_id].remove(wallet)
        if not user_wallets[user_id]:  # Remove empty list
            del user_wallets[user_id]
        return True
    
    return False

def get_all_users_with_wallets():
    """Get all users who have linked wallets"""
    return list(user_wallets.keys())

def get_wallet_count():
    """Get total number of linked wallets"""
    return sum(len(wallets) for wallets in user_wallets.values())

def get_user_count():
    """Get total number of users with linked wallets"""
    return len(user_wallets)