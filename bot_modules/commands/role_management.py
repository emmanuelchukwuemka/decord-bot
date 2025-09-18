"""
Role management module for Crosuite Bot
Handles Discord role configuration and assignment based on token holdings
"""

import discord
from discord import app_commands

from ..core.config import logger, role_configurations, user_wallets
from ..core.blockchain import get_web3
from ..core.wallet_utils import get_token_balance

class RoleSetupModal(discord.ui.Modal, title="Set Role Configurations"):
    """Modal for setting up role configurations"""
    
    def __init__(self):
        super().__init__()
        self.token_address = discord.ui.TextInput(
            label="Token Contract Address",
            placeholder="Enter the token contract address (e.g., 0x5C7F8A570d578ED84E63fdFA7b1eE72dEae1AE23)",
            style=discord.TextStyle.short
        )
        self.roles_input = discord.ui.TextInput(
            label="Roles (Name,MinTokens,MaxTokens)",
            placeholder="e.g., Millionaire,0,1000000,Small Millionaire,1000300,5000000,Big Millionaire,5100000,10000000",
            style=discord.TextStyle.paragraph,
            required=True
        )
        self.add_item(self.token_address)
        self.add_item(self.roles_input)

    async def on_submit(self, interaction: discord.Interaction):
        w3 = get_web3()
        if not w3.is_address(self.token_address.value):
            await interaction.response.send_message("❌ Invalid token contract address.", ephemeral=True)
            return
            
        guild_id = interaction.guild_id
        roles = []
        role_entries = [entry.strip() for entry in self.roles_input.value.split(',') if entry.strip()]
        
        if len(role_entries) % 3 != 0:
            await interaction.response.send_message(
                "❌ Invalid role format. Must provide Name,MinTokens,MaxTokens for each role (e.g., Role1,0,1000,Role2,1000,5000).", 
                ephemeral=True
            )
            return
            
        for i in range(0, len(role_entries), 3):
            try:
                name = role_entries[i]
                min_tokens = float(role_entries[i + 1])
                max_tokens = float(role_entries[i + 2])
                
                if min_tokens < 0 or max_tokens < min_tokens:
                    await interaction.response.send_message(
                        "❌ Invalid range: Min tokens must be non-negative and less than or equal to max tokens.", 
                        ephemeral=True
                    )
                    return
                    
                role = discord.utils.get(interaction.guild.roles, name=name.strip())
                if not role:
                    await interaction.response.send_message(
                        f"❌ Role '{name.strip()}' not found in the server. Please create it first.", 
                        ephemeral=True
                    )
                    return
                    
                roles.append({
                    'name': name.strip(),
                    'min_tokens': min_tokens,
                    'max_tokens': max_tokens
                })
                
            except ValueError:
                await interaction.response.send_message(
                    "❌ Invalid number format for min/max tokens. Use numbers (e.g., 0,1000000).", 
                    ephemeral=True
                )
                return
                
        if not roles:
            await interaction.response.send_message("❌ At least one role must be specified.", ephemeral=True)
            return
            
        role_configurations[guild_id] = {
            'token_address': w3.to_checksum_address(self.token_address.value),
            'roles': roles
        }
        
        embed = discord.Embed(
            title="🎭 Role Configurations Set",
            description=f"**Token Address:** `{self.token_address.value}`\n"
                        f"**Roles Configured:** {len(roles)}\n" +
                        "\n".join([f"• **{r['name']}**: {r['min_tokens']:,.0f} - {r['max_tokens']:,.0f} tokens" for r in roles]),
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        logger.info(f"[DEBUG] Role configurations set for guild {guild_id}: {role_configurations[guild_id]}")

async def setup_role_commands(bot):
    """Setup role-related slash commands"""
    
    @bot.tree.command(name="setroles", description="Set role configurations based on token amounts (Admin only)")
    async def setroles_slash(interaction: discord.Interaction):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ You don't have permission to use this command. You need the **Administrator** permission.",
                ephemeral=True
            )
            return
        await interaction.response.send_modal(RoleSetupModal())

    @bot.tree.command(name="refreshrole", description="Check your balance and update your Discord role")
    async def refreshrole_slash(interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        user_id = interaction.user.id
        
        wallets = user_wallets.get(user_id)
        if not wallets or not isinstance(wallets, list):
            await interaction.followup.send("❌ Please link your wallet first using `/linkwallet`!", ephemeral=True)
            return
            
        guild_id = interaction.guild_id
        if guild_id not in role_configurations:
            await interaction.followup.send("❌ No role configurations set for this server. Ask an admin to use `/setroles`.", ephemeral=True)
            return
            
        config = role_configurations[guild_id]
        token_address = config['token_address']
        
        try:
            wallet = wallets[0]
            balance, error = await get_token_balance(wallet, token_address)
            if error:
                await interaction.followup.send(f"❌ {error}", ephemeral=True)
                return
                
            assigned_role = get_role_for_balance(balance, config['roles'])
            
            embed = discord.Embed(
                title="🎖 Role Refreshed",
                description=f"**Wallet:** `{wallet}`\n**Balance:** {balance:,.2f} tokens\n**Assigned Role:** {assigned_role or 'None'}",
                color=0x0099ff
            )
            
            await update_user_roles(interaction, config['roles'], assigned_role, embed)
            await interaction.followup.send(embed=embed, ephemeral=True)
            
            logger.info(f"[DEBUG] Refreshed role for user {user_id} in guild {guild_id}: balance={balance:.2f}, assigned_role={assigned_role}")
            
        except Exception as e:
            await interaction.followup.send(f"❌ Error refreshing role: {str(e)}", ephemeral=True)
            logger.error(f"[DEBUG] Error in refreshrole: {e}")

def get_role_for_balance(balance, role_configs):
    """Determine which role a user should have based on their token balance"""
    for role_config in sorted(role_configs, key=lambda x: x['min_tokens']):
        if role_config['min_tokens'] <= balance <= role_config['max_tokens']:
            return role_config['name']
    return None

async def update_user_roles(interaction, role_configs, assigned_role, embed):
    """Update user's roles by removing old ones and adding new one"""
    current_roles = [r.name for r in interaction.user.roles]
    configured_role_names = [r['name'] for r in role_configs]
    
    # Remove existing configured roles
    roles_to_remove = [
        discord.utils.get(interaction.guild.roles, name=name) 
        for name in current_roles 
        if name in configured_role_names
    ]
    roles_to_remove = [r for r in roles_to_remove if r]
    
    if roles_to_remove:
        await interaction.user.remove_roles(*roles_to_remove)
        embed.add_field(name="Removed Roles", value=", ".join([r.name for r in roles_to_remove]), inline=False)
    
    # Add new role if applicable
    if assigned_role:
        role = discord.utils.get(interaction.guild.roles, name=assigned_role)
        if role:
            await interaction.user.add_roles(role)
            embed.add_field(name="Assigned Role", value=assigned_role, inline=False)
        else:
            embed.add_field(name="Error", value=f"Role '{assigned_role}' not found in server.", inline=False)
    else:
        embed.add_field(name="Status", value="No qualifying role found.", inline=False)

def get_guild_role_config(guild_id):
    """Get role configuration for a specific guild"""
    return role_configurations.get(guild_id)

def set_guild_role_config(guild_id, token_address, roles):
    """Set role configuration for a specific guild"""
    w3 = get_web3()
    role_configurations[guild_id] = {
        'token_address': w3.to_checksum_address(token_address),
        'roles': roles
    }

def remove_guild_role_config(guild_id):
    """Remove role configuration for a specific guild"""
    if guild_id in role_configurations:
        del role_configurations[guild_id]
        return True
    return False

def get_all_configured_guilds():
    """Get list of all guilds with role configurations"""
    return list(role_configurations.keys())

async def auto_refresh_user_role(user, guild_id, wallet_address):
    """Automatically refresh a user's role based on their current token balance"""
    if guild_id not in role_configurations:
        return False
        
    config = role_configurations[guild_id]
    token_address = config['token_address']
    
    try:
        balance, error = await get_token_balance(wallet_address, token_address)
        if error:
            logger.error(f"[DEBUG] Error getting balance for auto role refresh: {error}")
            return False
            
        assigned_role = get_role_for_balance(balance, config['roles'])
        
        # Get current configured roles
        current_roles = [r.name for r in user.roles]
        configured_role_names = [r['name'] for r in config['roles']]
        
        # Remove existing configured roles
        roles_to_remove = [
            discord.utils.get(user.guild.roles, name=name) 
            for name in current_roles 
            if name in configured_role_names
        ]
        roles_to_remove = [r for r in roles_to_remove if r]
        
        if roles_to_remove:
            await user.remove_roles(*roles_to_remove)
        
        # Add new role if applicable
        if assigned_role:
            role = discord.utils.get(user.guild.roles, name=assigned_role)
            if role:
                await user.add_roles(role)
                
        logger.info(f"[DEBUG] Auto-refreshed role for user {user.id}: balance={balance:.2f}, assigned_role={assigned_role}")
        return True
        
    except Exception as e:
        logger.error(f"[DEBUG] Error in auto role refresh: {e}")
        return False