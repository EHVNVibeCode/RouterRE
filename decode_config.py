import os
import runpy
import sys

REPO = r"Z:\VMShare\Router\zte-config-utility-viettel"
sys.path.insert(0, REPO)
runpy.run_path(os.path.join(REPO, "examples", "decode.py"), run_name="__main__")
