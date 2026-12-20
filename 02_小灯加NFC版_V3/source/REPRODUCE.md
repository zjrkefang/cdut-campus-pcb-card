# Reproduction

Python dependencies: shapely, numpy, Pillow, fonttools, pymupdf, gerbonara.
Windows font path: C:/Windows/Fonts/simhei.ttf. Update the EDA executable and Python paths for your machine.

Run design.py, route.py, verify.py, build.py, native.py, documents.py in that order.
Then run run_eda.py open; run_eda.py invoke check_export.js; cam.py; run_eda.py close.
package.py is a release packager intended for the authoring workspace and expects all validation reports and previews; the editable production files are already in the package parent directory.

The embedded V2 geometry is an input reference. V2 was preserved in the original workspace.
The source/native-project copy exists for reproduction; the package-root native-project is the user-facing deliverable.
