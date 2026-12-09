#!/usr/bin/env python3
"""Experimental Arabic resource insertion into a COPY of a signed APKs ZIP.

Uses three independently prepared archives, and then zipalign/apksigner. This
has NOT been tested on the game APK/OBB or an Android device. Failure must not
be interpreted as a successful localization. Does not overwrite input files.
"""
import argparse
import copy
import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from nctt_replace_probe import replace as replace_nctt
from sign_split_apks import sign_archive, apk_members

TARGETS = {
 'Fables_android-adreno_Menu_data.ttarch2': ('menu-arabic-probe.ttarch2','a4b53a762cf14a17eba69fbc6feb5844be9ec389bfddbbbed0992d98a4e08ed9'),
 'Fables_android-adreno_Fables101_data.ttarch2': ('english-visual-probe.ttarch2','7c2f8b74357d319c2b29b925b9f984151349f016800a148b8bbf66814a194499'),
 'Fables_android-mali_Project_all.ttarch2': ('project-font-probe.ttarch2','ea6f8229c42d829796fef1caea2d2e6ee98515680c5926da31213744ab096644')}

def stream_copy(source, dest): shutil.copyfileobj(source,dest,1024*1024)

def copy_entry(z, entry, output):
    with z.open(entry) as src, open(output,'xb') as dst: stream_copy(src,dst)

def rewrite_zip(source, destination, substitutions):
    """Copy all ZIP entries, substituting complete named files, no extraction paths."""
    with zipfile.ZipFile(source) as z:
        infos=z.infolist();names=[x.filename for x in infos]
        if len(names)!=len(set(names)) or any(names.count(k)!=1 for k in substitutions):
            raise ValueError('duplicate or missing ZIP entry')
        with zipfile.ZipFile(destination,'x',allowZip64=True) as out:
            for entry in infos:
                with out.open(copy.copy(entry),'w',force_zip64=True) as dst:
                    if entry.filename in substitutions:
                        with open(substitutions[entry.filename],'rb') as src: stream_copy(src,dst)
                    else:
                        with z.open(entry) as src: stream_copy(src,dst)

def build(input_apks, resources, output, keystore):
    resources=Path(resources)
    for filename,_ in TARGETS.values():
        if not (resources/filename).is_file(): raise ValueError('missing resource: '+filename)
    if Path(output).exists(): raise FileExistsError(output)
    with tempfile.TemporaryDirectory(prefix='arabic-test-') as td:
        t=Path(td); original=t/'base.apk'; obb=t/'original.obb'; newobb=t/'arabic.obb';base=t/'arabic-base.apk'; unsigned=t/'unsigned.apks'
        with zipfile.ZipFile(input_apks) as z:
            infos=apk_members(z); bases=[x for x in infos if PurePosixPath(x.filename).name=='base.apk']
            if len(bases)!=1: raise ValueError('base.apk missing or duplicated')
            copy_entry(z,bases[0],original)
        with zipfile.ZipFile(original) as z:
            matches=[x for x in z.infolist() if x.filename=='assets/cache_episode_01.obb']
            if len(matches)!=1: raise ValueError('episode OBB missing or duplicated')
            copy_entry(z,matches[0],obb)
        replace_nctt(obb,newobb,{k:(resources/v[0],v[1]) for k,v in TARGETS.items()})
        rewrite_zip(original,base,{'assets/cache_episode_01.obb':newobb})
        rewrite_zip(input_apks,unsigned,{bases[0].filename:base})
        reports=sign_archive([unsigned],output,keystore)
        return reports

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True);p.add_argument('--resources',required=True)
    p.add_argument('--output',required=True);p.add_argument('--keystore',required=True)
    a=p.parse_args();reports=build(a.input,a.resources,a.output,a.keystore)
    for r in reports: print(r['name'],r['certificate_sha256'])
    print('Experimental APK-only archive: not tested on device, does not guarantee Arabic rendering.')
if __name__=='__main__': main()
