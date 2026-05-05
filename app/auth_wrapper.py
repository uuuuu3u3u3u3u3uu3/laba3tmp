import ctypes
from pathlib import Path

def _load_lib():
    here = Path(__file__).parent
    candidates = [
        here / "libauth.dylib",
        here / "build" / "libauth.dylib",
        here.parent / "build" / "libauth.dylib",
    ]
    for path in candidates:
        if path.exists():
            return ctypes.CDLL(str(path))
    raise FileNotFoundError("libauth.dylib не найдена. Запустите build_libs.sh")

class AuthLib:
    def __init__(self, users_file="USERS.txt"):
        self._lib = _load_lib()
        self._setup_signatures()
        count = self._lib.auth_load(users_file.encode())
        if count < 0:
            raise IOError(f"Не удалось открыть файл пользователей: {users_file}")

    def _setup_signatures(self):
        lib = self._lib
        lib.auth_load.restype = ctypes.c_int
        lib.auth_load.argtypes = [ctypes.c_char_p]
        lib.auth_login.restype = ctypes.c_int
        lib.auth_login.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        lib.auth_current_user.restype = None
        lib.auth_current_user.argtypes = [ctypes.c_char_p, ctypes.c_int]
        lib.auth_item_status.restype = ctypes.c_int
        lib.auth_item_status.argtypes = [ctypes.c_char_p]
        lib.auth_logout.restype = None
        lib.auth_logout.argtypes = []

    def login(self, username, password):
        return bool(self._lib.auth_login(username.encode(), password.encode()))

    def logout(self):
        self._lib.auth_logout()

    def current_user(self):
        buf = ctypes.create_string_buffer(256)
        self._lib.auth_current_user(buf, 256)
        return buf.value.decode("utf-8", errors="replace")

    def item_status(self, menu_item):
        return self._lib.auth_item_status(menu_item.encode())

class AuthLibExplicit:
    def __init__(self):
        self._lib = None

    def load(self, users_file="USERS.txt"):
        self._lib = _load_lib()
        self._setup_signatures()
        count = self._lib.auth_load(users_file.encode())
        if count < 0:
            raise IOError(f"Не удалось открыть файл пользователей: {users_file}")
        return count

    def unload(self):
        self._lib = None

    def _setup_signatures(self):
        AuthLib._setup_signatures(self)

    def login(self, username, password):
        return AuthLib.login(self, username, password)

    def logout(self):
        AuthLib.logout(self)

    def current_user(self):
        return AuthLib.current_user(self)

    def item_status(self, menu_item):
        return AuthLib.item_status(self, menu_item)