import random

from faker import Faker

from .Entity import Entity
from .Role import Role
from .Inventory import Inventory
from .Dice import Dice

class Enemy(Entity):
    
    # =========================================================
    # INIT
    # =========================================================
    def __init__(self):
        super().__init__()
        self.ent_type = "Enemy"
        self.tag = "Common"
        self.created = True
        self.stat_point = 0

    

    # =========================================================
    # Main methods
    # =========================================================
    def create(self, level = None, name = None, race = None, gender = None, role = None, nsfw = False):
        self.ent_type = "Enemy"
        fake = Faker()
        
        if type(name) is not str:
            name = 'Amelia'

        self.name = name
        self.surname = ""

        # Fills the blanks
        if race is None:
            race = self.RACES[random.randint(0, len(self.RACES) - 1)]

        if gender is None:
            gender = self.GENDERS[random.randint(0, len(self.GENDERS) - 1)]

        if role is None:
            role = self.ROLES[random.randint(0, len(self.ROLES) - 1)]
            
            if role == 'Any':
                role = 'Warrior'

        # Check inputs
        if race not in self.RACES:
            return "Creation Failed: Race not in scope"
        
        if gender not in self.GENDERS:
            return "Creation Failed: Gender not in scope"
        
        if role not in self.ROLES:
            return "Creation Failed: Role not in scope"
        
        # Find ID for the enemy
        enemy_id = 0
        db_enemies = self.get_entities('Enemy')

        if db_enemies != []:
            for db_enemy in db_enemies:
                if enemy_id < int(db_enemy['uid']):
                    enemy_id = int(db_enemy['uid'])

        enemy_id += 1
        self.set_entity_id(str(enemy_id))
        
        # Create the enemy
        self.race = race
        self.gender = gender
        self.set_nsfw(nsfw)
        self.set_role(role)

        if self.race in ["Phoenix", "Bat", "Slime", "Basilisk", "Demon", "Harpy", "Imp", "Minotaur", "Gnoll", "Succubus"]:
            self.name = self.race
            self.surname = ""

            if self.gender == "Female":
                self.pronoun_self = "her"
            else:
                self.pronoun_self = "his"

        else:
            if self.gender == "Female":
                self.pronoun_self = "her"

                if self.name == "Amelia":
                    self.name = fake.first_name_female()
                    self.surname = fake.last_name_female()
            else:
                self.pronoun_self = "his"
                
                if self.name == "Amelia":
                    self.name = fake.first_name_male()
                    self.surname = fake.last_name_male()
            

        rolled_stats = self.roll_stats('stats')
        
        # Decide tag
        rolled_stats_sum = sum(rolled_stats)

        if rolled_stats_sum == 18:
            self.tag = "Epic Fail"
        elif rolled_stats_sum <= 30:
            self.tag = "Fail"
        elif rolled_stats_sum > 30 and rolled_stats_sum <= 40:
            self.tag = "Weakling"
        elif rolled_stats_sum > 40 and rolled_stats_sum <= 60:
            self.tag = "Common"
        elif rolled_stats_sum > 60 and rolled_stats_sum <= 80:
            self.tag = "Elite"
        elif rolled_stats_sum > 80 and rolled_stats_sum <= 90:
            self.tag = "Epic"
        elif rolled_stats_sum > 90 and rolled_stats_sum < 108:
            self.tag = "Legendary"
        elif rolled_stats_sum == 108:
            self.tag = "Epic Legendary"

        self.description = f"{race} {role} [{self.tag}]"
        self.assign_battle_value(level, rolled_stats_sum)
        self.assign_stat_order()
        self.calc_stats()

        if level is not None:
            level = int(level)

            if level <= self.MAX_LEVEL:
                cur_level = self.char_level

                while cur_level < level:
                    self.check_level_up(force=True)
                    cur_level += 1      


        return self
    
    # Pick a 2 stat preference based on Job
    def assign_stat_order(self):
        sample = random.sample([2, 3, 4, 5], 4)
        sample_index = 0
        role_main_stat = self.char_role.get_main_stat()
        role_sub_stat = self.char_role.get_sub_stat()

        for stat in self.STATS:
            if stat == 'luck':
                continue

            if stat == role_main_stat:
                stat_index = 0
            elif stat == role_sub_stat:
                stat_index = 1
            else:
                stat_index = sample[sample_index]
                sample_index += 1

            self.set_raw_stat(stat_index, stat, False)

        self.set_raw_stat(0, "", True)

    def check_level_up(self, force = False):
        leveled = super().check_level_up(force)

        if leveled:
            self.set_stat(1, self.char_role.get_main_stat())
            self.set_stat(1, self.char_role.get_sub_stat())
            self.set_stat(1, self.STATS[random.randint(0, len(self.STATS) - 1)])
            self.calc_stats()
    
    # Takes care of the battle logic for the enemy and returns the selected ability
    def use_ability(self, ability_name = None, targets=[]):
        logic_result = self.perform_enemy_battle_logic()
        ability_name = logic_result[0]
        targets = logic_result[1]

        return super().use_ability(ability_name, targets)
    
    def perform_enemy_battle_logic(self):
        ability_name = "Pat"
        abilities = []
        targets = []

        for ability in self.get_abilities():
            if ability['name'] == 'Defend':
                continue
            if ability['name'] == 'Pat':
                continue
            if ability['name'] == 'Revive':
                continue
            if ability['name'] == 'Cure':
                continue

            abilities.append(ability)

        # Check on HP and heal
        if self.hp <= round(self.mhp * 0.25):
            random_heal = random.randint(1, 100)

            if random_heal <= 7:
                ability_name = 'Pat'

        random_index = random.randint(0, len(abilities) - 1)
        ability = abilities[random_index]
        ability_name = ability['name']

        # Select target
        if ability_name in ["Pat", "Cure", "Cura", "Curaga"]:
            targets = []

        else:
            entity = Entity()
            
            possible_targets = self.combat_state["combat_claims"]
            random_index = random.randint(0, len(possible_targets) - 1)
            possible_target = entity.load(possible_targets[random_index])
            targets = [possible_target]

        result = [ability_name, targets]

        return result
    
    def assign_battle_value(self, level, total_stats):
        if level is None:
            level = 1
        
        gold = 100 * int(level)
        exp = 150 * int(level)

        # Extract random loot item
        query = "SELECT MAX(id) as max_id FROM Items"
        self.db_cursor.execute(query)
        result = self.db_cursor.fetchall()
        
        max_item_id = 1

        if result[0]['max_id'] is not None:
            max_item_id = int(result[0]['max_id'])

        # Adjust this for max random (can't currently because of code limits)
        random_index = random.randint(8, 13)

        query = f"SELECT DISTINCT name FROM Items WHERE id = {random_index}"
        self.db_cursor.execute(query)
        result = self.db_cursor.fetchall()

        if result != []:
            self.add_item(str(result[0]['name']))

        self.inventory.add_exp(exp)
        self.inventory.add_gold(gold)
    
    
    def test(self):
        pass