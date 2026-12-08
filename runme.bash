#!/bin/bash
python3 ./ascii_text_glfw.py --clock --font font_amber.bmp --caps \
    --format "%Y%m%d %a %H:%M" -H 15 --noborder --top $* &
#python3 ./ascii_text_glfw.py --font font_amber.bmp hello
