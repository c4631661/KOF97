import logging
import re
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, 
                             QLabel, QPushButton, QSplitter)
from PyQt6.QtCore import Qt, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QTextCursor

class QtLogHandler(logging.Handler, QObject):
    """
    Custom logging handler that emits a signal when a log record is created.
    """
    log_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        QObject.__init__(self)

    def emit(self, record):
        msg = self.format(record)
        self.log_signal.emit(msg)

class ClickableLogTextEdit(QTextEdit):
    # Signal: (row_id, char_name)
    navigation_requested = pyqtSignal(str, str)

    def mouseDoubleClickEvent(self, event):
        # Get the cursor at the mouse position
        cursor = self.cursorForPosition(event.pos())
        # Select the line under the cursor
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        line_text = cursor.selectedText()
        
        self.parse_and_emit(line_text)
        
        super().mouseDoubleClickEvent(event)

    def parse_and_emit(self, text):
        # Format example: 
        # [21:01:42] 14960  :八神(1942)[一88#跳] 触发=八神--无责任跳起手2
        
        # Regex to extract ID and Character Name
        # :Name(ID)
        # :(\S+)\((\d+)\)
        
        match = re.search(r':(\S+)\((\d+)\)', text)
        
        if match:
            char_name = match.group(1)
            row_id = match.group(2)
            self.navigation_requested.emit(row_id, char_name)
        else:
             # Fallback for old format or just ID?
             # User specifically mentioned "Name(ID)" format.
             # If simple ID is found without name, emit with None name.
             id_match = re.search(r'\((\d+)\)', text)
             if id_match:
                 row_id = id_match.group(1)
                 self.navigation_requested.emit(row_id, "")

class LogMonitorWidget(QWidget):
    # Relay signal
    navigation_requested = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        self.setup_logging()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Splitter for adjustable height
        splitter = QSplitter(Qt.Orientation.Vertical)
        
        # --- Top Section: Local Operations Log ---
        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        top_header = QHBoxLayout()
        top_header.addWidget(QLabel("<b>本地操作日志</b>"))
        top_header.addStretch()
        clear_local_btn = QPushButton("清空")
        clear_local_btn.clicked.connect(self.clear_local_log)
        top_header.addWidget(clear_local_btn)
        top_layout.addLayout(top_header)
        
        # Text Area
        self.local_log_text = QTextEdit()
        self.local_log_text.setReadOnly(True)
        self.local_log_text.setFont(QFont("Consolas", 9))
        top_layout.addWidget(self.local_log_text)
        
        splitter.addWidget(top_widget)
        
        # --- Bottom Section: UDP Remote Log ---
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        bottom_header = QHBoxLayout()
        bottom_header.addWidget(QLabel("<b>主程序日志 (UDP: 23333) - 双击跳转</b>"))
        bottom_header.addStretch()
        
        self.udp_status_label = QLabel("正在监听...")
        bottom_header.addWidget(self.udp_status_label)
        
        clear_udp_btn = QPushButton("清空")
        clear_udp_btn.clicked.connect(self.clear_udp_log)
        bottom_header.addWidget(clear_udp_btn)
        bottom_layout.addLayout(bottom_header)
        
        # Text Area (Custom Clickable)
        self.udp_log_text = ClickableLogTextEdit()
        self.udp_log_text.setReadOnly(True)
        self.udp_log_text.setFont(QFont("Consolas", 9))
        # Darker background for console-like feel
        self.udp_log_text.setStyleSheet("QTextEdit { background-color: #2b2b2b; color: #f0f0f0; }")
        
        # Connect internal signal to widget signal
        self.udp_log_text.navigation_requested.connect(self.navigation_requested.emit)
        
        bottom_layout.addWidget(self.udp_log_text)
        
        splitter.addWidget(bottom_widget)
        
        # Add splitter to main layout
        layout.addWidget(splitter)
        
        # Set initial sizes: Hide local log (top) by setting its size to 0
        # Total height ~800. 
        splitter.setSizes([0, 800])
        
        # Optional: Hide top widget completely if splitter size isn't enough
        # top_widget.hide() # User can't drag it back if hidden? 
        # Actually QSplitter handles 0 size fine.

    def setup_logging(self):
        # Create and configure the custom handler
        self.log_handler = QtLogHandler()
        self.log_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S'))
        self.log_handler.log_signal.connect(self.append_local_log)
        
        # Add to root logger
        logging.getLogger().addHandler(self.log_handler)
        logging.getLogger().setLevel(logging.INFO)

    def append_local_log(self, message):
        self.local_log_text.append(message)

    def append_udp_log(self, message):
        # Add timestamp locally if needed, or assume message has it
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.udp_log_text.append(f"[{timestamp}] {message}")

    def clear_local_log(self):
        self.local_log_text.clear()

    def clear_udp_log(self):
        self.udp_log_text.clear()
