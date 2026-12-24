import gzip, copy, pathlib, xml.etree.ElementTree as ET

def generate(project_path, track_name, output_path, mappings, device_index=0, template_path=None):
    root=ET.fromstring(gzip.open(project_path).read())
    tracks=[t for t in root.find("LiveSet/Tracks") if t.find("Name/EffectiveName") is not None and t.find("Name/EffectiveName").get("Value")==track_name]
    if len(tracks)!=1: raise ValueError("Track must be unique")
    source=tracks[0].find("DeviceChain/DeviceChain/Devices")
    if len(mappings)!=8: raise ValueError("Exactly eight macros required")
    if not template_path: raise ValueError("Provide a compatible instrument rack template ADG containing a device")
    template=pathlib.Path(template_path)
    doc=ET.fromstring(gzip.open(template).read()); rack=doc.find("GroupDevicePreset/Device/InstrumentGroupDevice")
    old=rack.find("Branches"); rack.remove(old); rack.append(copy.deepcopy(next(root.iter("InstrumentGroupDevice")).find("Branches"))); branch=rack.find("Branches/InstrumentBranch"); chain=branch.find("DeviceChain/MidiToAudioDeviceChain/Devices")
    chain.clear(); instrument=copy.deepcopy(source[device_index]); instrument.set("Id","0"); chain.append(instrument)
    branch.find("Name/EffectiveName").set("Value",track_name); rack.find("UserName").set("Value","DEVICE CONTROL")
    for i,m in enumerate(mappings):
        matches=list(instrument.iter(m["parameter"]));
        if "occurrence" in m: matches=[matches[m["occurrence"]]]
        if len(matches)!=1: raise ValueError(m["parameter"])
        target=matches[0]; manual=float(target.find("Manual").get("Value")); lo,hi=float(m["min"]),float(m["max"])
        if not lo<=manual<=hi or lo==hi: raise ValueError("Range excludes original value")
        for tag in ("KeyMidi","MidiControllerRange"):
            old=target.find(tag)
            if old is not None: target.remove(old)
        key=ET.Element("KeyMidi")
        for tag,val in [("PersistentKeyString",""),("IsNote","false"),("Channel",16),("NoteOrController",i),("LowerRangeNote",-1),("UpperRangeNote",-1),("ControllerMapMode",0)]: ET.SubElement(key,tag,Value=str(val))
        target.insert(1,key); rng=ET.Element("MidiControllerRange"); ET.SubElement(rng,"Min",Value=str(lo)); ET.SubElement(rng,"Max",Value=str(hi)); target.insert(3,rng)
        rack.find("MacroDisplayNames."+str(i)).set("Value",m["name"]); rack.find("MacroControls."+str(i)+"/Manual").set("Value",str(round(127*(manual-lo)/(hi-lo))))
    rack.remove(rack.find("Branches")); ET.SubElement(rack,"Branches")
    presets=doc.find("GroupDevicePreset/BranchPresets/InstrumentBranchPreset/DevicePresets"); preset=presets[0]; presets.clear(); presets.append(preset); device=preset.find("Device"); device.clear(); device.append(instrument)
    ref=preset.find("PresetRef"); ref.clear()
    out=pathlib.Path(output_path)
    if out.suffix.lower()!=".adg" or out.exists(): raise ValueError("New ADG path required")
    out.parent.mkdir(parents=True,exist_ok=True)
    with gzip.open(out,"wb") as f: f.write(ET.tostring(doc,encoding="utf-8",xml_declaration=True))
    return {"path":str(out),"macros":[m["name"] for m in mappings],"status":"experimental_unvalidated"}
