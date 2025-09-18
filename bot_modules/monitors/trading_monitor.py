"""
Trading monitor module for Crosuite Bot
Handles trade monitoring, alerts, and price tracking functionality
"""

import asyncio
import aiohttp
from datetime import datetime, timedelta
from pytz import timezone
from discord.ext import tasks, commands
import discord
import matplotlib.pyplot as plt
import io

from ..core.config import (
    logger, processed_transactions, recent_trades, token_price_cache,
    last_processed_block, ALERTS_CHANNEL_ID, DEX_PAIR_ADDRESS,
    CONTRACT_ADDRESS, COINGECKO_TOKEN_ID, PAIR_ABI
)
from ..core.blockchain import get_web3, is_websocket_connection, determine_trade_type, format_number

async def get_token_price():
    """Get current token price from CoinGecko API with caching"""
    global token_price_cache
    current_time = datetime.now(timezone('Africa/Lagos')).timestamp()
    
    # Return cached price if recent
    if current_time - token_price_cache["last_update"] < 300:  # 5 minutes
        logger.info(f"[DEBUG] Using cached token price: ${token_price_cache['price']:.6f}")
        return token_price_cache["price"]
    
    try:
        if COINGECKO_TOKEN_ID:
            async with aiohttp.ClientSession() as session:
                url = f"https://api.coingecko.com/api/v3/simple/price?ids={COINGECKO_TOKEN_ID}&vs_currencies=usd"
                async with session.get(url, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        price = data.get(COINGECKO_TOKEN_ID, {}).get('usd', 0)
                        token_price_cache = {"price": price, "last_update": current_time}
                        logger.info(f"[DEBUG] Fetched new token price: ${price:.6f}")
                        return price
                    else:
                        logger.info(f"[DEBUG] Error fetching price from CoinGecko: HTTP {resp.status}")
        else:
            logger.info("[DEBUG] COINGECKO_TOKEN_ID not set. Using cached price.")
    except Exception as e:
        logger.info(f"[DEBUG] Error fetching price from CoinGecko: {e}")
    
    return token_price_cache["price"]

async def send_trade_alert(trade_data, bot):
    """Send trade alert to Discord channel"""
    global processed_transactions, recent_trades
    
    if not ALERTS_CHANNEL_ID:
        logger.info("[DEBUG] ALERTS_CHANNEL_ID is not set. No alert will be sent to Discord.")
        return
    
    try:
        channel = bot.get_channel(int(ALERTS_CHANNEL_ID))
        if not channel:
            logger.info(f"[DEBUG] Could not find channel with ID {ALERTS_CHANNEL_ID}.")
            return
        
        trade_type = trade_data['type']
        amount = trade_data['amount']
        usd_value = trade_data['usd_value']
        trader = trade_data['trader']
        tx_hash = trade_data['tx_hash']
        current_time = datetime.now(timezone('Africa/Lagos'))
        
        # Check for duplicate transactions
        if tx_hash in processed_transactions:
            logger.info(f"[DEBUG] Skipping duplicate transaction: {tx_hash}, last processed at {processed_transactions[tx_hash]}")
            return
        
        # Record transaction
        processed_transactions[tx_hash] = current_time
        
        # Clean old transactions (older than 1 hour)
        processed_transactions = {
            k: v for k, v in processed_transactions.items() 
            if v > current_time - timedelta(hours=1)
        }
        
        # Add to recent trades
        recent_trades.append({
            'type': trade_type,
            'amount': amount,
            'usd_value': usd_value,
            'trader': trader,
            'tx_hash': tx_hash,
            'time': current_time.strftime('%Y-%m-%d %H:%M:%S')
        })
        
        # Keep only last 10 trades
        if len(recent_trades) > 10:
            recent_trades.pop(0)
        
        # Create alert embed
        emoji = "🟢" if trade_type == "BUY" else "🔴"
        embed = discord.Embed(
            title=f"{emoji} {trade_type} Alert",
            description=f"**Amount:** {format_number(amount)} tokens\n"
                        f"**USD Value:** ${format_number(usd_value)}\n"
                        f"**Trader:** `{trader[:8]}...{trader[-4:]}`\n"
                        f"**TX:** [{tx_hash[:10]}...](https://cronosscan.com/tx/{tx_hash})",
            color=0x00ff00 if trade_type == "BUY" else 0xff0000,
            timestamp=current_time
        )
        embed.set_footer(text="Crosuite Bot • " + current_time.strftime("%A, %B %d, %Y • %I:%M:%S %p WAT"))
        
        await channel.send(embed=embed)
        logger.info(f"[DEBUG] Posted trade alert: {trade_type} {amount:.2f} tokens by {trader[:8]}...{trader[-4:]}")
        
    except Exception as e:
        logger.error(f"[DEBUG] Exception when sending trade alert: {str(e)}")

async def monitor_trades_websocket(bot):
    """Monitor trades using WebSocket connection (real-time)"""
    global processed_transactions, recent_trades
    
    if not DEX_PAIR_ADDRESS or not ALERTS_CHANNEL_ID:
        logger.info(f"⚠️ Monitoring disabled: DEX_PAIR_ADDRESS={DEX_PAIR_ADDRESS}, ALERTS_CHANNEL_ID={ALERTS_CHANNEL_ID}")
        return
    
    try:
        w3 = get_web3()
        pair_contract = w3.eth.contract(address=w3.to_checksum_address(DEX_PAIR_ADDRESS), abi=PAIR_ABI)
        token0 = pair_contract.functions.token0().call()
        token1 = pair_contract.functions.token1().call()
        token_is_token0 = w3.to_checksum_address(CONTRACT_ADDRESS) == w3.to_checksum_address(token0)
        
        logger.info(f"[DEBUG] DEX pair: token0={token0}, token1={token1}, monitored_token={CONTRACT_ADDRESS}, is_token0={token_is_token0}")
        
        event_filter = pair_contract.events.Swap.create_filter(fromBlock='latest')
        logger.info(f"[DEBUG] Started monitoring Swap events for DEX pair: {DEX_PAIR_ADDRESS}")
        
        while True:
            try:
                new_entries = event_filter.get_new_entries()
                if new_entries:
                    logger.info(f"[DEBUG] Found {len(new_entries)} new Swap events")
                    current_price = await get_token_price()
                    
                    for event in new_entries:
                        await process_swap_event(event, token_is_token0, current_price, bot)
                        
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.error(f"[DEBUG] Error processing events: {e}")
                await asyncio.sleep(5)
                event_filter = pair_contract.events.Swap.create_filter(fromBlock='latest')
                logger.info(f"[DEBUG] Recreated event filter for DEX pair: {DEX_PAIR_ADDRESS}")
                
    except Exception as e:
        logger.error(f"[DEBUG] Error starting monitor_trades_websocket: {str(e)}")
        raise

@tasks.loop(seconds=20)
async def monitor_trades_polling(bot):
    """Monitor trades using polling (for HTTP connections)"""
    global last_processed_block, processed_transactions, recent_trades
    
    if not DEX_PAIR_ADDRESS or not ALERTS_CHANNEL_ID:
        logger.info(f"⚠️ Monitoring disabled: DEX_PAIR_ADDRESS={DEX_PAIR_ADDRESS}, ALERTS_CHANNEL_ID={ALERTS_CHANNEL_ID}")
        return
    
    max_retries = 3
    retry_delay = 5
    
    for attempt in range(max_retries):
        try:
            w3 = get_web3()
            current_block = w3.eth.block_number
            
            if last_processed_block == 0:
                last_processed_block = current_block - 50
            
            blocks_to_process = min(current_block - last_processed_block, 50)
            if blocks_to_process <= 0:
                logger.info(f"ℹ️ No new blocks to process. Current: {current_block}, Last: {last_processed_block}")
                return
            
            pair_contract = w3.eth.contract(
                address=w3.to_checksum_address(DEX_PAIR_ADDRESS),
                abi=PAIR_ABI
            )
            
            token0 = pair_contract.functions.token0().call()
            token1 = pair_contract.functions.token1().call()
            token_is_token0 = w3.to_checksum_address(CONTRACT_ADDRESS) == w3.to_checksum_address(token0)
            current_price = await get_token_price()
            
            from_block = last_processed_block + 1
            to_block = last_processed_block + blocks_to_process
            
            swap_events = pair_contract.events.Swap.get_logs(
                fromBlock=from_block,
                toBlock=to_block
            )
            
            if swap_events:
                logger.info(f"📡 Found {len(swap_events)} swap events in blocks {from_block}-{to_block}")
            
            for event in swap_events:
                await process_swap_event(event, token_is_token0, current_price, bot)
            
            last_processed_block = to_block
            break
            
        except Exception as e:
            logger.error(f"[DEBUG] Error monitoring trades (Attempt {attempt + 1}/{max_retries}): {str(e)}")
            if attempt < max_retries - 1:
                await asyncio.sleep(retry_delay)
            else:
                break

async def process_swap_event(event, token_is_token0, current_price, bot):
    """Process a single swap event"""
    tx_hash = event['transactionHash'].hex()
    
    if tx_hash in processed_transactions:
        logger.info(f"[DEBUG] Skipping duplicate transaction: {tx_hash}")
        return
    
    # For WebSocket, check confirmations
    if is_websocket_connection():
        w3 = get_web3()
        block_number = event['blockNumber']
        if w3.eth.block_number - block_number < 2:
            logger.info(f"[DEBUG] Waiting for confirmations: tx_hash={tx_hash}, block={block_number}")
            await asyncio.sleep(10)
            return
    
    args = event['args']
    amount0_in = args['amount0In']
    amount1_in = args['amount1In']
    amount0_out = args['amount0Out']
    amount1_out = args['amount1Out']
    trader = args['to']
    
    trade_type, token_amount = determine_trade_type(
        amount0_in, amount1_in, amount0_out, amount1_out, token_is_token0
    )
    
    if trade_type:
        token_amount = token_amount / 10**18
        usd_value = token_amount * current_price if current_price > 0 else 0
        
        trade_data = {
            'type': trade_type,
            'amount': token_amount,
            'usd_value': usd_value,
            'trader': trader,
            'tx_hash': tx_hash
        }
        
        await send_trade_alert(trade_data, bot)
    else:
        logger.info(f"[DEBUG] No valid trade type for tx_hash={tx_hash}")

@tasks.loop(seconds=60)
async def post_recent_trades_summary(bot):
    """Post summary of recent trades with pie chart"""
    if not ALERTS_CHANNEL_ID:
        logger.info("[DEBUG] ALERTS_CHANNEL_ID is not set. No summary will be sent.")
        return
    
    channel = bot.get_channel(int(ALERTS_CHANNEL_ID))
    if not channel:
        logger.info(f"[DEBUG] Could not find channel with ID {ALERTS_CHANNEL_ID} for summary.")
        return
    
    if not recent_trades:
        logger.info("[DEBUG] No recent trades to summarize.")
        return
    
    embed = discord.Embed(title="🕒 Recent Trades (Auto)", color=0x00ff00)
    
    for trade in reversed(recent_trades):
        emoji = "🟢" if trade['type'] == 'BUY' else "🔴"
        embed.add_field(
            name=f"{emoji} {trade['type']} {trade['amount']:.2f} tokens (${trade['usd_value']:.2f})",
            value=f"Trader: `{trade['trader'][:8]}...{trade['trader'][-4:]}`\nTX: [{trade['tx_hash'][:10]}...](https://cronosscan.com/tx/{trade['tx_hash']})\nTime: {trade['time']}",
            inline=False
        )
    
    wat_tz = timezone('Africa/Lagos')
    now = datetime.now(wat_tz)
    embed.set_footer(text=now.strftime("%A, %B %d, %Y • %I:%M:%S %p WAT"))
    
    # Create pie chart
    buy_count = sum(1 for t in recent_trades if t['type'] == 'BUY')
    sell_count = sum(1 for t in recent_trades if t['type'] == 'SELL')
    
    plt.figure(figsize=(4, 4))
    plt.pie([buy_count, sell_count], labels=['BUY', 'SELL'], colors=['#00ff00', '#ff0000'], autopct='%1.1f%%', startangle=90)
    plt.title('Trade Type Distribution (Last 10)')
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    plt.close()
    
    file = discord.File(buf, filename="trade_type_pie.png")
    embed.set_image(url="attachment://trade_type_pie.png")
    
    try:
        await channel.send(embed=embed, file=file)
        logger.info("[DEBUG] Posted recent trades summary to alert channel.")
    except Exception as e:
        logger.info(f"[DEBUG] Error posting recent trades summary: {e}")

def setup_trading_commands(bot):
    """Setup trading-related commands"""
    
    @bot.command(name='startalerts')
    @commands.has_permissions(administrator=True)
    async def start_alerts(ctx):
        if is_websocket_connection():
            if not hasattr(bot, 'monitor_task') or bot.monitor_task.done():
                bot.monitor_task = bot.loop.create_task(monitor_trades_websocket(bot))
                logger.info("🔔 Trade monitoring started by admin command (WebSocket)")
                await ctx.send("✅ **Trade alerts started!** Monitoring buy/sell transactions in real-time...")
            else:
                await ctx.send("ℹ️ Trade monitoring is already running!")
        else:
            if not monitor_trades_polling.is_running():
                monitor_trades_polling.start(bot)
                logger.info("🔔 Trade monitoring started by admin command (Polling)")
                await ctx.send("✅ **Trade alerts started!** Monitoring buy/sell transactions every 20 seconds...")
            else:
                await ctx.send("ℹ️ Trade monitoring is already running!")

    @bot.command(name='stopalerts')
    @commands.has_permissions(administrator=True)
    async def stop_alerts(ctx):
        if is_websocket_connection():
            if hasattr(bot, 'monitor_task') and not bot.monitor_task.done():
                bot.monitor_task.cancel()
                logger.info("⏹️ Trade monitoring stopped by admin command (WebSocket)")
                await ctx.send("⏹️ **Trade alerts stopped!**")
            else:
                await ctx.send("ℹ️ Trade monitoring is not running!")
        else:
            if monitor_trades_polling.is_running():
                monitor_trades_polling.cancel()
                logger.info("⏹️ Trade monitoring stopped by admin command (Polling)")
                await ctx.send("⏹️ **Trade alerts stopped!**")
            else:
                await ctx.send("ℹ️ Trade monitoring is not running!")

    @bot.command(name='alertstatus')
    async def alert_status(ctx):
        w3 = get_web3()
        status = "🟢 Active" if (
            (is_websocket_connection() and hasattr(bot, 'monitor_task') and not bot.monitor_task.done()) or
            (not is_websocket_connection() and monitor_trades_polling.is_running())
        ) else "🔴 Inactive"
        
        embed = discord.Embed(title="📊 Trade Alert Status", color=0x0099ff)
        embed.add_field(name="Status", value=status, inline=True)
        embed.add_field(name="RPC Type", value="WebSocket" if is_websocket_connection() else "HTTP (polling)", inline=True)
        embed.add_field(name="Connected RPC", value=f"{w3.provider.endpoint_uri}", inline=True)
        embed.add_field(name="Price Cache", value=f"${token_price_cache['price']:.6f}", inline=True)
        embed.add_field(name="Processed Transactions", value=f"{len(processed_transactions)}", inline=True)
        await ctx.send(embed=embed)

    @bot.command(name='lasttrades')
    async def lasttrades(ctx):
        if not recent_trades:
            await ctx.send("No trades have been detected yet.")
            return
        
        trade = recent_trades[-1]
        emoji = "🟢" if trade['type'] == 'BUY' else "🔴"
        embed = discord.Embed(
            title=f"{emoji} Latest {trade['type']} Trade",
            description=f"**Amount:** {format_number(trade['amount'])} tokens\n"
                        f"**USD Value:** ${format_number(trade['usd_value'])}\n"
                        f"**Trader:** `{trade['trader'][:8]}...{trade['trader'][-4:]}`\n"
                        f"**TX:** [{trade['tx_hash'][:10]}...](https://cronosscan.com/tx/{trade['tx_hash']})\n"
                        f"**Time:** {trade['time']}",
            color=0x00ff00 if trade['type'] == 'BUY' else 0xff0000
        )
        embed.set_footer(text="Crosuite Bot • " + datetime.now(timezone('Africa/Lagos')).strftime("%A, %B %d, %Y • %I:%M:%S %p WAT"))
        await ctx.send(embed=embed)

    @bot.command(name='checkdex')
    async def check_dex(ctx):
        if not DEX_PAIR_ADDRESS:
            await ctx.send("❌ DEX_PAIR_ADDRESS is not set in environment variables.")
            return
        
        try:
            w3 = get_web3()
            pair_contract = w3.eth.contract(address=w3.to_checksum_address(DEX_PAIR_ADDRESS), abi=PAIR_ABI)
            token0 = pair_contract.functions.token0().call()
            token1 = pair_contract.functions.token1().call()
            token_is_token0 = w3.to_checksum_address(CONTRACT_ADDRESS) == w3.to_checksum_address(token0)
            
            embed = discord.Embed(title="🔍 DEX Pair Configuration", color=0x0099ff)
            embed.add_field(name="DEX Pair Address", value=f"`{DEX_PAIR_ADDRESS}`", inline=False)
            embed.add_field(name="Token0", value=f"`{token0}`", inline=True)
            embed.add_field(name="Token1", value=f"`{token1}`", inline=True)
            embed.add_field(name="Monitored Token", value=f"`{CONTRACT_ADDRESS}` ({'Token0' if token_is_token0 else 'Token1'})", inline=True)
            embed.add_field(name="RPC Type", value="WebSocket" if is_websocket_connection() else "HTTP (polling)", inline=True)
            embed.add_field(name="Connected RPC", value=f"{w3.provider.endpoint_uri}", inline=True)
            await ctx.send(embed=embed)
            
        except Exception as e:
            await ctx.send(f"❌ Error checking DEX pair: {str(e)}")

def start_monitoring_tasks(bot):
    """Start background monitoring tasks"""
    if DEX_PAIR_ADDRESS and ALERTS_CHANNEL_ID:
        if is_websocket_connection() and (not hasattr(bot, 'monitor_task') or bot.monitor_task.done()):
            bot.monitor_task = bot.loop.create_task(monitor_trades_websocket(bot))
            logger.info("🔔 Started trade monitoring automatically in real-time (WebSocket)")
        elif not is_websocket_connection() and not monitor_trades_polling.is_running():
            monitor_trades_polling.start(bot)
            logger.info("🔔 Started trade monitoring automatically every 20 seconds (Polling)")
    
    if ALERTS_CHANNEL_ID and not post_recent_trades_summary.is_running():
        post_recent_trades_summary.start(bot)
        logger.info("🔔 Started auto-posting recent trades summary every 60 seconds")