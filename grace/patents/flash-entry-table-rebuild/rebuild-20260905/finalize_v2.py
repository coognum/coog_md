from pathlib import Path
import json,re
from datetime import datetime, timezone
from docx import Document
from pypdf import PdfReader
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent
root=R.parents[3]
info=json.loads((R/'delivery-v2.json').read_text(encoding='utf-8'))
stem=info['stem'];md=(R/(stem+'.md')).read_text(encoding='utf-8')
d=Document(R/(stem+'.docx'));raw=''.join(d.element.itertext())
for line in md.splitlines():
 s=line.strip()
 if not s or s.startswith(('!','<!--','|')): continue
 s=re.sub(r'^#+ ','',s);s=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',s).replace('**','')
 assert s in raw,s[:100]
assert len(d.inline_shapes)==5
pages=PdfReader(R/'qa-v2/review.pdf').pages
assert len(pages)==14 and all(len(p.extract_text().strip())>50 for p in pages)
before=md.split('### 3.7 具体实施例')[0]
assert not any(x in before for x in ['4096','464','1024','CRC16','board_type','sheet_index'])
for target in re.findall(r'!\[[^\]]*\]\(([^)]+)\)',md): assert (R/target).exists()
can=Image.new('RGB',(1200,1750),'#ddd')
for i in range(14):
 im=Image.open(R/'qa-v2'/f'page-{i+1:02}.png');im.thumbnail((285,400));x=(i%4)*300+7;y=(i//4)*435+20
 can.paste(im,(x,y));ImageDraw.Draw(can).text((x,y+403),str(i+1),fill='black')
can.save(R/'qa-v2/contact-sheet.png')
p=root/'grace/patents/flash-entry-patent.md';s=p.read_text(encoding='utf-8')
old='一种多产品Flash配置镜像生成与逐级校验加载方法及系统_20260905130109'
s=s.replace(old,stem).replace('/figures/','/figures-v2/')
s=s.replace('最新正文区分已核实的基础实现与需要补充代码的增强实施方式。','最新正文按通用方案、可选实施方式和具体实施例组织；固定数值集中到实施例，保留已实现基础行为与增强设计的边界。')
s=s.replace('- [原稿]',f'- [上一轮源码核对版 Word](flash-entry-table-rebuild/rebuild-20260905/{old}.docx)\n- [原稿]')
p.write_text(s,encoding='utf-8')
p=root/'wiki/hot.md';s=p.read_text(encoding='utf-8').replace('按生成与加载源码重写交底书及五张配图，区分基础实现与增强设计','已完成全文概括化及五图同步，具体参数集中到实施例，保留基础实现与增强设计边界');p.write_text(s,encoding='utf-8')
p=root/'wiki/log.md';s=p.read_text(encoding='utf-8').replace('## 2026-09-05\n','## 2026-09-05\n\n- 对 Flash Entry Table 交底书完成全文表述优化：分离通用机制与具体实施参数，同步五张图，另存新版 Word/Markdown 并保留前版。\n',1);p.write_text(s,encoding='utf-8')
now=datetime.now().astimezone();utc=datetime.now(timezone.utc)
p=R/'交底书修订对话记录.md'
s=p.read_text(encoding='utf-8') if p.exists() else '# 交底书修订对话记录\n'
s+=f'\n## {now.isoformat(timespec="seconds")} 纠正迭代\n\n- UTC：{utc.isoformat(timespec="seconds")}\n- 用户说明：认为交底书参数过于具体，要求全文优化并输出文档。\n- 交付：[Word]({stem}.docx)、[Markdown]({stem}.md)。\n- 纠正摘要：全文分为通用技术机制、可选实施方式和具体参数实施例；同步五图，保留两级定位、三级校验与加载成功条件。未新增查新或授权结论，技术保护主线不变。\n'
p.write_text(s,encoding='utf-8')
print('VERIFIED: 14 pages, 5 figures, all paragraphs, no blank pages, generic sections parameter-free, links exist')
