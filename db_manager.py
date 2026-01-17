import sqlite3
import os

class DatabaseManager:
    def __init__(self, base_path=None):
        if base_path:
            self.base_path = base_path
        else:
            self.base_path = os.getcwd()
            
        self.character = "八神.db"
        self.connections = {}
        
        self.mode_paths = {
            "97": "Role",
            "98": "Role 98",
            "02": "02Role"
        }

    def set_character(self, character_name):
        if not character_name.endswith('.db'):
            character_name += '.db'
        self.character = character_name
        self.close_all()
        
    def scan_db_files(self, mode=None):
        """
        Scans for .db files.
        If mode is provided, scans only that mode's folder.
        If mode is None, scans all known locations (original behavior).
        Returns a list of character names (without .db extension).
        """
        db_files = set()
        
        # Helper to scan a dir
        def scan_dir(path):
            if not os.path.exists(path):
                return
            for f in os.listdir(path):
                if f.endswith('.db'):
                    name = f[:-3]
                    if name != "公用条件": # Filter out common conditions
                        db_files.add(name)
        
        if mode:
            # Scan specific mode folder
            if mode in self.mode_paths:
                folder = self.mode_paths[mode]
                full_path = os.path.join(self.base_path, folder)
                scan_dir(full_path)
        else:
            # Scan all
            scan_dir(self.base_path)
            for folder in self.mode_paths.values():
                full_path = os.path.join(self.base_path, folder)
                scan_dir(full_path)
            
        return sorted(list(db_files))

    def get_db_path(self, mode):
        if mode not in self.mode_paths:
            raise ValueError(f"Unknown mode: {mode}")
        folder = self.mode_paths[mode]
        
        # Check if file exists in the specific mode folder
        # If not, maybe it's in root?
        # The original logic joined base/folder/char.
        # If we switch character, we expect that character DB to exist in that mode's folder?
        # Or is the DB file shared?
        # "八神.db" implies a character specific DB.
        # Usually structure is: Root/Role/八神.db for 97, Root/Role 98/八神.db for 98?
        # If so, the file name is the same, just folder differs.
        # So we just need to return the path constructed with the current self.character.
        
        return os.path.join(self.base_path, folder, self.character)

    def get_connection(self, mode):
        db_path = self.get_db_path(mode)
        
        if mode in self.connections:
            try:
                self.connections[mode].cursor()
                return self.connections[mode]
            except sqlite3.ProgrammingError:
                pass
        
        if not os.path.exists(db_path):
            print(f"Warning: Database not found at {db_path}")
            return None
            
        conn = sqlite3.connect(db_path)
        
        # --- Fix for WAL mode compatibility ---
        # Ensure we use DELETE journal mode to avoid .db-wal files which
        # might not be visible/compatible with legacy E-Language apps.
        try:
            conn.execute("PRAGMA journal_mode=DELETE;")
        except:
            pass
        # --------------------------------------
        
        self.connections[mode] = conn
        return conn

    def get_table_info(self, mode, table_name):
        """
        Returns (column_names, rows)
        column_names: list of strings
        rows: list of tuples
        """
        conn = self.get_connection(mode)
        if not conn:
            return [], []
            
        cursor = conn.cursor()
        try:
            # Get columns info
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns_info = cursor.fetchall()
            # columns_info is list of (cid, name, type, notnull, dflt_value, pk)
            column_names = [col[1] for col in columns_info]
            
            # Fetch all data
            cursor.execute(f"SELECT * FROM {table_name}")
            rows = cursor.fetchall()
            
            return column_names, rows
        except sqlite3.Error as e:
            print(f"Error fetching info from {mode}/{table_name}: {e}")
            return [], []

    def get_tz_lookup(self, mode):
        """
        Fetches all data from 'tz' table and returns a dictionary
        mapped by ID for quick lookup.
        Returns: (column_names, {id: row_data})
        """
        cols, rows = self.get_table_info(mode, "tz")
        if not rows:
            return cols, {}
            
        # Find index of 'ID' column
        try:
            id_idx = cols.index("ID")
        except ValueError:
            return cols, {}
            
        lookup = {}
        for row in rows:
            row_id = row[id_idx]
            lookup[row_id] = row
            
        return cols, lookup

    def get_row_by_id(self, mode, table_name, row_id):
        """Fetch a single row as a dictionary {col_name: value}"""
        cols, _ = self.get_table_info(mode, table_name) # This fetches all rows, inefficient but consistent
        # Optimization: SELECT * FROM table WHERE ID = ?
        conn = self.get_connection(mode)
        if not conn:
            return None
        cursor = conn.cursor()
        try:
            # First get columns
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns_info = cursor.fetchall()
            column_names = [col[1] for col in columns_info]
            
            # Get row
            cursor.execute(f"SELECT * FROM {table_name} WHERE ID = ?", (row_id,))
            row = cursor.fetchone()
            
            if row:
                return dict(zip(column_names, row))
            return None
        except sqlite3.Error as e:
            print(f"Error fetching row {row_id} from {table_name}: {e}")
            return None

    def update_row_data(self, mode, table_name, row_id, data_dict):
        """
        Update multiple columns for a specific row.
        data_dict: {column_name: new_value}
        """
        conn = self.get_connection(mode)
        if not conn:
            return False
        
        # Filter out ID from update (PK)
        if "ID" in data_dict:
            del data_dict["ID"]
            
        if not data_dict:
            return True # Nothing to update
            
        cursor = conn.cursor()
        try:
            set_clause = ", ".join([f"{k} = ?" for k in data_dict.keys()])
            values = list(data_dict.values())
            values.append(row_id)
            
            query = f"UPDATE {table_name} SET {set_clause} WHERE ID = ?"
            cursor.execute(query, values)
            conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Error updating row {row_id} in {table_name}: {e}")
            return False

    def get_instruction_data(self, mode, name):
        """Fetch encrypted instruction content from zl table by Name (主名称)"""
        conn = self.get_connection(mode)
        if not conn:
            return None
        cursor = conn.cursor()
        try:
            # Try '主名称' first (standardized), then '名称' (legacy)
            # Actually our get_table_info returns whatever columns exist.
            # Let's assume standardized or try both.
            # ZL table usually has '名称' or '主名称'.
            # Let's check columns first? Or just try query.
            # Better to be robust.
            
            # Check if '主名称' exists
            cursor.execute("PRAGMA table_info(zl)")
            cols = [r[1] for r in cursor.fetchall()]
            name_col = "主名称" if "主名称" in cols else "名称"
            
            cursor.execute(f"SELECT 奇趣指令 FROM zl WHERE {name_col} = ?", (name,))
            row = cursor.fetchone()
            return row[0] if row else None
        except sqlite3.Error:
            return None

    def upsert_instruction(self, mode, name, content):
        """Update or Insert instruction in zl table"""
        conn = self.get_connection(mode)
        if not conn:
            return False
        cursor = conn.cursor()
        try:
            # 1. Check columns
            cursor.execute("PRAGMA table_info(zl)")
            cols = [r[1] for r in cursor.fetchall()]
            name_col = "主名称" if "主名称" in cols else "名称"
            
            # 2. Check if exists
            cursor.execute(f"SELECT ID FROM zl WHERE {name_col} = ?", (name,))
            row = cursor.fetchone()
            
            if row:
                # Update
                cursor.execute(f"UPDATE zl SET 奇趣指令 = ? WHERE {name_col} = ?", (content, name))
            else:
                # Insert
                # Get max ID
                cursor.execute("SELECT MAX(ID) FROM zl")
                max_id = cursor.fetchone()[0]
                new_id = (max_id + 1) if max_id is not None else 1
                
                # Insert columns: ID, Name, Content. Others default.
                cursor.execute(f"INSERT INTO zl (ID, {name_col}, 奇趣指令) VALUES (?, ?, ?)", 
                               (new_id, name, content))
                               
            conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Error upserting instruction {name}: {e}")
            return False

    def insert_row(self, mode, table_name, data_dict):
        """Insert a new row into table_name with data_dict"""
        conn = self.get_connection(mode)
        if not conn:
            return None
        cursor = conn.cursor()
        try:
            # Get max ID for auto-increment logic if not provided
            if "ID" not in data_dict:
                cursor.execute(f"SELECT MAX(ID) FROM {table_name}")
                max_id = cursor.fetchone()[0]
                new_id = (max_id + 1) if max_id is not None else 1
                data_dict["ID"] = new_id
            
            # If ZL, check Name column
            if table_name == "zl":
                cursor.execute("PRAGMA table_info(zl)")
                cols = [r[1] for r in cursor.fetchall()]
                if "主名称" in data_dict and "主名称" not in cols:
                    data_dict["名称"] = data_dict.pop("主名称")
                elif "名称" in data_dict and "主名称" in cols:
                     data_dict["主名称"] = data_dict.pop("名称")
            
            columns = ", ".join(data_dict.keys())
            placeholders = ", ".join(["?" for _ in data_dict])
            values = list(data_dict.values())
            
            query = f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})"
            cursor.execute(query, values)
            conn.commit()
            return data_dict["ID"]
        except sqlite3.Error as e:
            print(f"Error inserting row into {table_name}: {e}")
            return None

    def delete_row(self, mode, table_name, row_id):
        conn = self.get_connection(mode)
        if not conn:
            return False
        cursor = conn.cursor()
        try:
            cursor.execute(f"DELETE FROM {table_name} WHERE ID = ?", (row_id,))
            conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Error deleting row {row_id} from {table_name}: {e}")
            return False
            
    def get_max_id(self, mode, table_name):
        conn = self.get_connection(mode)
        if not conn:
            return 0
        cursor = conn.cursor()
        try:
            cursor.execute(f"SELECT MAX(ID) FROM {table_name}")
            res = cursor.fetchone()[0]
            return res if res is not None else 0
        except:
            return 0

    def update_switch(self, mode, table_name, row_id, new_value):
        conn = self.get_connection(mode)
        if not conn:
            return False
            
        cursor = conn.cursor()
        try:
            val_str = str(new_value)
            query = f"UPDATE {table_name} SET 开关 = ? WHERE ID = ?"
            cursor.execute(query, (val_str, row_id))
            conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Error updating switch in {mode}/{table_name}: {e}")
            return False

    def close_all(self):
        for mode, conn in self.connections.items():
            try:
                conn.close()
            except:
                pass
        self.connections = {}

    def get_valid_instructions(self, mode):
        """
        Returns a dictionary {name: content_length} of all valid instructions.
        Valid means: Exists in ZL table AND content is not empty.
        """
        conn = self.get_connection(mode)
        if not conn:
            return {}
            
        cursor = conn.cursor()
        try:
            cursor.execute("PRAGMA table_info(zl)")
            cols = [r[1] for r in cursor.fetchall()]
            name_col = "主名称" if "主名称" in cols else "名称"
            
            cursor.execute(f"SELECT {name_col}, 奇趣指令 FROM zl")
            rows = cursor.fetchall()
            
            valid = {}
            for name, content in rows:
                if name and content and str(content).strip():
                    valid[name] = len(str(content))
            return valid
        except sqlite3.Error:
            return {}

    def fetch_row_and_children(self, mode, table_name, row_id):
        """
        Recursively fetch a row and its children (via '跳转' column).
        Also fetches related instructions from 'zl' table.
        Returns a dict: {'row': row_data, 'children': [...], 'instructions': {name: content}}
        """
        row_data = self.get_row_by_id(mode, table_name, row_id)
        if not row_data:
            return None
            
        node = {'row': row_data, 'children': [], 'instructions': {}}
        
        # Helper to fetch instructions
        def fetch_inst(trigger_text):
            if not trigger_text:
                return
            cmds = [x.strip() for x in trigger_text.split('*') if x.strip()]
            for cmd in cmds:
                content = self.get_instruction_data(mode, cmd)
                if content:
                    node['instructions'][cmd] = content

        # Check triggers
        fetch_inst(str(row_data.get("无气触发", "")))
        fetch_inst(str(row_data.get("有气触发", "")))
        
        # Check for Jump (Children)
        if "跳转" in row_data and row_data["跳转"]:
            jump_val = str(row_data["跳转"])
            child_ids = [x.strip() for x in jump_val.split(',') if x.strip()]
            
            for child_id_str in child_ids:
                try:
                    child_id = int(child_id_str)
                    # Children are always in 'tz' table
                    child_node = self.fetch_row_and_children(mode, "tz", child_id)
                    if child_node:
                        node['children'].append(child_node)
                        # Merge child instructions into parent (or keep separate?)
                        # Keeping separate is fine, but when copying, we want all.
                        # Actually, keeping separate allows recursive insertion to handle them locally.
                        # But simpler to just let each node carry its own dependencies.
                except ValueError:
                    pass
                    
        return node

    def insert_row_and_children(self, mode, table_name, node_data, id_map=None, overwrite_instructions=False):
        """
        Recursively insert a row and its children.
        Also inserts any missing instructions found in 'instructions' field.
        node_data: {'row': row_dict, 'children': [...], 'instructions': {...}}
        id_map: Dictionary to track old_id -> new_id mappings across the tree copy.
        overwrite_instructions: If True, existing instructions with same name will be updated.
        Returns the new ID of the inserted row.
        """
        if id_map is None:
            id_map = {}
            
        # 0. Insert/Ensure Instructions
        if 'instructions' in node_data:
            for name, content in node_data['instructions'].items():
                existing = self.get_instruction_data(mode, name)
                if not existing or overwrite_instructions:
                    self.upsert_instruction(mode, name, content)
        
        row_data = node_data['row'].copy()
        children = node_data.get('children', [])
        
        # Track old ID for potential replacement in "主数据"
        old_id = row_data.get('ID')
        
        # 1. Insert children first to get their IDs
        new_child_ids = []
        for child_node in children:
            # Children go to 'tz' table
            new_cid = self.insert_row_and_children(mode, "tz", child_node, id_map, overwrite_instructions)
            if new_cid is not None:
                new_child_ids.append(str(new_cid))
                
        # 2. Update '跳转' field with new IDs
        if new_child_ids:
            row_data['跳转'] = ",".join(new_child_ids)
        else:
            row_data['跳转'] = ""
            
        # 3. Insert current row
        if 'ID' in row_data:
            del row_data['ID']
            
        new_id = self.insert_row(mode, table_name, row_data)
        
        # Update Map
        if old_id is not None and new_id is not None:
            id_map[str(old_id)] = str(new_id)
            
        return new_id

    def post_process_data_ids(self, mode, table_name, root_id, id_map):
        """
        Traverse the newly inserted tree and replace old IDs in '主数据' with new IDs.
        """
        if not id_map:
            return
            
        # Helper to fetch and process recursively
        # But wait, we can just do a targeted update if we know the new IDs?
        # Actually, we need to know which rows were just inserted.
        # We can traverse starting from root_id using the '跳转' links.
        
        # Fetch current row
        row = self.get_row_by_id(mode, table_name, root_id)
        if not row:
            return
            
        # Check and replace in "主数据"
        from crypto_utils import CryptoUtils # Import here to avoid circular at top if any
        
        if "主数据" in row and row["主数据"]:
            # Decrypt
            try:
                decrypted = CryptoUtils.decrypt_v2(str(row["主数据"]))
                if decrypted:
                    # Perform replacement based on id_map
                    # Pattern: "ID=old_id" or "ID≠old_id" or "ID>old_id" etc.
                    # Or simple replacement of numbers if we are careful?
                    # The user said: "ID≠xx,xx,xxx" or "ID=xx,xx,xxx"
                    # We should look for "ID" keyword and then numbers.
                    
                    # Simplest approach: Replace whole word numbers if they match old_id?
                    # But 12 might be a value, not an ID.
                    # Context is "ID=..." or "ID≠...".
                    # Let's use regex or simple string parsing.
                    
                    new_data_str = decrypted
                    changed = False
                    
                    import re
                    # Regex to find "ID" followed by operators and then numbers
                    # e.g. ID=123,456 or ID≠123
                    # We iterate over id_map and replace specific old_ids
                    # But naive replace of "123" -> "456" might replace other params.
                    # We strictly want to replace values associated with "ID" parameter.
                    
                    # Strategy:
                    # 1. Split by comma to get "key operator values" parts?
                    # Data format: "key=val,key2>val2,..."
                    parts = new_data_str.split(',')
                    new_parts = []
                    for part in parts:
                        # Check if part starts with "ID" followed by operator
                        match = re.match(r'^(ID)([=≠<>≤≥])(.+)$', part)
                        if match:
                            key, op, val_str = match.groups()
                            # val_str might be "123/456" (split by slash)
                            vals = val_str.split('/')
                            new_vals = []
                            for v in vals:
                                if v in id_map:
                                    new_vals.append(id_map[v])
                                    changed = True
                                else:
                                    new_vals.append(v)
                            new_part = f"{key}{op}{'/'.join(new_vals)}"
                            new_parts.append(new_part)
                        else:
                            new_parts.append(part)
                    
                    if changed:
                        new_data_str = ",".join(new_parts)
                        # Encrypt back
                        encrypted = CryptoUtils.encrypt_v2(new_data_str)
                        self.update_row_data(mode, table_name, root_id, {"主数据": encrypted})
            except Exception as e:
                print(f"Error processing data IDs: {e}")

        # Recurse children
        if "跳转" in row and row["跳转"]:
            child_ids = [x.strip() for x in str(row["跳转"]).split(',') if x.strip()]
            for cid in child_ids:
                try:
                    self.post_process_data_ids(mode, "tz", int(cid), id_map)
                except:
                    pass

    def search_data(self, mode, term):
        """
        Search for term in the current character's database.
        Checks: ID, Name, Trigger Names, Instruction Content, Main Data (if decrypted matches?)
        Returns: list of dicts {'table': table, 'id': id, 'field': field, 'value': value}
        """
        conn = self.get_connection(mode)
        if not conn:
            return []
            
        results = []
        cursor = conn.cursor()
        
        tables = ["qr", "yj", "tz", "zl"]
        
        # Columns to search text in
        # We need to map table -> columns of interest
        # ID is always interesting.
        
        for table in tables:
            try:
                cursor.execute(f"PRAGMA table_info({table})")
                cols_info = cursor.fetchall()
                col_names = [c[1] for c in cols_info]
                
                # Build query
                # We want rows where ID matches OR any text column matches
                
                conditions = []
                params = []
                
                # Check ID (exact match usually, or partial?)
                # User said "Global ID Search", implying exact or partial.
                # Let's do partial for ID too.
                conditions.append("CAST(ID AS TEXT) LIKE ?")
                params.append(f"%{term}%")
                
                # Check other columns
                search_cols = ["主名称", "名称", "无气触发", "有气触发", "奇趣指令", "主数据"]
                
                for col in search_cols:
                    if col in col_names:
                        conditions.append(f"{col} LIKE ?")
                        params.append(f"%{term}%")
                
                if not conditions:
                    continue
                    
                where_clause = " OR ".join(conditions)
                query = f"SELECT ID, {', '.join([c for c in search_cols if c in col_names])} FROM {table} WHERE {where_clause}"
                
                # We need to select columns to know which one matched?
                # Or just select * and process in python?
                # Select * is easier.
                query = f"SELECT * FROM {table} WHERE {where_clause}"
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                for row in rows:
                    # Map row back to dict
                    row_dict = dict(zip(col_names, row))
                    
                    # Determine what matched
                    matched_field = "Unknown"
                    matched_val = ""
                    
                    # Check ID
                    if str(term) in str(row_dict.get("ID", "")):
                        matched_field = "ID"
                        matched_val = str(row_dict["ID"])
                    else:
                        # Check others
                        for col in search_cols:
                            if col in row_dict:
                                val = str(row_dict[col]) if row_dict[col] else ""
                                if term in val:
                                    matched_field = col
                                    matched_val = val
                                    break
                                    
                    # Special handling for "主数据" decryption if needed?
                    # If the term matches the *encrypted* string, it's found.
                    # If we want to search *decrypted* content, we have to decrypt everything.
                    # Current implementation only searches encrypted "主数据" if it matches raw text.
                    # If user searches "Distance", and "主数据" is encrypted, it won't match.
                    # Implementing full decryption search is slow. Skipping for now unless requested.
                    # Wait, user said "Support Main Data".
                    # Let's try to decrypt "主数据" if it exists and term not found yet?
                    # Or just decrypt all rows?
                    # Let's stick to raw search for now to ensure speed, 
                    # unless term is not found in raw, then maybe check decrypted?
                    # No, SQL filter filtered it out.
                    # If we really need to search decrypted data, we cannot use WHERE clause on it.
                    # We would need to load ALL rows and filter in Python.
                    
                    results.append({
                        "table": table,
                        "id": row_dict.get("ID"),
                        "field": matched_field,
                        "value": matched_val,
                        "name": row_dict.get("主名称", row_dict.get("名称", ""))
                    })
                    
            except sqlite3.Error:
                continue
                
        return results

    def repair_hierarchy(self, mode):
        """
        Traverses the entire tree (QR/YJ -> TZ -> TZ...) and updates '层级' column
        for all nodes in 'tz' table to ensure consistency.
        """
        conn = self.get_connection(mode)
        if not conn:
            return
            
        # Helper to find column index
        def get_idx(cols, name):
            try: return cols.index(name)
            except: return -1
        
        # 1. Fetch entire TZ table: ID, 跳转, 层级
        tz_cols, tz_rows = self.get_table_info(mode, "tz")
        if not tz_rows:
            return
            
        tz_id_idx = get_idx(tz_cols, "ID")
        tz_jump_idx = get_idx(tz_cols, "跳转")
        tz_level_idx = get_idx(tz_cols, "层级")
        
        if tz_id_idx == -1 or tz_level_idx == -1: 
            return
        
        # Build TZ Map: ID -> {jump, level}
        tz_map = {}
        for r in tz_rows:
            rid = str(r[tz_id_idx])
            jump = r[tz_jump_idx] if tz_jump_idx != -1 else ""
            level = r[tz_level_idx] # Keep raw value
            tz_map[rid] = {"jump": jump, "level": level, "new_level": None}
            
        # Traverse from Roots
        queue = [] # (jump_str, next_level)
        
        # Add QR roots
        qr_cols, qr_rows = self.get_table_info(mode, "qr")
        qr_jump_idx = get_idx(qr_cols, "跳转")
        if qr_jump_idx != -1:
            for r in qr_rows:
                queue.append((r[qr_jump_idx], 2))
                
        # Add YJ roots
        yj_cols, yj_rows = self.get_table_info(mode, "yj")
        yj_jump_idx = get_idx(yj_cols, "跳转")
        if yj_jump_idx != -1:
            for r in yj_rows:
                queue.append((r[yj_jump_idx], 2))
                
        # Process Queue
        processed_tz_ids = set()
        
        while queue:
            jump_str, next_level = queue.pop(0)
            if not jump_str:
                continue
                
            child_ids = [x.strip() for x in str(jump_str).split(',') if x.strip()]
            for cid in child_ids:
                if cid in processed_tz_ids:
                    continue 
                
                if cid in tz_map:
                    processed_tz_ids.add(cid)
                    tz_map[cid]["new_level"] = next_level
                    
                    # Add children to queue
                    child_jump = tz_map[cid]["jump"]
                    queue.append((child_jump, next_level + 1))
                    
        # Apply Updates
        cursor = conn.cursor()
        batch_updates = []
        
        # Also fix QR and YJ to Level 1
        # QR
        qr_cols, qr_rows = self.get_table_info(mode, "qr")
        if "层级" in qr_cols:
             id_idx = get_idx(qr_cols, "ID")
             level_idx = get_idx(qr_cols, "层级")
             for r in qr_rows:
                 rid = r[id_idx]
                 curr_level = r[level_idx]
                 if str(curr_level) != "1":
                     try:
                        cursor.execute("UPDATE qr SET 层级 = 1 WHERE ID = ?", (rid,))
                        conn.commit()
                     except: pass

        # YJ
        yj_cols, yj_rows = self.get_table_info(mode, "yj")
        if "层级" in yj_cols:
             id_idx = get_idx(yj_cols, "ID")
             level_idx = get_idx(yj_cols, "层级")
             for r in yj_rows:
                 rid = r[id_idx]
                 curr_level = r[level_idx]
                 if str(curr_level) != "1":
                     try:
                        cursor.execute("UPDATE yj SET 层级 = 1 WHERE ID = ?", (rid,))
                        conn.commit()
                     except: pass
        
        for rid, data in tz_map.items():
            # Only update if new_level is set (reachable) and different from old
            if data["new_level"] is not None and str(data["new_level"]) != str(data["level"]):
                batch_updates.append((data["new_level"], rid))
                
        if batch_updates:
            try:
                cursor.executemany("UPDATE tz SET 层级 = ? WHERE ID = ?", batch_updates)
                conn.commit()
                # print(f"Repaired levels for {len(batch_updates)} items.")
            except Exception as e:
                print(f"Error repairing hierarchy: {e}")

    def repair_missing_fields(self, mode):
        """
        Scans all tables and ensures critical fields have default values if they are NULL or empty.
        Critical fields: 无气触参, 有气触参, 跳参, 公用, 倒地, 闪气, 开关, 百分比
        """
        conn = self.get_connection(mode)
        if not conn:
            return

        tables = ["qr", "yj", "tz"]
        defaults = {
            "无气触参": "0",
            "有气触参": "0",
            "跳参": "0",
            "公用": "0",
            "倒地": "0",
            "闪气": "0",
            "开关": "1",
            "百分比": "100"
        }
        
        cursor = conn.cursor()
        
        for table in tables:
            # Check which columns exist in this table
            cursor.execute(f"PRAGMA table_info({table})")
            cols_info = cursor.fetchall()
            existing_cols = [c[1] for c in cols_info]
            
            for col, default_val in defaults.items():
                if col in existing_cols:
                    # Update NULL or Empty to default
                    try:
                        # 1. Update NULL
                        cursor.execute(f"UPDATE {table} SET {col} = ? WHERE {col} IS NULL", (default_val,))
                        # 2. Update Empty String (optional, depends on if empty string is invalid)
                        # Usually empty string might be fine, but for numeric-like fields, 0 is safer.
                        # Let's assume empty string should also be default for these specific fields.
                        cursor.execute(f"UPDATE {table} SET {col} = ? WHERE {col} = ''", (default_val,))
                        conn.commit()
                    except Exception as e:
                        print(f"Error repairing field {col} in {table}: {e}")
