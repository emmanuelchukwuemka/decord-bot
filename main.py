"""         
Crosuite Bot - Main Entry Point
A modular Discord bot for token community management

Run this file to start the bot:
    python main.py

Project structure:
- bot_modules/: Core bot functionality
- blockchain/: Smart contracts and blockchain tools  
- config/: Configuration files
- docs/: Documentation
- tests/: Test files
- tools/: Utility scripts
"""

import asyncio
import discord
from discord.ext import commands

# Import our modules
from bot_modules.core.config import (
    logger, validate_config, DISCORD_TOKEN, CONTRACT_ADDRESS, 
    CRONOS_RPC
)
from bot_modules.core.blockchain import initialize_blockchain
from bot_modules.commands.basic_commands import setup_basic_commands, setup_prefix_commands, setup_event_handlers
from bot_modules.commands.airdrop_commands import setup_airdrop_commands
from bot_modules.commands.role_management import setup_role_commands
from bot_modules.monitors.trading_monitor import setup_trading_commands, start_monitoring_tasks
from bot_modules.monitors.stats_monitor import setup_stats_commands, start_stats_monitoring

# Initialize Discord bot
wanted_intents = discord.Intents.default()
wanted_intents.message_content = True
wanted_intents.members = True
bot = commands.Bot(command_prefix='!', intents=wanted_intents)

async def setup_bot():
    """Setup all bot components"""
    
    # Validate configuration
    if not validate_config():
        logger.error("❌ Configuration validation failed. Exiting.")
        return False
    
    # Initialize blockchain components
    if not initialize_blockchain():
        logger.error("❌ Blockchain initialization failed. Exiting.")
        return False
    
    # Setup commands
    await setup_basic_commands(bot)
    await setup_airdrop_commands(bot)
    await setup_role_commands(bot)
    
    # Setup prefix commands
    setup_prefix_commands(bot)
    setup_trading_commands(bot)
    setup_stats_commands(bot)
    
    # Setup event handlers
    setup_event_handlers(bot)
    
    logger.info("✅ Bot setup completed successfully")
    return True

@bot.event
async def on_ready():
    """Enhanced on_ready event that starts monitoring tasks"""
    logger.info(f'✅ Bot connected as {bot.user}')
    logger.info(f'📊 Bot is in {len(bot.guilds)} guilds')
    
    # Sync slash commands
    try:
        synced_commands = await bot.tree.sync()
        logger.info(f"🔔 Command tree synced successfully: {len(synced_commands)} commands registered")
    except Exception as e:
        logger.error(f"❌ Error syncing command tree: {e}")
    
    # Start monitoring tasks
    start_monitoring_tasks(bot)
    start_stats_monitoring(bot)
    
    logger.info("🔔 All monitoring tasks started")

async def shutdown_bot():
    """Graceful shutdown"""
    logger.info("✅ Bot shutdown complete")

async def main():
    """Main function to setup and run the bot"""
    
    # Setup bot components
    if not await setup_bot():
        return
    
    # Check required environment variables
    if not DISCORD_TOKEN:
        logger.error("❌ Missing DISCORD_TOKEN environment variable")
        return
        
    if not CONTRACT_ADDRESS:
        logger.error("❌ Missing CONTRACT_ADDRESS environment variable")
        return
    
    if not CRONOS_RPC:
        logger.warning("⚠️ Warning: CRONOS_RPC not set. Using fallback RPCs.")
    
    logger.info("🚀 Starting Crosuite Bot...")
    
    try:
        # Run the bot
        await bot.start(DISCORD_TOKEN)
    except KeyboardInterrupt:
        logger.info("Received KeyboardInterrupt, shutting down...")
    except Exception as e:
        logger.error(f"❌ Error running bot: {e}")
    finally:
        await shutdown_bot()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")