from pathlib import Path
from datetime import datetime, timezone, timedelta
import re,json
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
R=Path(__file__).resolve().parent
meta=R/'delivery-v2.json'
if meta.exists(): info=json.loads(meta.read_text(encoding='utf-8'))
else:
 stamp=datetime.now(timezone(timedelta(hours=8))).strftime('%Y%m%d%H%M%S')
 info={'stem':'一种多产品Flash配置镜像生成与逐级校验加载方法及系统_'+stamp}
 meta.write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
src=(R/'disclosure-content-v2.md').read_text(encoding='utf-8')
(R/(info['stem']+'.md')).write_text(src,encoding='utf-8')
d=Document(); sec=d.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=Cm(1.8);sec.bottom_margin=Cm(1.8);sec.left_margin=Cm(2.2);sec.right_margin=Cm(2.2)
for name,size in [('Normal',11),('Title',22),('Heading 1',15),('Heading 2',12.5),('Heading 3',11.5),('Caption',9)]:
 s=d.styles[name];s.font.name='Microsoft YaHei';s.font.size=Pt(size);s.font.color.rgb=RGBColor(0,0,0)
 s.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Microsoft YaHei')
 s.paragraph_format.space_after=Pt(6 if name=='Normal' else 8)
 s.paragraph_format.space_before=Pt(0 if name in ['Normal','Title','Caption'] else 7)
 s.paragraph_format.line_spacing=1.12
 if name.startswith('Heading'): s.paragraph_format.keep_with_next=True
d.styles['Normal'].paragraph_format.widow_control=True
for elem in d.styles.element.iter():
 if elem.tag==qn('w:pBdr'): elem.getparent().remove(elem)
def runs(p,text):
 # Links remain descriptive, with clickable external relationships.
 pattern=r'(\*\*.*?\*\*|\[[^\]]+\]\([^\)]+\))'
 for part in re.split(pattern,text):
  if part.startswith('**') and part.endswith('**'): p.add_run(part[2:-2]).bold=True
  elif part.startswith('[') and '](' in part:
   m=re.match(r'\[([^\]]+)\]\(([^\)]+)\)',part)
   label,url=m.groups()
   link=OxmlElement('w:hyperlink');rid=p.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True);link.set(qn('r:id'),rid)
   run=OxmlElement('w:r');t=OxmlElement('w:t');t.text=label;run.append(t);link.append(run);p._p.append(link)
  else: p.add_run(part)
lines=src.splitlines();i=0
while i<len(lines):
 s=lines[i].strip();i+=1
 if not s: continue
 if s=='<!-- pagebreak -->': d.add_page_break();continue
 if s.startswith('|'):
  rows=[s]
  while i<len(lines) and lines[i].strip().startswith('|'): rows.append(lines[i].strip());i+=1
  rows=[r for r in rows if not re.match(r'^\|[\s:|\-]+\|$',r)]
  data=[[c.strip() for c in r.strip('|').split('|')] for r in rows]
  table=d.add_table(rows=1,cols=len(data[0]));table.style='Table Grid'
  for j,row in enumerate(data):
   cells=table.rows[0].cells if j==0 else table.add_row().cells
   for k,txt in enumerate(row):
    p=cells[k].paragraphs[0];runs(p,txt);p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3);p.paragraph_format.line_spacing=1.08
    for run in p.runs:run.font.size=Pt(9.5);run.bold=(j==0)
   prop=table.rows[j]._tr.get_or_add_trPr();prop.append(OxmlElement('w:cantSplit'))
   if j==0:prop.append(OxmlElement('w:tblHeader'))
  gap=d.add_paragraph();gap.paragraph_format.space_after=Pt(0);gap.paragraph_format.space_before=Pt(0);gap.paragraph_format.line_spacing=Pt(1);gap.add_run().font.size=Pt(1);continue
 if s.startswith('!['):
  m=re.match(r'!\[([^\]]*)\]\(([^\)]+)\)',s)
  p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
  shape=p.add_run().add_picture(str(R/m.group(2)),width=Cm(16.6))
  shape._inline.docPr.set('descr',m.group(1));continue
 m=re.match(r'^(#{1,4}) (.*)',s)
 if m:
  n=len(m.group(1));p=d.add_paragraph(style='Title' if n==1 else f'Heading {n-1}');runs(p,m.group(2));continue
 p=d.add_paragraph();runs(p,s)
foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');foot._p.append(fld)
d.core_properties.title='一种多产品 Flash 配置镜像生成与逐级校验加载方法及系统'
d.core_properties.author='';d.core_properties.last_modified_by=''
dest=R/(info['stem']+'.docx');d.save(dest)
print(dest)
print('PAGES_PLANNED',src.count('<!-- pagebreak -->')+1,'FIGURES',len(d.inline_shapes))
