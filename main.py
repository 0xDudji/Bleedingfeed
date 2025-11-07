import asyncio
import os
import sys
from pathlib import Path
import discord
from discord.ext import tasks, commands

# Add src directory to path
sys.path.append(str(Path(__file__).parent / "src"))

from src.rss_manager import get_feeds, fetch_new_articles
from src.utils import get_channel_for_category
from src.discord_bot import bot

class RSSScheduler:
    def __init__(self, bot):
        self.bot = bot
        
    @tasks.loop(minutes=15)
    async def check_feeds_task(self):
        """Check all RSS feeds for new articles every 15 minutes"""
        print("🔍 Checking RSS feeds for new articles...")
        
        feeds = get_feeds()
        total_new_articles = 0
        
        for feed in feeds:
            try:
                # Fetch new articles for this feed
                new_articles = fetch_new_articles(feed["url"])
                
                if new_articles:
                    # Get the channel for this feed's category
                    category = feed.get("category", "general")
                    channel_id = get_channel_for_category(category)
                    
                    if channel_id:
                        channel = self.bot.get_channel(int(channel_id))
                        if channel:
                            # Post each new article to the channel
                            for article in new_articles:
                                embed = discord.Embed(
                                    title=article.title,
                                    url=article.link,
                                    description=getattr(article, 'summary', '')[:500] + "..." if getattr(article, 'summary', '') else "",
                                    color=0x00ff00
                                )
                                embed.add_field(
                                    name="Source", 
                                    value=feed.get("name", "RSS Feed"), 
                                    inline=True
                                )
                                embed.add_field(
                                    name="Category", 
                                    value=category, 
                                    inline=True
                                )
                                
                                # Add published date if available
                                if hasattr(article, 'published'):
                                    embed.set_footer(text=f"Published: {article.published}")
                                
                                await channel.send(embed=embed)
                                
                            total_new_articles += len(new_articles)
                            print(f"📄 Posted {len(new_articles)} new articles from {feed.get('name', feed['url'])} to #{channel.name}")
                        else:
                            print(f"⚠️ Channel not found for category '{category}' (ID: {channel_id})")
                    else:
                        print(f"⚠️ No channel configured for category '{category}'. Use /routefeeds to set up routing.")
                        
            except Exception as e:
                print(f"❌ Error processing feed {feed.get('name', feed['url'])}: {e}")
        
        if total_new_articles > 0:
            print(f"✅ Successfully posted {total_new_articles} new articles!")
        else:
            print("ℹ️ No new articles found.")
    
    @check_feeds_task.before_loop
    async def before_check_feeds(self):
        """Wait for the bot to be ready before starting the loop"""
        await self.bot.wait_until_ready()
        print("🤖 Bot is ready! Starting RSS feed checker...")
        print("⏰ RSS feeds will be checked every 15 minutes.")

async def main():
    """Main function to run the bot and scheduler"""
    
    # Check if Discord token is set
    discord_token = os.getenv('DISCORD_TOKEN')
    if not discord_token:
        print("❌ DISCORD_TOKEN environment variable not set!")
        print("Please set your Discord bot token as an environment variable.")
        return
    
    # Initialize the RSS scheduler
    scheduler = RSSScheduler(bot)
    
    # Start the scheduled task
    scheduler.check_feeds_task.start()
    
    print("🚀 Starting BleedingFeed RSS Bot...")
    print("📡 The bot will automatically check RSS feeds every 15 minutes")
    print("💬 Use Discord slash commands to manage feeds and routing")
    
    try:
        # Run the Discord bot
        await bot.start(discord_token)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
        scheduler.check_feeds_task.stop()
        await bot.close()
    except Exception as e:
        print(f"❌ Error running bot: {e}")
        scheduler.check_feeds_task.stop()
        await bot.close()

if __name__ == "__main__":
    # Run the main function
    asyncio.run(main())