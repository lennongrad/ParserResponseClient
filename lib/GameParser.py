import json
import regex as re
import difflib

class GameParser:
    directory = "data/"
    prefix = ""
    
    IgnoreLoadTypes = []
    
    def find_data(self, query_string: str) -> list:
        bracketed = re.findall(rf'(?:^| |\]){self.prefix}\[\[(.*?)\]\]', query_string, overlapped=True)
        matched_data = list(filter(lambda b: not b is None, map(self.match_to_data, bracketed)))
        return matched_data
    
    @staticmethod
    def get_close_match(value, dictionary, cutoff=0.9):
        close_matches = difflib.get_close_matches(value.lower(), dictionary.keys(), cutoff=cutoff)
        if len(close_matches) >= 1:
            return close_matches[0]
        return None
    
    def match_to_data(self, value):
        cutoff = 1.0
        while cutoff > 0:
            for dictionary in self.data.values():
                matching = GameParser.get_close_match(value, dictionary)
                if matching != None:
                    return dictionary[matching]
            cutoff -= 0.05
        return None
    
    def load_data_type(self, filename, data_type):
        if data_type not in self.data:
            self.data[data_type] = {}
        dictionary = self.data[data_type]
        
        with open(filename, "r", encoding = "utf-8") as f:
            data = json.load(f)
            
            for datum in data:
                datum["data_type"] = data_type
                dictionary[datum["name"].lower()] = datum
    
    def load_data(self):
        for data_type in self.DataType:
            if not data_type in self.IgnoreLoadTypes:
                self.load_data_type(f"{self.directory}/{data_type.value}.json", data_type)
    
    def get_embed(self, datum):
        method_name = f"get_{datum['data_type'].value}_embed"
        try:
            method = getattr(self, method_name)
        except AttributeError:
            raise NotImplementedError(f"Class `{my_cls.__class__.__name__}` does not implement `{method_name}`")
        
        return method(datum)
    
    def __init__(self):
        self.data = {}
        
        self.load_data()