#https://github.com/ptrlrd/spire-codex/tree/main

from enum import Enum
import re
from PIL import ImageColor
import json

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
from lib.GameParser import GameParser

class STSParser(GameParser):
    directory = "data/STS2"
    
    class DataType(Enum):
        CARD = "cards"
        RELIC = "relics"
        MONSTER = "monsters"
        EVENT =  "events"
        POTION = "potions"
        ENCOUNTER = "encounters"
        ASCENSION = "ascensions"

    IgnoreLoadTypes = [
        DataType.ASCENSION
    ]

    CharacterData = {
        "ironclad": ( ImageColor.getcolor("#f54242", "RGB"), "<:ironclad_energy:1481345832170160421>" ),
        "silent": ( ImageColor.getcolor("#31ad3f", "RGB"), "<:silent_energy:1481345668030140417>" ),
        "defect": ( ImageColor.getcolor("#318cad", "RGB"), "<:defect_energy:1481345597247193218>"),
        "regent": ( ImageColor.getcolor("#ad6d31", "RGB"), "<:regent_energy:1481345747474583694>" ),
        "necrobinder": ( ImageColor.getcolor("#ad31ad", "RGB"), "<:necrobinder_energy:1481345777115598959>" ),
        "token": ( ImageColor.getcolor("#c1e0f5", "RGB"), "<:colorless_energy:1481345632592592936>" ),
        "colorless": ( ImageColor.getcolor("#c1e0f5", "RGB"), "<:colorless_energy:1481345632592592936>" ),
        "status": ( ImageColor.getcolor("#f0f9ff", "RGB"), "<:colorless_energy:1481345632592592936>" ),
        "curse": ( ImageColor.getcolor("#31254d", "RGB"), "<:colorless_energy:1481345632592592936>" )
    }
    
    @staticmethod
    def clean_up_text(text,bold="**", italics="*"):
        cleaned_text = text
        # apply text effects as italics/bold
        for modifier in ["jitter", "sine"]:
            cleaned_text = cleaned_text.replace(f"[{modifier}]", italics).replace(f"[/{modifier}]", italics)
        for color_code in ["blue", "b", "gold", "red", "purple", "green", "orange", "aqua", "teal", "jitter", "sine"]:
            cleaned_text = cleaned_text.replace(f"[{color_code}]", bold).replace(f"[/{color_code}]", bold)
        return cleaned_text
    
    def convert_description(self, text, bold="**", italics="*", energy_icon="<:colorless_energy:1481345632592592936>"):
        new_text = STSParser.clean_up_text(text,bold=bold,italics=italics)
        
        # add keyword reminder text
        for keyword, definition in self.keywords.items():
            if keyword in new_text and not keyword in ["Exhaust", "Ethereal"]:
                new_text = new_text.replace(f"{bold}{keyword}{bold}", f"{bold}{keyword}{bold} ({italics}{STSParser.clean_up_text(definition)}{italics})")
        
        for placeholder in [("Amount", "X"), ("DamageIncrease", "50"), ("OwnerName", "it")]:
            new_text = new_text.replace(f"[{placeholder[0]}]", placeholder[1])
        
        new_text = new_text.replace("[InCombat]", "")
        
        # replace energy
        new_text = re.sub(r"\[energy:(\d+)\]", lambda m: energy_icon * int(m.group(1)), new_text)
        
        return new_text
    
    def get_cards_embed(self, datum):
        character_color = self.CharacterData[datum["color"]][0]
        character_energy = self.CharacterData[datum["color"]][1]
        
        cost = f"({"X" if datum["is_x_cost"] else datum["cost"]} {self.CharacterData[datum["color"]][1]})" if datum["cost"] != -1 else ""
        
        if not datum["star_cost"] is None:
            cost += f" ({datum['star_cost']} <:regent_star:1481345706362011719>)"
        
        dict = {
            "title": f"{datum["name"]} {cost}",
            "description": self.convert_description(datum["description"], energy_icon=character_energy),
            "color": character_color,
            "url": f"https://sts2.untapped.gg/en/cards/{datum['id'].lower()}",
            "thumbnail": f"https://spire-codex.com{datum['image_url']}",
            "fields": [
                { "name": "Type", "value": datum["type"] , "inline": True}          
            ]
        }
        
        if datum["color"] in ["ironclad", "silent", "regent", "necrobinder", "defect", "colorless"]:
            dict["fields"].append({"name": "Character", "value": datum["color"].capitalize(), "inline": True})
            dict["fields"].append({"name": "Rarity", "value": datum["rarity"], "inline": True})
        
        if "keywords" in datum and not datum["keywords"] is None:
            for keyword in datum["keywords"]:
                dict["description"] += f"\n**{keyword}**"
                if keyword in self.keywords:
                    dict["description"] += f" (*{self.convert_description(self.keywords[keyword], energy_icon=character_energy)}*)"
        
        return dict
    
    def get_encounters_embed(self, datum):
        is_weak = "Weak " if datum["is_weak"] else ""
        loss_text = datum["loss_text"].replace("{encounter}", datum["name"]).replace("{character}", "Ironclad")
        
        monsters_text = ""
        for index, monster in enumerate(datum["monsters"]):
            monsters_text += monster["name"] + (", " if index != (len(datum["monsters"]) - 1) else "")
        
        dict = {
            "title": f"{datum["name"]}",
            "description": monsters_text,
            "footer": {"text": self.convert_description(loss_text, bold="", italics="")},
            "fields": [
                { "name": "Type", "value": f"{is_weak}{datum["room_type"]}", "inline": True}, 
                { "name": "Act", "value": datum["act"], "inline": True}
            ],
            "color": ImageColor.getcolor("#a8324c", "RGB")
        }
        
        return dict
    
    def get_monsters_embed(self, datum):
        moves = ""
        
        for move in datum["moves"]:
            moves += move["name"] + ", "
        
        if len(moves) >= 1:
            moves = moves[:-2]
        
        dict = {
            "title": f"{datum["name"]}",
            "description": f"**Moves**: {moves}",
            "url": f"https://spire-codex.com{datum['image_url']}",
            "fields": [
                { "name": "Type", "value": datum["type"] , "inline": True},
                { "name": "HP", "value": f"{datum["min_hp"]}-{datum["max_hp"]}" , "inline": True},
                { "name": "HP (Ascension)", "value": f"{datum["min_hp_ascension"]}-{datum["max_hp_ascension"]}" , "inline": True},     
            ],
            "color": ImageColor.getcolor("#a8324c", "RGB")
        }
            
        return dict
    
    def get_relics_embed(self, datum):
        url = datum['id'].lower().replace("_", "-")
        
        dict = {
            "title": f"{datum["name"]}",
            "description": self.convert_description(datum["description"]),
            "url": f"https://sts2.untapped.gg/en/relics/{url}",
            "thumbnail": f"https://spire-codex.com{datum['image_url']}",
            "fields": [
                {"name": "Rarity", "value": datum["rarity"], "inline": True}      
            ]
        }
        
        if datum["pool"] in ["ironclad", "silent", "regent", "necrobinder", "defect"]:
            character_color = self.CharacterData[datum["pool"]][0]
            dict["color"] = character_color
            dict["fields"].append({"name": "Character", "value": datum["pool"].capitalize(), "inline": True})
            
        return dict
    
    def get_potions_embed(self, datum):
        url = datum['id'].lower().replace("_", "-")
        
        dict = {
            "title": f"{datum["name"]}",
            "description": self.convert_description(datum["description"]),
            "url": f"https://sts2.untapped.gg/en/potions/{url}",
            "thumbnail": f"https://spire-codex.com{datum['image_url']}",
            "fields": [
                { "name": "Rarity", "value": datum["rarity"] , "inline": True}          
            ]
        }
        
        if datum["pool"] in ["ironclad", "silent", "regent", "necrobinder", "defect"]:
            character_color = self.CharacterData[datum["pool"]][0]
            dict["color"] = character_color
            dict["fields"].append({"name": "Character", "value": datum["pool"].capitalize(), "inline": True})
            
        return dict
    
    def get_ascensions_embed(self, datum):
        dict = {
            "title": f"Ascension {datum['level']}: {datum["name"]}",
            "description": f"{self.convert_description(datum["description"])}",
            "color": ImageColor.getcolor("#a83c32", "RGB")
        }
           
        return dict
    
    def get_events_embed(self, datum):
        dict = {
            "title": f"{datum["name"]}",
            "description": self.convert_description(datum["description"]),
            "fields": [
                {"name": "Type", "value": datum["type"], "inline": True}      
            ],
            "color": ImageColor.getcolor("#324ca8", "RGB")
        }
        
        if datum["act"] != None:
            dict["fields"].append({"name": "Act", "value": datum["act"], "inline": True})
        
        if len(datum["options"]) != 0:
            dict["description"] += "\n\n"
        for (index, option) in enumerate(datum["options"]):
            dict["description"] += f"{index+1}. (*{option['title']}*): {self.convert_description(option['description'])}\n"
        
        return dict

    def load_data(self):
        super().load_data()
        
        self.data[self.DataType.ASCENSION] = {}
        with open(f"{self.directory}/ascensions.json", "r", encoding = "utf-8") as f:
            data = json.load(f)
            
            for index, ascension in enumerate(data):
                self.data[self.DataType.ASCENSION][f"a{index}"] = ascension
                ascension["data_type"] = self.DataType.ASCENSION
        
        self.keywords = {}
        for filename in ["keywords", "enchantments", "afflictions", "powers", "enchantments"]:
            with open(f"{self.directory}/{filename}.json", "r", encoding = "utf-8") as f:
                data = json.load(f)
                
                for datum in data:
                    self.keywords[datum["name"]] = datum["description"]

if __name__ == "__main__":
    parser = STSParser()
    parser.prefix = "sts"
    parser.load_data()
    matched_data = parser.find_data('sts[[A9]]')
    
    for data in matched_data:
        print(parser.get_embed(data))
    
    