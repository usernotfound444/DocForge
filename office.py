"""Text-only HTML import and optional local Office rendering."""
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
import re, subprocess, shutil, zipfile, os

class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','head','template'):self.hidden+=1
        if tag in ('p','div','br','li','tr','h1','h2','h3'):self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style','head','template'):self.hidden=max(0,self.hidden-1)
    def handle_data(self,text):
        if not self.hidden:self.parts.append(text+' ')

def office(source,dest):
    program=Path(os.environ['ProgramFiles'])/'LibreOffice/program/soffice.com'
    if not program.is_file(): raise ValueError('Install x64 LibreOffice in Program Files, then try again.')
    if source.suffix.lower() not in ['.xlsx','.docx','.pptx']:raise ValueError('Only DOCX, XLSX and PPTX are accepted')
    with TemporaryDirectory(prefix='forge-office-') as temp:
        root=Path(temp)
        copy=root/('document'+source.suffix.lower())
        shutil.copyfile(source,copy)
        discard=set()
        with zipfile.ZipFile(copy) as zipdoc:
            if len(zipdoc.namelist())!=len(set(n.casefold() for n in zipdoc.namelist())):
                raise ValueError('Duplicate Office parts rejected')
            if sum(m.file_size for m in zipdoc.infolist())>256*1024*1024:raise ValueError('Office data too large')
            for item in zipdoc.infolist():
                name=item.filename.lower()
                if re.fullmatch(r'(ppt|xl|word)/printersettings/printersettings[0-9]+\.bin',name):
                    discard.add(item.filename)
                    continue
                if any(s in name for s in ['activex','macrosheets','vbaproject','externallinks','embeddings/']) or name.endswith('.bin'):
                    raise ValueError('Embedded or active Office component rejected')
                if name.endswith('.rels') or name=='[content_types].xml':
                    data=zipdoc.read(item).lower()
                    if b'external' in data or b'macroenabled' in data or b'vba' in data or b'\0' in data:
                        raise ValueError('External relationship or active content rejected')
            if discard:
                clean=root/('clean'+source.suffix.lower())
                with zipfile.ZipFile(clean,'w',zipfile.ZIP_DEFLATED) as output:
                    for item in zipdoc.infolist():
                        if item.filename not in discard:
                            output.writestr(item.filename,zipdoc.read(item))
        if discard:
            clean.replace(copy)
        profile=root/'profile'
        (profile/'user').mkdir(parents=True)
        (profile/'user/registrymodifications.xcu').write_text("""<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry">
<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item>
</oor:items>""",'utf8')
        subprocess.run([str(program),'-env:UserInstallation='+profile.as_uri(),'--headless','--nologo','--norestore','--convert-to','pdf','--outdir',str(root),str(copy)],stdin=subprocess.DEVNULL,capture_output=True,timeout=180,check=True,creationflags=0x08000000)
        result=root/'document.pdf'
        if not result.exists():raise ValueError('LibreOffice could not convert this file')
        shutil.copyfile(result,dest)

