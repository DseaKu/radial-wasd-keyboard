OPENSCAD ?= /Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD

.PHONY: all b3d demo

all:
	for p in case stick_plate stick_carrier knob bottom; do \
	  $(OPENSCAD) -o $$p.stl -D "part=\"$$p\"" body.scad; \
	done

# Build case and bottom plate with build123d and run clearance checks
b3d:
	b3d/.venv/bin/python b3d/case.py
	b3d/.venv/bin/python b3d/check.py

# Turntable GIF for the README (needs ImageMagick "magick")
demo:
	rm -rf frames && mkdir frames
	$(OPENSCAD) --animate 36 --imgsize=640,480 --projection=p --camera=11.26,-16.20,19.49,55,0,25,400 --colorscheme=Tomorrow -o frames/f.png demo.scad
	magick -delay 8 -loop 0 frames/f*.png -layers Optimize ../docs/keyboard_demo.gif
	rm -rf frames
