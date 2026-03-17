from enum import Enum
import re
from PIL import ImageColor
import json
import os

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
from lib.GameParser import GameParser

class BOTCParser(GameParser):
    directory = "data/BOTC"
    
    show_jinxes = False
    italicize_team_names = False
    alt_prefix = "#"
    
    class DataType(Enum):
        CHARACTER = "characters"
        SCRIPT = "scripts"

    IgnoreLoadTypes = [
        DataType.SCRIPT
    ]

    EditionData = {
        "tb": ( "Trouble Brewing", "<:TB:1313954247426965635>", ImageColor.getcolor("#a83232", "RGB") ),
        "snv": ( "Sects & Violets", "<:SNV:1313954198940811264>", ImageColor.getcolor("#c45d1d", "RGB") ),
        "bmr": ( "Bad Moon Rising", "<:BMR:1313954294508027944>", ImageColor.getcolor("#6e1dc4", "RGB") ),
        "carousel": ( "Carousel", "" ),
    }
    
    TeamData = {
        "townsfolk": ( ImageColor.getcolor("#04C3E0", "RGB"), "_g", "<:townsfolk:1483094381950013491>", "🔵" ),
        "outsider": ( ImageColor.getcolor("#04C3E0", "RGB"), "_g", "<:outsider:1483094351729922048>", "🔵" ),
        "minion": ( ImageColor.getcolor("#DD1929", "RGB"), "_e", "<:minion:1483094314597748786>", "🔴" ),
        "demon": ( ImageColor.getcolor("#DD1929", "RGB"), "_e", "<:demon:1483094283300110407>", "🔴" ),
        "traveller": ( ImageColor.getcolor("#B61CD8", "RGB"), "", "<:traveller:1483094254292307968>", "🟣" ),
        "fabled": ( ImageColor.getcolor("#C79100", "RGB"), "", "<:fabled:1483530910619144433>", "🟠" ),
        "loric": ( ImageColor.getcolor("#8CA619", "RGB"), "", "<:loric:1483094412144676967>", "🟢" ),
    }
    
    def convert_description(self, description):        
        # bold setup modifiers
        description = description.replace("[", "**[")
        description = description.replace("]", "]**")
        
        if self.italicize_team_names:
            for team in self.TeamData.keys():
                description =  re.sub(rf"({team.capitalize()}s*)", lambda m: f"*{m.group(1)}*", description)
        
        return description
    
    
    def get_scripts_embed(self, datum):
        total_characters = 0
        characters_linked = 0
        
        # https://stackoverflow.com/questions/1883980/find-the-nth-occurrence-of-substring-in-a-string
        def find_nth(haystack: str, needle: str, n: int) -> int:
            start = haystack.find(needle)
            while start >= 0 and n > 1:
                start = haystack.find(needle, start+len(needle))
                n -= 1
            return start
        
        def get_character_string(character):
            nonlocal total_characters
            nonlocal characters_linked
            
            if not character in self.data[self.DataType.CHARACTER]:
                return "INVALID CHARACTER"
            
            character_data = self.data[self.DataType.CHARACTER][character]
            
            base_emoji = self.TeamData[character_data["team"]][3]
            if character in self.character_emojis.keys():
                base_emoji = self.character_emojis[character]
            
            warning_emoji = "❗" if character_data["setup"] else ""
            
            total_characters += 1
            if total_characters < characters_linked:
                return f"{base_emoji} [{character.capitalize()}](https://wiki.bloodontheclocktower.com/{character.capitalize()}) {warning_emoji}"
            return  f"{base_emoji} {character.capitalize()} {warning_emoji}"
        
        def get_team_name(team):
            return f"{team.capitalize()} {self.TeamData[team][2]}"
        
        def set_combined_field(lst, teams):
            combined_string = "a" * 1020
            
            nonlocal total_characters
            nonlocal characters_linked
            characters_linked = 20
            
            while len(combined_string) > 1000:
                combined_string = ""
                
                total_characters = 0
                for index, team in enumerate(teams):
                    if team in datum and len(datum[team]) > 0:
                        combined_string += f"\n\n**{get_team_name(team)}**\n"
                        combined_string += "\n".join([get_character_string(character) for character in datum[team]])
                characters_linked -= 1
           
            if len(combined_string) == 0:
                return
            
            first_team_index = find_nth(combined_string, "\n", 3)
            
            lst.append({
                "name": combined_string[:first_team_index], "value": combined_string[first_team_index+1:], "inline": True
            })
        
        dict = {
            "title": f"{datum["name"]}",
            "color": ImageColor.getcolor("#a88d32", "RGB"),
            "fields": []
        }
        
        matching_edition = list(filter(lambda x:  x[1][0] == datum["name"], self.EditionData.items()))
        if len(matching_edition) == 1:
            dict["title"] = f"{matching_edition[0][1][1]} {dict['title']}"
            dict["color"] = matching_edition[0][1][2]
        
        set_combined_field(dict["fields"], ["townsfolk"])
        set_combined_field(dict["fields"], ["outsider", "minion", "demon"])
        set_combined_field(dict["fields"], ["traveller", "fabled", "loric"])
        
        return dict
    
    def get_characters_embed(self, datum):
        team_color, team_extension, _, _ = self.TeamData[datum["team"]]
        
        dict = {
            "title": f"{datum["name"]}",
            "color": team_color,
            "description": f"{self.convert_description(datum['ability'])}",
            "footer": {"text": f"\"{datum['flavor']}\"" },
            "url": f"https://wiki.bloodontheclocktower.com/{datum['name']}",
            "thumbnail": f"https://raw.githubusercontent.com/ThePandemoniumInstitute/botc-release/refs/heads/main/resources/characters/{datum['edition']}/{datum['id']}{team_extension}.webp",
            "fields": []
        }
        
        if datum["id"] in self.character_emojis:
            dict["title"] = f"{self.character_emojis[datum['id']]} " + dict["title"]
        
        jinx_string = ""
        for (other_character, jinxes) in self.jinxes.items():
            for (character, jinx) in jinxes.items():
                if other_character != datum["id"] and character == datum["id"]:
                    jinx_string += f"\n* **{other_character.capitalize()}**: {jinx}"
                elif other_character == datum["id"]:
                    jinx_string += f"\n* **{character.capitalize()}**: {jinx}"
        
        if jinx_string != "":
            if self.show_jinxes:
                dict["description"] += jinx_string
            else:
                dict["footer"]["text"] += f"\n\n>> Send {self.alt_prefix}[[{datum['name']}]] to see jinxes!"
        
        _, _, team_emoji, _ = self.TeamData[datum["team"]]
        dict["fields"].append(
            { "name": f"Type {team_emoji}", "value": f"{datum["team"].capitalize()}", "inline": True }
        )
        
        if datum["edition"] in self.EditionData:
            edition_name, edition_emoji, _ = self.EditionData[datum["edition"]]
            
            dict["fields"].append(
                { "name": f"Base Script {edition_emoji}", "value": f"{edition_name}", "inline": True }
            )
        
        if "reminders" in datum and datum["reminders"] != []:
            dict["fields"].append(
                { "name": "Reminders", "value": ", ".join(datum["reminders"]), "inline": True }
            )
        
        return dict
    
    def download_script(self, download_url):
        pattern = r"^https://www\.botcscripts\.com/api/scripts/\d+/json/$"
        if True:#re.match(pattern, download_url) is not None:
            local_file, headers = urllib.request.urlretrieve(download_url)
            with open(local_file, "r") as local_contents:
                data = json.load(local_contents)
                if not "name" in data[0].keys():
                    return -1
                filename = f"{data[0]['name']}.json"
                with open(f"{self.directory}/Scripts/{filename}", "w") as output_file:
                    json.dump(data, output_file)
                self.load_script(data, filename)
        else:
            return -1
        return 0
    
    def load_script(self, script_data, filename):
        new_script = {"data_type": self.DataType.SCRIPT, "name": filename[:-5],
            "townsfolk": [], "outsider": [], "minion": [], "demon": [], "traveller": [], "fabled": [], "loric": []
        }
        for character in script_data:
            if character["id"] != "_meta":
                if character["id"] in self.data[self.DataType.CHARACTER].keys():
                    character_data = self.data[self.DataType.CHARACTER][character["id"]]
                    new_script[character_data["team"]].append(character_data["id"])
            else:
                new_script["name"] = character["name"]
        
        self.data[self.DataType.SCRIPT][new_script["name"].lower()] = new_script
    
    def load_data(self):
        super().load_data()
        
        self.jinxes = {}
        with open(f"{self.directory}/jinxes.json") as jinx_file:
            for jinx in json.load(jinx_file):
                jinx_dict = {}
                for jinx_instance in jinx["jinx"]:
                    jinx_dict[jinx_instance["id"]] = jinx_instance["reason"]
                self.jinxes[jinx["id"]] = jinx_dict
        
        with open(f"{self.directory}/emojis.json") as emoji_file:
            self.character_emojis = json.load(emoji_file)
        
        self.data[self.DataType.SCRIPT] = {}
        script_directory = self.directory + "/Scripts"
        for filename in os.listdir(script_directory):
            with open(os.path.join(script_directory, filename), 'r') as f:
                try:
                    script_data = json.load(f)
                    self.load_script(script_data, filename)
                except json.JSONDecodeError as e:
                    print(f"Error with {filename}: {e}")

import urllib.request
import re
if __name__ == "__main__":
    test_string = '#[[the beautiful people]]'
    
    parser = BOTCParser()
    parser.alt_prefix = "#"
    parser.prefix = ""
    parser.load_data()
    
    parser.download_script("https://www.botcscripts.com/api/scripts/18648/json/")
    
    
    matched_data = parser.find_data(test_string)

    for data in matched_data:
        print(f"Matched base: {parser.get_embed(data)}")

    prefix_parser = BOTCParser()
    prefix_parser.prefix = "#"
    prefix_parser.show_jinxes = True
    prefix_parser.load_data()
    matched_data = prefix_parser.find_data(test_string)

    for data in matched_data:
        print(f"Matched prefix: {prefix_parser.get_embed(data)}")
    