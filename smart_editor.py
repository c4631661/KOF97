from PyQt6.QtWidgets import QTextEdit, QCompleter
from PyQt6.QtCore import Qt, QStringListModel, QSortFilterProxyModel
from PyQt6.QtGui import QTextCursor, QKeyEvent
import re
from ui_resources import UIStrings
from pypinyin import lazy_pinyin

class PinyinFilterModel(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.filter_pattern = ""
        
    def setFilterPattern(self, pattern):
        self.filter_pattern = pattern
        self.invalidateFilter()
        
    def filterAcceptsRow(self, source_row, source_parent):
        index = self.sourceModel().index(source_row, 0, source_parent)
        text = self.sourceModel().data(index, Qt.ItemDataRole.DisplayRole)
        
        pattern = self.filter_pattern
        if not pattern:
            return True
            
        # 1. Direct match
        if pattern.lower() in text.lower():
            return True
            
        # 2. Pinyin First Letter Match
        try:
            pinyin_list = lazy_pinyin(text)
            initials = "".join([p[0] for p in pinyin_list if p])
            if pattern.lower() in initials.lower():
                return True
        except:
            pass
            
        return False

class SmartDataEditor(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setPlaceholderText("输入参数，例如：我方动作≠3/7,敌方Y>1")
        
        # Models
        self.param_model = QStringListModel(UIStrings.DATA_PARAMETERS, self)
        self.operator_model = QStringListModel(UIStrings.DATA_OPERATORS, self)
        
        # Proxy Filter
        self.proxy_model = PinyinFilterModel(self)
        self.proxy_model.setSourceModel(self.param_model) # Default to params
        
        self.completer = QCompleter(self)
        self.completer.setModel(self.proxy_model)
        self.completer.setWidget(self)
        # Use UnfilteredPopupCompletion to show all items in the (already filtered) proxy model
        self.completer.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.activated.connect(self.insert_completion)
        
    def text(self):
        """Compatibility method for QLineEdit interface."""
        return self.toPlainText()
    def switch_model(self, model_type):
        if model_type == 'param':
            self.proxy_model.setSourceModel(self.param_model)
        else:
            self.proxy_model.setSourceModel(self.operator_model)
            
    def insert_completion(self, completion):
        tc = self.textCursor()
        prefix = self.textUnderCursor()
        
        # Move left by prefix length and replace with completion
        tc.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, len(prefix))
        tc.insertText(completion)
        self.setTextCursor(tc)
        
        # Post-insertion logic
        if completion in UIStrings.DATA_PARAMETERS:
            # Just inserted a parameter, switch to operators and popup
            self.switch_model('operator')
            self.proxy_model.setFilterPattern("") # Clear filter to show all ops
            
            # Use a slight delay or force update to ensure prefix logic doesn't hide everything
            # Since we just inserted a full parameter, prefix will be that parameter.
            # But operators don't match that prefix. 
            # We need to tell the completer that the NEW prefix for the NEXT completion is empty.
            self.completer.setCompletionPrefix("") 
            
            # Force popup
            cr = self.cursorRect()
            cr.setWidth(self.completer.popup().sizeHintForColumn(0) + self.completer.popup().verticalScrollBar().sizeHint().width())
            self.completer.complete(cr)
            
        elif completion in UIStrings.DATA_OPERATORS:
            # Just inserted an operator, next is value (no autocomplete)
            self.completer.popup().hide()
            self.switch_model('param') # Reset to param for next time
            self.completer.setCompletionPrefix("")
            
    def textUnderCursor(self):
        tc = self.textCursor()
        # If showing operators, we don't want to select the preceding word (parameter) as prefix
        # We want empty prefix unless user typed part of operator
        
        # Check current model
        if self.proxy_model.sourceModel() == self.operator_model:
            # We are expecting an operator. 
            # If cursor is right after a parameter (no space), textUnderCursor will return the parameter!
            # We must detect this.
            
            # Get char before cursor
            pos = tc.position()
            if pos > 0:
                char_before = self.toPlainText()[pos-1]
                # If char before is not operator part, and we are in operator mode,
                # it means we just finished typing param. Prefix should be empty or just what we typed for op.
                
                # Actually, standard WordUnderCursor logic is:
                # "Param|" -> returns "Param"
                # We want ""
                
                # Check if the word under cursor is a valid Parameter
                tc.select(QTextCursor.SelectionType.WordUnderCursor)
                selected = tc.selectedText()
                if selected in UIStrings.DATA_PARAMETERS:
                     return "" # Don't use parameter as prefix for operator
                     
        tc.select(QTextCursor.SelectionType.WordUnderCursor)
        return tc.selectedText()
        
    def focusInEvent(self, e):
        if self.completer:
            self.completer.setWidget(self)
        super().focusInEvent(e)
        
    def keyPressEvent(self, e: QKeyEvent):
        if self.completer and self.completer.popup().isVisible():
            # Let the completer handle key events first
            if e.key() in (Qt.Key.Key_Enter, Qt.Key.Key_Return, Qt.Key.Key_Escape, Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
                e.ignore()
                return
                
        # Shortcut for popup
        is_shortcut = (e.modifiers() & Qt.KeyboardModifier.ControlModifier) and e.key() == Qt.Key.Key_Space
        if not self.completer or not is_shortcut:
            super().keyPressEvent(e)
            
        ctrl_or_shift = e.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        if not self.completer or (ctrl_or_shift and len(e.text()) == 0):
            return
            
        # Context Detection logic
        # Check text before cursor to decide model
        
        # Get current segment (after last comma)
        full_text = self.toPlainText()
        cursor_pos = self.textCursor().position()
        text_before = full_text[:cursor_pos]
        
        # Find start of current segment
        last_comma = text_before.rfind(',')
        if last_comma == -1:
            segment_start = 0
        else:
            segment_start = last_comma + 1
            
        current_segment = text_before[segment_start:]
        
        # Determine state based on current_segment
        # 1. Check if we have an operator
        has_operator = False
        for op in UIStrings.DATA_OPERATORS:
            if op in current_segment:
                has_operator = True
                break
        
        if has_operator:
            # We are in Value part -> No autocomplete
            self.completer.popup().hide()
            return
            
        # 2. No operator. Check if we have a full parameter match
        # Clean segment
        clean_seg = current_segment.strip()
        
        if clean_seg in UIStrings.DATA_PARAMETERS:
            # Exact match -> Show Operators
            self.switch_model('operator')
            self.proxy_model.setFilterPattern("")
            
            # Show popup
            cr = self.cursorRect()
            cr.setWidth(self.completer.popup().sizeHintForColumn(0) + self.completer.popup().verticalScrollBar().sizeHint().width())
            self.completer.complete(cr)
            return
            
        # 3. Partial or empty -> Show Parameters
        self.switch_model('param')
        
        completion_prefix = self.textUnderCursor()
        
        if len(completion_prefix) < 1 and not is_shortcut:
             self.completer.popup().hide()
             return
             
        # Update filter
        self.proxy_model.setFilterPattern(completion_prefix)
        
        # Check if we have matches
        if self.proxy_model.rowCount() == 0:
             self.completer.popup().hide()
             return
            
        self.completer.setCompletionPrefix(completion_prefix)
        
        # Force popup update
        cr = self.cursorRect()
        cr.setWidth(self.completer.popup().sizeHintForColumn(0) + self.completer.popup().verticalScrollBar().sizeHint().width())
        self.completer.complete(cr)
        
    def get_validated_text(self):
        """
        Auto-corrects separators and validates syntax.
        Returns: (is_valid, corrected_text_or_error_msg)
        """
        raw_text = self.toPlainText()
        # 1. Auto-correction
        # Replace Chinese comma and other separators with English comma
        corrected = raw_text.replace("，", ",").replace("；", ",").replace(";", ",")
        # Replace newlines with comma
        corrected = corrected.replace("\r\n", ",").replace("\n", ",")
        
        # Auto-correct Operators (Full-width to Half-width)
        # ＝ -> = , ＜ -> < , ＞ -> > , ≤ ? (Special chars might be ok)
        corrected = corrected.replace("＝", "=").replace("＜", "<").replace("＞", ">")
        
        # Remove spaces around operators and commas
        parts = [p.strip() for p in corrected.split(',') if p.strip()]
        corrected_text = ",".join(parts)
        
        # 2. Validation
        if not corrected_text:
            return True, "" # Empty is valid? Assuming yes.
            
        errors = []
        valid_params = set(UIStrings.DATA_PARAMETERS)
        
        # Regex to find Operator: = ≠ < > ≤ ≥
        # Need to sort operators by length desc to match >= before >
        ops_pattern = "|".join(sorted(UIStrings.DATA_OPERATORS, key=len, reverse=True))
        
        for part in parts:
            # Try to split by operator
            match = re.search(f"({ops_pattern})", part)
            if not match:
                errors.append(f"缺少运算符: {part}")
                continue
                
            op = match.group(1)
            # Split only on first occurrence
            idx = part.find(op)
            left = part[:idx].strip()
            right = part[idx+len(op):].strip()
            
            # Check Parameter
            # Handle dynamic parameters like "按键状态(77)"
            # If left contains parenthesis, we check the prefix part
            
            is_valid_param = False
            
            # 1. Direct match
            if left in valid_params:
                is_valid_param = True
            
            # 2. Dynamic match "按键状态(xxx)"
            if not is_valid_param and "(" in left and ")" in left:
                # Extract base name
                base_name = left.split('(')[0]
                if base_name == "按键状态":
                     # Check if content inside () is number
                     # Regex for 按键状态(\d+)
                     if re.match(r'^按键状态\(\d+\)$', left):
                         is_valid_param = True
            
            if not is_valid_param:
                errors.append(f"无效参数: {left}")
                
            # Check Value
            # Regex allow: digits, dot, slash, minus, pipe, A-F (hex)
            if not re.match(r'^[\d\.\/\-\|A-Fa-f]+$', right):
                 errors.append(f"无效数值格式: {right}")

        if errors:
            return False, "\n".join(errors)
            
        return True, corrected_text
