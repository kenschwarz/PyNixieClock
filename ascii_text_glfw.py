#!/usr/bin/env python3
"""
Render a string from the command line with OpenGL (GLFW window), using a BMP
font atlas as the texture.  GLFW version of ascii_text.py.

Usage:
    python ascii_text_glfw.py "Hello, World!" --height 48
    python ascii_text_glfw.py --clock --height 64   # live date and time
    python ascii_text_glfw.py "Hi" --noborder       # borderless window
    python ascii_text_glfw.py "Hello" --caps                 # HELLO
    python ascii_text_glfw.py --clock --format "%A %H:%M"   # custom clock format
    python ascii_text_glfw.py "Hi" --top            # always on top of other windows
    python ascii_text_glfw.py --make-font           # (re)create font.bmp only

The atlas (font.bmp) holds ASCII 32..127 in a 16 x 6 grid of equal cells,
bright glyphs on black (cell size may be anything; see make_atlas.py). It is created automatically if it does not exist.
The BMP is written and parsed with the standard library only.

Requirements: Python 3, the `glfw` bindings and PyOpenGL.
  Any OS:         pip install glfw PyOpenGL     (use a venv on Debian 12+)
  Debian/Ubuntu:  sudo apt install python3-glfw python3-opengl
                  (if python3-glfw is unavailable, use the pip/venv route)
The pip `glfw` wheel bundles the GLFW library for Windows, macOS and Linux.
OpenGL and GLFW are not in the Python standard library.
"""
import argparse
import os
import struct
import sys
import time

# --------------------------------------------------------------------------
# Classic 5x7 font, ASCII 32..126. Each glyph = 5 column bytes, bit 0 = top.
# --------------------------------------------------------------------------
FONT_5X7 = [
    (0x00,0x00,0x00,0x00,0x00),(0x00,0x00,0x5F,0x00,0x00),(0x00,0x07,0x00,0x07,0x00),
    (0x14,0x7F,0x14,0x7F,0x14),(0x24,0x2A,0x7F,0x2A,0x12),(0x23,0x13,0x08,0x64,0x62),
    (0x36,0x49,0x56,0x20,0x50),(0x00,0x08,0x07,0x03,0x00),(0x00,0x1C,0x22,0x41,0x00),
    (0x00,0x41,0x22,0x1C,0x00),(0x2A,0x1C,0x7F,0x1C,0x2A),(0x08,0x08,0x3E,0x08,0x08),
    (0x00,0x80,0x70,0x30,0x00),(0x08,0x08,0x08,0x08,0x08),(0x00,0x00,0x60,0x60,0x00),
    (0x20,0x10,0x08,0x04,0x02),(0x3E,0x51,0x49,0x45,0x3E),(0x00,0x42,0x7F,0x40,0x00),
    (0x72,0x49,0x49,0x49,0x46),(0x21,0x41,0x49,0x4D,0x33),(0x18,0x14,0x12,0x7F,0x10),
    (0x27,0x45,0x45,0x45,0x39),(0x3C,0x4A,0x49,0x49,0x31),(0x41,0x21,0x11,0x09,0x07),
    (0x36,0x49,0x49,0x49,0x36),(0x46,0x49,0x49,0x29,0x1E),(0x00,0x00,0x14,0x00,0x00),
    (0x00,0x40,0x34,0x00,0x00),(0x00,0x08,0x14,0x22,0x41),(0x14,0x14,0x14,0x14,0x14),
    (0x00,0x41,0x22,0x14,0x08),(0x02,0x01,0x59,0x09,0x06),(0x3E,0x41,0x5D,0x59,0x4E),
    (0x7C,0x12,0x11,0x12,0x7C),(0x7F,0x49,0x49,0x49,0x36),(0x3E,0x41,0x41,0x41,0x22),
    (0x7F,0x41,0x41,0x41,0x3E),(0x7F,0x49,0x49,0x49,0x41),(0x7F,0x09,0x09,0x09,0x01),
    (0x3E,0x41,0x41,0x51,0x73),(0x7F,0x08,0x08,0x08,0x7F),(0x00,0x41,0x7F,0x41,0x00),
    (0x20,0x40,0x41,0x3F,0x01),(0x7F,0x08,0x14,0x22,0x41),(0x7F,0x40,0x40,0x40,0x40),
    (0x7F,0x02,0x1C,0x02,0x7F),(0x7F,0x04,0x08,0x10,0x7F),(0x3E,0x41,0x41,0x41,0x3E),
    (0x7F,0x09,0x09,0x09,0x06),(0x3E,0x41,0x51,0x21,0x5E),(0x7F,0x09,0x19,0x29,0x46),
    (0x26,0x49,0x49,0x49,0x32),(0x03,0x01,0x7F,0x01,0x03),(0x3F,0x40,0x40,0x40,0x3F),
    (0x1F,0x20,0x40,0x20,0x1F),(0x3F,0x40,0x38,0x40,0x3F),(0x63,0x14,0x08,0x14,0x63),
    (0x03,0x04,0x78,0x04,0x03),(0x61,0x59,0x49,0x4D,0x43),(0x00,0x7F,0x41,0x41,0x41),
    (0x02,0x04,0x08,0x10,0x20),(0x00,0x41,0x41,0x41,0x7F),(0x04,0x02,0x01,0x02,0x04),
    (0x40,0x40,0x40,0x40,0x40),(0x00,0x03,0x07,0x08,0x00),(0x20,0x54,0x54,0x78,0x40),
    (0x7F,0x28,0x44,0x44,0x38),(0x38,0x44,0x44,0x44,0x28),(0x38,0x44,0x44,0x28,0x7F),
    (0x38,0x54,0x54,0x54,0x18),(0x00,0x08,0x7E,0x09,0x02),(0x18,0xA4,0xA4,0x9C,0x78),
    (0x7F,0x08,0x04,0x04,0x78),(0x00,0x44,0x7D,0x40,0x00),(0x20,0x40,0x40,0x3D,0x00),
    (0x7F,0x10,0x28,0x44,0x00),(0x00,0x41,0x7F,0x40,0x00),(0x7C,0x04,0x78,0x04,0x78),
    (0x7C,0x08,0x04,0x04,0x78),(0x38,0x44,0x44,0x44,0x38),(0xFC,0x18,0x24,0x24,0x18),
    (0x18,0x24,0x24,0x18,0xFC),(0x7C,0x08,0x04,0x04,0x08),(0x48,0x54,0x54,0x54,0x24),
    (0x04,0x04,0x3F,0x44,0x24),(0x3C,0x40,0x40,0x20,0x7C),(0x1C,0x20,0x40,0x20,0x1C),
    (0x3C,0x40,0x30,0x40,0x3C),(0x44,0x28,0x10,0x28,0x44),(0x4C,0x90,0x90,0x90,0x7C),
    (0x44,0x64,0x54,0x4C,0x44),(0x00,0x08,0x36,0x41,0x00),(0x00,0x00,0x77,0x00,0x00),
    (0x00,0x41,0x36,0x08,0x00),(0x02,0x01,0x02,0x04,0x02),
]
assert len(FONT_5X7) == 95

FIRST_CHAR = 32
GRID_COLS, GRID_ROWS = 16, 6          # 96 cells: ASCII 32..127
# Atlas convention: every cell holds one character including its own spacing.
# A character advances one cell width, and the cell's width:height ratio sets
# the character's proportions.  The built-in atlas uses 24x32 pixel cells
# (a 5x7 font in a 6x8 grid, scaled 4x).
CELL_W, CELL_H = 24, 32
FONT_COLS, FONT_ROWS = 6, 8

CLOCK_FORMAT = "%Y-%m-%d %H:%M:%S"


CAPS = False                                    # set by --caps


def clock_text():
    out = time.strftime(CLOCK_FORMAT)
    return out.upper() if CAPS else out


DEFAULT_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "font.bmp")


# --------------------------------------------------------------------------
# BMP writing / reading (24-bit uncompressed, standard library only)
# --------------------------------------------------------------------------
def make_font_bmp(path):
    scale = CELL_H // FONT_ROWS
    w, h = GRID_COLS * CELL_W, GRID_ROWS * CELL_H
    rows = []                                   # top-to-bottom
    for y in range(h):
        row = bytearray()
        cy, py = divmod(y, CELL_H)
        fy = py // scale
        for x in range(w):
            cx, px = divmod(x, CELL_W)
            fx = px // scale
            idx = cy * GRID_COLS + cx
            on = False
            if idx < 95 and fx < 5:
                on = (FONT_5X7[idx][fx] >> fy) & 1
            row += b"\xff\xff\xff" if on else b"\x00\x00\x00"
        row += b"\x00" * (-len(row) % 4)        # rows padded to 4 bytes
        rows.append(bytes(row))
    pixels = b"".join(reversed(rows))           # BMP is stored bottom-up
    offset = 14 + 40
    with open(path, "wb") as f:
        f.write(b"BM" + struct.pack("<IHHI", offset + len(pixels), 0, 0, offset))
        f.write(struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(pixels),
                            2835, 2835, 0, 0))
        f.write(pixels)


def load_bmp_rgba(path):
    """Return (width, height, RGBA bytes top row first, is_grayscale).

    The atlas's own colours are kept; alpha = brightest colour channel, so
    dark background pixels are transparent.
    """
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] != b"BM":
        raise ValueError("not a BMP file")
    offset = struct.unpack_from("<I", data, 10)[0]
    _, w, h, _, bpp, comp = struct.unpack_from("<IiiHHI", data, 14)
    if bpp != 24 or comp != 0:
        raise ValueError("only uncompressed 24-bit BMP files are supported")
    bottom_up = h > 0
    h = abs(h)
    stride = (w * 3 + 3) & ~3
    out = bytearray()
    gray = True
    order = range(h - 1, -1, -1) if bottom_up else range(h)
    for r in order:
        row = data[offset + r * stride: offset + r * stride + w * 3]
        b, g, rr = row[0::3], row[1::3], row[2::3]
        gray = gray and rr == g == b
        px = bytearray(w * 4)
        px[0::4], px[1::4], px[2::4] = rr, g, b
        px[3::4] = bytes(map(max, rr, g, b))
        out += px
    return w, h, bytes(out), gray


# --------------------------------------------------------------------------
# OpenGL rendering with GLFW
# --------------------------------------------------------------------------
def run(text, height, font_path, clock=False, noborder=False, top=False):
    import glfw
    from OpenGL.GL import (
        glGenTextures, glBindTexture, glTexParameteri, glTexImage2D, glEnable,
        glBlendFunc, glClearColor, glClear, glViewport, glMatrixMode,
        glLoadIdentity, glOrtho, glBegin, glEnd, glTexCoord2f, glVertex2f,
        glColor3f, glTexEnvf, GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER,
        GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE, GL_BLEND,
        GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_COLOR_BUFFER_BIT,
        GL_PROJECTION, GL_MODELVIEW, GL_QUADS, GL_TEXTURE_ENV,
        GL_TEXTURE_ENV_MODE, GL_MODULATE, GL_UNPACK_ALIGNMENT, glPixelStorei,
    )

    if not os.path.exists(font_path):
        make_font_bmp(font_path)
    tex_w, tex_h, rgba, gray_atlas = load_bmp_rgba(font_path)
    cell_w, cell_h = tex_w // GRID_COLS, tex_h // GRID_ROWS

    if clock:
        text = clock_text()                     # fixed width, so size once

    adv = height * cell_w / cell_h              # advance = one cell width
    win_h = height                              # no margin: text fills the window

    def width_for(n):
        return max(int(round(adv * n)), 1)

    win_w = width_for(len(text))
    cur_len = {"n": len(text)}                  # characters the window is sized for

    if not glfw.init():
        sys.exit("Could not initialise GLFW (is a display available?)")
    if noborder:
        glfw.window_hint(glfw.DECORATED, glfw.FALSE)
    if top:
        glfw.window_hint(glfw.FLOATING, glfw.TRUE)      # keep above other windows
    window = glfw.create_window(win_w, win_h, "ASCII text", None, None)
    if not window:
        glfw.terminate()
        sys.exit("Could not create a GLFW window / OpenGL context")
    glfw.make_context_current(window)
    glfw.swap_interval(1)

    # --- keyboard: Esc or Q quits
    def on_key(win, key, scancode, action, mods):
        if action == glfw.PRESS and key in (glfw.KEY_ESCAPE, glfw.KEY_Q):
            glfw.set_window_should_close(win, True)
    glfw.set_key_callback(window, on_key)

    # --- left-button drag moves the window (useful when borderless)
    drag = {"on": False, "x": 0.0, "y": 0.0}

    def on_button(win, button, action, mods):
        if button == glfw.MOUSE_BUTTON_LEFT:
            drag["on"] = action == glfw.PRESS
            if drag["on"]:
                drag["x"], drag["y"] = glfw.get_cursor_pos(win)

    def on_cursor(win, x, y):
        if drag["on"]:
            wx, wy = glfw.get_window_pos(win)
            glfw.set_window_pos(win, int(wx + x - drag["x"]),
                                int(wy + y - drag["y"]))

    if noborder:
        glfw.set_mouse_button_callback(window, on_button)
        glfw.set_cursor_pos_callback(window, on_cursor)

    # --- texture
    tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, tex_w, tex_h, 0,
                 GL_RGBA, GL_UNSIGNED_BYTE, rgba)
    glEnable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glTexEnvf(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)
    glClearColor(0.05, 0.05, 0.1, 1.0)

    u_span = cell_w / tex_w
    v_span = cell_h / tex_h

    def draw():
        shown = clock_text() if clock else text
        if clock and len(shown) != cur_len["n"]:
            # A --format with variable width (e.g. %A, %B) changes the length.
            cur_len["n"] = len(shown)
            glfw.set_window_size(window, width_for(len(shown)), win_h)
        fbw, fbh = glfw.get_framebuffer_size(window)    # pixels (HiDPI aware)
        ww, wh = glfw.get_window_size(window)           # screen units
        glViewport(0, 0, fbw, fbh)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0, ww, wh, 0, -1, 1)                    # origin top-left, y down
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        glClear(GL_COLOR_BUFFER_BIT)
        if gray_atlas:                                  # monochrome atlas: tint it
            glColor3f(1.0, 1.0, 0.6)
        else:                                           # coloured atlas: as is
            glColor3f(1.0, 1.0, 1.0)
        # Stretch the text to fill the whole window (no border): each of the
        # n characters gets an equal share of the width, and the full height.
        cw, chh = ww / max(len(shown), 1), float(wh)
        x, y = 0.0, 0.0
        glBegin(GL_QUADS)
        for ch in shown:
            code = ord(ch)
            if not (FIRST_CHAR <= code <= 127):
                code = ord("?")
            idx = code - FIRST_CHAR
            col, row = idx % GRID_COLS, idx // GRID_COLS
            u0, v0 = col * cell_w / tex_w, row * cell_h / tex_h
            u1, v1 = u0 + u_span, v0 + v_span
            glTexCoord2f(u0, v0); glVertex2f(x, y)
            glTexCoord2f(u1, v0); glVertex2f(x + cw, y)
            glTexCoord2f(u1, v1); glVertex2f(x + cw, y + chh)
            glTexCoord2f(u0, v1); glVertex2f(x, y + chh)
            x += cw
        glEnd()

    try:
        while not glfw.window_should_close(window):
            draw()
            glfw.swap_buffers(window)
            if clock:
                glfw.wait_events_timeout(0.1)           # refresh ~10x/second
            else:
                glfw.wait_events_timeout(0.5)           # also redraws on expose
    finally:
        glfw.terminate()


def main():
    global CLOCK_FORMAT, CAPS
    p = argparse.ArgumentParser(description="Render text with an OpenGL BMP font texture (GLFW).")
    p.add_argument("text", nargs="?", help="string to render (ASCII 32-127)")
    p.add_argument("--height", "-H", type=int, default=32,
                   help="character height in pixels (default 32)")
    p.add_argument("--clock", action="store_true",
                   help="show the current date and time (continually updated) "
                        "instead of the text string")
    help_fmt = ("strftime format for --clock, replacing the default ("
                + CLOCK_FORMAT + '); e.g. --format "%A %H:%M"')
    p.add_argument("--format", metavar="FMT",
                   help=help_fmt.replace("%", "%%"))   # argparse expands '%'
    p.add_argument("--caps", action="store_true",
                   help="show all letters in capitals (the text string, or "
                        "the formatted --clock output, e.g. WEDNESDAY, NOV, PM)")
    p.add_argument("--noborder", action="store_true",
                   help="open a borderless window; drag with the left mouse "
                        "button, Esc or q to quit")
    p.add_argument("--top", action="store_true",
                   help="keep the window on top of all other windows")
    p.add_argument("--font", default=DEFAULT_FONT, help="path to the BMP font atlas")
    p.add_argument("--make-font", action="store_true",
                   help="write the BMP font atlas and exit")
    args = p.parse_args()

    if args.make_font:
        make_font_bmp(args.font)
        print("Wrote", args.font)
        return
    if args.text is None and not args.clock:
        p.error("text is required unless --clock is given")
    if args.height < 1:
        p.error("--height must be positive")
    if args.format is not None:
        if not args.clock:
            p.error("--format can only be used together with --clock")
        CLOCK_FORMAT = args.format              # redefine the default format
        try:
            if not clock_text():
                p.error("--format produces empty output")
        except ValueError as e:
            p.error("invalid --format: %s" % e)
    CAPS = args.caps
    text = args.text or ""
    if CAPS:
        text = text.upper()
    try:
        run(text, args.height, args.font, clock=args.clock,
            noborder=args.noborder, top=args.top)
    except ImportError as e:
        sys.exit("Missing module (%s).\n"
                 "Install with: pip install glfw PyOpenGL   (use a venv on Debian 12+)\n"
                 "or on Debian/Ubuntu: sudo apt install python3-glfw python3-opengl" % e)


if __name__ == "__main__":
    main()
