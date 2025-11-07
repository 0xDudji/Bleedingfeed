import discord
from discord.ext import commands
from discord import app_commands
import os
import json
import sys
from pathlib import Path
from dotenv import load_dotenv
from rss_manager import get_feeds, fetch_new_articles
from utils import load_channel_routes, save_channel_routes, get_channel_for_category, set_channel_route, clear_all_routes

# Load environment variables from .env file
load_dotenv()

sys.path.append(str(Path(__file__).parent))

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=None, intents=intents)


# Event when the bot is ready
@bot.event
async def on_ready():
    print(f'We have logged in as {bot.user}')
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} command(s)")
    except Exception as e:
        print(f"Failed to sync commands: {e}")

# Slash command to check feeds
@bot.tree.command(name="checkfeeds", description="Check RSS feeds for new articles")
async def checkfeeds(interaction: discord.Interaction):
    feeds = get_feeds()
    categories = []

    for feed in feeds:
        if "category" in feed:
            categories.append(feed["category"])
    categories = sorted(list(set(categories)))

    await interaction.response.send_message(f'Found {len(feeds)} valid RSS feeds.')
    
    # Build one big message with all categories
    full_message = ""
    
    for category in categories:
        category_feeds = []
        for feed in feeds:
            if feed.get("category") == category:
                category_feeds.append(feed)
        
        # Add category header
        full_message += f"**{category}:**\n"
        
        # Add each feed in this category
        for feed in category_feeds:
            feed_name = feed.get("name", "Unknown Feed")
            feed_url = feed.get("url", "No URL")
            full_message += f"{feed_name}: {feed_url}\n"
        
        # Add blank line between categories
        full_message += "\n"
    
    # Send one followup message with all categories
    await interaction.followup.send(full_message)

# Slash command to route feeds to channels

# Autocomplete function for category
async def autocomplete_category(interaction: discord.Interaction, current: str):
    try:
        feeds = get_feeds()
        categories = sorted(list(set(feed["category"] for feed in feeds if "category" in feed)))
        # Filter by current input
        return [app_commands.Choice(name=cat, value=cat) for cat in categories if current.lower() in cat.lower()][:25]
    except Exception as e:
        print(f"[autocomplete_category] Error: {e}")
        return []



@bot.tree.command(name="routefeeds", description="Configure channel routing for RSS feed categories")
@app_commands.describe(
    action="Choose what you want to do: setup, view, or reset",
    category="The feed category to configure (required for 'setup')",
    channel="The Discord channel to route feeds to (required for 'setup')"
)
@app_commands.choices(action=[
    app_commands.Choice(name="🆕 Setup", value="setup"),
    app_commands.Choice(name="👁️ View", value="view"),
    app_commands.Choice(name="🔄 Reset", value="reset")
])
@app_commands.autocomplete(category=autocomplete_category)
async def routefeeds(
    interaction: discord.Interaction,
    action: str,
    category: str = None,
    channel: discord.TextChannel = None
):
    if action == "setup":
        if not category or not channel:
            await interaction.response.send_message("❌ Please provide both category and channel for setup!", ephemeral=True)
            return
        feeds = get_feeds()
        available_categories = list(set(feed["category"] for feed in feeds if "category" in feed))
        if category not in available_categories:
            await interaction.response.send_message(f"❌ Category '{category}' not found! Available: {', '.join(available_categories)}", ephemeral=True)
            return
        if not channel.permissions_for(interaction.guild.me).send_messages:
            await interaction.response.send_message(f"❌ I don't have permission to send messages in {channel.mention}!", ephemeral=True)
            return
        set_channel_route(category, channel.id)
        embed = discord.Embed(
            title="✅ Route Configured",
            description=f"Successfully set route: **{category}** → {channel.mention}",
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    elif action == "view":
        routes = load_channel_routes()
        embed = discord.Embed(
            title="📋 Current Feed Routes",
            description="Here are the current channel routes for RSS feed categories:",
            color=0x0099ff
        )
        if routes:
            for cat, channel_id in routes.items():
                channel_obj = interaction.guild.get_channel(int(channel_id))
                channel_mention = channel_obj.mention if channel_obj else f"❌ Unknown Channel (ID: {channel_id})"
                embed.add_field(
                    name=f"📂 {cat}",
                    value=f"→ {channel_mention}",
                    inline=False
                )
        else:
            embed.add_field(
                name="No routes configured",
                value="Use `/routefeeds action:setup category:[category] channel:[channel]` to set up routing",
                inline=False
            )
        embed.set_footer(text="Use 'setup' to configure routes or 'reset' to clear all")
        await interaction.response.send_message(embed=embed, ephemeral=True)
    elif action == "reset":
        clear_all_routes()
        embed = discord.Embed(
            title="🔄 Routes Reset",
            description="All channel routes have been cleared!",
            color=0xff9900
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    else:
        await interaction.response.send_message("❌ Invalid action! Use: setup, view, or reset.", ephemeral=True)

bot.run(os.getenv('DISCORD_TOKEN'))