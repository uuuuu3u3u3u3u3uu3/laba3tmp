import sys
import ctypes
from pathlib import Path
from PyQt6.QtGui import QIcon, QPixmap

try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QDialog, QWidget, QLabel,
        QLineEdit, QPushButton, QVBoxLayout, QHBoxLayout,
        QFrame, QStatusBar, QMessageBox, QMenuBar, QMenu
    )
    from PyQt6.QtGui import QFont, QAction
    from PyQt6.QtCore import Qt, QTimer
except ImportError:
    sys.exit(1)

HERE = Path(__file__).parent
ROOT = HERE.parent
DATA_DIR = ROOT / "data"
BUILD_DIR = ROOT / "build"

MENU_FILE = str(DATA_DIR / "menu.txt")
USERS_FILE = str(DATA_DIR / "USERS.txt")

APP_NAME = "АИС Отдел кадров"
APP_VERSION = "1.0.0.0"
EXPLICIT = "--explicit" in sys.argv

def _dylib(name: str) -> ctypes.CDLL:
    for p in [HERE / name, BUILD_DIR / name, ROOT / name]:
        if p.exists():
            return ctypes.CDLL(str(p))
    raise FileNotFoundError(
        f"Библиотека {name} не найдена.\n"
        f"Запустите из корня проекта:  bash build_libs.sh\n"
        f"(ожидается в {BUILD_DIR})"
    )


class MenuLib:
    def __init__(self, f: str = MENU_FILE):
        self._L = _dylib("libmenu.dylib")
        self._setup_signatures()
        if self._L.menu_load(f.encode()) < 0:
            raise IOError(f"Не удалось открыть файл меню: {f}")

    def _setup_signatures(self):
        L = self._L
        L.menu_load.restype = ctypes.c_int
        L.menu_load.argtypes = [ctypes.c_char_p]
        L.menu_count.restype = ctypes.c_int
        L.menu_count.argtypes = []
        L.menu_item_level.restype = ctypes.c_int
        L.menu_item_level.argtypes = [ctypes.c_int]
        L.menu_item_status.restype = ctypes.c_int
        L.menu_item_status.argtypes = [ctypes.c_int]

        for fn in ("menu_item_title_ru", "menu_item_title_en", "menu_item_handler"):
            f = getattr(L, fn)
            f.restype = None
            f.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]

    def _get_str(self, fn, i):
        buf = ctypes.create_string_buffer(256)
        getattr(self._L, fn)(i, buf, 256)
        return buf.value.decode("utf-8", "replace").strip()

    def count(self) -> int:
        return self._L.menu_count()

    def level(self, i) -> int:
        return self._L.menu_item_level(i)

    def status(self, i) -> int:
        return self._L.menu_item_status(i)

    def title_ru(self, i) -> str:
        return self._get_str("menu_item_title_ru", i)

    def title_en(self, i) -> str:
        return self._get_str("menu_item_title_en", i)

    def handler(self, i) -> str:
        return self._get_str("menu_item_handler", i)

    def all_items(self) -> list:
        return [
            {"i": i, "level": self.level(i), "status": self.status(i),
             "title_ru": self.title_ru(i), "title_en": self.title_en(i),
             "handler": self.handler(i)}
            for i in range(self.count())
        ]


class MenuLibExplicit:
    def __init__(self):
        self._L = None

    def load(self, f=MENU_FILE):
        self._L = _dylib("libmenu.dylib")
        MenuLib._setup_signatures(self)
        if self._L.menu_load(f.encode()) < 0:
            raise IOError(f"Нет файла: {f}")

    def unload(self):
        self._L = None

    def __getattr__(self, name):
        if self._L is None:
            raise RuntimeError("Библиотека не загружена")
        return getattr(MenuLib, name).__get__(self)


class AuthLib:
    def __init__(self, f: str = USERS_FILE):
        self._L = _dylib("libauth.dylib")
        self._setup_signatures()
        if self._L.auth_load(f.encode()) < 0:
            raise IOError(f"Не удалось открыть файл пользователей: {f}")

    def _setup_signatures(self):
        L = self._L
        L.auth_load.restype = ctypes.c_int
        L.auth_load.argtypes = [ctypes.c_char_p]
        L.auth_login.restype = ctypes.c_int
        L.auth_login.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        L.auth_current_user.restype = None
        L.auth_current_user.argtypes = [ctypes.c_char_p, ctypes.c_int]
        L.auth_item_status.restype = ctypes.c_int
        L.auth_item_status.argtypes = [ctypes.c_char_p]
        L.auth_logout.restype = None
        L.auth_logout.argtypes = []

    def login(self, u: str, p: str) -> bool:
        return bool(self._L.auth_login(u.encode(), p.encode()))

    def logout(self):
        self._L.auth_logout()

    def current_user(self) -> str:
        buf = ctypes.create_string_buffer(256)
        self._L.auth_current_user(buf, 256)
        return buf.value.decode("utf-8", "replace")

    def item_status(self, item: str) -> int:
        return self._L.auth_item_status(item.strip().encode())


class AuthLibExplicit:
    def __init__(self):
        self._L = None

    def load(self, f=USERS_FILE):
        self._L = _dylib("libauth.dylib")
        AuthLib._setup_signatures(self)
        if self._L.auth_load(f.encode()) < 0:
            raise IOError(f"Нет файла: {f}")

    def unload(self):
        self._L = None

    def __getattr__(self, name):
        if self._L is None:
            raise RuntimeError("Библиотека не загружена")
        return getattr(AuthLib, name).__get__(self)


class LoginDialog(QDialog):
    def __init__(self, auth):
        super().__init__()
        self.auth = auth
        self._caps = False
        self.setWindowTitle("Вход")
        self.setFixedSize(418, 216)
        self.setStyleSheet("QDialog { background: #C8D8E8; }")
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setFixedHeight(66)
        header.setStyleSheet("background: #C8D8E8;")
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(0, 0, 0, 0)
        h_lay.setSpacing(0)

        gold = QFrame()
        gold.setFixedWidth(78)
        gold.setStyleSheet("background: #C8D8E8;")

        g_lay = QVBoxLayout(gold)
        g_lay.setContentsMargins(0, 0, 0, 0)

        key_icon = QIcon("key.png")

        ico = QLabel()
        ico.setPixmap(key_icon.pixmap(56, 56))
        ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ico.setStyleSheet("background: transparent;")

        g_lay.addWidget(ico)
        h_lay.addWidget(gold)

        cream = QFrame()
        cream.setStyleSheet("background: transparent;")
        c_lay = QVBoxLayout(cream)
        c_lay.setContentsMargins(10, 8, 12, 8)
        c_lay.setSpacing(2)

        lbl_app_frame = QFrame()
        lbl_app_frame.setStyleSheet("background: #FFFACD; border-radius: 3px;")
        lbl_app_layout = QHBoxLayout(lbl_app_frame)
        lbl_app_layout.setContentsMargins(8, 2, 8, 2)
        
        lbl_app = QLabel(APP_NAME)
        lbl_app.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        lbl_app.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_app.setStyleSheet("background: transparent; color: #000000;")
        lbl_app_layout.addWidget(lbl_app)
        c_lay.addWidget(lbl_app_frame)

        lbl_ver_frame = QFrame()
        lbl_ver_frame.setStyleSheet("background: #FFD700; border-radius: 3px;")
        lbl_ver_layout = QHBoxLayout(lbl_ver_frame)
        lbl_ver_layout.setContentsMargins(8, 2, 8, 2)
        
        lbl_ver = QLabel(f"Версия {APP_VERSION}")
        lbl_ver.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        lbl_ver.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_ver.setStyleSheet("background: transparent; color: #000000;")
        lbl_ver_layout.addWidget(lbl_ver)
        c_lay.addWidget(lbl_ver_frame)
        
        h_lay.addWidget(cream, 1)
        root.addWidget(header)

        hint_frame = QFrame()
        hint_frame.setFixedHeight(26)
        hint_frame.setStyleSheet("background: #FFFFFF;")
        hf_lay = QHBoxLayout(hint_frame)
        hf_lay.setContentsMargins(4, 0, 10, 0)
        lbl_hint = QLabel("Введите имя пользователя и пароль")
        lbl_hint.setFont(QFont("Arial", 9))
        lbl_hint.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_hint.setStyleSheet("background: transparent; color: #000000;")
        hf_lay.addWidget(lbl_hint)
        root.addWidget(hint_frame)

        sep1 = QFrame()
        sep1.setFixedHeight(1)
        sep1.setStyleSheet("background: #8899AA;")
        root.addWidget(sep1)

        form_frame = QFrame()
        form_frame.setStyleSheet("background: #C8D8E8;")
        form_lay = QVBoxLayout(form_frame)
        form_lay.setContentsMargins(14, 14, 14, 8)
        form_lay.setSpacing(10)

        ENTRY_STYLE = (
            "QLineEdit {"
            "  background: #FFFFFF;"
            "  color: #000000;"
            "  border: 1px solid #708090;"
            "  padding: 1px 4px;"
            "  font-family: Arial;"
            "  font-size: 12px;"
            "}"
        )
        ENTRY_FOCUS = (
            "QLineEdit {"
            "  background: #FFFFFF;"
            "  color: #000000;"
            "  border: 2px solid #4A80C0;"
            "  padding: 1px 4px;"
            "  font-family: Arial;"
            "  font-size: 12px;"
            "}"
        )

        self._user_edit = QLineEdit()
        self._user_edit.setFixedHeight(22)
        self._user_edit.setStyleSheet(ENTRY_STYLE)

        self._pass_edit = QLineEdit()
        self._pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self._pass_edit.setFixedHeight(22)
        self._pass_edit.setStyleSheet(ENTRY_FOCUS)
        self._pass_edit.returnPressed.connect(self._do_login)

        for lbl_txt, widget in (("Имя пользователя", self._user_edit),
                                ("Пароль", self._pass_edit)):
            row = QHBoxLayout()
            row.setSpacing(8)
            lbl = QLabel(lbl_txt)
            lbl.setFont(QFont("Arial", 9))
            lbl.setFixedWidth(134)
            lbl.setStyleSheet("background: transparent; color: #000000;")
            row.addWidget(lbl)
            row.addWidget(widget)
            form_lay.addLayout(row)

        root.addWidget(form_frame)

        sep2 = QFrame()
        sep2.setFixedHeight(1)
        sep2.setStyleSheet("background: #8899AA;")
        root.addWidget(sep2)

        BTN_CSS = (
            "QPushButton {"
            "  background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
            "    stop:0 #FFFFFF, stop:1 #D4CCC4);"
            "  border: 1px solid #707070;"
            "  color: #000000;"
            "  font-family: Arial; font-size: 12px;"
            "  padding: 3px 0;"
            "  min-width: 76px;"
            "}"
            "QPushButton:hover   { background: #EEF4FF; }"
            "QPushButton:pressed { background: #AABBD0; }"
        )

        btn_frame = QFrame()
        btn_frame.setStyleSheet("background: #C8D8E8;")
        bl = QHBoxLayout(btn_frame)
        bl.setContentsMargins(14, 8, 14, 10)

        btn_ok = QPushButton("Вход")
        btn_ok.setFixedSize(80, 26)
        btn_ok.setDefault(True)
        btn_ok.setStyleSheet(BTN_CSS)
        btn_ok.clicked.connect(self._do_login)

        btn_cl = QPushButton("Отмена")
        btn_cl.setFixedSize(80, 26)
        btn_cl.setStyleSheet(BTN_CSS)
        btn_cl.clicked.connect(self.reject)

        bl.addWidget(btn_ok)
        bl.addStretch()
        bl.addWidget(btn_cl)
        root.addWidget(btn_frame)

        sb = QFrame()
        sb.setFixedHeight(22)
        sb.setStyleSheet(
            "background: #B0C4D8;"
            "border-top: 1px solid #8090A0;"
        )
        sb_lay = QHBoxLayout(sb)
        sb_lay.setContentsMargins(6, 0, 6, 0)

        self._lang_lbl = QLabel("Язык ввода Английский")
        self._lang_lbl.setFont(QFont("Arial", 8))
        self._lang_lbl.setStyleSheet("background: transparent; color: #000000;")

        self._caps_lbl = QLabel("")
        self._caps_lbl.setFont(QFont("Arial", 8))
        self._caps_lbl.setStyleSheet("background: transparent; color: #000000;")

        sb_lay.addWidget(self._lang_lbl)
        sb_lay.addStretch()
        sb_lay.addWidget(self._caps_lbl)
        root.addWidget(sb)

        self._user_edit.setFocus()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_CapsLock:
            self._caps = not self._caps
            self._caps_lbl.setText("Клавиша CapsLock нажата" if self._caps else "")
        super().keyPressEvent(event)

    def _do_login(self):
        u = self._user_edit.text().strip()
        p = self._pass_edit.text().strip()
        if not u or not p:
            QMessageBox.warning(self, "Вход", "Заполните все поля.")
            return
        if self.auth.login(u, p):
            self.accept()
        else:
            QMessageBox.critical(self, "Ошибка авторизации",
                                 "Неверное имя пользователя или пароль.")
            self._pass_edit.clear()
            self._pass_edit.setFocus()


def create_menu_bar(menu_lib, auth, status_cb, main_window):
    items = menu_lib.all_items()
    
    print(f"Загружено пунктов меню: {len(items)}")
    for item in items:
        print(f"  уровень={item['level']}, название={item['title_ru']}, обработчик={item['handler']}")
    
    def make_slot(hname: str, title: str):
        def _():
            status_cb(f"Вызван обработчик: {hname}()   [{title}]")
            msg = QMessageBox()
            msg.setWindowTitle("Обработчик")
            msg.setText(f"Выбран пункт: {title}\nОбработчик: {hname}()")
            msg.exec()
        return _
    
    menu_bar = main_window.menuBar()
    menu_bar.clear()
    menu_bar.setNativeMenuBar(False)
    
    menu_stack = []
    
    for i, item in enumerate(items):
        lvl = item["level"]
        title = item["title_ru"]
        handler = item["handler"]
        
        auth_status = auth.item_status(title)
        
        if auth_status == 2:
            print(f"Пункт скрыт: {title}")
            continue
        
        has_children = (i + 1 < len(items) and items[i + 1]["level"] > lvl)
        
        if lvl == 0: 
            menu_stack.clear()
            
            if has_children or not handler:
                menu = QMenu(title, menu_bar)
                if auth_status == 1:
                    menu.setEnabled(False)
                menu_bar.addMenu(menu)
                menu_stack.append((menu, lvl))
                print(f"Добавлено главное меню: {title}")
            else: 
                action = QAction(title, menu_bar)
                if auth_status == 1:
                    action.setEnabled(False)
                else:
                    action.triggered.connect(make_slot(handler, title))
                menu_bar.addAction(action)
                print(f"Добавлено действие верхнего уровня: {title}")
                
        else:
            while menu_stack and menu_stack[-1][1] >= lvl:
                menu_stack.pop()
            
            if not menu_stack:
                continue
                
            parent_menu = menu_stack[-1][0]
            
            if has_children or not handler:
                submenu = QMenu(title, parent_menu)
                if auth_status == 1:
                    submenu.setEnabled(False)
                parent_menu.addMenu(submenu)
                menu_stack.append((submenu, lvl))
                print(f"  Добавлено подменю: {title}")
            else:
                action = QAction(title, parent_menu)
                if auth_status == 1:
                    action.setEnabled(False)
                else:
                    action.triggered.connect(make_slot(handler, title))
                parent_menu.addAction(action)
                print(f"  Добавлено действие: {title}")
    
    return menu_bar


MAIN_CSS = """
QMenuBar {
    background: #FFFFFF;
    border-bottom: 1px solid #D0D0D0;
    font-family: Arial;
    font-size: 13px;
    color: #000000;
}
QMenuBar::item {
    background: transparent;
    padding: 5px 10px;
    color: #000000;
}
QMenuBar::item:selected {
    background: #E8E8E8;
    color: #000000;
}
QMenuBar::item:pressed {
    background: #316AC5;
    color: #FFFFFF;
}
QMenu {
    background: #FFFFFF;
    border: 1px solid #D0D0D0;
    font-family: Arial;
    font-size: 13px;
    color: #000000;
}
QMenu::item {
    padding: 4px 28px 4px 28px;
    color: #000000;
}
QMenu::item:selected {
    background: #316AC5;
    color: #FFFFFF;
}
QMenu::item:disabled {
    color: #999999;
}
QMenu::separator {
    height: 1px;
    background: #D0D0D0;
    margin: 2px 4px;
}
QStatusBar {
    background: #F0F0F0;
    border-top: 1px solid #D0D0D0;
    font-family: Arial;
    font-size: 11px;
    color: #000000;
}
QMainWindow, QWidget {
    background: #F5F5F5;
    font-family: Arial;
    font-size: 13px;
    color: #000000;
}
QPushButton {
    background: #FFFFFF;
    border: 1px solid #C0C0C0;
    color: #000000;
    font-family: Arial;
    font-size: 12px;
    padding: 4px 16px;
    min-width: 120px;
}
QPushButton:hover { 
    background: #F0F0F0; 
}
QPushButton:pressed { 
    background: #E0E0E0; 
}
"""


class MainWindow(QMainWindow):
    def __init__(self, menu_lib, auth):
        super().__init__()
        self._ml = menu_lib
        self._auth = auth
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(760, 480)
        self.setStyleSheet(MAIN_CSS)
        self._build()

    def _build(self):
        user = self._auth.current_user()
        mode = "явное (explicit)" if EXPLICIT else "неявное (implicit)"

        cw = QWidget()
        self.setCentralWidget(cw)
        lay = QVBoxLayout(cw)
        lay.setContentsMargins(36, 28, 36, 20)
        lay.setSpacing(14)

        lbl_w = QLabel(f"Добро пожаловать, {user}!")
        lbl_w.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        lbl_w.setStyleSheet("color: #000000;")
        lay.addWidget(lbl_w)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background: #000000; border: none; max-height: 1px;")
        lay.addWidget(sep)

        info_lines = [

        ]
        for line in info_lines:
            lbl = QLabel(line)
            lbl.setStyleSheet("color: #333333; font-size: 12px; background: transparent;")
            lay.addWidget(lbl)

        lay.addStretch()

        btn = QPushButton("Выйти из системы")
        btn.clicked.connect(self._logout)
        lay.addWidget(btn, alignment=Qt.AlignmentFlag.AlignLeft)

        self._sb = QStatusBar()
        self._sb.showMessage("Готов")
        self.setStatusBar(self._sb)

    def _logout(self):
        self._auth.logout()
        if EXPLICIT:
            try:
                self._ml.unload()
                self._auth.unload()
            except:
                pass
        self.close()
        main()


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")

    try:
        if EXPLICIT:
            auth = AuthLibExplicit()
            auth.load(USERS_FILE)
            mlib = MenuLibExplicit()
            mlib.load(MENU_FILE)
        else:
            auth = AuthLib(USERS_FILE)
            mlib = MenuLib(MENU_FILE)
    except (FileNotFoundError, IOError) as e:
        QMessageBox.critical(None, "Ошибка загрузки библиотек", str(e))
        sys.exit(1)

    dlg = LoginDialog(auth)
    if dlg.exec() != QDialog.DialogCode.Accepted:
        sys.exit(0)

    win = MainWindow(mlib, auth)

    def status_cb(msg):
        win._sb.showMessage(msg)

    menu_bar = create_menu_bar(mlib, auth, status_cb, win)
    win.setMenuBar(menu_bar)

    win.show()
    win.raise_()
    win.activateWindow()

    QTimer.singleShot(100, lambda: menu_bar.update())

    app.exec()


if __name__ == "__main__":
    main()