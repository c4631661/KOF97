import sys
import time
import logging
import re
import json
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QTreeWidget, QTreeWidgetItem, 
                             QWidget, QVBoxLayout, QHBoxLayout, QHeaderView, 
                             QLabel, QComboBox, QTabWidget, QMenu, QMessageBox, QInputDialog, 
                             QTreeWidgetItemIterator, QListWidget, QSplitter, QPushButton, QSizePolicy,
                             QDockWidget, QToolBar, QLineEdit, QDialog, QTableWidget, QTableWidgetItem)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QAction, QKeySequence, QBrush, QColor, QFont
from db_manager import DatabaseManager
from crypto_utils import CryptoUtils
from edit_dialog import EditDialog
from find_dialog import FindDialog
from ui_resources import UIStrings
from udp_utils import notifier, UdpReceiverThread
from log_widget import LogMonitorWidget

# Valid Main Data Parameters
VALID_MAIN_DATA_PARAMS = set(UIStrings.DATA_PARAMETERS)

class BaseTreeWidget(QTreeWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlternatingRowColors(True)
        # Setup basic header behavior
        self.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.itemDoubleClicked.connect(self.on_item_double_clicked)
        
        # Increase indentation for better hierarchy visibility
        self.setIndentation(25) 
        
        # Stylesheet for Hover/Selection and Tree Lines
        # NOTE: This stylesheet might be overridden by MainWindow global theme.
        # But we keep it here as a fallback or if we want specific overrides.
        # However, for full theme support, it's better to let MainWindow set the stylesheet.
        # So we will remove the hardcoded styles here and rely on global theme.
        pass
        
        # Context Menu
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
        
        # Clipboard
        self.copied_data = None
        
        # Search State
        self.last_search_text = ""
        self.search_results = []
        self.current_search_index = 0
        
    def save_selection(self):
        """Returns metadata of currently selected item"""
        item = self.currentItem()
        if item:
            return item.data(0, Qt.ItemDataRole.UserRole)
        return None
        
    def restore_selection(self, saved_data):
        """Restores selection based on metadata"""
        if not saved_data:
            return
            
        target_table = saved_data.get("table")
        target_id = saved_data.get("id")
        if not target_table or target_id is None:
            return
            
        # Find item by ID text
        # LogicTree: ID is col 1. InstructionTree: ID is col 0.
        # We can iterate or try to guess column.
        # Or search all columns for the ID string?
        # Better: use QTreeWidgetItemIterator
        
        iterator = QTreeWidgetItemIterator(self)
        while iterator.value():
            item = iterator.value()
            data = item.data(0, Qt.ItemDataRole.UserRole)
            if data and data.get("table") == target_table and str(data.get("id")) == str(target_id):
                self.setCurrentItem(item)
                self.scrollToItem(item)
                # Expand parents
                p = item.parent()
                while p:
                    p.setExpanded(True)
                    p = p.parent()
                return
            iterator += 1

    def select_by_id(self, target_id):
        """Select item by ID column value"""
        target_str = str(target_id)
        # Find ID column
        id_col = -1
        for i in range(self.columnCount()):
            if self.headerItem().text(i) == "ID":
                id_col = i
                break
        
        iterator = QTreeWidgetItemIterator(self, QTreeWidgetItemIterator.IteratorFlag.All)
        while iterator.value():
            item = iterator.value()
            # If ID column found, check it. Else check UserRole or fallback?
            # User specifically asked for "query ID".
            if id_col != -1:
                if item.text(id_col) == target_str:
                    self.setCurrentItem(item)
                    self.scrollToItem(item)
                    self.expand_path(item)
                    return True
            else:
                # Fallback: check all columns or UserRole
                # Check UserRole first as it is reliable
                data = item.data(0, Qt.ItemDataRole.UserRole)
                if data and str(data.get("id")) == target_str:
                     self.setCurrentItem(item)
                     self.scrollToItem(item)
                     self.expand_path(item)
                     return True
                     
            iterator += 1
        return False

    def expand_path(self, item):
        p = item.parent()
        while p:
            p.setExpanded(True)
            p = p.parent()

    def show_context_menu(self, position):
        item = self.itemAt(position)
        menu = QMenu()
        
        if item:
            data = item.data(0, Qt.ItemDataRole.UserRole)
            # data: {"table": table_name, "id": row_id}
            
            # Add Actions
            add_sibling_action = QAction("添加平级", self)
            add_sibling_action.triggered.connect(lambda: self.add_sibling(item))
            menu.addAction(add_sibling_action)
            
            if data and data.get("table") != "zl": # ZL usually flat? Or has jumps? ZL has jumps.
                # If we are in LogicTree, TZ items can have children.
                # If root item (Category), can't add child directly via this generic method usually,
                # but category items don't have UserRole data in our impl.
                add_child_action = QAction("添加下级", self)
                add_child_action.triggered.connect(lambda: self.add_child(item))
                menu.addAction(add_child_action)
                
            menu.addSeparator()
            
            copy_action = QAction("复制", self)
            copy_action.triggered.connect(lambda: self.copy_row(item))
            menu.addAction(copy_action)
            
            if self.copied_data:
                paste_action = QAction("粘贴", self)
                paste_action.triggered.connect(lambda: self.paste_row(item))
                menu.addAction(paste_action)
            
            menu.addSeparator()
            
            find_action = QAction("查找", self)
            find_action.setShortcut(QKeySequence.StandardKey.Find)
            find_action.triggered.connect(self.show_find_dialog)
            menu.addAction(find_action)
            
            menu.addSeparator()
            
            del_action = QAction("删除", self)
            del_action.triggered.connect(lambda: self.delete_row(item))
            menu.addAction(del_action)
            
        else:
            # Clicked on empty space
            pass
            
        menu.exec(self.viewport().mapToGlobal(position))
        
    def show_find_dialog(self):
        # Use custom non-modal dialog
        if not hasattr(self, 'find_dialog') or self.find_dialog is None:
            self.find_dialog = FindDialog(self)
        
        self.find_dialog.show()
        self.find_dialog.raise_()
        self.find_dialog.activateWindow()
            
    def find_items(self, text, interactive=True):
        # Improved Find with Cycling (Find Next)
        
        # 1. Check if new search
        if text != self.last_search_text:
            self.last_search_text = text
            self.search_results = []
            
            # Find all matches
            # We iterate over all items using iterator which traverses all, including collapsed
            iterator = QTreeWidgetItemIterator(self, QTreeWidgetItemIterator.IteratorFlag.All)
            while iterator.value():
                item = iterator.value()
                # Check all columns
                matched = False
                for col in range(self.columnCount()):
                    val = item.text(col)
                    if text in val: # Simple contains check
                        matched = True
                        break
                
                if matched:
                    self.search_results.append(item)
                    
                iterator += 1
            
            self.current_search_index = 0
        else:
            # Same text, cycle to next
            if self.search_results:
                self.current_search_index = (self.current_search_index + 1) % len(self.search_results)
            
        if self.search_results:
            # Select current
            item = self.search_results[self.current_search_index]
            self.setCurrentItem(item)
            self.scrollToItem(item)
            self.expand_path(item)
            
            count = len(self.search_results)
            idx = self.current_search_index + 1
            
            if interactive:
                QMessageBox.information(self, "查找结果", f"找到 {count} 个匹配项。\n当前显示第 {idx} 个。")
            return count, idx
        else:
            if interactive:
                QMessageBox.information(self, "查找结果", "未找到匹配项。")
            return None
        
    def get_item_metadata(self, item):
        return item.data(0, Qt.ItemDataRole.UserRole)

    def add_sibling(self, item):
        data = self.get_item_metadata(item)
        if not data:
            return
        
        table_name = data.get("table")
        current_id = data.get("id")
        
        if hasattr(self, 'db_manager'):
            # Default data
            new_data = {}
            if table_name == "zl":
                new_data["主名称"] = "新建指令"
            else:
                new_data["主名称"] = "新建项目"
                new_data["百分比"] = 100
                new_data["无气触参"] = 0
                new_data["有气触参"] = 0
                new_data["开关"] = 1  # Default Switch ON
                
                # If TZ, add specific defaults and copy level
                if table_name == "tz":
                    new_data.update({
                        "跳参": 0,
                        "公用": 0,
                        "倒地": 0,
                        "闪气": 0
                    })
                    
                    # Fetch sibling to get level
                    sibling_row = self.db_manager.get_row_by_id(self.current_mode, table_name, current_id)
                    if sibling_row and "层级" in sibling_row:
                        new_data["层级"] = sibling_row["层级"]
                    else:
                        new_data["层级"] = 2 # Fallback level for TZ (Level 1 is usually QR/YJ)
                elif table_name in ["qr", "yj"]:
                    new_data["层级"] = 1
                    new_data["跳参"] = 0
                    new_data["公用"] = 0 # Default Public
                    new_data["倒地"] = 0
                    new_data["闪气"] = 0
                
            new_id = self.db_manager.insert_row(self.current_mode, table_name, new_data)
            
            logging.info(f"添加平级节点: 表={table_name}, 参照ID={current_id}, 新ID={new_id}")

            # Check parent
            parent_item = item.parent()
            if parent_item:
                parent_data = self.get_item_metadata(parent_item)
                if parent_data: 
                    if new_id:
                        self.append_child_to_parent(parent_data, new_id)
            
            # Select the new item
            self.refresh(self.current_mode, select_target={"table": table_name, "id": new_id})
            
            # Send UDP
            notifier.send_refresh_signal()

    def add_child(self, item):
        data = self.get_item_metadata(item)
        if not data:
            return
            
        parent_table = data.get("table")
        parent_id = data.get("id")
        
        if hasattr(self, 'db_manager'):
            # Create in TZ
            new_data = {
                "主名称": "新建子项",
                "百分比": 100,
                "跳参": 0,
                "公用": 0,
                "倒地": 0,
                "闪气": 0,
                "无气触参": 0,
                "有气触参": 0,
                "开关": 1, # Default Switch ON
                "层级": 2 # Default fallback
            }
            
            # Calculate Level
            # Fetch parent row
            parent_row = self.db_manager.get_row_by_id(self.current_mode, parent_table, parent_id)
            if parent_row:
                if "层级" in parent_row and parent_row["层级"]:
                    try:
                        parent_level = int(parent_row["层级"])
                        new_data["层级"] = parent_level + 1
                    except:
                        new_data["层级"] = 2
                else:
                    # Parent has no level (QR/YJ), so parent is Level 1, Child is Level 2
                    new_data["层级"] = 2
            
            new_id = self.db_manager.insert_row(self.current_mode, "tz", new_data)
            
            logging.info(f"添加子级节点: 父表={parent_table}, 父ID={parent_id}, 新ID={new_id}")

            if new_id:
                self.append_child_to_parent(data, new_id)
                self.refresh(self.current_mode, select_target={"table": "tz", "id": new_id})
                
                # Send UDP
                notifier.send_refresh_signal()
                
    def append_child_to_parent(self, parent_data, child_id):
        p_table = parent_data.get("table")
        p_id = parent_data.get("id")
        
        # Fetch current jump
        row = self.db_manager.get_row_by_id(self.current_mode, p_table, p_id)
        current_jump = str(row.get("跳转", "") or "")
        
        if current_jump:
            new_jump = f"{current_jump},{child_id}"
        else:
            new_jump = str(child_id)
            
        self.db_manager.update_row_data(self.current_mode, p_table, p_id, {"跳转": new_jump})
        logging.info(f"更新父节点跳转: 表={p_table}, ID={p_id}, 新跳转={new_jump}")

    def delete_row(self, item):
        data = self.get_item_metadata(item)
        if not data:
            return
            
        confirm = QMessageBox.question(self, "确认", "确定要删除该项目吗？", 
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if confirm != QMessageBox.StandardButton.Yes:
            return
            
        table = data.get("table")
        row_id = data.get("id")
        
        # Determine parent to select after deletion
        parent_target = None
        parent_item = item.parent()
        if parent_item:
            parent_data = self.get_item_metadata(parent_item)
            if parent_data:
                parent_target = parent_data
        
        if hasattr(self, 'db_manager'):
            # 1. Delete row
            self.db_manager.delete_row(self.current_mode, table, row_id)
            logging.info(f"删除节点: 表={table}, ID={row_id}")
            
            # 2. If it has a parent, remove from parent's jump list
            if parent_item and parent_target:
                self.remove_child_from_parent(parent_target, row_id)
                    
            self.refresh(self.current_mode, select_target=parent_target)
            
            # Send UDP
            notifier.send_refresh_signal()
            
    def remove_child_from_parent(self, parent_data, child_id):
        p_table = parent_data.get("table")
        p_id = parent_data.get("id")
        
        row = self.db_manager.get_row_by_id(self.current_mode, p_table, p_id)
        current_jump = str(row.get("跳转", "") or "")
        
        ids = [x.strip() for x in current_jump.split(',') if x.strip()]
        str_id = str(child_id)
        if str_id in ids:
            ids.remove(str_id)
            new_jump = ",".join(ids)
            self.db_manager.update_row_data(self.current_mode, p_table, p_id, {"跳转": new_jump})
            logging.info(f"移除父节点跳转引用: 父表={p_table}, 父ID={p_id}, 移除ID={str_id}")

    def copy_row(self, item):
        data = self.get_item_metadata(item)
        if not data:
            return
        
        # Fetch data
        if hasattr(self, 'db_manager'):
            # Use deep fetch
            tree_data = self.db_manager.fetch_row_and_children(self.current_mode, data.get("table"), data.get("id"))
            if tree_data:
                self.copied_data = tree_data
                QMessageBox.information(self, "复制", "已复制项目及其子项。")
                logging.info(f"复制节点: 表={data.get('table')}, ID={data.get('id')}")

    def collect_instructions(self, node, collected=None):
        if collected is None:
            collected = set()
        
        if 'instructions' in node:
            for name in node['instructions']:
                collected.add(name)
                
        for child in node.get('children', []):
            self.collect_instructions(child, collected)
            
        return collected

    def rename_instruction_in_tree(self, node, old_name, new_name):
        # 1. Rename in 'instructions' dict
        if 'instructions' in node:
            if old_name in node['instructions']:
                content = node['instructions'].pop(old_name)
                node['instructions'][new_name] = content
        
        # 2. Rename in row data (triggers)
        if 'row' in node:
            row = node['row']
            for col in ["无气触发", "有气触发"]:
                if col in row and row[col]:
                    text = str(row[col])
                    parts = text.split('*')
                    new_parts = []
                    for part in parts:
                        if part.strip() == old_name:
                            new_parts.append(new_name)
                        else:
                            new_parts.append(part)
                    row[col] = "*".join(new_parts)
        
        # 3. Recurse
        for child in node.get('children', []):
            self.rename_instruction_in_tree(child, old_name, new_name)
                    
    def paste_row(self, item):
        # Paste means:
        # Insert new row with copied data (as sibling? or overwrite?)
        # Usually "Paste" on an item implies "Paste as Sibling" or "Paste as Child"?
        # Or "Paste Values"?
        # Standard Tree behavior: Paste usually adds as sibling or child.
        # Let's assume "Paste as Sibling" for now to match "Add Sibling".
        
        if not self.copied_data:
            return
            
        data = self.get_item_metadata(item)
        if not data:
            return
            
        target_table = data.get("table")
        
        # --- Instruction Conflict Check ---
        all_insts = self.collect_instructions(self.copied_data)
        conflicts = []
        if hasattr(self, 'db_manager'):
            for name in all_insts:
                if self.db_manager.get_instruction_data(self.current_mode, name):
                    conflicts.append(name)
        
        overwrite_instructions = False
        if conflicts:
            msg = f"以下指令在目标角色中已存在:\n{', '.join(conflicts[:5])}{'...' if len(conflicts)>5 else ''}\n\n请选择操作："
            box = QMessageBox(self)
            box.setWindowTitle("指令冲突")
            box.setText(msg)
            btn_overwrite = box.addButton("覆盖", QMessageBox.ButtonRole.AcceptRole)
            btn_rename = box.addButton("重命名(fz)", QMessageBox.ButtonRole.ActionRole)
            btn_cancel = box.addButton("取消", QMessageBox.ButtonRole.RejectRole)
            
            box.exec()
            clicked = box.clickedButton()
            
            if clicked == btn_cancel:
                return
            elif clicked == btn_overwrite:
                overwrite_instructions = True
            elif clicked == btn_rename:
                # Rename Logic
                for name in conflicts:
                    new_name = name + "fz"
                    # Recursively update tree in memory
                    self.rename_instruction_in_tree(self.copied_data, name, new_name)
                    
        # Insert
        if hasattr(self, 'db_manager'):
            # Use deep insert
            # Check compatibility if needed? 
            # insert_row_and_children handles ID regeneration and jump reconstruction
            
            # Pass an id_map to track changes
            id_map = {}
            # Pass overwrite_instructions flag
            new_id = self.db_manager.insert_row_and_children(self.current_mode, target_table, self.copied_data, id_map, overwrite_instructions)
            
            logging.info(f"粘贴节点: 目标表={target_table}, 新根ID={new_id}")

            # Post-process to fix ID references in data
            if new_id and id_map:
                self.db_manager.post_process_data_ids(self.current_mode, target_table, new_id, id_map)
            
            # Handle Parent Link if Sibling
            parent_item = item.parent()
            if parent_item:
                p_data = self.get_item_metadata(parent_item)
                if p_data:
                    self.append_child_to_parent(p_data, new_id)
                    
            self.refresh(self.current_mode, select_target={"table": target_table, "id": new_id})
            
            # Send UDP
            notifier.send_refresh_signal()

    def on_item_double_clicked(self, item, column):
        # Fetch metadata
        # We stored metadata in column 0 (Status) usually
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if not data:
            # Check if it's stored in other columns?
            # Our logic currently only sets it on col 0 if '开关' exists.
            # If '开关' doesn't exist (ZL?), we might need to store it elsewhere.
            # Wait, LogicTreeWidget sets it on col 0 if '开关' exists.
            # InstructionTreeWidget? 
            # Let's check where data is stored.
            pass
        
        # If LogicTree, data is in col 0 UserRole
        # If InstructionTree, we didn't set UserRole! Need to fix InstructionTree.
        
        if data:
            table_name = data.get("table")
            row_id = data.get("id")
            if table_name and row_id:
                self.open_edit_dialog(table_name, row_id)
                
    def open_edit_dialog(self, table_name, row_id):
        # Assuming we have access to db_manager and current_mode
        # But BaseTreeWidget doesn't know them explicitly in __init__ (subclasses do).
        # We can pass them or access via self.db_manager if subclasses set it.
        if hasattr(self, 'db_manager') and hasattr(self, 'current_mode'):
            dialog = EditDialog(self, self.db_manager, self.current_mode, table_name, row_id)
            # Use WindowModal to allow interaction with independent NoviceMode window (if parent=None)
            dialog.setWindowModality(Qt.WindowModality.WindowModal) 
            if dialog.exec():
                logging.info(f"编辑节点并保存: 表={table_name}, ID={row_id}")
                # Refresh if saved
                self.refresh(self.current_mode)

    def setup_columns(self, columns):
        self.columns = columns
        header_labels = [UIStrings.HEADERS.get(c, c) for c in columns]
        self.setColumnCount(len(header_labels))
        self.setHeaderLabels(header_labels)
        
        # Adjust resize modes
        # If "开关" (Status) exists, it's usually index 0
        if "开关" in columns:
            idx = columns.index("开关")
            self.header().setSectionResizeMode(idx, QHeaderView.ResizeMode.ResizeToContents)
            
        if "ID" in columns:
            idx = columns.index("ID")
            self.header().setSectionResizeMode(idx, QHeaderView.ResizeMode.ResizeToContents)
            
        # Adjust widths for narrow columns
        for col_name in ["无气触参", "有气触参", "百分比"]:
            if col_name in columns:
                idx = columns.index(col_name)
                # Use Fixed mode or ResizeToContents, or just set a small width
                # ResizeToContents is good for small numbers
                self.header().setSectionResizeMode(idx, QHeaderView.ResizeMode.ResizeToContents)
                # Or set a fixed max width if needed, but ResizeToContents should work well for "1" or "100"

class LogicTreeWidget(BaseTreeWidget):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.itemChanged.connect(self.on_item_changed)
        
        # Determine union of columns for QR/YJ/TZ
        # Strategy: Use YJ as base (largest set usually) + TZ extras
        self.display_columns = []
        seen = set()
        
        def add_cols(cols):
            for c in cols:
                if c not in seen:
                    self.display_columns.append(c)
                    seen.add(c)
        
        # Order: Status, ID, Start Key, Name...
        add_cols(UIStrings.YJ_COLUMNS) 
        add_cols(UIStrings.QR_COLUMNS)
        add_cols(UIStrings.TZ_COLUMNS)
        
        self.setup_columns(self.display_columns)

    def show_context_menu(self, position):
        item = self.itemAt(position)
        menu = QMenu()
        
        if item:
            data = item.data(0, Qt.ItemDataRole.UserRole)
            
            add_sibling_action = QAction("添加平级", self)
            add_sibling_action.triggered.connect(lambda: self.add_sibling(item))
            menu.addAction(add_sibling_action)
            
            if data and data.get("table") != "zl":
                add_child_action = QAction("添加下级", self)
                add_child_action.triggered.connect(lambda: self.add_child(item))
                menu.addAction(add_child_action)
                
            menu.addSeparator()
            
            copy_action = QAction("复制", self)
            copy_action.triggered.connect(lambda: self.copy_row(item))
            menu.addAction(copy_action)
            
            if self.copied_data:
                paste_action = QAction("粘贴", self)
                paste_action.triggered.connect(lambda: self.paste_row(item))
                menu.addAction(paste_action)
            
            menu.addSeparator()
            
            find_action = QAction("查找", self)
            find_action.setShortcut(QKeySequence.StandardKey.Find)
            find_action.triggered.connect(self.show_find_dialog)
            menu.addAction(find_action)
            
            menu.addSeparator()
            
            del_action = QAction("删除", self)
            del_action.triggered.connect(lambda: self.delete_row(item))
            menu.addAction(del_action)

        # --- New Feature: Database Check ---
        menu.addSeparator()
        check_action = QAction("数据库检测", self)
        check_action.triggered.connect(self.run_database_check)
        menu.addAction(check_action)
        
        menu.exec(self.viewport().mapToGlobal(position))

    def run_database_check(self):
        self.blockSignals(True)
        try:
            # 1. Get Valid Instructions
            self.valid_instructions = self.db_manager.get_valid_instructions(self.current_mode)
            
            error_count = 0
            error_logs = []
            
            iterator = QTreeWidgetItemIterator(self)
            while iterator.value():
                item = iterator.value()
                
                # Reset color
                for i in range(self.columnCount()):
                    item.setBackground(i, QBrush(Qt.GlobalColor.transparent))
                    item.setForeground(i, QBrush(Qt.GlobalColor.black)) 
                
                item_errors = []
                
                # Check Triggers (Existing logic)
                for col_name in ["无气触发", "有气触发"]:
                    if col_name in self.display_columns:
                        col_idx = self.display_columns.index(col_name)
                        text = item.text(col_idx)
                        if text:
                            cmds = [x.strip() for x in text.split('*') if x.strip()]
                            for cmd in cmds:
                                if cmd not in self.valid_instructions:
                                    item_errors.append(f"{col_name}指令错误: '{cmd}'")
                                    
                # Check Main Data (New logic)
                if "主数据" in self.display_columns:
                    col_idx = self.display_columns.index("主数据")
                    text = item.text(col_idx)
                    if text:
                        # Format: key1=val1,key2=val2...
                        # or key1=val1 (single)
                        # Split by comma first, but values might contain commas? Assuming standard format.
                        # It seems format is comma separated k=v
                        
                        # Decryption is handled in display, but we check raw or displayed text?
                        # item.text() returns displayed text (decrypted).
                        
                        # Improved parsing: allow operators other than '=' if needed?
                        # User says: "指令行号<1", "敌方Y>1", "我方残留≠9/A/B/C/D/10" are valid.
                        # So separator can be =, <, >, ≠, <=, >= etc.
                        # But the split separator between parameters is comma.
                        
                        pairs = [x.strip() for x in text.split(',') if x.strip()]
                        for pair in pairs:
                            # Find the operator
                            operator_match = re.search(r'([=<>≠≥≤])', pair)
                            if operator_match:
                                operator = operator_match.group(1)
                                key = pair.split(operator, 1)[0].strip()
                                
                                is_valid_param = False
                                # 1. Direct match
                                if key in VALID_MAIN_DATA_PARAMS:
                                    is_valid_param = True
                                
                                # 2. Dynamic match "按键状态(xxx)"
                                if not is_valid_param and "(" in key and ")" in key:
                                    base_name = key.split('(')[0]
                                    if base_name == "按键状态":
                                         # Regex for 按键状态(\d+)
                                         if re.match(r'^按键状态\(\d+\)$', key):
                                             is_valid_param = True
                                
                                if not is_valid_param:
                                    item_errors.append(f"主数据参数未知: '{key}'")
                            else:
                                 item_errors.append(f"主数据格式错误: '{pair}'")

                if item_errors:
                    error_count += 1
                    # Highlight Item (Light Red Background)
                    for i in range(self.columnCount()):
                        item.setBackground(i, QBrush(QColor("#FFCCCC"))) 
                        item.setForeground(i, QBrush(Qt.GlobalColor.red))
                    
                    # Highlight Parents (Red Text)
                    p = item.parent()
                    while p:
                        for i in range(self.columnCount()):
                            p.setForeground(i, QBrush(Qt.GlobalColor.red))
                        p = p.parent()
                    
                    # Log
                    item_id = "Unknown"
                    if "ID" in self.display_columns:
                        item_id = item.text(self.display_columns.index("ID"))
                    
                    error_logs.append(f"检测到错误 - ID {item_id}: " + ", ".join(item_errors))
                    
                iterator += 1
                
            if error_logs:
                logging.info(f"=== 数据库检测完成，发现 {error_count} 个错误 ===")
                for log in error_logs:
                    logging.info(log)
                QMessageBox.warning(self, "检测完成", f"发现 {error_count} 个错误，已在日志中列出并高亮显示。")
            else:
                QMessageBox.information(self, "检测完成", "未发现明显数据库错误。")
        finally:
            self.blockSignals(False)
        
    def refresh(self, mode, select_target=None):
        # Save selection (if no explicit target provided)
        if select_target:
            saved_sel = select_target
        else:
            saved_sel = self.save_selection()
        
        self.current_mode = mode
        self.blockSignals(True)
        self.clear()
        
        # Disable alternating row colors to use custom background colors
        self.setAlternatingRowColors(False)
        
        # Pre-fetch TZ lookup for recursion
        tz_cols, tz_lookup = self.db_manager.get_tz_lookup(mode)
        tz_col_map = {name: i for i, name in enumerate(tz_cols)}
        
        # Pre-fetch valid instructions for highlighting
        self.valid_instructions = self.db_manager.get_valid_instructions(mode)
        
        # Track max depth to adjust column width later
        self.max_depth_reached = 0
        
        categories = {
            "QR表 (逻辑)": "qr",
            "YJ表 (一键)": "yj"
        }
        
        for display_name, table_name in categories.items():
            root_item = QTreeWidgetItem(self)
            root_item.setText(0 if "开关" in self.display_columns else 0, display_name)
            # Root style (Level 0) - Distinct but standard
            font = QFont()
            font.setBold(True)
            font.setPointSize(10)
            for i in range(self.columnCount()):
                root_item.setFont(i, font)
                root_item.setBackground(i, QBrush(QColor("#E0E0E0"))) # Light Grey for Root
                
            root_item.setExpanded(False)
            
            db_cols, rows = self.db_manager.get_table_info(mode, table_name)
            
            if not rows:
                continue
                
            col_map = {name: i for i, name in enumerate(db_cols)}
            
            items = []
            total_count = 0
            for row in rows:
                # Level 1 items
                item, count = self.create_item_recursive(row, col_map, table_name, tz_lookup, tz_col_map, depth=1)
                items.append(item)
                total_count += count
            
            # Show count in root item text
            root_item.setText(0 if "开关" in self.display_columns else 0, f"{display_name} ({total_count})")
            
            root_item.addChildren(items)
        
        # Auto-adjust "Switch" (Status) column width based on depth
        # Indentation is 25px per level. 
        # Base width for checkbox + margin ~ 30px?
        if "开关" in self.display_columns:
            switch_col_idx = self.display_columns.index("开关")
            # Calculate required width: base + (max_depth * indentation)
            # Actually, the checkbox itself moves right.
            # We need to ensure the column is wide enough to show the checkbox at max depth.
            # But QTreeWidget indentation affects the *first* column content visual position.
            # If "开关" is the first column (index 0), then indentation applies to it.
            
            # Base width for checkbox: ~20px
            # Padding/Margin: ~10px
            # Indentation: 25px * max_depth
            
            required_width = 40 + (self.max_depth_reached * 25)
            self.header().resizeSection(switch_col_idx, required_width)
            
        self.blockSignals(False)
        
        # Restore selection
        self.restore_selection(saved_sel)
        
    def create_item_recursive(self, row_data, col_map, table_name, tz_lookup, tz_col_map, visited_ids=None, depth=1):
        if visited_ids is None:
            visited_ids = set()
        
        # Update max depth tracker
        if hasattr(self, 'max_depth_reached'):
            if depth > self.max_depth_reached:
                self.max_depth_reached = depth
            
        item = QTreeWidgetItem()
        total_items_created = 1 # Self
        
        # --- Visual Hierarchy Logic ---
        if depth == 1:
            # Level 1: Main Items (Larger, Bold, Blue Text, White BG)
            item.setSizeHint(0, QSize(0, 28)) 
            font = QFont()
            font.setPointSize(11) # Larger
            font.setBold(True)
            # Use a brighter/more distinct blue, or maybe a dark teal?
            # User said "Navy Blue" (#000080) was too close to black/children?
            # Let's try Royal Blue or something more vibrant but still readable.
            # Or keep Navy but make children lighter?
            # User said "make level 1 more conspicuous".
            # Let's use a strong Dark Blue-Purple or Deep Sky Blue?
            # Actually, standard #0000FF (Blue) might be too harsh.
            # Let's try #0033CC (Medium Dark Blue) or keep #000080 but increase font size more?
            # I increased font to 11. Let's change color to #0044CC (Vibrant Blue) to stand out from black/dark green.
            text_color = QColor("#0044CC") 
            
            for i in range(self.columnCount()):
                item.setFont(i, font)
                item.setBackground(i, QBrush(Qt.GlobalColor.white))
                item.setForeground(i, QBrush(text_color))
                
        else:
            # Level 2+: Children
            # Background Gradient (Grey) + Text Color Variation
            
            # Background: Darkens with depth
            val = max(220, 255 - ((depth - 1) * 5))
            bg_color = QColor(val, val, val)
            
            # Text Color: Cycle or distinct per level
            # Level 2: Black
            # Level 3: Dark Green
            # Level 4: Dark Red
            # Level 5: Dark Blue
            # Level 6: Purple ...
            
            text_colors = [
                Qt.GlobalColor.black,    # Depth 2 (Index 0)
                QColor("#006400"),       # Depth 3: DarkGreen
                QColor("#8B0000"),       # Depth 4: DarkRed
                QColor("#00008B"),       # Depth 5: DarkBlue
                QColor("#4B0082"),       # Depth 6: Indigo
                QColor("#8B4513")        # Depth 7: SaddleBrown
            ]
            
            # Map depth to color index (Depth 2 -> Index 0)
            color_idx = (depth - 2) % len(text_colors)
            text_color = text_colors[color_idx]
            
            for i in range(self.columnCount()):
                item.setBackground(i, QBrush(bg_color))
                item.setForeground(i, QBrush(text_color))
            
            # Standard height
            item.setSizeHint(0, QSize(0, 20))

        # Data Mapping
        id_idx = col_map.get("ID")
        current_id = row_data[id_idx] if id_idx is not None else None
        
        # Cycle Check
        node_key = (table_name, current_id)
        if node_key in visited_ids:
            item.setText(1, f"ID: {current_id} (Cycle)")
            return item, 1
            
        new_visited = visited_ids.copy()
        new_visited.add(node_key)
        
        # Set Metadata on Column 0 (CRITICAL for restore_selection/find)
        if current_id is not None:
            item.setData(0, Qt.ItemDataRole.UserRole, {"table": table_name, "id": current_id})

        # Populate Columns
        for i, col_name in enumerate(self.display_columns):
            val = None
            
            # Normal map
            if col_name in col_map:
                val = row_data[col_map[col_name]]
            
            # Special Handling: Status Checkbox
            if col_name == "开关":
                # Checkbox logic
                is_checked = str(val) == '1' if val is not None else False
                item.setCheckState(i, Qt.CheckState.Checked if is_checked else Qt.CheckState.Unchecked)
                # Store metadata on Switch Column too (for on_item_changed)
                if current_id is not None and i != 0:
                    item.setData(i, Qt.ItemDataRole.UserRole, {"table": table_name, "id": current_id})
                continue # Text is usually empty for checkbox column, or we can set it.
                
            # Decryption
            if val is not None:
                if col_name == "主数据" and val:
                    decrypted = CryptoUtils.decrypt_v2(str(val))
                    val = decrypted if decrypted else val
            
            val_str = str(val) if val is not None else ""
            item.setText(i, val_str)
            
            # Highlight missing instructions in Trigger columns
            if col_name in ["无气触发", "有气触发"] and val_str:
                # Parse instructions
                is_invalid = False
                cmds = [x.strip() for x in val_str.split('*') if x.strip()]
                for cmd in cmds:
                    # Check if valid (exists and len > 0)
                    if cmd not in self.valid_instructions:
                        is_invalid = True
                        break
                
                if is_invalid:
                    item.setForeground(i, QBrush(QColor("red")))
            
        # Recursion (Children from '跳转')
        jump_idx = col_map.get("跳转")
        if jump_idx is not None:
            jump_val = row_data[jump_idx]
            if jump_val and isinstance(jump_val, str):
                child_ids = [x.strip() for x in jump_val.split(',') if x.strip()]
                for cid_str in child_ids:
                    try:
                        cid = int(cid_str)
                        child_row = tz_lookup.get(cid)
                    except ValueError:
                        child_row = tz_lookup.get(cid_str)
                        
                    if child_row:
                        child_item, child_count = self.create_item_recursive(child_row, tz_col_map, "tz", tz_lookup, tz_col_map, new_visited, depth=depth+1)
                        item.addChild(child_item)
                        total_items_created += child_count
                        
        return item, total_items_created

    def on_item_changed(self, item, column):
        # Handle Checkbox toggle
        # Check if this column is the "开关" column
        if self.display_columns[column] == "开关":
            data = item.data(column, Qt.ItemDataRole.UserRole)
            if data:
                table = data.get("table")
                row_id = data.get("id")
                state = item.checkState(column)
                new_val = 1 if state == Qt.CheckState.Checked else 0
                self.db_manager.update_switch(self.current_mode, table, row_id, new_val)
                logging.info(f"切换开关: 表={table}, ID={row_id}, 状态={new_val}")
                
                # Send UDP
                notifier.send_refresh_signal()

class InstructionTreeWidget(BaseTreeWidget):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.setup_columns(UIStrings.ZL_COLUMNS)
        
    def refresh(self, mode, select_target=None):
        # Save selection
        if select_target:
            saved_sel = select_target
        else:
            saved_sel = self.save_selection()
        
        self.current_mode = mode # Store mode
        self.blockSignals(True)
        self.clear()
        
        db_cols, rows = self.db_manager.get_table_info(mode, "zl")
        if not rows:
            self.blockSignals(False)
            return
            
        col_map = {name: i for i, name in enumerate(db_cols)}
        
        items = []
        for row in rows:
            item = QTreeWidgetItem()
            item.setSizeHint(0, QSize(0, 30)) # Set row height to 30
            
            # Store metadata for edit
            # ZL doesn't have "开关", so store in col 0 anyway
            id_idx = col_map.get("ID")
            if id_idx is not None:
                row_id = row[id_idx]
                item.setData(0, Qt.ItemDataRole.UserRole, {"table": "zl", "id": row_id})
            
            for i, col_name in enumerate(self.columns):
                val = None
                
                # Normal Map
                if col_name in col_map:
                    val = row[col_map[col_name]]
                    
                # Alias Map (主名称 -> 名称)
                if col_name == "主名称" and val is None:
                    idx = col_map.get("名称")
                    if idx is not None:
                        val = row[idx]
                        
                # Decryption (Instruction)
                if col_name == "奇趣指令" and val:
                    decrypted = CryptoUtils.decrypt_v1(str(val))
                    val = decrypted if decrypted else val
                    
                item.setText(i, str(val) if val is not None else "")
            
            items.append(item)
            
        self.addTopLevelItems(items)
        self.blockSignals(False)
        
        # Restore selection
        self.restore_selection(saved_sel)

class GameConfigWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        # Use QHBoxLayout for sidebar + content
        self.main_layout = QHBoxLayout(self)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(0)
        
        self.db_manager = DatabaseManager()
        self.current_mode = "97"
        
        # 1. Sidebar (Character List)
        self.sidebar_widget = QWidget()
        self.sidebar_layout = QVBoxLayout(self.sidebar_widget)
        self.sidebar_layout.setContentsMargins(0, 0, 5, 0)
        
        self.sidebar_layout.addWidget(QLabel("人物列表:"))
        
        # Search Box for Characters
        self.char_search_input = QLineEdit()
        self.char_search_input.setPlaceholderText("🔍 搜索人物...")
        self.char_search_input.textChanged.connect(self.filter_char_list)
        self.sidebar_layout.addWidget(self.char_search_input)
        
        self.char_list = QListWidget()
        self.char_list.setMaximumWidth(120)
        self.char_list.currentItemChanged.connect(self.on_char_changed)
        self.sidebar_layout.addWidget(self.char_list)
        
        # Refresh List Btn (Optional but good)
        # self.sidebar_layout.addWidget(QPushButton("刷新列表", clicked=self.refresh_char_list))
        
        self.main_layout.addWidget(self.sidebar_widget, 0)
        
        # 2. Toggle Button
        self.toggle_btn = QPushButton("<")
        self.toggle_btn.setFixedWidth(15)
        self.toggle_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.toggle_btn.clicked.connect(self.toggle_sidebar)
        self.toggle_btn.setStyleSheet("QPushButton { border: none; background-color: #ddd; } QPushButton:hover { background-color: #ccc; }")
        self.main_layout.addWidget(self.toggle_btn, 0)
        
        # 3. Right Content
        self.right_widget = QWidget()
        self.layout = QVBoxLayout(self.right_widget)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        # Tabs
        self.tabs = QTabWidget()
        self.logic_tree = LogicTreeWidget(self.db_manager)
        self.inst_tree = InstructionTreeWidget(self.db_manager)
        
        self.tabs.addTab(self.logic_tree, UIStrings.TAB_LOGIC)
        self.tabs.addTab(self.inst_tree, UIStrings.TAB_INSTRUCTION)
        
        self.layout.addWidget(self.tabs)
        
        self.main_layout.addWidget(self.right_widget, 1)
        
        # Initial Load (will be triggered by MainWindow after setting up toolbar)
        # self.refresh_char_list() 
            
    def toggle_sidebar(self):
        if self.sidebar_widget.isVisible():
            self.sidebar_widget.hide()
            self.toggle_btn.setText(">")
        else:
            self.sidebar_widget.show()
            self.toggle_btn.setText("<")
            
    def refresh_char_list(self):
        self.char_list.blockSignals(True)
        self.char_list.clear()
        self.char_files = self.db_manager.scan_db_files(self.current_mode)
        self.char_list.addItems(self.char_files)
        self.char_list.blockSignals(False)
        
        # Re-apply filter if any
        if hasattr(self, 'char_search_input') and self.char_search_input.text():
            self.filter_char_list(self.char_search_input.text())
        
        if self.char_list.count() > 0:
            # Check visible items first?
            # Or just select first
            self.char_list.setCurrentRow(0) # This triggers currentItemChanged
        else:
            # Clear trees if no chars
            self.logic_tree.clear()
            self.inst_tree.clear()

    def filter_char_list(self, text):
        for i in range(self.char_list.count()):
            item = self.char_list.item(i)
            if text.lower() in item.text().lower():
                item.setHidden(False)
            else:
                item.setHidden(True)
        
    def on_char_changed(self, current, previous):
        if not current:
            return
        
        char_name = current.text()
        self.db_manager.set_character(char_name)
        
        # Auto-repair hierarchy (Levels) on character switch
        self.db_manager.repair_hierarchy(self.current_mode)
        
        # Auto-repair missing fields
        self.db_manager.repair_missing_fields(self.current_mode)
        
        self.refresh_all()
        
    def on_mode_changed(self, text):
        self.current_mode = text
        self.refresh_char_list() # Refresh list based on new mode, then refresh trees
        
    def refresh_all(self):
        start_time = time.time()
        self.logic_tree.refresh(self.current_mode)
        self.inst_tree.refresh(self.current_mode)
        elapsed = (time.time() - start_time) * 1000
        
        if self.parent() and hasattr(self.parent(), "update_status"):
             # Calculate actual count
             logic_count = 0
             for i in range(self.logic_tree.topLevelItemCount()):
                 logic_count += self.logic_tree.topLevelItem(i).childCount()
             
             inst_count = self.inst_tree.topLevelItemCount()
             total_count = logic_count + inst_count
             
             self.parent().update_status(UIStrings.STATUS_LOADED.format(count=total_count, time=elapsed))
    
    def select_character(self, char_name):
        """Programmatically select a character"""
        # Find item with text == char_name
        # Assuming exact match or contains? Log name "八神" vs List "八神" (or "八神.db" stripped?)
        # List items are populated from `scan_db_files` which strips .db
        # So it should be exact match.
        
        items = self.char_list.findItems(char_name, Qt.MatchFlag.MatchExactly)
        if items:
            self.char_list.setCurrentItem(items[0])
            return True
        return False
        
    def navigate_to_id(self, row_id):
        # Try finding in logic tree first
        found = self.logic_tree.select_by_id(row_id)
        if found:
            self.tabs.setCurrentWidget(self.logic_tree)
            return True
        
        # Try instruction tree
        found = self.inst_tree.select_by_id(row_id)
        if found:
            self.tabs.setCurrentWidget(self.inst_tree)
            return True
            
        return False

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(UIStrings.WINDOW_TITLE)
        self.resize(1200, 800)
        self.setMinimumSize(800, 600)
        
        # Load Config
        self.config_file = "app_config.json"
        self.settings = self.load_settings()
        
        # Apply Theme (Default to Dark if not set)
        current_theme = self.settings.get("theme", "墨韵 (Dark)")
        # Backward compatibility check
        if current_theme == "Dark": current_theme = "墨韵 (Dark)"
        
        self.apply_theme(current_theme)
        
        self.status_label = QLabel(UIStrings.STATUS_READY)
        self.statusBar().addWidget(self.status_label)
        
        # --- Central Widget (Config Editor) ---
        self.config_widget = GameConfigWidget(self)
        self.setCentralWidget(self.config_widget)
        
        # --- Dock Widget (Log Monitor) ---
        self.log_dock = QDockWidget("运行日志", self)
        self.log_dock.setAllowedAreas(Qt.DockWidgetArea.BottomDockWidgetArea | Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        self.log_widget = LogMonitorWidget(self)
        self.log_widget.navigation_requested.connect(self.on_log_navigation) # Connect signal
        self.log_dock.setWidget(self.log_widget)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.log_dock)
        
        # Set default size/position?
        # Note: resizeDocks works only for docks in the same area.
        # But we can try to set a preferred size on the widget.
        self.log_widget.setMinimumWidth(350)
        
        # --- Toolbar (Setup after Dock because it references dock action) ---
        self.setup_toolbar()
        
        # --- UDP Receiver Thread ---
        self.udp_thread = UdpReceiverThread(port=23334)
        self.udp_thread.message_received.connect(self.log_widget.append_udp_log)
        self.udp_thread.start()
        
        # Trigger initial load after setup
        self.config_widget.refresh_char_list()

    def setup_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        
        # Mode Selection
        toolbar.addWidget(QLabel(f" {UIStrings.MODE_LABEL} "))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["97", "98", "02"])
        self.mode_combo.currentTextChanged.connect(self.on_mode_changed)
        toolbar.addWidget(self.mode_combo)
        
        toolbar.addSeparator()
        
        # Actions can be added here (Refresh, Save, etc.)
        refresh_action = QAction("刷新", self)
        refresh_action.triggered.connect(self.on_refresh_triggered)
        toolbar.addAction(refresh_action)
        
        # View Toggle for Log
        toolbar.addSeparator()
        self.toggle_log_action = self.log_dock.toggleViewAction()
        self.toggle_log_action.setText("显示/隐藏日志")
        toolbar.addAction(self.toggle_log_action)
        
        toolbar.addSeparator()
        
        # Theme Selection
        toolbar.addWidget(QLabel(" 主题: "))
        self.theme_combo = QComboBox()
        # Get themes from UIStrings and sort them (optional)
        theme_names = list(UIStrings.THEMES.keys())
        self.theme_combo.addItems(theme_names)
        
        # Set current selection based on loaded settings
        # Default to "墨韵 (Dark)" if "Dark" or None
        current_theme = self.settings.get("theme", "墨韵 (Dark)")
        # If saved theme is old key (e.g. "Dark"), try to map it or just default
        if current_theme not in theme_names:
            # Map old keys to new Chinese keys
            mapping = {
                "Dark": "墨韵 (Dark)",
                "Light": "素雅 (Light)",
                "Dracula": "紫禁 (Dracula)",
                "Solarized Dark": "青花 (Solarized Dark)",
                "Solarized Light": "宣纸 (Solarized Light)",
                "Forest": "竹林 (Forest)",
                "Ocean": "沧海 (Ocean)"
            }
            current_theme = mapping.get(current_theme, "墨韵 (Dark)")
            
        self.theme_combo.setCurrentText(current_theme)
        self.theme_combo.currentTextChanged.connect(self.on_theme_changed)
        toolbar.addWidget(self.theme_combo)
        
        toolbar.addSeparator()
        
        # Global Search
        toolbar.addWidget(QLabel(" 🔍 "))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("全局搜索 (ID/数据/指令名)")
        self.search_input.setFixedWidth(200)
        self.search_input.returnPressed.connect(self.perform_global_search)
        toolbar.addWidget(self.search_input)
        
        search_btn = QPushButton("搜索")
        search_btn.clicked.connect(self.perform_global_search)
        toolbar.addWidget(search_btn)

    def perform_global_search(self):
        term = self.search_input.text().strip()
        if not term:
            return
            
        if hasattr(self, 'config_widget') and hasattr(self.config_widget, 'db_manager'):
            # Get current mode
            mode = self.config_widget.current_mode
            results = self.config_widget.db_manager.search_data(mode, term)
            
            self.show_search_results(results, term)

    def show_search_results(self, results, term):
        if not results:
            QMessageBox.information(self, "搜索结果", f"未找到: {term}")
            return
            
        dialog = QDialog(self)
        dialog.setWindowTitle(f"搜索结果: {term} ({len(results)} 条)")
        dialog.resize(600, 400)
        
        layout = QVBoxLayout(dialog)
        
        table = QTableWidget()
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels(["ID", "名称", "匹配字段", "匹配内容"])
        table.setRowCount(len(results))
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        for i, res in enumerate(results):
            table.setItem(i, 0, QTableWidgetItem(str(res['id'])))
            table.setItem(i, 1, QTableWidgetItem(str(res['name'])))
            table.setItem(i, 2, QTableWidgetItem(str(res['field'])))
            table.setItem(i, 3, QTableWidgetItem(str(res['value'])))
            
        layout.addWidget(table)
        
        def on_double_click(item):
            row = item.row()
            target_id = results[row]['id']
            # Navigate
            self.config_widget.navigate_to_id(target_id)
            dialog.accept()
            
        table.itemDoubleClicked.connect(on_double_click)
        
        dialog.exec()

    def load_settings(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logging.error(f"Failed to load settings: {e}")
        return {}

    def save_settings(self):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            logging.error(f"Failed to save settings: {e}")

    def apply_theme(self, theme_name):
        style = UIStrings.THEMES.get(theme_name)
        if style:
            # Special handling for Anime theme background
            if "Anime" in theme_name:
                bg_path = "anime_bg.png"
                if os.path.exists(bg_path):
                    # Replace relative path with absolute or use standard QSS url format
                    # Windows paths need forward slashes for QSS
                    abs_path = os.path.abspath(bg_path).replace("\\", "/")
                    style = style.replace("background-color: #222222;", f"background-image: url({abs_path}); background-position: center; background-repeat: no-repeat;")
            
            self.setStyleSheet(style)
            self.settings["theme"] = theme_name
            self.save_settings()

    def on_theme_changed(self, text):
        self.apply_theme(text)

    def on_mode_changed(self, text):
        # Relay to config widget
        if hasattr(self, 'config_widget'):
            self.config_widget.on_mode_changed(text)

    def on_refresh_triggered(self):
        if hasattr(self, 'config_widget'):
            self.config_widget.refresh_all()

    def update_status(self, message):
        self.status_label.setText(message)
    
    def on_log_navigation(self, row_id, char_name):
        # 1. Ensure Log Dock is visible (optional)
        self.log_dock.show()
        self.log_dock.raise_()
        
        # 1.5 Switch Character if needed
        if char_name:
            current_item = self.config_widget.char_list.currentItem()
            current_char = current_item.text() if current_item else ""
            
            if current_char != char_name:
                logging.info(f"日志跳转: 切换人物 {current_char} -> {char_name}")
                found_char = self.config_widget.select_character(char_name)
                if not found_char:
                     self.update_status(f"未找到人物: {char_name}")
        
        # 2. Navigate in Config Widget
        found = self.config_widget.navigate_to_id(row_id)
        
        if found:
            self.update_status(f"跳转至 {char_name} ID={row_id}")
        else:
            self.update_status(f"未找到 ID={row_id}")
            QMessageBox.warning(self, "跳转失败", f"在 {char_name or '当前人物'} 中未找到 ID: {row_id}")
        
    def closeEvent(self, event):
        # Stop threads gracefully
        if hasattr(self, 'udp_thread'):
            self.udp_thread.stop()
        super().closeEvent(event)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
