import ctypes
from pathlib import Path

def _load_lib():
    here = Path(__file__).parent
    candidates = [
        here / "libmenu.dylib",
        here / "build" / "libmenu.dylib",
        here.parent / "build" / "libmenu.dylib",
    ]
    for path in candidates:
        if path.exists():
            return ctypes.CDLL(str(path))
    raise FileNotFoundError("libmenu.dylib не найдена. Запустите build_libs.sh")

class MenuLib:
    def __init__(self, menu_file="menu.txt"):
        self._lib = _load_lib()
        self._setup_signatures()
        count = self._lib.menu_load(menu_file.encode())
        if count < 0:
            raise IOError(f"Не удалось открыть файл меню: {menu_file}")

    def _setup_signatures(self):
        lib = self._lib
        lib.menu_load.restype = ctypes.c_int
        lib.menu_load.argtypes = [ctypes.c_char_p]
        lib.menu_count.restype = ctypes.c_int
        lib.menu_count.argtypes = []
        lib.menu_item_level.restype = ctypes.c_int
        lib.menu_item_level.argtypes = [ctypes.c_int]
        for fn in ("menu_item_title_ru", "menu_item_title_en", "menu_item_handler"):
            f = getattr(lib, fn)
            f.restype = None
            f.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]

    def count(self):
        return self._lib.menu_count()

    def level(self, i):
        return self._lib.menu_item_level(i)

    def status(self, i):
        return self._lib.menu_item_status(i)

    def _get_str(self, fn, i):
        buf = ctypes.create_string_buffer(256)
        getattr(self._lib, fn)(i, buf, 256)
        return buf.value.decode("utf-8", errors="replace").strip()

    def title_ru(self, i):
        return self._get_str("menu_item_title_ru", i)

    def title_en(self, i):
        return self._get_str("menu_item_title_en", i)

    def handler(self, i):
        return self._get_str("menu_item_handler", i)

    def all_items(self):
        return [
            {
                "i": i,
                "level": self.level(i),
                "status": self.status(i),
                "title_ru": self.title_ru(i),
                "title_en": self.title_en(i),
                "handler": self.handler(i)
            }
            for i in range(self.count())
        ]

class MenuLibExplicit:
    def __init__(self):
        self._lib = None

    def load(self, menu_file="menu.txt"):
        self._lib = _load_lib()
        self._setup_signatures()
        count = self._lib.menu_load(menu_file.encode())
        if count < 0:
            raise IOError(f"Не удалось открыть файл меню: {menu_file}")
        return count

    def unload(self):
        self._lib = None

    def _setup_signatures(self):
        MenuLib._setup_signatures(self)

    def count(self):
        return MenuLib.count(self)

    def level(self, i):
        return MenuLib.level(self, i)

    def status(self, i):
        return MenuLib.status(self, i)

    def title_ru(self, i):
        return MenuLib.title_ru(self, i)

    def title_en(self, i):
        return MenuLib.title_en(self, i)

    def handler(self, i):
        return MenuLib.handler(self, i)

    def all_items(self):
        return MenuLib.all_items(self)