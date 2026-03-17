import random
import re

from lib.ParserResponseClient import ParserResponseClient

from parsers.STSParser import STSParser
from parsers.BOTCParser import BOTCParser

class BGCClient(ParserResponseClient):
    yaggababble_phrases = []
    mez_words = set()
    
    async def configure_parsers(self):
        sts_parser = STSParser()
        self.parsers.append(sts_parser)
        
        botc_parser = BOTCParser()
        botc_parser.alt_prefix = "#"
        self.parsers.append(botc_parser)
        
        botc_jinx_parser = BOTCParser()
        botc_jinx_parser.prefix = "#"
        botc_jinx_parser.show_jinxes = True
        self.parsers.append(botc_jinx_parser)
        
        
        regex = re.compile('[^a-zA-Z]')
        
        channel = self.get_channel(1448839284902727804)
        if not channel is None:
            for msg in [msg async for msg in channel.history(limit=500)]:
                self.yaggababble_phrases.append((msg.content, msg.id))
                
                for word in msg.content.split(" "):
                    if not "http" in word and not ":" in word:
                        self.mez_words.add(regex.sub('', word.lower()))
        
        with open("data/1000-most-common-words.txt", "r") as common_words:
            for word in common_words.read().splitlines()[:500]:
                if word in self.mez_words:
                    self.mez_words.remove(word)
    
    async def additional_message(self, message):
        if "<<yaggababble>>" in message.content:
            random_message = ("", 0)
            while random_message[0] == "":
                random_message = random.choice(self.yaggababble_phrases)
            
            message_string, message_id = random_message
            if message_string[0] != '"':
                message_string = '"' + message_string
            if message_string[-1] != '"':
                message_string += '"'
            await message.reply(f"*{message_string}* https://discord.com/channels/1248366719584436285/1448839284902727804/{message_id}", mention_author=False)
        
        if "<<mezepheles>>" in message.content:
            random_word = random.choice(list(self.mez_words))
            await message.reply(f"*{random_word}*", mention_author=False)
           
        if "<<download>>" in message.content:
            arguments = message.content.split(" ")
            download_index = arguments.index("<<download>>")
            
            if download_index != -1 and download_index != len(arguments) - 1:
                url = arguments[download_index+1]
                
                result = -1
                for parser in self.parsers:
                    if isinstance(parser, BOTCParser):
                        result = parser.download_script(url)
                        self.log(f"Download {url} result: {result}", "DOWNLOAD")
                
                if result == 0:
                    await message.reply(f"Successfully downloaded script.", mention_author=False)
                else:
                    await message.reply(f"Experienced error while downloading script.", mention_author=False)
        
if __name__ == "__main__":
    loaded_key = ""
    with open("data/private_key.txt") as key_file:
        loaded_key = key_file.read()
    
    if loaded_key != "":
        bot = BGCClient(key=loaded_key)
        bot.run_client()
    else:
        print("No key file found!")