.PHONY: all b3d check

all:
	b3d/.venv/bin/python b3d/case.py
	b3d/.venv/bin/python b3d/parts.py
	b3d/.venv/bin/python b3d/check.py

b3d: all

check:
	b3d/.venv/bin/python b3d/check.py
