import discord
from abc import ABC, abstractmethod
import atexit
from datetime import datetime

class ParserResponseClient(discord.Client, ABC):
    key = ""
    delete_emoji = "❌"
    is_ready = False
    
    @abstractmethod
    async def configure_parsers(self):
        ...
    
    @abstractmethod
    def additional_message(self, message):
        ...
    
    def __init__(self, key="", intents=None):
        self.key = key
        self.parsers = []
        
        if intents is None:
            intents = discord.Intents.default()
            intents.message_content = True
        
        super().__init__(intents=intents)
    
    def log(self, msg, situation):
        timestamp = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
        print(f"{timestamp} {msg}")
    
    def close_client(self):
        self.log("Closed", "CLOSE")
    
    def run_client(self):     
        self.log("Starting client...", "START")
        self.run(self.key)
        
        atexit.register(lambda: self.close_client())
    
    async def on_ready(self):        
        # set up parsers
        await self.configure_parsers()
        
        self.log(f"Logged in as {self.user}", "LOG_IN")
        self.is_ready = True

    async def on_raw_reaction_add(self, payload):
        channel = self.get_channel(payload.channel_id)
        message = await channel.fetch_message(payload.message_id)
        user = await self.fetch_user(payload.user_id)
        
        if message.author != self.user or user == self.user:
            return
        
        if payload.emoji.name == self.delete_emoji:
            self.log(f"Deleting response [{message.id}]", "DELETE")
            await message.delete()
            return
        
        self.log(f"Removing react [{payload.emoji.name}] to [{message.id}]", "REMOVE_REACT")
        await message.remove_reaction(payload.emoji,user)

    async def on_message(self, message):
        if message.author == self.user or not self.is_ready:
            return

        await self.additional_message(message)

        if "[[" in message.content:
            self.log(f"Attempted to parse [{message.id}]", "PARSE")
            for parser in self.parsers:
                matched_data = parser.find_data(message.content)
                
                for data in matched_data:
                    embed_dict = parser.get_embed(data)
                    
                    color = None
                    if "color" in embed_dict:
                        color = discord.Colour.from_rgb(embed_dict["color"][0], embed_dict["color"][1], embed_dict["color"][2])
                        embed_dict.pop("color", None)
                    
                    embed = discord.Embed.from_dict(embed_dict)
                    if not color is None:
                        embed.colour = color
                    if "image" in embed_dict:
                        embed.set_image(url=embed_dict["image"])
                    
                    if "thumbnail" in embed_dict:
                        if not "image" in embed_dict:
                            embed.set_image(url=embed_dict["thumbnail"])
                        embed.set_thumbnail(url=embed_dict["thumbnail"])
                        
                        if not "image" in embed_dict:
                            embed.set_image(url=None)
                    
                    text = ""
                    if "text" in embed_dict:
                        text = embed_dict["text"]
                    
                    self.log(f"Sending response to [{message.id}]", "RESPOND")
                    sent_message = await message.reply(text, embed = embed, mention_author=False)
                    await sent_message.add_reaction(self.delete_emoji)