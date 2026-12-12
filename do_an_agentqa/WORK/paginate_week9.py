"""Run with LibreOffice's bundled Python; update fields and export a review PDF."""
from pathlib import Path
import subprocess,time,json,sys,socket
import uno
from com.sun.star.beans import PropertyValue
W=Path(__file__).resolve().parent
OUT=W.parent/'OUTPUT/Bao_cao_tuan_9.docx'
REVIEW=W/'review_week9';REVIEW.mkdir(exist_ok=True)
PROFILE=REVIEW/'lo_profile'
def prop(name,value):
    p=PropertyValue();p.Name=name;p.Value=value;return p
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
proc=subprocess.Popen(['C:/Program Files/LibreOffice/program/soffice.exe','-env:UserInstallation='+PROFILE.as_uri(),'--headless','--nologo','--nodefault','--nofirststartwizard',f'--accept=socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext'],creationflags=subprocess.CREATE_NO_WINDOW)
doc=None
try:
    ctx=uno.getComponentContext();resolver=ctx.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',ctx)
    for _ in range(50):
        try:remote=resolver.resolve(f'uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext');break
        except Exception:time.sleep(.5)
    else:raise RuntimeError('LibreOffice connection timed out')
    desktop=remote.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',remote)
    doc=desktop.loadComponentFromURL(OUT.as_uri(),'_blank',0,(prop('Hidden',True),prop('UpdateDocMode',3),prop('ReadOnly',False)))
    if doc is None:raise RuntimeError('Failed to load DOCX')
    if doc.DocumentIndexes.Count==0:
        anchor=doc.Bookmarks.getByName('toc_anchor').Anchor
        index=doc.createInstance('com.sun.star.text.ContentIndex')
        index.CreateFromOutline=True;index.Level=3;index.Title=''
        doc.Text.insertTextContent(anchor,index,False)
    doc.refresh()
    for _ in range(3):
        for i in range(doc.DocumentIndexes.Count):doc.DocumentIndexes.getByIndex(i).update()
        doc.TextFields.refresh();doc.refresh()
    pdf=REVIEW/'Bao_cao_tuan_9.pdf'
    doc.storeToURL(pdf.as_uri(),(prop('FilterName','writer_pdf_Export'),prop('Overwrite',True)))
    # Preserve the python-docx authored file as the canonical output. A separately saved
    # office copy provides cached page fields, evaluated later before promotion.
    office=REVIEW/'Bao_cao_tuan_9_fields.docx'
    doc.storeAsURL(office.as_uri(),(prop('FilterName','Office Open XML Text'),prop('Overwrite',True)))
    stats={p.Name:p.Value for p in doc.DocumentProperties.DocumentStatistics}
    (REVIEW/'pagination.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=True),flush=True)
finally:
    if doc is not None:doc.close(True)
    try:desktop.terminate()
    except Exception:pass
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.terminate()
