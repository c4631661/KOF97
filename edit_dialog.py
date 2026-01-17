import re
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLineEdit, 
                             QDialogButtonBox, QScrollArea, QWidget, QMessageBox,
                             QCheckBox, QTextEdit, QLabel, QHBoxLayout, QTabWidget,
                             QGridLayout, QComboBox, QPushButton)
from PyQt6.QtCore import Qt
from crypto_utils import CryptoUtils
from ui_resources import UIStrings 
from smart_editor import SmartDataEditor
from udp_utils import notifier

NOVICE_MODE_PARAMETERS = [
    "行号", "ID", "指令行号", "距离", "距离1", "距离2","逆向",
    "我方人物", "敌方人物", "我方动作", "敌方动作", "我方三动", "敌方三动", 
    "我方三帧", "敌方三帧", "我方蹲姿", "敌方蹲姿", "我方跳向", "敌方跳向", 
    "我方被打", "敌方被打", "我方画面", "敌方画面",  "我方X", 
    "敌方X", "我方Y", "敌方Y", "我方Y1", "敌方Y1", "我方动帧", "敌方动帧", 
    "我方画帧", "敌方画帧", "我方真距", "敌方真距", "我方收招时间", "敌方收招时间", 
    "我方不能出招", "敌方不能出招", "我方被防", "敌方被防", "我方实时方向", 
    "敌方实时方向", "我方曝气", "敌方曝气", "我方在角落", "敌方在角落", 
    "我方实时按键", "敌方实时按键", "我方连击数", "敌方连击数", "我方血量", 
    "敌方血量", "我方能量", "敌方能量", "我方晕值", "敌方晕值", "我方状态", 
    "敌方状态", "我方跳类型", 
    "敌方跳类型",  "我方AB收招", "敌方AB收招", "我方气槽值", 
    "敌方气槽值", "我方人物面向", "敌方人物面向", "我方下蓄力", "我方后蓄力", 
    "我方晕时间", "敌方晕时间", "我方猴子扎数", 
    "我方按键", "敌方按键",  "我方残留", "敌方残留", 
]

class ParamUnitWidget(QWidget):
    """
    A single parameter unit: [Label] [Operator] [Value]
    """
    def __init__(self, param_name, parent=None):
        super().__init__(parent)
        self.param_name = param_name
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(2) # Tighter spacing
        self.setFixedHeight(24) # Reduce height (compact row)
        
        # Determine Display Name and Color
        display_name = param_name
        color_style = "color: #CCCCCC;" # Default greyish
        
        if param_name.startswith("我方"):
            color_style = "color: #4CAF50; font-weight: bold;" # Green
            if len(display_name) > 4:
                display_name = display_name.replace("我方", "我")
            
        elif param_name.startswith("敌方"):
            color_style = "color: #FF5252; font-weight: bold;" # Red
            if len(display_name) > 4:
                display_name = display_name.replace("敌方", "敌")
        
        # Hard truncate if still too long
        if len(display_name) > 4:
             display_name = display_name[:4]
        
        # Label
        self.lbl = QLabel(display_name)
        self.lbl.setToolTip(param_name) # Show full name on hover
        self.lbl.setFixedWidth(60) # Reduced width (was 80)
        self.lbl.setStyleSheet(color_style)
        self.layout.addWidget(self.lbl)
        
        # Operator
        self.op_combo = QComboBox()
        self.op_combo.addItems(UIStrings.DATA_OPERATORS)
        self.op_combo.setFixedWidth(50) # Increased width
        self.layout.addWidget(self.op_combo)
        
        # Value
        self.val_edit = QLineEdit()
        self.val_edit.setPlaceholderText("") # Remove placeholder to save space
        self.val_edit.setFixedWidth(50) # Reduced width (was 60)
        self.layout.addWidget(self.val_edit)
        
        # Connect signals
        self.op_combo.currentTextChanged.connect(self.on_changed)
        self.val_edit.textChanged.connect(self.on_val_changed)
        
        # Callback placeholder
        self.on_update = None
        
    def on_changed(self):
        if self.on_update:
            self.on_update()
            
    def on_val_changed(self, text):
        # Auto-detect operator in text
        found_op = None
        # Sort operators by length desc to match longer ops first (e.g. <= before <)
        ops = sorted(UIStrings.DATA_OPERATORS, key=len, reverse=True)
        
        for op in ops:
            if op in text:
                found_op = op
                break
        
        if found_op:
            # Update combo
            self.op_combo.setCurrentText(found_op)
            
            # Remove operator from text
            new_text = text.replace(found_op, "")
            self.val_edit.blockSignals(True)
            self.val_edit.setText(new_text)
            self.val_edit.blockSignals(False)
            
        # Highlight logic on manual input
        val = self.val_edit.text()
        if val and val.strip():
             self.val_edit.setStyleSheet("background-color: #FFF9C4; font-weight: bold;")
        else:
             self.val_edit.setStyleSheet("")

        if self.on_update:
            self.on_update()
            
    def get_expression(self):
        # Only return expression if value is not empty
        val = self.val_edit.text().strip()
        if not val:
            return None 
            
        op = self.op_combo.currentText()
        return f"{self.param_name}{op}{val}"
        
    def set_expression(self, op, val):
        self.op_combo.setCurrentText(op)
        self.val_edit.setText(val)
        
        # Highlight if value is not empty
        if val and val.strip():
            self.val_edit.setStyleSheet("background-color: #FFF9C4; font-weight: bold;") # Light yellow
        else:
             self.val_edit.setStyleSheet("")
        
    def reset(self):
        self.val_edit.clear()
        self.val_edit.setStyleSheet("") # Clear highlight
        self.op_combo.setCurrentIndex(0)

class VisualLogicEditor(QWidget):
    """
    Grid of ParamUnitWidgets
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        # Grid Area
        grid_widget = QWidget()
        self.grid = QGridLayout(grid_widget)
        self.grid.setHorizontalSpacing(10)
        self.grid.setVerticalSpacing(2) # Tighter vertical spacing
        
        self.units = {} # param_name -> ParamUnitWidget
        self.extra_parts = [] # To store parameters not in Novice Mode
        
        # Populate Grid
        cols = 4
        params = NOVICE_MODE_PARAMETERS
        
        # Calculate rows needed
        import math
        total_items = len(params)
        rows = math.ceil(total_items / cols)
        
        for i, param in enumerate(params):
            unit = ParamUnitWidget(param)
            self.units[param] = unit
            
            # Vertical filling logic
            # i = 0 -> col=0, row=0
            # i = 1 -> col=0, row=1
            # ...
            # i = rows -> col=1, row=0
            
            col = i // rows
            row = i % rows
            
            self.grid.addWidget(unit, row, col)
            
        self.layout.addWidget(grid_widget)
        
        self.is_updating = False
        
    def parse_string(self, text):
        """Parse string and update UI"""
        self.is_updating = True
        self.extra_parts = [] # Reset extras
        
        # Reset all
        for unit in self.units.values():
            unit.reset()
            
        if not text:
            self.is_updating = False
            return
            
        # Split by comma
        parts = [p.strip() for p in text.split(',') if p.strip()]
        
        for part in parts:
            # Find operator
            # Sort operators by length desc to match "<=" before "<"
            ops = sorted(UIStrings.DATA_OPERATORS, key=len, reverse=True)
            matched_op = None
            
            for op in ops:
                if op in part:
                    matched_op = op
                    break
            
            if matched_op:
                try:
                    name, val = part.split(matched_op, 1)
                    name = name.strip()
                    val = val.strip()
                    
                    if name in self.units:
                        self.units[name].set_expression(matched_op, val)
                    else:
                        # Try base name match for brackets
                        base_match = re.match(r'([^(]+)', name)
                        if base_match:
                            base = base_match.group(1)
                            if base in self.units:
                                self.extra_parts.append(part)
                            else:
                                self.extra_parts.append(part)
                        else:
                            self.extra_parts.append(part)
                except:
                    self.extra_parts.append(part)
            else:
                self.extra_parts.append(part)
                
        self.is_updating = False

    def get_string(self):
        """Build string from UI"""
        parts = []
        
        for param in NOVICE_MODE_PARAMETERS:
            if param in self.units:
                expr = self.units[param].get_expression()
                if expr:
                    parts.append(expr)
        
        # Append extras
        parts.extend(self.extra_parts)
                    
        return ",".join(parts)

# Global singleton instance for NoviceModeDialog
_novice_mode_instance = None

def show_novice_mode(parent=None):
    global _novice_mode_instance
    if _novice_mode_instance is None:
        _novice_mode_instance = NoviceModeDialog(None) # Always top-level
    
    _novice_mode_instance.show()
    _novice_mode_instance.activateWindow()
    # Bring to front
    _novice_mode_instance.raise_()
    return _novice_mode_instance

class NoviceModeDialog(QDialog):
    def __init__(self, parent=None):
        # Use Tool window type to act like a floating palette/IME
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowTitle("新手模式 - 可视化逻辑")
        self.resize(600, 400)
        
        self.target_editor = None
        
        layout = QVBoxLayout(self)
        
        # Editor
        self.editor = VisualLogicEditor()
        layout.addWidget(self.editor)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        self.fill_btn = QPushButton("填入数据")
        self.fill_btn.setFixedHeight(40)
        self.fill_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; font-size: 14px;")
        self.fill_btn.clicked.connect(self.fill_data)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.fill_btn)
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
    def set_target_editor(self, editor):
        self.target_editor = editor
        # Ensure we connect text changed signal to auto-refresh
        try:
            # Check if already connected to avoid multiple connections?
            # PyQt signal disconnect throws if not connected, so try-except is standard pattern
            # But here we are connecting a new editor.
            # We should probably disconnect the old one if any?
            pass
        except: pass
        
        # Connect new editor's textChanged to our parser
        # Note: We need to be careful about loops (parser updates editor -> editor updates parser)
        # VisualLogicEditor.is_updating flag handles the UI->Text loop.
        # But for Text->UI, we need to handle it.
        # Let's just do initial refresh. Continuous sync might be annoying if typing partial text.
        # User said: "Open project edit... automatically map".
        # So initial sync is key.
        self.refresh_from_target()
        
        # Optional: Auto-sync when target text changes (if user types manually)
        # self.target_editor.textChanged.connect(self.refresh_from_target)
        
    def fill_data(self):
        if not self.target_editor:
            QMessageBox.warning(self, "错误", "未关联编辑窗口，请重新打开编辑窗口。")
            return
            
        try:
            # Check if editor is still valid (C++ object might be deleted)
            if not self.target_editor.isVisible(): # Simple check, might throw if deleted
                pass
        except RuntimeError:
             QMessageBox.warning(self, "错误", "目标窗口已关闭。")
             self.target_editor = None
             return

        text = self.editor.get_string()
        self.target_editor.setText(text)
        
    def refresh_from_target(self):
        if self.target_editor:
             try:
                self.editor.parse_string(self.target_editor.text())
             except RuntimeError:
                self.target_editor = None

class InstructionEditor(QWidget):
    def __init__(self, db_manager, mode, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.mode = mode
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 5, 0, 5)
        
        self.tabs = QTabWidget()
        self.layout.addWidget(self.tabs)
        
        self.editors = {} # name -> text_edit
        
    def load_instructions(self, trigger_text):
        # Initial load can just use sync logic with empty current state
        self.sync_instructions(trigger_text)
            
    def sync_instructions(self, trigger_text):
        if trigger_text is None:
            trigger_text = ""
            
        # Parse trigger text: "Cmd1*Cmd2*Cmd3"
        new_cmds = [x.strip() for x in trigger_text.split('*') if x.strip()]
        
        # 1. Identify removals
        current_cmds = list(self.editors.keys())
        for cmd in current_cmds:
            if cmd not in new_cmds:
                # Remove tab
                editor = self.editors[cmd]
                idx = self.tabs.indexOf(editor)
                if idx != -1:
                    self.tabs.removeTab(idx)
                del self.editors[cmd]
                
        # 2. Identify additions
        for cmd in new_cmds:
            if cmd not in self.editors:
                # New command, fetch and add
                enc_content = self.db_manager.get_instruction_data(self.mode, cmd)
                content = ""
                if enc_content:
                    dec = CryptoUtils.decrypt_v1(str(enc_content))
                    content = dec if dec else str(enc_content)
                
                # Normalize newlines for editor
                normalized_content = content.replace('\r\n', '\n').replace('\r', '\n')
                
                editor = QTextEdit()
                editor.setPlainText(normalized_content)
                editor.setPlaceholderText(f"指令 [{cmd}] 的内容...")
                
                self.tabs.addTab(editor, cmd)
                self.editors[cmd] = editor
        
    def get_data(self):
        """Returns dict {cmd_name: content}"""
        data = {}
        for cmd, editor in self.editors.items():
            data[cmd] = editor.toPlainText()
        return data

class EditDialog(QDialog):
    def __init__(self, parent, db_manager, mode, table_name, row_id):
        super().__init__(parent)
        self.setWindowTitle(f"编辑 - {table_name} (ID: {row_id})")
        self.resize(800, 800) # Increased size
        
        self.db_manager = db_manager
        self.mode = mode
        self.table_name = table_name
        self.row_id = row_id
        
        # 1. Fetch Data
        self.original_data = self.db_manager.get_row_by_id(mode, table_name, row_id)
        if not self.original_data:
            QMessageBox.critical(self, "错误", "无法获取数据")
            self.reject()
            return
            
        self.fields = {} # Map col_name -> widget
        self.inst_editors = {} # Map col_name (trigger) -> InstructionEditor
        self.setup_ui()
        
        # Auto-link to Novice Mode if open
        global _novice_mode_instance
        if _novice_mode_instance and _novice_mode_instance.isVisible():
             if "主数据" in self.fields:
                 w = self.get_main_data_editor()
                 if w:
                    _novice_mode_instance.set_target_editor(w)

    def showEvent(self, event):
        super().showEvent(event)
        # Register with Novice Mode when shown
        global _novice_mode_instance
        if _novice_mode_instance:
             w = self.get_main_data_editor()
             if w:
                 _novice_mode_instance.set_target_editor(w)

    def get_main_data_editor(self):
        if "主数据" not in self.fields:
            return None
            
        w = self.fields["主数据"]
        return w
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Scroll Area for many fields
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        form_layout = QFormLayout(container)
        form_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        
        # Get whitelist for current table
        whitelist = UIStrings.EDIT_COLUMNS.get(self.table_name)
        
        if whitelist:
            sorted_keys = [col for col in whitelist if col in self.original_data]
        else:
            sorted_keys = list(self.original_data.keys())
            if "ID" in sorted_keys:
                sorted_keys.remove("ID")
                sorted_keys.insert(0, "ID")
        
        handled_keys = set()
        
        for col in sorted_keys:
            if col in handled_keys:
                continue
                
            val = self.original_data[col]
            label_text = UIStrings.HEADERS.get(col, col)
            
            # Helper to create widget based on col type/name
            def create_widget(c, v):
                w = None
                if c == "ID":
                    w = QLineEdit(str(v))
                    w.setReadOnly(True)
                    w.setStyleSheet("background-color: #f0f0f0;")
                elif c == "开关":
                    w = QCheckBox("启用")
                    w.setChecked(str(v) == '1')
                elif c == "主数据":
                    w = SmartDataEditor()
                    w.setMaximumHeight(100)
                    if v:
                        dec = CryptoUtils.decrypt_v2(str(v))
                        w.setText(dec if dec else str(v))
                    else:
                        w.setText("")
                        
                    # --- New Independent Window Mode ---
                    container_widget = QWidget()
                    vbox = QVBoxLayout(container_widget)
                    vbox.setContentsMargins(0, 0, 0, 0)
                    
                    # Original Editor
                    vbox.addWidget(w)
                    
                    # Button to Open Novice Mode
                    novice_btn = QPushButton("打开新手模式 (独立窗口)")
                    novice_btn.setStyleSheet("background-color: #E0E0E0; padding: 5px;")
                    novice_btn.clicked.connect(lambda checked, ed=w: self.open_novice_mode(ed))
                    vbox.addWidget(novice_btn)
                    
                    # Store the actual editor widget in fields map, NOT the container
                    self.fields[c] = w 
                    
                    # Update w to point to container for adding to form layout
                    w = container_widget

                elif c in ["奇趣指令", "游聚指令"]:
                    w = QTextEdit()
                    w.setMaximumHeight(80)
                    if v:
                        dec = CryptoUtils.decrypt_v1(str(v))
                        raw = dec if dec else str(v)
                        # Normalize for display
                        normalized = raw.replace('\r\n', '\n').replace('\r', '\n')
                        w.setText(normalized)
                    else:
                        w.setText("")
                else:
                    w = QLineEdit(str(v) if v is not None else "")
                return w

            # Check for merged rows (Trigger + Param)
            merged = False
            if col in ["无气触发", "有气触发"]:
                # Determine counterpart
                param_col = col.replace("触发", "触参") # e.g. 无气触参
                if param_col in sorted_keys:
                    # Create VBox for this block
                    block_vbox = QVBoxLayout()
                    
                    # 1. HBox for Trigger + Param
                    hbox = QHBoxLayout()
                    
                    trigger_widget = create_widget(col, val)
                    self.fields[col] = trigger_widget
                    
                    param_val = self.original_data[param_col]
                    param_widget = create_widget(param_col, param_val)
                    param_widget.setFixedWidth(60) 
                    self.fields[param_col] = param_widget
                    
                    hbox.addWidget(trigger_widget)
                    hbox.addWidget(QLabel(UIStrings.HEADERS.get(param_col, param_col)))
                    hbox.addWidget(param_widget)
                    
                    block_vbox.addLayout(hbox)
                    
                    # 2. Instruction Editor (Tabs)
                    # Show instruction content for the trigger(s)
                    inst_editor = InstructionEditor(self.db_manager, self.mode)
                    inst_editor.load_instructions(str(val) if val else "")
                    inst_editor.setMinimumHeight(150)
                    
                    # Connect change signal to sync tabs
                    trigger_widget.textChanged.connect(lambda t, ie=inst_editor: ie.sync_instructions(t))
                    
                    block_vbox.addWidget(inst_editor)
                    self.inst_editors[col] = inst_editor
                    
                    # Add to Form
                    # We need a wrapper widget for VBox
                    wrapper = QWidget()
                    wrapper.setLayout(block_vbox)
                    form_layout.addRow(label_text, wrapper)
                    
                    handled_keys.add(col)
                    handled_keys.add(param_col)
                    merged = True
            
            if not merged:
                # Standard Field
                widget = create_widget(col, val)
                
                if col != "主数据":
                     self.fields[col] = widget
                     
                form_layout.addRow(label_text, widget)
                handled_keys.add(col)
            
        scroll.setWidget(container)
        layout.addWidget(scroll)
        
        # Buttons
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.validate_and_save)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)

    def open_novice_mode(self, editor):
        show_novice_mode().set_target_editor(editor)
        
    def validate_and_save(self):
        # Implementation of Split Phase:
        raw_values = {}
        new_data = {}
        
        for col, widget in self.fields.items():
            if col == "ID": continue
            if isinstance(widget, QCheckBox):
                raw_values[col] = '1' if widget.isChecked() else '0'
            elif isinstance(widget, SmartDataEditor):
                is_valid, result = widget.get_validated_text()
                if not is_valid:
                    QMessageBox.warning(self, "格式错误", f"主数据格式有误：\n{result}")
                    return
                raw_values[col] = result
            elif isinstance(widget, QTextEdit):
                raw_values[col] = widget.toPlainText()
            elif isinstance(widget, QLineEdit):
                raw_values[col] = widget.text()
            elif hasattr(widget, 'text'):
                raw_values[col] = str(widget.text())
            else:
                raw_values[col] = ""

        # Auto-Repair Logic on raw_values
        if "启动键" in raw_values and "主数据" in raw_values:
            start_key = raw_values["启动键"].upper().strip()
            if len(start_key) == 1 and start_key.isalpha():
                key_code = ord(start_key)
                main_text = raw_values["主数据"]
                
                pattern = r'按键状态(\((\d+)\))?>(\d+)'
                
                def replace_callback(match):
                    return f"按键状态({key_code})>0"
                
                if "按键状态" in main_text:
                    # Update existing
                    new_main_text = re.sub(pattern, replace_callback, main_text)
                    raw_values["主数据"] = new_main_text
                else:
                    # Append
                    if main_text:
                        raw_values["主数据"] = f"{main_text},按键状态({key_code})>0"
                    else:
                        raw_values["主数据"] = f"按键状态({key_code})>0"

        # Auto-Remove "真" from Main Data
        if "主数据" in raw_values:
            main_text = raw_values["主数据"]
            if "真" in main_text:
                parts = [p.strip() for p in main_text.split(',') if p.strip()]
                filtered_parts = [p for p in parts if p != "真"]
                raw_values["主数据"] = ",".join(filtered_parts)

        # Encrypt and Build new_data
        for col, val in raw_values.items():
            if col == "主数据" and val:
                val = CryptoUtils.encrypt_v2(val)
            elif col in ["奇趣指令", "游聚指令"] and val:
                if '\r\n' not in val:
                    val = val.replace('\n', '\r\n')
                val = CryptoUtils.encrypt_v1(val)
            new_data[col] = val
            
        # 1. Save Row Data
        success = self.db_manager.update_row_data(self.mode, self.table_name, self.row_id, new_data)
        
        # 2. Save Instructions
        inst_success = True
        for col, editor in self.inst_editors.items():
            inst_data = editor.get_data()
            for cmd, content in inst_data.items():
                if content: 
                    # Also normalize instructions editor content
                    if '\r\n' not in content:
                        content = content.replace('\n', '\r\n')
                    enc_content = CryptoUtils.encrypt_v1(content)
                    if not self.db_manager.upsert_instruction(self.mode, cmd, enc_content):
                        inst_success = False
                        
        if success and inst_success:
            # Send UDP notification
            notifier.send_refresh_signal()
            
            QMessageBox.information(self, "成功", "保存成功")
            self.accept()
        else:
            QMessageBox.critical(self, "错误", "保存部分或全部失败")
            
    def closeEvent(self, event):
        super().closeEvent(event)
