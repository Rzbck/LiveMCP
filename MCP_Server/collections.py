import pathlib, xml.etree.ElementTree as E, shutil, time
R="{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
A="{https://ns.ableton.com/xmp/fs-resources/1.0/}"
from MCP_Server.paths import user_library, require_closed

def manage(relative_path: str, colors: list[int] | None = None):
    ROOT=user_library()
    candidates=[]
    for p in (ROOT/"Ableton Folder Info").glob("*.xmp"):
        if E.parse(p).findtext(".//"+A+"resource")=="folder": candidates.append(p)
    if len(candidates)!=1: raise RuntimeError("Expected one existing User Library folder metadata file")
    META=candidates[0]
    if colors is not None: require_closed()
    path=(ROOT/relative_path).resolve()
    rel=path.relative_to(ROOT.resolve()).as_posix()
    if not path.is_file(): raise ValueError("Preset not found")
    tree=E.parse(META); bag=tree.find(".//"+A+"items/"+R+"Bag")
    item=next((x for x in bag if x.findtext(A+"filePath")==rel),None)
    if colors is None: return {"path":rel,"colors":[] if item is None else [int(x.text) for x in item.find(A+"colors/"+R+"Bag")]}
    if any(type(x) is not int or not 1<=x<=7 for x in colors): raise ValueError("Invalid color")
    if item is None:
        item=E.SubElement(bag,R+"li",{R+"parseType":"Resource"}); E.SubElement(item,A+"filePath").text=rel; E.SubElement(E.SubElement(item,A+"colors"),R+"Bag")
    cb=item.find(A+"colors/"+R+"Bag"); cb.clear()
    for color in sorted(set(colors)): E.SubElement(cb,R+"li").text=str(color)
    backup= META.with_suffix(".xmp.bak-"+str(time.time_ns())); shutil.copy2(META,backup)
    for prefix,uri in [("rdf",R[1:-1]),("ablFR",A[1:-1]),("x","adobe:ns:meta/"),("dc","http://purl.org/dc/elements/1.1/"),("xmp","http://ns.adobe.com/xap/1.0/")]: E.register_namespace(prefix,uri)
    tmp=META.with_suffix(".tmp"); tree.write(tmp,encoding="utf-8",xml_declaration=True); tmp.replace(META)
    return manage(rel)
