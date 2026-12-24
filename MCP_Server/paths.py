import os, pathlib, subprocess, xml.etree.ElementTree as ET

def preferences():
    override=os.getenv("LIVEMCP_LIBRARY_CFG")
    if override: return pathlib.Path(override).expanduser().resolve(strict=True)
    root=pathlib.Path(os.environ["APPDATA"])/"Ableton" if os.name=="nt" else pathlib.Path.home()/"Library/Preferences/Ableton"
    candidates=list(root.glob("Live */Preferences/Library.cfg"))
    if not candidates: raise RuntimeError("Set LIVEMCP_LIBRARY_CFG to your Library.cfg")
    return max(candidates,key=lambda p:p.stat().st_mtime)

def user_library():
    override=os.getenv("LIVEMCP_USER_LIBRARY")
    if override: return pathlib.Path(override).expanduser().resolve(strict=True)
    node=ET.parse(preferences()).find(".//UserLibrary/LibraryProject")
    return (pathlib.Path(node.find("ProjectPath").get("Value"))/node.find("ProjectName").get("Value")).resolve(strict=True)

def require_closed():
    cmd=["tasklist"] if os.name=="nt" else ["ps","-axo","comm"]
    output=subprocess.check_output(cmd,text=True,errors="replace").lower()
    if "ableton live" in output or "/macos/live" in output: raise RuntimeError("Close Ableton Live first")
