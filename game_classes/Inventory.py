# Class to handle inventories
import json

class Inventory:
    max_slots = 20
    items = {}

    def __init__(self, vars = None):
        if vars is None:
            self.max_slots = 20
            self.items = {
                "exp": 10,
                "gold": 0,
                "equipment": {
                    "main_weapon": {"id": 7, "name": "Bare hands", "item_type": "weapon", "description": "", "attack_type": "melee", "dice_roll": "1d4", "base_drop_rate": 0, "base_drop_rate": 0, "base_drop_rate": 0, "effects": {}},
                    "sub_weapon": {"id": 0, "name": "Empty", "item_type": "equip", "description": "", "attack_type": "", "dice_roll": "", "base_drop_rate": 0, "base_drop_rate": 0, "base_drop_rate": 0, "effects": {}},
                    "head": {"id": 0, "name": "Empty", "item_type": "equip", "description": "", "attack_type": "", "dice_roll": "", "base_drop_rate": 0, "base_drop_rate": 0, "base_drop_rate": 0, "effects": {}},
                    "chest": {"id": 0, "name": "Empty", "item_type": "equip", "description": "", "attack_type": "", "dice_roll": "", "base_drop_rate": 0, "base_drop_rate": 0, "base_drop_rate": 0, "effects": {}},
                    "arms": {"id": 0, "name": "Empty", "item_type": "equip", "description": "", "attack_type": "", "dice_roll": "", "base_drop_rate": 0, "base_drop_rate": 0, "base_drop_rate": 0, "effects": {}},
                    "legs": {"id": 0, "name": "Empty", "item_type": "equip", "description": "", "attack_type": "", "dice_roll": "", "base_drop_rate": 0, "base_drop_rate": 0, "base_drop_rate": 0, "effects": {}},
                    "necklace": {"id": 0, "name": "Empty", "item_type": "equip", "description": "", "attack_type": "", "dice_roll": "", "base_drop_rate": 0, "base_drop_rate": 0, "base_drop_rate": 0, "effects": {}}
                },
                "pouch": []
            }

        else:
            if vars != {}:
                self.max_slots = vars['max_slots']
                self.items = vars['items']

    def print(self):
        return json.dumps({
            "max_slots": self.max_slots,
            "items": self.items
        })
    
    def get_max_slots(self):
        return self.max_slots
    
    def get_items(self):
        return self.items

    def add_gold(self, value: int):
        self.items["gold"] += value

    def add_exp(self, value: int):
        self.items["exp"] += value

    def add_item_by_name(self, item_name: str = "", quantity: int = 1):
        query = f"SELECT DISTINCT * FROM Items WHERE name = {item_name}"
        self.db_cursor.execute(query)
        result = self.db_cursor.fetchall()

        if result != []:
            for res in result:
                item = {
                    "id": res['id'],
                    "name": res['name'],
                    "item_type": res['item_type'],
                    "description": res['description'],
                    "item_price": res['item_price'],
                    "attack_type": res['attack_type'],
                    "dice_roll": res['dice_roll'],
                    "base_drop_rate": res['base_drop_rate'],
                    "map_drop_rate": res['map_drop_rate'],
                    "effects": res['effects']
                }

                if quantity != 0:
                    # Improve quantity handling
                    self.items["pouch"].append(item)

        else:
            return False
    
    def port(self, inventory):
        self.max_slots = inventory.max_slots
        self.items = inventory.items


    
