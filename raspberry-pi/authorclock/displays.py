"""Output backends. Each has .size, .show(img, full_refresh) and .close()."""

import importlib
import os


class PngDisplay:
    """Writes each frame to a file. For testing on any computer."""

    def __init__(self, cfg):
        self.size = (int(cfg.get("width", 800)), int(cfg.get("height", 480)))
        self.path = cfg.get("png_path", "clock.png")

    def show(self, img, full_refresh=True):
        img.save(self.path)

    def close(self):
        pass


class EpdDisplay:
    """Waveshare e-Paper HAT through the official waveshare_epd Python library.

    model is the module name in waveshare_epd, e.g. "epd7in5_V2" (800x480),
    "epd7in5_HD" (880x528), "epd5in83_V2" (648x480) or "epd4in2_V2" (400x300).
    """

    def __init__(self, cfg):
        model = cfg.get("epd_model", "epd7in5_V2")
        mod = importlib.import_module(f"waveshare_epd.{model}")
        self.epd = mod.EPD()
        self.rotate = int(cfg.get("rotate", 0))
        w, h = self.epd.width, self.epd.height
        # The library reports the panel's native (landscape) size.
        self.size = (h, w) if self.rotate in (90, 270) else (w, h)
        self.partial_ok = bool(cfg.get("partial_refresh", True)) and hasattr(self.epd, "display_Partial")
        self.mode = None

    def _init(self, mode):
        if mode == self.mode:
            return
        if mode == "part":
            self.epd.init_part()
        elif hasattr(self.epd, "init_fast") and self.mode is not None:
            self.epd.init_fast()
        else:
            self.epd.init()
        self.mode = mode

    def show(self, img, full_refresh=True):
        if self.rotate:
            img = img.rotate(self.rotate, expand=True)
        img = img.convert("L").point(lambda v: 255 if v >= 140 else 0, mode="1")
        if full_refresh or not self.partial_ok:
            self._init("full")
            self.epd.display(self.epd.getbuffer(img))
        else:
            self._init("part")
            self.epd.display_Partial(self.epd.getbuffer(img), 0, 0,
                                     self.epd.width, self.epd.height)

    def close(self):
        try:
            self.epd.init()
            self.epd.Clear()
            self.epd.sleep()
        except Exception:
            pass


class ScreenDisplay:
    """Any HDMI/DSI screen, full screen through pygame (works without a desktop)."""

    def __init__(self, cfg):
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame
        self.pg = pygame
        pygame.display.init()
        pygame.mouse.set_visible(False)
        if cfg.get("fullscreen", True):
            info = pygame.display.Info()
            self.screen = pygame.display.set_mode((info.current_w, info.current_h),
                                                  pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(
                (int(cfg.get("width", 800)), int(cfg.get("height", 480))))
        self.size = self.screen.get_size()

    def show(self, img, full_refresh=True):
        rgb = img.convert("RGB")
        surf = self.pg.image.frombytes(rgb.tobytes(), rgb.size, "RGB")
        self.screen.blit(surf, (0, 0))
        self.pg.display.flip()

    def pump(self):
        """Keep the window responsive; returns False if asked to quit."""
        for ev in self.pg.event.get():
            if ev.type == self.pg.QUIT:
                return False
            if ev.type == self.pg.KEYDOWN and ev.key in (self.pg.K_ESCAPE, self.pg.K_q):
                return False
        return True

    def close(self):
        self.pg.quit()


def make_display(cfg):
    kind = cfg.get("type", "png")
    if kind == "epd":
        return EpdDisplay(cfg)
    if kind == "screen":
        return ScreenDisplay(cfg)
    return PngDisplay(cfg)
