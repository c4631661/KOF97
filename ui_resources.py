# Localization / Text Resources
class UIStrings:
    WINDOW_TITLE = "编辑器5.0"
    MODE_LABEL = "游戏模式:"
    STATUS_READY = "就绪"
    STATUS_LOADING = "正在加载数据..."
    STATUS_LOADED = "已加载 {count} 条数据，耗时 {time:.2f}ms"
    NO_DATA = "(无数据)"
    
    TAB_LOGIC = "逻辑配置 (QR/YJ)"
    TAB_INSTRUCTION = "指令配置 (ZL)"

    # Column Whitelists
    
    # Logic Tab Columns
    # QR Table
    QR_COLUMNS = [
        "开关", "ID", "主名称", "百分比", "主数据", "无气触发", "无气触参", 
        "有气触发", "有气触参", "跳转"
    ]
    
    # YJ Table
    YJ_COLUMNS = [
        "开关", "ID", "启动键", "主名称", "百分比", "主数据", "无气触发", 
        "无气触参", "有气触发", "有气触参", "跳转"
    ]
    
    # TZ Table (Children)
    TZ_COLUMNS = [
        "开关", "ID", "主名称", "层级", "主数据", "无气触发", 
        "无气触参", "有气触发", "有气触参", "跳转", "跳参", "公用",
        "倒地", "百分比", "函数", "闪气", "跳转函数", "备用C"
    ]
    
    # Instruction Tab Columns
    # ZL Table - Simplified
    ZL_COLUMNS = [
        "ID", "主名称", "奇趣指令"
    ]

    # Edit Dialog Whitelists (User Defined)
    EDIT_COLUMNS = {
        "qr": ["主名称", "主数据", "无气触发", "无气触参", "有气触发", "有气触参", "跳转"],
        "tz": ["主名称", "主数据", "无气触发", "无气触参", "有气触发", "有气触参", "跳转"],
        "yj": ["启动键", "主名称", "主数据", "无气触发", "无气触参", "有气触发", "有气触参", "跳转"],
        "zl": ["主名称", "奇趣指令"]
    }
    
    # Data Parameters for Autocomplete
    DATA_PARAMETERS = [
        "行号", "ID", "指令行号", "距离", "距离1", "距离2", "逆向", "我方人物", "敌方人物", 
        "我方动作", "敌方动作", "我方三动", "敌方三动", "我方三帧", "敌方三帧", 
        "我方起身", "敌方起身", "我方蹲姿", "敌方蹲姿", "我方跳姿帧", "敌方跳姿帧", 
        "我方跳向", "敌方跳向", "我方被打", "敌方被打", "我方画面", "敌方画面", 
        "当前方向", "我方身姿", "敌方身姿", "我方X", "敌方X", "我方Y", "敌方Y", 
        "我方Y1", "敌方Y1", "我方动帧", "敌方动帧", "我方画帧", "敌方画帧", 
        "我方真距", "敌方真距", "我方收招时间", "敌方收招时间", "我方不能出招", 
        "敌方不能出招", "我方被打帧", "敌方被打帧", "我方被防", "敌方被防", 
        "我方实时方向", "敌方实时方向", "我方曝气", "敌方曝气", "我方在角落", 
        "敌方在角落", "我方实时按键", "敌方实时按键", "我方连击数", "敌方连击数", 
        "我方血量", "敌方血量", "我方能量", "敌方能量", "我方晕值", "敌方晕值", 
        "我方晕时间", "敌方晕时间", "我方防值", "敌方防值", "我方状态", "敌方状态", 
        "游戏时间", "我方起身时间", "敌方起身时间", "我方跳类型", "敌方跳类型", 
        "我方影跳", "敌方影跳", "我方跳", "敌方跳", "左右", "我方动作特征", 
        "敌方动作特征", "我方AB收招", "敌方AB收招", "敌方是否影跳", "我方是否影跳", 
        "我方气槽值", "敌方气槽值", "我方人物面向", "敌方人物面向", "我方收招计时", 
        "敌方收招计时", "我方后续收招", "敌方后续收招", "我方防御圈", "敌方防御圈", 
        "我方影子区分", "敌方影子区分", "我方下蓄力", "我方后蓄力", "我方跳帧", 
        "敌方跳帧", "我方猴子扎数", "我方按键", "敌方按键", "随机数", "我方残留", "敌方残留", "串招"
    ]
    
    # Operators
    DATA_OPERATORS = ["=", "≠", "<", ">", "≤", "≥"] 
    # Note: / - | are usually value separators or modifiers, but user listed them as operators.
    # We will treat them as allowed characters in values or logic.

    # Column Headers Mapping
    HEADERS = {
        "开关": "状态", 
        "ID": "ID",
        "启动键": "启动键",
        "主名称": "名称",
        "百分比": "百分比",
        "主数据": "数据",
        "无气触发": "无气触发",
        "无气触参": "无气参数",
        "有气触发": "有气触发",
        "有气触参": "有气参数",
        "跳转": "跳转ID",
        "游聚指令": "游聚指令",
        "奇趣指令": "奇趣指令",
        "判断": "判断",
        "层级": "层级",
        "跳参": "跳转参数",
        "公用": "公用",
        "倒地": "倒地",
        "函数": "函数",
        "闪气": "闪气",
        "跳转函数": "跳转函数",
        "备用C": "备用C"
    }

    # Dark Theme Palette
    # Using a VSCode-like dark theme
    DARK_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #1E1E1E;
        color: #CCCCCC;
    }
    
    /* --- QTreeWidget --- */
    QTreeWidget {
        background-color: #252526;
        border: none;
        alternate-background-color: #2D2D30;
        show-decoration-selected: 1;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #2D2D30;
        padding: 4px;
    }
    QTreeWidget::item:hover {
        background-color: #2A2D2E;
        color: #FFFFFF;
    }
    QTreeWidget::item:selected {
        background-color: #094771; /* VSCode Blue Selection */
        color: #FFFFFF;
    }
    QTreeWidget::item:selected:!active {
        background-color: #04395e;
    }
    QHeaderView::section {
        background-color: #252526;
        color: #BBBBBB;
        border: none;
        border-right: 1px solid #3E3E42;
        border-bottom: 1px solid #3E3E42;
        padding: 4px;
        font-weight: bold;
    }
    
    /* --- QListWidget (Character List) --- */
    QListWidget {
        background-color: #252526;
        border-right: 1px solid #3E3E42;
        outline: 0;
    }
    QListWidget::item {
        padding: 6px;
        color: #CCCCCC;
    }
    QListWidget::item:hover {
        background-color: #2A2D2E;
    }
    QListWidget::item:selected {
        background-color: #37373D;
        color: #FFFFFF;
        border-left: 2px solid #007ACC;
    }
    
    /* --- QDockWidget --- */
    QDockWidget {
        titlebar-close-icon: url(close.png);
        titlebar-normal-icon: url(float.png);
    }
    QDockWidget::title {
        text-align: left;
        background: #252526;
        padding-left: 5px;
        border-bottom: 1px solid #3E3E42;
    }
    
    /* --- QToolBar --- */
    QToolBar {
        background-color: #333333;
        border-bottom: 1px solid #1E1E1E;
        spacing: 10px;
        padding: 5px;
    }
    QToolButton {
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 3px;
        color: #CCCCCC;
        padding: 4px;
    }
    QToolButton:hover {
        background-color: #3E3E42;
    }
    
    /* --- QTabWidget --- */
    QTabWidget::pane {
        border-top: 1px solid #3E3E42;
    }
    QTabBar::tab {
        background: #2D2D30;
        color: #969696;
        padding: 8px 15px;
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
        margin-right: 1px;
    }
    QTabBar::tab:selected {
        background: #1E1E1E;
        color: #FFFFFF;
        border-top: 2px solid #007ACC;
    }
    QTabBar::tab:hover {
        background: #3E3E42;
    }
    
    /* --- Inputs --- */
    QLineEdit, QComboBox, QTextEdit {
        background-color: #3C3C3C;
        border: 1px solid #3E3E42;
        color: #CCCCCC;
        selection-background-color: #264F78;
        padding: 2px;
    }
    QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
        border: 1px solid #007ACC;
    }
    
    /* --- ScrollBar --- */
    QScrollBar:vertical {
        border: none;
        background: #1E1E1E;
        width: 14px;
        margin: 0px 0 0px 0;
    }
    QScrollBar::handle:vertical {
        background: #424242;
        min-height: 20px;
        border-radius: 7px;
        margin: 2px;
    }
    QScrollBar::handle:vertical:hover {
        background: #686868;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }
    
    /* --- Splitter --- */
    QSplitter::handle {
        background-color: #3E3E42;
    }
    QSplitter::handle:hover {
        background-color: #007ACC;
    }
    """

    # Light Theme Palette (Clean/Modern Light)
    LIGHT_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #F3F3F3;
        color: #333333;
    }
    
    /* --- QTreeWidget --- */
    QTreeWidget {
        background-color: #FFFFFF;
        border: 1px solid #E0E0E0;
        alternate-background-color: #FAFAFA;
        show-decoration-selected: 1;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #F0F0F0;
        padding: 4px;
    }
    QTreeWidget::item:hover {
        background-color: #E6F3FF;
        color: #000000;
    }
    QTreeWidget::item:selected {
        background-color: #0078D7;
        color: #FFFFFF;
    }
    QTreeWidget::item:selected:!active {
        background-color: #CCE8FF;
        color: #000000;
    }
    QHeaderView::section {
        background-color: #F3F3F3;
        color: #333333;
        border: none;
        border-right: 1px solid #D0D0D0;
        border-bottom: 1px solid #D0D0D0;
        padding: 4px;
        font-weight: bold;
    }
    
    /* --- QListWidget (Character List) --- */
    QListWidget {
        background-color: #FFFFFF;
        border-right: 1px solid #E0E0E0;
        outline: 0;
    }
    QListWidget::item {
        padding: 6px;
        color: #333333;
    }
    QListWidget::item:hover {
        background-color: #E6F3FF;
    }
    QListWidget::item:selected {
        background-color: #E6F3FF;
        color: #000000;
        border-left: 3px solid #0078D7;
    }
    
    /* --- QDockWidget --- */
    QDockWidget::title {
        text-align: left;
        background: #F3F3F3;
        padding-left: 5px;
        border-bottom: 1px solid #D0D0D0;
        color: #333333;
    }
    
    /* --- QToolBar --- */
    QToolBar {
        background-color: #F9F9F9;
        border-bottom: 1px solid #E0E0E0;
        spacing: 10px;
        padding: 5px;
    }
    QToolButton {
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 3px;
        color: #333333;
        padding: 4px;
    }
    QToolButton:hover {
        background-color: #E6E6E6;
    }
    
    /* --- QTabWidget --- */
    QTabWidget::pane {
        border-top: 1px solid #D0D0D0;
    }
    QTabBar::tab {
        background: #E0E0E0;
        color: #666666;
        padding: 8px 15px;
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
        margin-right: 1px;
    }
    QTabBar::tab:selected {
        background: #F3F3F3;
        color: #000000;
        border-top: 2px solid #0078D7;
    }
    QTabBar::tab:hover {
        background: #D0D0D0;
    }
    
    /* --- Inputs --- */
    QLineEdit, QComboBox, QTextEdit {
        background-color: #FFFFFF;
        border: 1px solid #CCCCCC;
        color: #333333;
        padding: 2px;
    }
    QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
        border: 1px solid #0078D7;
    }
    
    /* --- ScrollBar --- */
    QScrollBar:vertical {
        border: none;
        background: #F0F0F0;
        width: 14px;
    }
    QScrollBar::handle:vertical {
        background: #CDCDCD;
        min-height: 20px;
        border-radius: 7px;
        margin: 2px;
    }
    QScrollBar::handle:vertical:hover {
        background: #A6A6A6;
    }
    
    /* --- Splitter --- */
    QSplitter::handle {
        background-color: #E0E0E0;
    }
    QSplitter::handle:hover {
        background-color: #0078D7;
    }
    """
    
    # 1. Dracula Theme
    DRACULA_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #282a36;
        color: #f8f8f2;
    }
    QTreeWidget {
        background-color: #282a36;
        border: none;
        alternate-background-color: #44475a;
        show-decoration-selected: 1;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #44475a;
        padding: 4px;
    }
    QTreeWidget::item:hover {
        background-color: #44475a;
        color: #f8f8f2;
    }
    QTreeWidget::item:selected {
        background-color: #bd93f9;
        color: #282a36;
    }
    QHeaderView::section {
        background-color: #282a36;
        color: #8be9fd;
        border: none;
        border-right: 1px solid #44475a;
        border-bottom: 1px solid #6272a4;
        padding: 4px;
        font-weight: bold;
    }
    QListWidget {
        background-color: #282a36;
        border-right: 1px solid #44475a;
        outline: 0;
    }
    QListWidget::item {
        padding: 6px;
        color: #f8f8f2;
    }
    QListWidget::item:hover {
        background-color: #44475a;
    }
    QListWidget::item:selected {
        background-color: #44475a;
        color: #ff79c6;
        border-left: 2px solid #bd93f9;
    }
    QDockWidget::title {
        background: #282a36;
        border-bottom: 1px solid #44475a;
        color: #f8f8f2;
    }
    QToolBar {
        background-color: #44475a;
        border-bottom: 1px solid #6272a4;
        spacing: 10px;
        padding: 5px;
    }
    QToolButton {
        color: #f8f8f2;
    }
    QToolButton:hover {
        background-color: #6272a4;
    }
    QTabBar::tab {
        background: #44475a;
        color: #f8f8f2;
    }
    QTabBar::tab:selected {
        background: #282a36;
        border-top: 2px solid #bd93f9;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: #44475a;
        border: 1px solid #6272a4;
        color: #f8f8f2;
    }
    QLineEdit:focus {
        border: 1px solid #bd93f9;
    }
    QScrollBar:vertical {
        background: #282a36;
        border: none;
        width: 14px;
    }
    QScrollBar::handle:vertical {
        background: #6272a4;
        min-height: 20px;
        border-radius: 7px;
        margin: 2px;
    }
    """

    # 2. Solarized Dark
    SOLARIZED_DARK_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #002b36;
        color: #839496;
    }
    QTreeWidget {
        background-color: #073642;
        border: none;
        alternate-background-color: #002b36;
        show-decoration-selected: 1;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #586e75;
        padding: 4px;
    }
    QTreeWidget::item:hover {
        background-color: #586e75;
        color: #fdf6e3;
    }
    QTreeWidget::item:selected {
        background-color: #268bd2;
        color: #fdf6e3;
    }
    QHeaderView::section {
        background-color: #073642;
        color: #b58900;
        border: none;
        border-right: 1px solid #586e75;
        border-bottom: 1px solid #93a1a1;
        padding: 4px;
        font-weight: bold;
    }
    QListWidget {
        background-color: #073642;
        border-right: 1px solid #586e75;
        outline: 0;
    }
    QListWidget::item {
        padding: 6px;
        color: #839496;
    }
    QListWidget::item:hover {
        background-color: #586e75;
    }
    QListWidget::item:selected {
        background-color: #002b36;
        color: #2aa198;
        border-left: 2px solid #268bd2;
    }
    QDockWidget::title {
        background: #002b36;
        border-bottom: 1px solid #586e75;
        color: #839496;
    }
    QToolBar {
        background-color: #073642;
        border-bottom: 1px solid #586e75;
    }
    QToolButton {
        color: #839496;
    }
    QToolButton:hover {
        background-color: #586e75;
    }
    QTabBar::tab {
        background: #073642;
        color: #839496;
    }
    QTabBar::tab:selected {
        background: #002b36;
        border-top: 2px solid #2aa198;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: #073642;
        border: 1px solid #586e75;
        color: #839496;
    }
    QLineEdit:focus {
        border: 1px solid #268bd2;
    }
    QScrollBar:vertical {
        background: #002b36;
        border: none;
    }
    QScrollBar::handle:vertical {
        background: #586e75;
        border-radius: 7px;
        margin: 2px;
    }
    """

    # 3. Solarized Light
    SOLARIZED_LIGHT_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #fdf6e3;
        color: #657b83;
    }
    QTreeWidget {
        background-color: #eee8d5;
        border: none;
        alternate-background-color: #fdf6e3;
        show-decoration-selected: 1;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #93a1a1;
        padding: 4px;
    }
    QTreeWidget::item:hover {
        background-color: #93a1a1;
        color: #fdf6e3;
    }
    QTreeWidget::item:selected {
        background-color: #268bd2;
        color: #fdf6e3;
    }
    QHeaderView::section {
        background-color: #eee8d5;
        color: #b58900;
        border: none;
        border-right: 1px solid #93a1a1;
        border-bottom: 1px solid #586e75;
        padding: 4px;
        font-weight: bold;
    }
    QListWidget {
        background-color: #eee8d5;
        border-right: 1px solid #93a1a1;
        outline: 0;
    }
    QListWidget::item {
        padding: 6px;
        color: #657b83;
    }
    QListWidget::item:hover {
        background-color: #93a1a1;
    }
    QListWidget::item:selected {
        background-color: #fdf6e3;
        color: #2aa198;
        border-left: 2px solid #268bd2;
    }
    QDockWidget::title {
        background: #fdf6e3;
        border-bottom: 1px solid #93a1a1;
        color: #657b83;
    }
    QToolBar {
        background-color: #eee8d5;
        border-bottom: 1px solid #93a1a1;
    }
    QToolButton {
        color: #657b83;
    }
    QToolButton:hover {
        background-color: #93a1a1;
    }
    QTabBar::tab {
        background: #eee8d5;
        color: #657b83;
    }
    QTabBar::tab:selected {
        background: #fdf6e3;
        border-top: 2px solid #2aa198;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: #eee8d5;
        border: 1px solid #93a1a1;
        color: #657b83;
    }
    QLineEdit:focus {
        border: 1px solid #268bd2;
    }
    QScrollBar:vertical {
        background: #fdf6e3;
        border: none;
    }
    QScrollBar::handle:vertical {
        background: #93a1a1;
        border-radius: 7px;
        margin: 2px;
    }
    """

    # 4. Forest Theme
    FOREST_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #1e3d2f;
        color: #e0f2e9;
    }
    QTreeWidget {
        background-color: #254b3a;
        border: none;
        alternate-background-color: #1e3d2f;
        show-decoration-selected: 1;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #2ecc71;
        padding: 4px;
    }
    QTreeWidget::item:hover {
        background-color: #2ecc71;
        color: #1e3d2f;
    }
    QTreeWidget::item:selected {
        background-color: #27ae60;
        color: #ffffff;
    }
    QHeaderView::section {
        background-color: #254b3a;
        color: #2ecc71;
        border: none;
        border-right: 1px solid #2ecc71;
        border-bottom: 1px solid #2ecc71;
        padding: 4px;
        font-weight: bold;
    }
    QListWidget {
        background-color: #254b3a;
        border-right: 1px solid #2ecc71;
        outline: 0;
    }
    QListWidget::item {
        padding: 6px;
        color: #e0f2e9;
    }
    QListWidget::item:hover {
        background-color: #2ecc71;
        color: #1e3d2f;
    }
    QListWidget::item:selected {
        background-color: #1e3d2f;
        color: #ffffff;
        border-left: 2px solid #2ecc71;
    }
    QDockWidget::title {
        background: #1e3d2f;
        border-bottom: 1px solid #2ecc71;
        color: #e0f2e9;
    }
    QToolBar {
        background-color: #254b3a;
        border-bottom: 1px solid #2ecc71;
    }
    QToolButton {
        color: #e0f2e9;
    }
    QToolButton:hover {
        background-color: #2ecc71;
    }
    QTabBar::tab {
        background: #254b3a;
        color: #e0f2e9;
    }
    QTabBar::tab:selected {
        background: #1e3d2f;
        border-top: 2px solid #2ecc71;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: #254b3a;
        border: 1px solid #2ecc71;
        color: #e0f2e9;
    }
    QLineEdit:focus {
        border: 1px solid #27ae60;
    }
    QScrollBar:vertical {
        background: #1e3d2f;
        border: none;
    }
    QScrollBar::handle:vertical {
        background: #254b3a;
        border-radius: 7px;
        margin: 2px;
    }
    """

    # 5. Ocean Theme
    OCEAN_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #1a2634;
        color: #c5d4e8;
    }
    QTreeWidget {
        background-color: #243447;
        border: none;
        alternate-background-color: #1a2634;
        show-decoration-selected: 1;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #3498db;
        padding: 4px;
    }
    QTreeWidget::item:hover {
        background-color: #3498db;
        color: #ffffff;
    }
    QTreeWidget::item:selected {
        background-color: #2980b9;
        color: #ffffff;
    }
    QHeaderView::section {
        background-color: #243447;
        color: #3498db;
        border: none;
        border-right: 1px solid #3498db;
        border-bottom: 1px solid #3498db;
        padding: 4px;
        font-weight: bold;
    }
    QListWidget {
        background-color: #243447;
        border-right: 1px solid #3498db;
        outline: 0;
    }
    QListWidget::item {
        padding: 6px;
        color: #c5d4e8;
    }
    QListWidget::item:hover {
        background-color: #3498db;
        color: #ffffff;
    }
    QListWidget::item:selected {
        background-color: #1a2634;
        color: #ffffff;
        border-left: 2px solid #3498db;
    }
    QDockWidget::title {
        background: #1a2634;
        border-bottom: 1px solid #3498db;
        color: #c5d4e8;
    }
    QToolBar {
        background-color: #243447;
        border-bottom: 1px solid #3498db;
    }
    QToolButton {
        color: #c5d4e8;
    }
    QToolButton:hover {
        background-color: #3498db;
    }
    QTabBar::tab {
        background: #243447;
        color: #c5d4e8;
    }
    QTabBar::tab:selected {
        background: #1a2634;
        border-top: 2px solid #3498db;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: #243447;
        border: 1px solid #3498db;
        color: #c5d4e8;
    }
    QLineEdit:focus {
        border: 1px solid #2980b9;
    }
    QScrollBar:vertical {
        background: #1a2634;
        border: none;
    }
    QScrollBar::handle:vertical {
        background: #243447;
        border-radius: 7px;
        margin: 2px;
    }
    """
    
    # 6. Mint Green Theme (薄荷绿)
    MINT_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #E0F2F1;
        color: #004D40;
    }
    QTreeWidget {
        background-color: #FFFFFF;
        border: 1px solid #80CBC4;
        alternate-background-color: #F5F5F5;
        show-decoration-selected: 1;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #B2DFDB;
        padding: 4px;
    }
    QTreeWidget::item:hover {
        background-color: #B2DFDB;
        color: #004D40;
    }
    QTreeWidget::item:selected {
        background-color: #4DB6AC;
        color: #FFFFFF;
    }
    QHeaderView::section {
        background-color: #E0F2F1;
        color: #00695C;
        border: none;
        border-right: 1px solid #B2DFDB;
        border-bottom: 1px solid #009688;
        padding: 4px;
        font-weight: bold;
    }
    QListWidget {
        background-color: #FFFFFF;
        border-right: 1px solid #80CBC4;
    }
    QListWidget::item {
        padding: 6px;
        color: #004D40;
    }
    QListWidget::item:selected {
        background-color: #B2DFDB;
        color: #004D40;
        border-left: 3px solid #009688;
    }
    QDockWidget::title {
        background: #E0F2F1;
        border-bottom: 1px solid #80CBC4;
        color: #00695C;
    }
    QToolBar {
        background-color: #FFFFFF;
        border-bottom: 1px solid #80CBC4;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: #FFFFFF;
        border: 1px solid #80CBC4;
        color: #004D40;
    }
    QLineEdit:focus {
        border: 1px solid #009688;
    }
    """

    # 7. Black Red Theme (黑红)
    BLACK_RED_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #0D0D0D;
        color: #E0E0E0;
    }
    QTreeWidget {
        background-color: #1A1A1A;
        border: 1px solid #330000;
        alternate-background-color: #0D0D0D;
        show-decoration-selected: 1;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #330000;
        padding: 4px;
    }
    QTreeWidget::item:hover {
        background-color: #4D0000;
        color: #FFFFFF;
    }
    QTreeWidget::item:selected {
        background-color: #800000;
        color: #FFFFFF;
    }
    QHeaderView::section {
        background-color: #1A1A1A;
        color: #FF3333;
        border: none;
        border-right: 1px solid #330000;
        border-bottom: 1px solid #800000;
        padding: 4px;
        font-weight: bold;
    }
    QListWidget {
        background-color: #1A1A1A;
        border-right: 1px solid #800000;
    }
    QListWidget::item {
        padding: 6px;
        color: #E0E0E0;
    }
    QListWidget::item:selected {
        background-color: #330000;
        color: #FF0000;
        border-left: 3px solid #FF0000;
    }
    QDockWidget::title {
        background: #0D0D0D;
        border-bottom: 1px solid #800000;
        color: #FF3333;
    }
    QToolBar {
        background-color: #1A1A1A;
        border-bottom: 1px solid #800000;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: #1A1A1A;
        border: 1px solid #800000;
        color: #FFCCCC;
    }
    QLineEdit:focus {
        border: 1px solid #FF0000;
    }
    """

    # 8. Minimalist Light (简约白)
    MINIMAL_LIGHT_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #FAFAFA;
        color: #212121;
        font-family: "Segoe UI", sans-serif;
    }
    QTreeWidget {
        background-color: #FFFFFF;
        border: 1px solid #E0E0E0;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #F5F5F5;
        padding: 5px;
    }
    QTreeWidget::item:selected {
        background-color: #EEEEEE;
        color: #000000;
        font-weight: bold;
    }
    QHeaderView::section {
        background-color: #FAFAFA;
        color: #757575;
        border: none;
        border-bottom: 1px solid #E0E0E0;
        padding: 5px;
    }
    QListWidget {
        background-color: #FFFFFF;
        border-right: 1px solid #E0E0E0;
    }
    QListWidget::item:selected {
        background-color: #EEEEEE;
        color: #000000;
        border-left: 3px solid #757575;
    }
    QToolBar {
        background-color: #FFFFFF;
        border-bottom: 1px solid #E0E0E0;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: #FFFFFF;
        border: 1px solid #E0E0E0;
        border-radius: 4px;
        padding: 4px;
    }
    """

    # 9. Minimalist Dark (简约黑)
    MINIMAL_DARK_THEME_QSS = """
    QMainWindow, QWidget {
        background-color: #121212;
        color: #E0E0E0;
        font-family: "Segoe UI", sans-serif;
    }
    QTreeWidget {
        background-color: #1E1E1E;
        border: 1px solid #333333;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid #2C2C2C;
        padding: 5px;
    }
    QTreeWidget::item:selected {
        background-color: #333333;
        color: #FFFFFF;
        font-weight: bold;
    }
    QHeaderView::section {
        background-color: #121212;
        color: #A0A0A0;
        border: none;
        border-bottom: 1px solid #333333;
        padding: 5px;
    }
    QListWidget {
        background-color: #1E1E1E;
        border-right: 1px solid #333333;
    }
    QListWidget::item:selected {
        background-color: #333333;
        color: #FFFFFF;
        border-left: 3px solid #A0A0A0;
    }
    QToolBar {
        background-color: #1E1E1E;
        border-bottom: 1px solid #333333;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: #2C2C2C;
        border: 1px solid #333333;
        border-radius: 4px;
        padding: 4px;
        color: #E0E0E0;
    }
    """

    # 10. Anime Theme (动漫风 - Requires Background Image handling in GUI)
    ANIME_THEME_QSS = """
    QMainWindow {
        /* Background image will be set dynamically or via style */
        background-color: #222222; 
    }
    QWidget {
        color: #FFFFFF;
    }
    QTreeWidget {
        background-color: rgba(30, 30, 30, 180); /* Semi-transparent */
        border: none;
        outline: 0;
    }
    QTreeWidget::item {
        border-bottom: 1px solid rgba(255, 255, 255, 30);
        padding: 5px;
    }
    QTreeWidget::item:selected {
        background-color: rgba(255, 105, 180, 150); /* Pinkish selection */
        color: #FFFFFF;
        border-radius: 5px;
    }
    QHeaderView::section {
        background-color: rgba(0, 0, 0, 150);
        color: #FF69B4; /* Hot Pink */
        border: none;
        padding: 5px;
    }
    QListWidget {
        background-color: rgba(30, 30, 30, 180);
        border-right: 1px solid rgba(255, 255, 255, 50);
    }
    QListWidget::item:selected {
        background-color: rgba(255, 105, 180, 100);
        color: #FFFFFF;
        border-left: 3px solid #FF69B4;
    }
    QDockWidget::title {
        background: rgba(0, 0, 0, 200);
        color: #FF69B4;
        text-align: center;
    }
    QToolBar {
        background-color: rgba(0, 0, 0, 150);
        border-bottom: 1px solid #FF69B4;
    }
    QLineEdit, QComboBox, QTextEdit {
        background-color: rgba(0, 0, 0, 150);
        border: 1px solid #FF69B4;
        color: #FFFFFF;
        border-radius: 5px;
    }
    """

    THEMES = {
        "墨韵 (Dark)": DARK_THEME_QSS,
        "素雅 (Light)": LIGHT_THEME_QSS,
        "紫禁 (Dracula)": DRACULA_THEME_QSS,
        "青花 (Solarized Dark)": SOLARIZED_DARK_THEME_QSS,
        "宣纸 (Solarized Light)": SOLARIZED_LIGHT_THEME_QSS,
        "竹林 (Forest)": FOREST_THEME_QSS,
        "沧海 (Ocean)": OCEAN_THEME_QSS,
        "薄荷 (Mint)": MINT_THEME_QSS,
        "黑红 (Black Red)": BLACK_RED_THEME_QSS,
        "简约 (Light)": MINIMAL_LIGHT_THEME_QSS,
        "简约 (Dark)": MINIMAL_DARK_THEME_QSS,
        "动漫 (Anime)": ANIME_THEME_QSS
    }
