from pathlib import Path
import html, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, 'C:/Users/coogn/.codex/skills/patent-disclosure-skill/tools/shared')
from browser import launch_chromium

R=Path(__file__).resolve().parent
F=R/'figures-v2'; F.mkdir(exist_ok=True)
class Figure:
 def __init__(self,name,title,subtitle,h=960):
  self.name=name; self.h=h
  self.a=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="{h}" viewBox="0 0 1300 {h}">','<rect width="1300" height="100%" fill="white"/>','<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0 L10 5 L0 10 Z" fill="#333"/></marker></defs>']
  self.text(40,48,title,34); self.text(40,96,subtitle,23)
 def text(self,x,y,s,size=24):
  self.a.append(f'<text x="{x}" y="{y}" fill="#222" font-family="Microsoft YaHei" font-size="{size}">{html.escape(s)}</text>')
 def box(self,x,y,w,h,title,lines=(),fill='#f4f4f4',ts=27):
  self.a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="#444" stroke-width="2"/>')
  self.text(x+18,y+46,title,ts)
  for i,line in enumerate(lines): self.text(x+18,y+85+i*34,line,23)
 def arrow(self,pts,dash=False):
  path='M'+' L'.join(f'{x} {y}' for x,y in pts)
  dd=' stroke-dasharray="8 6"' if dash else ''
  self.a.append(f'<path d="{path}" fill="none" stroke="#333" stroke-width="2"{dd} marker-end="url(#arrow)"/>')
 def save(self):
  (F/(self.name+'.svg')).write_text('\n'.join(self.a+['</svg>']),encoding='utf-8')

f=Figure('fig-01-system','图 1  多产品配置镜像的生成与加载','左侧为构建工具，右侧为设备；箭头表示数据或配置的传递。',1000)
f.box(40,145,540,150,'配置源与格式约定',['产品清单、模块参数、字段定义','目录布局、编码与校验规则'])
f.box(720,145,540,150,'设备启动信息',['主固件提供配置读取接口','从启动参数取得板型和分区表起点'])
f.box(40,350,540,150,'配置镜像生成器',['模块数据校验 → 模块索引集合校验','产品目录项 → 全局目录校验'])
f.box(720,350,540,150,'Flash 中的独立配置镜像',['分区表定位镜像有效载荷','载荷内包含产品目录、模块索引和数据'])
f.box(40,555,540,150,'镜像打包器',['将独立配置镜像关联至目标分区','固定槽位方案可保留缺省镜像槽位'])
f.box(720,555,540,150,'逐层校验加载器',['全局目录 → 目标产品模块索引集合','读取目标模块至 RAM，再验证数据'])
f.box(720,760,540,150,'配置使用模块',['成功返回后使用配置','设置参数或执行已有初始化路径'])
f.arrow([(310,295),(310,350)]);f.arrow([(310,500),(310,555)])
f.arrow([(580,630),(650,630),(650,425),(720,425)])
f.arrow([(990,295),(990,350)]);f.arrow([(990,500),(990,555)]);f.arrow([(990,705),(990,760)])
f.text(40,800,'生成端与加载端采用共同格式。',23)
f.text(40,843,'配置使用模块以加载成功为使用条件。',23)
f.text(40,945,'同一目录布局连接生成端和加载端；配置变化限定在主固件已支持的含义范围内。',23);f.save()

f=Figure('fig-02-layout','图 2  配置镜像的分层结构与定位关系','示意不按字节比例绘制；偏移均为相对偏移，地址基准不可混用。',1000)
f.box(40,150,565,170,'全局目录：位于镜像有效载荷起点',['目录控制信息与全局校验信息','有效产品目录项：描述各产品配置区','记录容量与头部预留空间由格式确定'])
f.box(40,380,565,170,'产品 A 配置区',['前部为模块索引集合','随后为预留空间和模块数据','占用长度可按预设步长取整'])
f.box(40,620,565,135,'产品 B 配置区',['起点根据前一产品占用长度确定','各产品分别组织所属模块'])
f.arrow([(320,320),(320,380)]);f.arrow([(320,550),(320,620)])
f.box(720,150,540,170,'产品内部：模块索引集合',['各项描述模块位置、长度及校验信息','有效项数量与记录大小由格式确定','集合校验信息保存于产品目录项'])
f.box(720,380,540,130,'产品内部：可选预留空间',['隔开索引集合与模块数据区域','首模块位置由布局规则确定'])
f.box(720,570,540,170,'产品内部：模块数据',['模块 A → 模块 B → 后续模块','连续排布时使用各模块实际长度','后续偏移按前一模块实际长度推进'])
f.arrow([(990,320),(990,380)]);f.arrow([(990,510),(990,570)])
f.arrow([(605,460),(660,460),(660,230),(720,230)])
f.text(40,827,'产品偏移：相对镜像起点；模块偏移：相对所属产品配置区起点。',24)
f.text(40,876,'产品占用长度取整与产品起始地址对齐是不同的布局条件。',23)
f.text(40,925,'图示表达相对寻址及连续排布方式；具体容量、记录大小和步长见实施例。',23);f.save()

f=Figure('fig-03-crc','图 3  生成顺序与校验顺序的对应关系','各层校验具有对应对象；上级保存下级校验信息与定位描述。',940)
f.text(40,154,'生成端  自下而上',28);f.text(720,154,'加载端  自上而下',28)
left=[('C3  全局目录校验信息',['按格式排除自身校验字段','覆盖约定控制字段及有效产品目录项']),('C2  模块索引集合校验信息',['覆盖同一产品的有效模块索引集合','结果保存在所属产品目录项']),('C1  模块数据校验信息',['覆盖各模块的实际数据字节','结果保存在对应模块索引项'])]
right=[('V1  验证全局目录副本',['通过后取得目标产品目录项','按共同约定的产品选择规则取项']),('V2  验证模块索引集合副本',['通过后取得目标模块索引项','按共同约定的模块选择规则取项']),('V3  验证已读入 RAM 的数据',['先检查实际长度满足接口要求','读取并校验数据，通过后返回成功'])]
for i in range(3):
 y=190+i*210
 f.box(40,y,565,160,*left[i]);f.box(720,y,540,160,*right[i],fill='#f0f4f7')
 if i<2:
  f.arrow([(320,y+207),(320,y+164)]);f.arrow([(990,y+164),(990,y+207)])
f.text(40,847,'范围检查、版本判断和缓冲区发布方式可按实施需求进一步规定。',23)
f.text(40,896,'CRC 校验链用于数据损坏检测，不等同于具有信任根的认证链。',23);f.save()

f=Figure('fig-04-load','图 4  设备端逐级校验加载流程','每次调用请求一个模块；右侧汇总读取失败、校验失败和长度不匹配。',1330)
nodes=[('S1  定位配置镜像',['依据平台布局或经核对的分区信息取得有效载荷起点']),('S2  读取并验证全局目录',['读取全局目录，验证约定范围内的目录内容']),('S3  选择产品并验证模块索引集合',['取得目标产品目录项，读取并校验该产品的模块索引集合']),('S4  取得目标模块索引并检查长度',['在已验证的集合中取项，检查实际长度是否满足接口要求']),('S5  读取并校验目标模块数据',['将目标数据读入 RAM，使用索引中保存的校验信息验证']),('S6  返回加载结果',['读取、长度检查及各层校验通过时，返回加载成功'])]
for i,(title,lines) in enumerate(nodes):
 y=145+i*165;f.box(40,y,835,120,title,lines)
 if i<5: f.arrow([(450,y+123),(450,y+162)])
 if i in [0,1,2,3,4]: f.arrow([(875,y+60),(950,y+60),(950,1150),(1010,1150)])
f.box(40,1150,835,110,'成功返回',['调用方仅在成功后使用配置'],fill='#f0f4f7')
f.arrow([(450,1093),(450,1147)])
f.box(1010,1050,250,210,'失败返回',['释放临时目录','调用方不得使用','输出状态依实现'],fill='#f7f1f1',ts=26)
f.text(1000,150,'分支线表示失败。',21)
f.text(1000,204,'成功沿主线向下。',21)
f.text(1000,365,'具体实现可采用',21)
f.text(1000,402,'位置或标识选择；',21)
f.text(1000,439,'直接缓冲区或',21)
f.text(1000,476,'私有暂存区。',21)
f.save()

f=Figure('fig-05-rebuild','图 5  模块变化对布局和校验信息的影响','示例为便于说明的三模块配置，不是原 Excel 的实际数据。',1040)
f.box(40,155,560,230,'修改前  SKU A',['模块 0：offset 1024，长度 100','模块 1：offset 1124，长度 200','模块 2：offset 1324，长度 300','SKU 实际长度 1624，占用步长 4096'])
f.box(710,155,550,230,'模块 1 增长至 500 字节',['模块 0：offset 1024，长度 100','模块 1：offset 1124，长度 500','模块 2：offset 1624，长度 300','SKU 实际长度 1924，占用步长 4096'])
f.arrow([(600,270),(708,270)])
f.box(40,445,1220,160,'需要重建的元数据',['重算模块 1 的数据 CRC；更新模块 1 长度和模块 2 偏移。','重算 SKU A 模块头集合 CRC，并更新全局目录 CRC。','模块 2 数据内容不变，不代表其存储位置不变。'])
f.arrow([(985,385),(985,442)])
f.box(40,665,1220,160,'是否影响下一 SKU 的起始位置',['本例未跨过 4096 字节步长，下一 SKU 的起始位置保持不变。','若 SKU A 实际长度从 4090 增至 4100 字节，占用步长由 4096 变为 8192。','后续 SKU 起始位置相应后移；其目录偏移及相关全局 CRC 需要重算。'])
f.arrow([(650,605),(650,662)])
f.text(40,902,'本实施例重新生成独立配置镜像；图中数值仅用于说明布局与校验依赖。',23)
f.text(40,955,'独立配置镜像可单独形成更新文件；实际 Flash 擦写、掉电恢复和提交机制另行实现。',23);f.save()

with sync_playwright() as p:
 launched=launch_chromium(p)
 browser=launched[0] if isinstance(launched,tuple) else launched
 page=browser.new_page(viewport={'width':1340,'height':1500},device_scale_factor=1.4)
 for s in sorted(F.glob('*.svg')):
  page.goto(s.as_uri());page.locator('svg').screenshot(path=str(s.with_suffix('.png')))
 browser.close()
print('FIGURES_OK',len(list(F.glob('*.png'))))
