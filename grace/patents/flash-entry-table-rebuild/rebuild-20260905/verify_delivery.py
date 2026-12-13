from pathlib import Path
import json,re
from docx import Document
from pypdf import PdfReader
from PIL import Image,ImageOps,ImageDraw
R=Path(__file__).resolve().parent
info=json.loads((R/'delivery.json').read_text(encoding='utf-8'))
md=(R/(info['stem']+'.md')).read_text(encoding='utf-8')
d=Document(R/(info['stem']+'.docx'))
raw=''.join(d.element.itertext())
for line in md.splitlines():
 s=line.strip()
 if not s or s.startswith(('!','<!--','|')): continue
 s=re.sub(r'^#+ ','',s);s=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',s);s=s.replace('**','')
 assert s in raw,s[:100]
assert len(d.inline_shapes)==5
pdf=PdfReader(R/'qa/review.pdf');assert len(pdf.pages)==14
lengths=[810,571,306,8508,10240,950]
off=1024;offsets=[]
for n in lengths:offsets.append(off);off+=n
assert offsets==[1024,1834,2405,2711,11219,21459]
assert sum(lengths)==21385 and off==22409
assert (off+4095)//4096*4096+1024==25600
assert 4+12+16*28==464 and 12+28==40 and 6*24==144
can=Image.new('RGB',(1200,1750),'#dddddd')
for i in range(14):
 p=R/'qa'/f'page-{i+1:02}.png'
 im=Image.open(p);im.thumbnail((285,400))
 x=(i%4)*300+7;y=(i//4)*435+20
 can.paste(im,(x,y));ImageDraw.Draw(can).text((x,y+403),str(i+1),fill='black')
can.save(R/'qa/contact-sheet.png')
can=Image.new('RGB',(1400,1600),'#dddddd')
for i,p in enumerate(sorted((R/'figures').glob('*.png'))):
 im=Image.open(p);im.thumbnail((680,510));can.paste(im,((i%2)*700,(i//2)*530))
can.save(R/'qa/figures-contact.png')
print('VERIFIED: 14 pages; 5 figures; paragraph completeness; declared-size arithmetic; contact sheets')
