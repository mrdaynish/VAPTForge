"""Run python tools/build_guide.py from the repository root with Pandoc installed."""
import re,base64,subprocess,zipfile
from pathlib import Path
repo='https://github.com/mrdaynish/VAPTForge/blob/main/'
def embed(path,mime):
    return 'data:'+mime+';base64,'+base64.b64encode(Path(path).read_bytes()).decode()
def link(m):
    path=m[1]
    if path.startswith(('#','http')):return m[0]
    f=Path(path)
    assert f.is_file(),path
    if f.suffix in ['.pdf','.csv','.docx','.nessus','.json','.sha256','.html'] or f.name=='SHA256SUMS':
        return 'download="'+f.name+'" href="'+embed(path,'application/octet-stream')+'"'
    return 'href="'+repo+path+'"'
md=Path('USER_GUIDE.md').read_text(encoding="utf-8")
html=subprocess.check_output(['pandoc','-f','gfm','-t','html5','--no-highlight','--wrap=none'],input=md[md.index('## Choose a download'):].encode()).decode()
html=re.sub('href="([^"]+)"',link,html)
html=re.sub('src="(docs/.*?png)"',lambda m:'loading="lazy" src="'+embed(m[1],'image/png')+'"',html)
html=html.replace('<table>','<div class="scroll"><table>').replace('</table>','</table></div>')
nav=body=''
parts=re.split('<h2 id="([^"]+)">([^<]+)</h2>',html)
for n,(slug,title,content) in enumerate(zip(parts[1::3],parts[2::3],parts[3::3]),1):
    if n in [1,5,9,11]:
        nav+='<small>'+{1:'Get started',5:'Workspace',9:'Delivery',11:'Reference'}[n]+'</small>'
    nav+=f'<a href="#{slug}"><i>{n:02}</i>{title}</a>'
    body+=f'<section id="{slug}"><h2>{title}</h2>{content}</section>'
page=Path('tools/guide.template').read_text(encoding="utf-8").replace('@@NAV@@',nav).replace('@@CONTENT@@',body).replace('@@HERO@@',embed('docs/overview.png','image/png')).replace('@@CSV@@',embed('tests/fixtures/access-matrix.csv','text/csv'))
out=Path('docs/VAPTForge-Guide.html')
out.write_text(page,encoding='utf-8')
with zipfile.ZipFile(out.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(out,out.name)
