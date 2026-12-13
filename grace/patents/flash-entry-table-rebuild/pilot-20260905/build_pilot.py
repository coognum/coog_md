from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import html

root=Path(__file__).resolve().parent
W,H=1400,1190
im=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(im)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">','<rect width="1400" height="1190" fill="white"/>','<defs><marker id="a" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0 L10 5 L0 10 Z" fill="#333333"/></marker></defs>']
def txt(x,y,t,size=25,color='#222222'):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
    d.text((x,y),t,font=font,fill=color)
    svg.append(f'<text x="{x}" y="{y+size}" font-family="Microsoft YaHei" font-size="{size}" fill="{color}">{html.escape(t)}</text>')
def box(x,y,w,h,title,lines,color):
    d.rectangle((x,y,x+w,y+h),fill=color,outline='#444444',width=2)
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" stroke="#444444" stroke-width="2"/>')
    txt(x+22,y+14,title,29)
    for i,t in enumerate(lines): txt(x+22,y+59+i*36,t,24)
def arrow(x1,y1,x2,y2):
    d.line((x1,y1,x2,y2),fill='#333333',width=3)
    if y2>y1: p=[(x2,y2),(x2-6,y2-10),(x2+6,y2-10)]
    else: p=[(x2,y2),(x2-6,y2+10),(x2+6,y2+10)]
    d.polygon(p,fill='#333333')
    svg.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="#333333" stroke-width="2" marker-end="url(#a)"/>')
txt(55,25,'分层 Flash 配置的生成与受控加载',38)
txt(55,83,'上级保存下级校验信息；通过本级检查后，才使用下级定位字段。',25)
txt(55,139,'生成端  从数据块向目录汇总 ↑',29)
txt(740,139,'加载端  从受限入口向配置验证 ↓',29)
left=[('G4  全局目录与产品目录项',['记录产品标识、产品范围和模块头集合 CRC','计算全局目录 CRC，按类型绑定 Flash 分区']),('G3  模块描述头集合',['记录模块标识、版本、数据偏移和长度','记录数据 CRC；计算模块头集合 CRC']),('G2  各模块配置数据块',['按约定格式序列化产品的模块参数','确定实际长度并计算数据 CRC']),('G1  产品与模块配置源',['产品 A：板级、内存、功耗','产品 B：板级、功耗'])]
right=[('S1  有界读取并验证全局目录',['先以已知分区边界限制固定头和目录读取','目录 CRC 通过后，选择唯一产品目录项']),('S2  验证目标产品模块头集合',['先检查产品范围、数量及目录占用长度','集合 CRC 通过后，选择唯一模块描述头']),('S3  验证目标配置的暂存副本',['检查数据范围、版本及调用方容量','读取至暂存区，对同一副本完成 CRC 检查']),('S4  发布配置并初始化硬件',['仅成功时返回有效配置及有效长度','任一失败：返回错误，配置保持不可用'])]
for i in range(4):
    y=200+i*200
    box(55,y,610,160,*left[i],'#F5F5F5')
    box(740,y,610,160,*right[i],'#F0F4F7')
    if i<3:
        arrow(355,y+199,355,y+164)
        arrow(1045,y+163,1045,y+197)
txt(55,1030,'实线箭头表示处理顺序；左右对应框表示同一层数据的生成与验证关系。',25)
txt(55,1080,'方案补强建议（inferred）：固定入口限界、唯一标识检查、暂存副本验证后发布。',24)
txt(55,1121,'来源：20260903141722 原稿第 3.2.3—3.2.8 节；新增细节尚未核对实现代码。',23)
svg.append('</svg>')
(root/'validation-chain.svg').write_text('\n'.join(svg),encoding='utf-8')
im.save(root/'validation-chain.png')
im.resize((700,595)).save(root/'validation-chain-page.png')
print(root/'validation-chain.png')
