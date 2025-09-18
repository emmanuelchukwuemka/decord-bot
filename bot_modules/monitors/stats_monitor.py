"""
Stats monitor module for Crosuite Bot
Handles holder statistics monitoring and reporting
"""

import asyncio
import aiohttp
import copy
from datetime import datetime
from pytz import timezone
from discord.ext import tasks
import discord
import matplotlib.pyplot as plt
import io

from ..core.config import (
    logger, previous_holder_stats, STATS_CHANNEL_ID, 
    CONTRACT_ADDRESS, COVALENT_API_KEY
)
from ..core.blockchain import get_web3, get_contract

@tasks.loop(minutes=5)
async def monitor_holder_stats(bot):
    """Background task to monitor and post updated holder stats"""
    if not STATS_CHANNEL_ID:
        logger.info("[DEBUG] STATS_CHANNEL_ID is not set. Skipping holder stats update.")
        return
    
    channel = bot.get_channel(int(STATS_CHANNEL_ID))
    if not channel:
        logger.info(f"[DEBUG] Could not find stats channel with ID {STATS_CHANNEL_ID}.")
        return
    
    global previous_holder_stats
    max_retries = 3
    retry_delay = 5
    
    for attempt in range(max_retries):
        try:
            w3 = get_web3()
            async with aiohttp.ClientSession() as session:
                url = f"https://api.covalenthq.com/v1/25/tokens/{w3.to_checksum_address(CONTRACT_ADDRESS)}/token_holders/?key={COVALENT_API_KEY}"
                async with session.get(url, timeout=30) as resp:
                    if resp.status == 429:
                        logger.info(f"[DEBUG] Rate limit hit, retrying after {retry_delay} seconds")
                        await asyncio.sleep(retry_delay)
                        continue
                    if resp.status != 200:
                        logger.info(f"[DEBUG] Error fetching holder stats: HTTP {resp.status} (Attempt {attempt + 1}/{max_retries})")
                        return
                    data = await resp.json()
                    if 'data' not in data or 'items' not in data['data']:
                        logger.info("[DEBUG] Invalid response from Covalent API.")
                        return
                    holders = data['data']['items']
            
            if not holders:
                logger.info("[DEBUG] No holder data available.")
                return
            
            total_holders = len(holders)
            top_10 = [h['address'] for h in holders[:10]]
            
            # Check if stats changed
            if (previous_holder_stats['total_holders'] is not None and 
                previous_holder_stats['top_10'] is not None):
                if (total_holders == previous_holder_stats['total_holders'] and 
                    top_10 == previous_holder_stats['top_10']):
                    logger.info("[DEBUG] No changes in holder stats. Skipping update.")
                    return
            
            # Update cache
            previous_holder_stats['total_holders'] = total_holders
            previous_holder_stats['top_10'] = copy.deepcopy(top_10)
            
            # Generate and post stats
            embed, file = await generate_holder_stats_embed(holders, total_holders)
            if embed and file:
                await channel.send(embed=embed, file=file)
                logger.info(f"[DEBUG] Posted updated holder stats: {total_holders} holders, top 10: {top_10}")
            
            break
            
        except Exception as e:
            logger.info(f"[DEBUG] Error in monitor_holder_stats (Attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                await asyncio.sleep(retry_delay)
            else:
                logger.info(f"[DEBUG] Failed to fetch holder stats after {max_retries} attempts.")

async def generate_holder_stats_embed(holders, total_holders):
    """Generate holder stats embed with chart"""
    try:
        contract = get_contract()
        total_supply = contract.functions.totalSupply().call() / 10**18
        
        # Prepare chart data
        distribution = []
        labels = []
        for i, holder in enumerate(holders[:10]):
            balance = float(holder['balance']) / 10**18
            distribution.append(balance)
            labels.append(f"#{i+1}")
        
        # Create pie chart
        plt.figure(figsize=(12, 8))
        plt.pie(distribution, labels=labels, autopct='%1.1f%%', startangle=90)
        plt.title('Top 10 Token Holders Distribution', fontsize=16, fontweight='bold')
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=300, bbox_inches='tight')
        buffer.seek(0)
        plt.close()
        
        # Create embed
        wat_tz = timezone('Africa/Lagos')
        now = datetime.now(wat_tz)
        
        embed = discord.Embed(
            title="📊 Token Holder Stats (Auto Update)",
            description="Shows the top 10 holders, their holdings, and percentage of total supply.",
            color=0x00ff00,
            timestamp=now
        )
        
        embed.add_field(name="📈 Total Holders", value=f"{total_holders:,}", inline=True)
        embed.add_field(name="🪙 Total Supply", value=f"{total_supply:,.2f} tokens", inline=True)
        embed.add_field(name="⭐ Top Holder", value=f"{float(holders[0]['balance']) / 10**18:,.2f} tokens", inline=True)
        
        # Top holders list
        top_holders_text = ""
        for i, holder in enumerate(holders[:10]):
            balance = float(holder['balance']) / 10**18
            percentage = (balance / total_supply) * 100
            top_holders_text += f"{i+1}. `{holder['address'][:8]}...{holder['address'][-4:]}` - {balance:,.2f} tokens ({percentage:.1f}%)\n"
        
        embed.add_field(name="🏆 Top 10 Holders", value=top_holders_text, inline=False)
        embed.set_footer(text=now.strftime("Last updated: %A, %B %d, %Y • %I:%M:%S %p WAT") + " • Crosuite Bot")
        
        file = discord.File(buffer, filename="holder_distribution.png")
        embed.set_image(url="attachment://holder_distribution.png")
        
        return embed, file
        
    except Exception as e:
        logger.error(f"[DEBUG] Error generating holder stats embed: {e}")
        return None, None

async def get_holder_stats():
    """Get holder stats for manual command"""
    max_retries = 3
    
    for attempt in range(max_retries):
        try:
            w3 = get_web3()
            async with aiohttp.ClientSession() as session:
                url = f"https://api.covalenthq.com/v1/25/tokens/{w3.to_checksum_address(CONTRACT_ADDRESS)}/token_holders/?key={COVALENT_API_KEY}"
                async with session.get(url, timeout=30) as resp:
                    if resp.status == 429:
                        logger.info(f"[DEBUG] Rate limit hit, retrying after {2 ** attempt} seconds")
                        await asyncio.sleep(2 ** attempt)
                        continue
                    if resp.status != 200:
                        return None, None, f"❌ Error fetching holder data: HTTP {resp.status}"
                    data = await resp.json()
                    if 'data' not in data or 'items' not in data['data']:
                        return None, None, "❌ Invalid response from API"
                    holders = data['data']['items']
            
            if not holders:
                return None, None, "ℹ️ No holder data available"
            
            total_holders = len(holders)
            embed, file = await generate_manual_holder_stats_embed(holders, total_holders)
            
            return embed, file, None
            
        except Exception as e:
            logger.info(f"[DEBUG] Error generating stats (Attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
            else:
                return None, None, f"❌ Failed to fetch holder data after {max_retries} attempts"

async def generate_manual_holder_stats_embed(holders, total_holders):
    """Generate holder stats embed for manual command (without auto update title)"""
    try:
        contract = get_contract()
        total_supply = contract.functions.totalSupply().call() / 10**18
        
        # Prepare chart data
        distribution = []
        labels = []
        for i, holder in enumerate(holders[:10]):
            balance = float(holder['balance']) / 10**18
            distribution.append(balance)
            labels.append(f"#{i+1}")
        
        # Create pie chart
        plt.figure(figsize=(12, 8))
        plt.pie(distribution, labels=labels, autopct='%1.1f%%', startangle=90)
        plt.title('Top 10 Token Holders Distribution', fontsize=16, fontweight='bold')
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=300, bbox_inches='tight')
        buffer.seek(0)
        plt.close()
        
        # Create embed
        embed = discord.Embed(
            title="📊 Token Holder Stats", 
            color=0x00ff00, 
            timestamp=datetime.now(timezone('Africa/Lagos'))
        )
        
        embed.add_field(name="📈 Total Holders", value=f"{total_holders:,}", inline=True)
        embed.add_field(name="🪙 Total Supply", value=f"{total_supply:,.2f} tokens", inline=True)
        embed.add_field(name="⭐ Top Holder", value=f"{float(holders[0]['balance']) / 10**18:,.2f} tokens", inline=True)
        
        # Top holders list
        top_holders_text = ""
        for i, holder in enumerate(holders[:10]):
            balance = float(holder['balance']) / 10**18
            percentage = (balance / total_supply) * 100
            top_holders_text += f"{i+1}. `{holder['address'][:8]}...{holder['address'][-4:]}` - {balance:,.2f} tokens ({percentage:.1f}%)\n"
        
        embed.add_field(name="🏆 Top 10 Holders", value=top_holders_text, inline=False)
        embed.set_footer(text="Crosuite Bot")
        
        file = discord.File(buffer, filename="holder_distribution.png")
        embed.set_image(url="attachment://holder_distribution.png")
        
        return embed, file
        
    except Exception as e:
        logger.error(f"[DEBUG] Error generating manual holder stats embed: {e}")
        return None, None

def setup_stats_commands(bot):
    """Setup stats-related commands"""
    
    @bot.command(name='holderstats')
    async def holderstats(ctx):
        if not STATS_CHANNEL_ID:
            await ctx.send("❌ No STATS_CHANNEL_ID configured to display holder stats.")
            return
        
        channel = bot.get_channel(int(STATS_CHANNEL_ID))
        if not channel:
            await ctx.send(f"❌ Stats channel {STATS_CHANNEL_ID} not found.")
            return
        
        await ctx.send("⏳ Fetching holder stats...")
        embed, file, error = await get_holder_stats()
        
        if error:
            await ctx.send(error)
        elif embed and file:
            await channel.send(embed=embed, file=file)
            await ctx.send("✅ Holder stats have been posted to the stats channel!")
        else:
            await ctx.send("❌ Unable to generate holder stats. Please try again later.")

def start_stats_monitoring(bot):
    """Start the holder stats monitoring task"""
    if STATS_CHANNEL_ID and not monitor_holder_stats.is_running():
        monitor_holder_stats.start(bot)
        logger.info("🔔 Started monitoring holder stats for auto updates")

def stop_stats_monitoring():
    """Stop the holder stats monitoring task"""
    if monitor_holder_stats.is_running():
        monitor_holder_stats.cancel()
        logger.info("⏹️ Stopped holder stats monitoring")

def get_current_holder_stats():
    """Get current cached holder stats"""
    return previous_holder_stats.copy()

def reset_holder_stats_cache():
    """Reset the holder stats cache"""
    global previous_holder_stats
    previous_holder_stats = {
        'total_holders': None,
        'top_10': None
    }