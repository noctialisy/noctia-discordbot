# This class handles player-to-player trading
import json, time

from .GameSystem import GameSystem
from .Entity import Entity


class Trade(GameSystem):
    def __init__(self):
        super().__init__()
        self.trade_id = 0
        self.initiator_id = ""
        self.target_id = ""
        self.initiator_gold = 0
        self.target_gold = 0
        self.initiator_items = []
        self.target_items = []
        self.initiator_accepted = False
        self.target_accepted = False
        self.status = "pending"

    # Create a new trade
    def create(self, initiator_id, target_id):
        self.initiator_id = initiator_id
        self.target_id = target_id
        
        # Find next trade id
        query = "SELECT MAX(trade_id) as max_id FROM Trades"
        self.db_cursor.execute(query)
        result = self.db_cursor.fetchall()
        
        self.trade_id = 1
        if result[0]['max_id'] is not None:
            self.trade_id = int(result[0]['max_id']) + 1

        self.save()
        return self.trade_id

    # Add gold to trade
    def add_gold(self, user_id, amount):
        # Verify user is part of this trade
        if user_id != self.initiator_id and str(user_id) != str(self.target_id).replace("@", ""):
            return "You're not part of this trade"

        # Load character to verify gold
        character = Entity()
        character.ent_type = 'Character'
        character = character.load(user_id)
        
        if type(character) is str:
            return "Character not found"

        if user_id == self.initiator_id:
            if character.inventory.items['gold'] < amount:
                return "Not enough gold"
            character.inventory.items['gold'] -= amount
            self.initiator_gold = amount
            character.save()
        else:
            if character.inventory.items['gold'] < amount:
                return "Not enough gold"
            character.inventory.items['gold'] -= amount
            self.target_gold = amount
            character.save()

        self.save()
        return True

    # Add item to trade (pouch item)
    def add_item(self, user_id, item_index):
        if user_id != self.initiator_id and str(user_id) != str(self.target_id).replace("@", ""):
            return "You're not part of this trade"

        character = Entity()
        character.ent_type = 'Character'
        character = character.load(user_id)

        if type(character) is str:
            return "Character not found"

        pouch = character.inventory.items['pouch']
        
        if item_index < 0 or item_index >= len(pouch):
            return "Invalid item index"

        item = pouch[item_index]

        if user_id == self.initiator_id:
            self.initiator_items.append(item)
            character.inventory.items['pouch'].pop(item_index)
        else:
            self.target_items.append(item)
            character.inventory.items['pouch'].pop(item_index)

        character.save()
        self.save()
        return True

    # Remove item from trade
    def remove_item(self, user_id, item_index):
        if user_id != self.initiator_id and str(user_id) != str(self.target_id).replace("@", ""):
            return "You're not part of this trade"

        character = Entity()
        character.ent_type = 'Character'
        character = character.load(user_id)

        if type(character) is str:
            return "Character not found"

        if user_id == self.initiator_id:
            if item_index < 0 or item_index >= len(self.initiator_items):
                return "Invalid item index"
            item = self.initiator_items.pop(item_index)
        else:
            if item_index < 0 or item_index >= len(self.target_items):
                return "Invalid item index"
            item = self.target_items.pop(item_index)

        character.inventory.items['pouch'].append(item)
        character.save()
        self.save()
        return True

    # Accept trade
    def accept(self, user_id):
        if user_id != self.initiator_id and str(user_id) != str(self.target_id).replace("@", ""):
            return "You're not part of this trade"

        if user_id == self.initiator_id:
            self.initiator_accepted = True
        else:
            self.target_accepted = True

        self.save()

        # Check if both accepted
        if self.initiator_accepted and self.target_accepted:
            return self.execute_trade()

        return True

    # Cancel trade
    def cancel(self, user_id):
        if user_id != self.initiator_id and str(user_id) != str(self.target_id).replace("@", ""):
            return "You're not part of this trade"

        # Return items to both players
        for target_user in [self.initiator_id, self.target_id]:
            character = Entity()
            character.ent_type = 'Character'
            character = character.load(target_user)

            if type(character) is str:
                continue

            # Return gold based on who
            if target_user == self.initiator_id:
                character.inventory.items['gold'] += self.initiator_gold
                for item in self.initiator_items:
                    character.inventory.items['pouch'].append(item)
            else:
                character.inventory.items['gold'] += self.target_gold
                for item in self.target_items:
                    character.inventory.items['pouch'].append(item)

            character.save()

        # Delete trade
        query = f"DELETE FROM Trades WHERE trade_id = {self.trade_id}"
        self.db_cursor.execute(query)

        return True

    # Execute the trade (swap items)
    def execute_trade(self):
        # Load both characters
        initiator = Entity()
        initiator.ent_type = 'Character'
        initiator = initiator.load(self.initiator_id)

        target = Entity()
        target.ent_type = 'Character'
        target = target.load(self.target_id)

        if type(initiator) is str or type(target) is str:
            return "Failed to load characters"

        # Swap gold
        initiator.inventory.items['gold'] += self.target_gold
        target.inventory.items['gold'] += self.initiator_gold

        # Swap items
        for item in self.target_items:
            initiator.inventory.items['pouch'].append(item)

        for item in self.initiator_items:
            target.inventory.items['pouch'].append(item)

        # Save both
        initiator.save()
        target.save()

        # Delete trade
        query = f"DELETE FROM Trades WHERE trade_id = {self.trade_id}"
        self.db_cursor.execute(query)

        self.status = "completed"
        return True

    # Check if user is in trade
    def is_participant(self, user_id):
        return user_id == self.initiator_id or user_id == self.target_id

    # Load trade by user (active trade they're in)
    def load_by_user(self, user_id):
        query = f"SELECT * FROM Trades WHERE (initiator_id = '{user_id}' OR target_id LIKE '%{user_id}') AND status = 'pending' ORDER BY created_at DESC LIMIT 1"
        self.db_cursor.execute(query)
        result = self.db_cursor.fetchall()

        if len(result) == 0:
            return self.NO_CHARACTER_FOUND_ERROR

        self.trade_id = result[0]['trade_id']
        self.initiator_id = result[0]['initiator_id']
        self.target_id = result[0]['target_id']
        self.initiator_gold = result[0]['initiator_gold']
        self.target_gold = result[0]['target_gold']
        self.initiator_items = json.loads(result[0]['initiator_items']) if result[0]['initiator_items'] else []
        self.target_items = json.loads(result[0]['target_items']) if result[0]['target_items'] else []
        self.initiator_accepted = bool(result[0]['initiator_accepted'])
        self.target_accepted = bool(result[0]['target_accepted'])
        self.status = result[0]['status']

        return self

    # Save trade
    def save(self):
        query_check = f"SELECT id FROM Trades WHERE trade_id = {self.trade_id}"
        self.db_cursor.execute(query_check)
        result = self.db_cursor.fetchall()

        data = {
            "id": self.trade_id,
            "initiator_id": self.initiator_id,
            "target_id": self.target_id,
            "initiator_gold": self.initiator_gold,
            "target_gold": self.target_gold,
            "initiator_items": json.dumps(self.initiator_items),
            "target_items": json.dumps(self.target_items),
            "initiator_accepted": int(self.initiator_accepted),
            "target_accepted": int(self.target_accepted),
            "status": self.status
        }

        if len(result) >= 1:
            query = (f"UPDATE Trades SET "
                     f"initiator_gold = {data['initiator_gold']}, "
                     f"target_gold = {data['target_gold']}, "
                     f"initiator_items = '{data['initiator_items']}', "
                     f"target_items = '{data['target_items']}', "
                     f"initiator_accepted = {data['initiator_accepted']}, "
                     f"target_accepted = {data['target_accepted']}, "
                     f"status = '{data['status']}' "
                     f"WHERE trade_id = {self.trade_id}")
        else:
            query = (f"INSERT INTO Trades "
                     f"(trade_id, initiator_id, target_id, initiator_gold, target_gold, initiator_items, target_items, initiator_accepted, target_accepted, status) "
                     f"VALUES({data['id']}, '{data['initiator_id']}', '{data['target_id']}', {data['initiator_gold']}, {data['target_gold']}, "
                     f"'{data['initiator_items']}', '{data['target_items']}', {data['initiator_accepted']}, {data['target_accepted']}, '{data['status']}')")

        self.db_cursor.execute(query)