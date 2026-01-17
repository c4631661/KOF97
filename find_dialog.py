from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QMessageBox)
from PyQt6.QtCore import Qt

class FindDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("查找")
        self.setModal(False) # Non-modal to allow interaction with main window if needed? 
        # Actually user wants to keep it open to click "Next".
        # If non-modal, user can click tree. If modal, they can't.
        # User said "don't close ... facilitate continue finding".
        # A non-modal dialog staying on top is best.
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.WindowStaysOnTopHint)
        self.resize(300, 100)
        
        self.parent_tree = parent
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Input
        input_layout = QHBoxLayout()
        input_layout.addWidget(QLabel("关键字:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入ID或名称")
        self.search_input.returnPressed.connect(self.find_next)
        input_layout.addWidget(self.search_input)
        layout.addLayout(input_layout)
        
        # Status Label
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: gray;")
        layout.addWidget(self.status_label)
        
        # Buttons
        btn_layout = QHBoxLayout()
        self.find_btn = QPushButton("查找下一个")
        self.find_btn.clicked.connect(self.find_next)
        self.find_btn.setDefault(True)
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.close)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.find_btn)
        btn_layout.addWidget(self.close_btn)
        layout.addLayout(btn_layout)
        
    def find_next(self):
        text = self.search_input.text()
        if not text:
            self.status_label.setText("请输入关键字")
            return
            
        result = self.parent_tree.find_items(text, interactive=False) 
        # interactive=False means don't show message boxes
        
        if result:
            count, idx = result
            self.status_label.setText(f"匹配: {idx}/{count}")
        else:
            self.status_label.setText("未找到匹配项")
