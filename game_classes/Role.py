# Main class for handling character roles (Mage, Warrior, Paladin, Dancer, etc.)
import json, mariadb

from .GameSystem import GameSystem

class Role(GameSystem):
    ROLES = []
    role_name = ""
    role_hit_dice = ""
    role_main_stat = ""
    role_sub_stat = ""
    role_abilities = []

    NO_DB_DATA_ERROR = "No data found"

    db_connection = ""
    db_cursor = ""

    # =========================================================
    # INIT
    # =========================================================
    def __init__(self, role_name :str):
        super().__init__()

        try:
            self.ROLES = self.get_db_role_names()

            if self.ROLES == self.NO_DB_DATA_ERROR:
                print("Role class had a db fetching error!")
                self.ROLES = []

            if role_name in self.ROLES:
                self.role_name = role_name

                query = f"SELECT * FROM Roles WHERE name = '{role_name}';"
                self.db_cursor.execute(query)
                result = self.db_cursor.fetchall()

                self.role_hit_dice = result[0]['hit_dice']
                self.role_main_stat = result[0]['main_stat']
                self.role_sub_stat = result[0]['sub_stat']
                self.role_abilities = self.get_db_role_abilities(role_name)

            else:
                raise Exception("Role name not found!")


        except Exception as e:
            error = "Role.init() excepted: " + str(e)
            print(error)
            return error
    

    
    # =========================================================
    # Main methods
    # =========================================================
    def use_ability(self, entity, ability_name, trg_entities=[]):
        ability = ''

        if type(self.role_abilities) is str:
            return "No abilities"
        
        # Attempts to find the ability
        for item in self.role_abilities:
            if item['name'] == ability_name:
                ability = item
                break

        # Check if the ability was found
        if ability == "":
            return "You don't have that ability."

        # Attempt to use the ability
        # Check ability reqs
        if entity.get_level() < ability['req_level']:
            return "You don't have that ability."
        
        # If no target then target self
        if type(trg_entities) is not list:
            trg_entities = [entity]
        
        # Use ability
        if ability['type'] == '':
            ability_class = entity.inventory.items['equipment']["main_weapon"]['attack_type']
            ability_type = 'physical'

        else:
            ability_class = ability['type'].split('_')[0]
            ability_type = ability['type'].split('_')[1]

        ability_lines = {
            "cast": ability['usage_line_cast'],
            "success": ability['usage_line_success'],
            "fail": ability['usage_line_fail']
        }
        ability_roll = ability['dice_roll']

        for key, value in ability_lines.items():
            ability_lines[key] = str(ability_lines[key]).replace('{entity_name}', entity.name)
            ability_lines[key] = str(ability_lines[key]).replace('{main_weapon}', entity.inventory.items['equipment']["main_weapon"]['name'].lower())
            ability_lines[key] = str(ability_lines[key]).replace('{pronoun_self}', entity.pronoun_self)

        calc_results = []
        action_results = []

        if ability_type == 'heal':
            # Perform Heal
            calc_results = self.calculate_heal(entity, trg_entities, ability_class, ability_roll)

        elif ability_type == 'revive':
            # Perform Revive
            calc_results = self.calculate_revive(entity, trg_entities, ability_class, ability_roll)

        else:
            # Perform Attack
            # # Attack check [] || [result, [dmg]]
            calc_results = self.calculate_dmg(entity, trg_entities, ability_class, ability_roll, ability_type)

        for result in calc_results:
            # Replace target names
            ability_lines['cast'] = str(ability_lines['cast']).replace('{target_name}', result[0])
            ability_lines['success'] = str(ability_lines['success']).replace('{target_name}', result[0])
            ability_lines['fail'] = str(ability_lines['fail']).replace('{target_name}', result[0])

            # Replace dmg type
            ability_lines['cast'] = str(ability_lines['cast']).replace('{dmg_type}', ability_type)
            ability_lines['success'] = str(ability_lines['success']).replace('{dmg_type}', ability_type)
            ability_lines['fail'] = str(ability_lines['fail']).replace('{dmg_type}', ability_type)

            # Replace heal/dmg amt
            ability_lines['cast'] = str(ability_lines['cast']).replace('{dmg}', str(result[2]))
            ability_lines['success'] = str(ability_lines['success']).replace('{dmg}', str(result[2]))
            ability_lines['fail'] = str(ability_lines['fail']).replace('{dmg}', str(result[2]))

            action_results.append([result, ability_lines])

        return action_results

    # Handle dmg
    def calculate_dmg(self, entity, entity_targets=[], ability_class="melee", ability_roll="", ability_type=""):
        action_results = []
        roll_explains = ''
        enemy_action_result = ""

        if type(entity_targets) is not list:
            # Target self if no target
            entity_targets = [entity]

        # There's an enemy entity
        if entity_targets != []:
            # Check ability class
            if ability_class == "melee":
                entity_modifier = entity.get_modifier('strength')

            elif ability_class == 'ranged' or ability_class == 'finesse':
                entity_modifier = entity.get_modifier('dexterity')

            elif ability_class == 'spellcasting':
                if ability_type in entity.get_stats().keys():
                    entity_modifier = entity.get_modifier(ability_type)

                else:
                    entity_modifier = entity.get_modifier('intelligence')

            else:
                entity_modifier = entity.get_modifier(entity.get_role().get_main_stat())  

            # Calculate dmg for all targets
            for target in entity_targets:
                target_ac = target.ac
                entity_roll = entity.roll_dice('d20')[0] + entity_modifier

                roll_explains = "-# " + entity.name + " Rolls for the Attack Check: " + str(entity_roll) + " + Modifier: " + str(entity_modifier)
                entity_roll = entity_roll + entity_modifier

                if target.get_combat_ready() == 0:
                    action_results.append([target.name, 'fail_dead', 0, roll_explains, enemy_action_result])

                elif entity_roll >= target_ac:
                    skill_dmg_result = 0
                    target.add_combat_claim(entity.get_id())

                    # Calc the dmg
                    if ability_class in ['melee', 'ranged', 'finesse', '']:
                        # Bare weapon
                        weap_dmg_result = 0
                        weap = entity.get_weapon()
                        weap_roll = weap['dice_roll'].split(',')

                        for dice in weap_roll:
                            dice_quantity = dice.split('d')[0]
                            dice_type = dice.split('d')[1]
                            weap_dmg_result += sum(entity.roll_dice('d'+dice_type, int(dice_quantity)))

                        # Final dmg apply
                        dmg = weap_dmg_result + entity_modifier
                        roll_explains = roll_explains + "\n" + "-# " + entity.name + " Rolls damage for: " + str(dmg) + "! " + str(weap_dmg_result) + " Weapon + " + str(entity_modifier) + " Modifier"

                    else:
                        # Skill (Spellcasting)
                        ability_roll = ability_roll.split(',')
                        skill_dmg_result = 0

                        for dice in ability_roll:
                            dice_quantity = dice.split('d')[0]
                            dice_type = dice.split('d')[1]
                            skill_dmg_result += sum(entity.roll_dice('d'+dice_type, int(dice_quantity)))

                        dmg = skill_dmg_result + entity_modifier
                        roll_explains = roll_explains + "\n" + "-# " + entity.name + " Rolls damage for: " + str(dmg) + "! " + str(skill_dmg_result) + " Skill + " + str(entity_modifier) + " Modifier"

                    
                    print(roll_explains)
                    target.add_combat_claim(entity.get_id())
                    drops = target.apply_dmg(dmg)
                    action_res_string = 'success'

                    if drops != {}:
                        action_res_string = 'success_win'

                    else:
                        # calc enemy action only if still alive
                        enemy_action_result = self.calculate_enemy_action(target, entity)

                    action_results.append([target.name, action_res_string, dmg, roll_explains, enemy_action_result])
                
                else:
                    enemy_action_result = self.calculate_enemy_action(target, entity)
                    action_results.append([target.name, 'fail', 0, roll_explains, enemy_action_result])

        else:
            action_results.append(['empty', 'fail', 0, roll_explains, enemy_action_result])


        return action_results
    
    # Handle heals
    def calculate_heal(self, entity, entity_targets=[], ability_class="melee", ability_roll=""):
        action_results = []
        roll_explains = ''
        enemy_action_result = ""

        if type(entity_targets) is not list:
            # Target self if no entity provided
            entity_targets = [entity]
        
        if entity_targets != []:

            # Heal all targets
            for target in entity_targets:

                # Roll skill dmg
                skill_dmg_result = 0

                if ability_roll != '':
                    ability_roll = ability_roll.split(',')
                    skill_dmg_result = 0

                    for dice in ability_roll:
                        dice_quantity = dice.split('d')[0]
                        dice_type = dice.split('d')[1]
                        skill_dmg_result += sum(entity.roll_dice('d'+dice_type, int(dice_quantity)))

                # Check ability class
                if ability_class == "melee":
                    entity_modifier = entity.get_modifier('strength')

                elif ability_class == 'ranged' or ability_class == 'finesse':
                    entity_modifier = entity.get_modifier('dexterity')

                elif ability_class == 'spellcasting':
                    entity_modifier = entity.get_modifier('intelligence')

                else:
                    entity_modifier = entity.get_modifier(entity.get_role().get_main_stat())

                # Perform Heal
                heal_amt = skill_dmg_result + entity_modifier
                roll_explains = "-# " + entity.name + " Rolls heal for: " + str(heal_amt) + "! " + str(skill_dmg_result) + " Skill + " + str(entity_modifier) + " Modifier"
                
                print(roll_explains)
                target.apply_heal(heal_amt)

                if target.ent_type == 'Enemy':
                    enemy_action_result = self.calculate_enemy_action(target, entity)

                action_results.append([target.name, 'success', heal_amt, roll_explains, enemy_action_result])

        else:
            action_results.append(['empty', 'fail', 0, roll_explains, enemy_action_result])

        return action_results
    
    # Handle revives
    def calculate_revive(self, entity, entity_targets=[], ability_class="melee", ability_roll=""):
        action_results = []
        roll_explains = ''
        enemy_action_result = ''

        if type(entity_targets) is not list:
            # Target self if no entity provided
            entity_targets = [entity]
        
        if entity_targets != []:

            # Heal all targets
            for target in entity_targets:

                if target.get_combat_ready() != 0:
                    action_results.append([target.name, 'fail', 0, roll_explains, enemy_action_result])

                else:
                    # Perform Revive
                    heal_amt = target.revive()
                    
                    if type(heal_amt) is int:
                        action_results.append([target.name, 'success', heal_amt, roll_explains, enemy_action_result])

                    else:
                        action_results.append([target.name, 'fail', 0, roll_explains, enemy_action_result])

        else:
            action_results.append(['empty', 'fail', 0, roll_explains, enemy_action_result])

        return action_results
    
    # Handles enemy actions
    def calculate_enemy_action(self, target, entity):
        enemy_action_result = ""

        if target.ent_type != 'Enemy' or target.get_combat_ready() == 0:
            return enemy_action_result

        enemy_action = target.use_ability(None, [entity])

        if type(enemy_action) == str:
            enemy_action_result = ""
            print(enemy_action)

        else:
            enemy_action_result = f"*{enemy_action[0][1]['cast']}!*\n"

            for ability_result in enemy_action:
                target_name = ability_result[0][0]
                result = ability_result[0][1]
                lines = ability_result[1]

            if result == "success" or result == "success_win":
                enemy_action_result = enemy_action_result + "  - " + lines["success"] + "\n"

            elif result == "fail":
                enemy_action_result = enemy_action_result + "  - " + lines["fail"] + "\n"
            
            else:
                enemy_action_result = enemy_action_result + "  - " + target_name + " Cannot continue to fight...\n"

            if result == "success_win":
                enemy_action_result = enemy_action_result + "  - " + target_name + " was defeated!\n"

        return enemy_action_result


    
    # =========================================================
    # Gets
    # =========================================================
    def get_name(self):
        return self.role_name
    
    def get_hit_dice(self):
        return self.role_hit_dice
    
    def get_main_stat(self):
        return self.role_main_stat
    
    def get_sub_stat(self):
        return self.role_sub_stat
    
    def get_abilities(self):
        return self.role_abilities
    
    def get_db_role_names(self):
        try:
            query = "SELECT name FROM Roles;"
            self.db_cursor.execute(query)
            result = self.db_cursor.fetchall()

            if result == []:
                raise Exception(self.NO_DB_DATA_ERROR)
            
            else:
                # Return the roles
                data = map(lambda row: row['name'], result)
                return list(data)
            
        except Exception as e:
            error = "Role.get_db_role_names() excepted: " + str(e)
            print(error)
            return error

    def get_db_role_hit_dice(self, role_name):
        query = f"SELECT hit_dice FROM Roles WHERE name = \"{role_name}\";"
        self.db_cursor.execute(query)
        result = self.db_cursor.fetchall()

        if result == []:
            return self.NO_DB_DATA_ERROR
        
        else:
            data = map(lambda row: row['hit_dice'], result)
            return list(data)[0]
        
    def get_db_role_magic_dice(self, role_name):
        query = f"SELECT magic_dice FROM Roles WHERE name = \"{role_name}\";"
        self.db_cursor.execute(query)
        result = self.db_cursor.fetchall()

        if result == []:
            return self.NO_DB_DATA_ERROR
        
        else:
            data = map(lambda row: row['magic_dice'], result)
            return list(data)[0]
        
    def get_db_role_special_dice(self, role_name):
        query = f"SELECT special_dice FROM Roles WHERE name = \"{role_name}\";"
        self.db_cursor.execute(query)
        result = self.db_cursor.fetchall()

        if result == []:
            return self.NO_DB_DATA_ERROR
        
        else:
            data = map(lambda row: row['special_dice'], result)
            return list(data)[0]
    
    def get_db_role_abilities(self, role_name):
        any_role = "Any"
        query = f"SELECT * FROM Abilities WHERE role_name = \"{role_name}\" OR role_name = \"{any_role}\";"
        self.db_cursor.execute(query)
        result = self.db_cursor.fetchall()

        if result == []:
            return self.NO_DB_DATA_ERROR
        
        else:
            # Return the ability list
            return result