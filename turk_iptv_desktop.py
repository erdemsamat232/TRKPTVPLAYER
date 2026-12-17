import sys
import os
import importlib.util

internal_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_internal")
if internal_dir not in sys.path:
    sys.path.insert(0, internal_dir)
os.chdir(internal_dir)

target_path = os.path.join(internal_dir, "turk_iptv_desktop.py")
spec = importlib.util.spec_from_file_location("turk_iptv_desktop_inner", target_path)
mod = importlib.util.module_from_spec(spec)
sys.modules["turk_iptv_desktop_inner"] = mod
spec.loader.exec_module(mod)

if __name__ == "__main__":
    mod.main()
