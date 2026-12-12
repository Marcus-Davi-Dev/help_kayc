"""Substituto MÍNIMO do pygame, só para rodar os testes de fumaça onde o pygame não está instalado.
NÃO desenha nada: serve para exercitar a lógica de telas/eventos e medir larguras de texto (PIL)."""
try:
    from PIL import ImageFont
except ImportError:
    ImageFont = None

SRCALPHA = 1; SCALED = 2; RESIZABLE = 4
QUIT = 1; KEYDOWN = 2; MOUSEBUTTONDOWN = 3; MOUSEBUTTONUP = 5; MOUSEMOTION = 6; MOUSEWHEEL = 4
FINGERDOWN = 20; WINDOWFOCUSLOST = 21; WINDOWFOCUSGAINED = 22; TEXTINPUT = 23
K_BACKSPACE = 8; K_RETURN = 13; K_TAB = 9; K_ESCAPE = 27; K_F11 = 300
K_LEFT = 276; K_RIGHT = 275; K_UP = 273; K_DOWN = 274
SYSTEM_CURSOR_HAND = 1; SYSTEM_CURSOR_ARROW = 0
LOG = []
CORES = set()          # toda cor RGB usada em desenho/texto (para auditar o tema)


def _registrar(c):
    if isinstance(c, tuple) and len(c) in (3, 4) and all(isinstance(v, int) for v in c[:3]):
        CORES.add(tuple(c[:3]))


class error(Exception):
    pass


class Rect:
    def __init__(self, *a):
        if len(a) == 1:
            a = (a[0].x, a[0].y, a[0].w, a[0].h) if isinstance(a[0], Rect) else tuple(a[0])
        self.x, self.y, self.w, self.h = a
    width = property(lambda s: s.w); height = property(lambda s: s.h)
    right = property(lambda s: s.x + s.w); bottom = property(lambda s: s.y + s.h)
    centerx = property(lambda s: s.x + s.w / 2); centery = property(lambda s: s.y + s.h / 2)
    center = property(lambda s: (s.x + s.w / 2, s.y + s.h / 2))
    topleft = property(lambda s: (s.x, s.y)); topright = property(lambda s: (s.x + s.w, s.y))

    def collidepoint(self, *p: tuple[int, int]):
        px, py = p[0] if len(p) == 1 else p
        return self.x <= px < self.x + self.w and self.y <= py < self.y + self.h

    def inflate(self, a: float, b: float):
        return Rect(self.x - a / 2, self.y - b / 2, self.w + a, self.h + b)


class Surf:
    def __init__(self, size=(10, 10), flags=0, texto: str | None = None):
        self.size = size; self.texto = texto
    def get_size(self): return self.size
    def copy(self): return Surf(self.size)
    def blit(self, o, pos: tuple[int, int], area: tuple[int, int] | None = None):
        if getattr(o, "texto", None):
            LOG.append((o.texto, pos[0], pos[1], o.size[0]))
    def fill(self, c): _registrar(c)
    def set_alpha(self, a: float): pass
    def set_clip(self, r: float): pass
    def get_clip(self): return Rect(0, 0, 1000, 730)
    def convert(self): return self
    def convert_alpha(self): return self


Surface = Surf


class Font:
    def __init__(self, size: int, bold: bool):
        self.size_ = size
        p = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
        try:
            self.f = ImageFont.truetype(p, size) if ImageFont else None
        except OSError:
            self.f = None
    def size(self, t: str):
        return (int(self.f.getlength(t)) if self.f else int(len(t) * self.size_ * 0.6), int(self.size_ * 1.2))
    def render(self, texto: str, antialias: bool, cor: tuple[int, int, int]):
        _registrar(cor)
        return Surf(self.size(texto), texto=texto)


class font:
    SysFont = staticmethod(lambda n, size, bold=False: Font(size, bold))
    init = staticmethod(lambda: None)


class _D:
    def __getattr__(self, n):
        def desenhar(*a, **k):
            if len(a) > 1:
                _registrar(a[1])
        return desenhar
draw = _D()


class display:
    titulo = None
    set_caption = staticmethod(lambda t, *a: setattr(display, "titulo", t))
    set_mode = staticmethod(lambda *a, **k: Surf((1000, 730)))
    get_surface = staticmethod(lambda: Surf())
    flip = staticmethod(lambda: None)
    toggle_fullscreen = staticmethod(lambda: None)


class mouse:
    pos = (0, 0)
    get_pos = staticmethod(lambda: mouse.pos)
    get_pressed = staticmethod(lambda: (False, False, False))
    set_cursor = staticmethod(lambda c: None)


class key:
    ativo = False
    @staticmethod
    def start_text_input(): key.ativo = True
    @staticmethod
    def stop_text_input(): key.ativo = False


class time:
    ticks = 0
    get_ticks = staticmethod(lambda: time.ticks)
    class Clock:
        def tick(self, f):
            time.ticks += 16
            return 16


def init(): pass
def quit(): pass


class Ev:
    def __init__(self, type, **k):
        self.type = type; self.button = 1; self.unicode = ""; self.key = 0; self.pos = (0, 0); self.y = 0
        self.__dict__.update(k)


class event:
    Event = Ev
    get = staticmethod(lambda: [])


class version:
    ver = "SIMULADO (sem significado)"
