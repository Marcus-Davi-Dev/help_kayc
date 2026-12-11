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
    def __init__(s, *a):
        if len(a) == 1:
            a = (a[0].x, a[0].y, a[0].w, a[0].h) if isinstance(a[0], Rect) else tuple(a[0])
        s.x, s.y, s.w, s.h = a
    width = property(lambda s: s.w); height = property(lambda s: s.h)
    right = property(lambda s: s.x + s.w); bottom = property(lambda s: s.y + s.h)
    centerx = property(lambda s: s.x + s.w / 2); centery = property(lambda s: s.y + s.h / 2)
    center = property(lambda s: (s.x + s.w / 2, s.y + s.h / 2))
    topleft = property(lambda s: (s.x, s.y)); topright = property(lambda s: (s.x + s.w, s.y))

    def collidepoint(s, *p):
        px, py = p[0] if len(p) == 1 else p
        return s.x <= px < s.x + s.w and s.y <= py < s.y + s.h

    def inflate(s, a, b):
        return Rect(s.x - a / 2, s.y - b / 2, s.w + a, s.h + b)


class Surf:
    def __init__(s, size=(10, 10), flags=0, texto=None):
        s.size = size; s.texto = texto
    def get_size(s): return s.size
    def copy(s): return Surf(s.size)
    def blit(s, o, pos, area=None):
        if getattr(o, "texto", None):
            LOG.append((o.texto, pos[0], pos[1], o.size[0]))
    def fill(s, c): _registrar(c)
    def set_alpha(s, a): pass
    def set_clip(s, r): pass
    def get_clip(s): return Rect(0, 0, 1000, 730)
    def convert(s): return s
    def convert_alpha(s): return s


Surface = Surf


class Font:
    def __init__(s, size, bold):
        s.size_ = size
        p = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else "")
        try:
            s.f = ImageFont.truetype(p, size) if ImageFont else None
        except OSError:
            s.f = None
    def size(s, t):
        return (int(s.f.getlength(t)) if s.f else int(len(t) * s.size_ * 0.6), int(s.size_ * 1.2))
    def render(s, t, aa, c):
        _registrar(c)
        return Surf(s.size(t), texto=t)


class font:
    SysFont = staticmethod(lambda n, size, bold=False: Font(size, bold))
    init = staticmethod(lambda: None)


class _D:
    def __getattr__(s, n):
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
        def tick(s, f):
            time.ticks += 16
            return 16


def init(): pass
def quit(): pass


class Ev:
    def __init__(s, type, **k):
        s.type = type; s.button = 1; s.unicode = ""; s.key = 0; s.pos = (0, 0); s.y = 0
        s.__dict__.update(k)


class event:
    Event = Ev
    get = staticmethod(lambda: [])


class version:
    ver = "SIMULADO (sem significado)"
