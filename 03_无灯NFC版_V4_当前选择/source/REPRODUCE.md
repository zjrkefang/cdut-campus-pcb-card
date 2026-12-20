# Reproduce V4

Python dependencies: shapely, Pillow, fonttools, gerbonara.
Windows font used: C:/Windows/Fonts/simhei.ttf. Update local font / EDA executable paths when moving machines.

Run build.py, native.py, run_eda.py open, run_eda.py invoke, run_eda.py close, then cam.py.
If EDA reports the board is not ready, retry invoke after opening.
The package-root native-project is the editable deliverable; this copy is for reproduction.
The full V2 geometry input is bundled and no V2/V3 workspace directory is required.
package.py performs authoring-workspace checks against prior release ZIP hashes and is not needed to regenerate the PCB or Gerber.

Gerber does not encode the order's selected finish or final board thickness. Use the Chinese README when ordering.
