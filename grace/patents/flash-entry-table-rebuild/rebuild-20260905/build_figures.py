from pathlib import Path
import html, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, 'C:/Users/coogn/.codex/skills/patent-disclosure-skill/tools/shared')
from browser import launch_chromium

R=Path(__file__).resolve().parent
F=R/'figures'; F.mkdir(exist_ok=True)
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
f.box(40,145,540,150,'配置源与格式约定',['产品清单、模块 Excel、模块清单','字段宽度、目录布局、CRC 规则'])
f.box(720,145,540,150,'设备启动信息',['主固件提供配置读取接口','从启动参数取得板型和分区表起点'])
f.box(40,350,540,150,'配置镜像生成器',['模块数据及 CRC → 模块头集合 CRC','产品目录项 → 全局目录 CRC'])
f.box(720,350,540,150,'Flash 中的独立配置镜像',['分区表定位镜像有效载荷','载荷内包含产品目录、模块头和数据'])
f.box(40,555,540,150,'镜像打包器',['缺省镜像仍保留分区表槽位','按镜像类型绑定对应分区并写入'])
f.box(720,555,540,150,'逐层校验加载器',['全局目录 → 目标 SKU 模块头集合','读取目标模块至 RAM，再验证数据 CRC'])
f.box(720,760,540,150,'配置使用模块',['成功返回后使用配置','设置参数或执行已有初始化路径'])
f.arrow([(310,295),(310,350)]);f.arrow([(310,500),(310,555)])
f.arrow([(580,630),(650,630),(650,425),(720,425)])
f.arrow([(990,295),(990,350)]);f.arrow([(990,500),(990,555)]);f.arrow([(990,705),(990,760)])
f.text(40,800,'当前已核实：生成与加载接口。',23)
f.text(40,843,'调用方启用与硬件效果另需集成验证。',23)
f.text(40,945,'同一目录布局连接生成端和加载端；配置变化限定在主固件已支持的含义范围内。',23);f.save()

f=Figure('fig-02-layout','图 2  Entry Table 的两级偏移与有效范围','示意不按字节比例绘制；偏移均为相对偏移，地址基准不可混用。',1000)
f.box(40,150,565,170,'镜像起点  +0x000',['CRC 4 B；数量等固定字段 12 B','产品目录项：每项 28 B，最多 16 项','整个固定结构 464 B，预留区域 1024 B'])
f.box(40,380,565,170,'SKU 0 数据区  +0x400',['前部为模块头集合','随后为预留空隙和连续模块数据','本例实际长度 22409 B，占用步长 24576 B'])
f.box(40,620,565,135,'下一 SKU 位置  +0x6400',['仅为多 SKU 布局扩展示意','当前配置清单只有一个 SKU'])
f.arrow([(320,320),(320,380)]);f.arrow([(320,550),(320,620)])
f.box(720,150,540,170,'SKU 内部  +0x000',['模块头 0 … 模块头 5','每项 24 B，集合共 144 B','集合 CRC 保存于所属产品目录项'])
f.box(720,380,540,130,'SKU 内部  +0x090 至 +0x3FF',['模块头集合后仍有预留空隙','首模块数据从 +0x400 开始'])
f.box(720,570,540,170,'SKU 内部  +0x400 起',['板级 → C2C → D2D → DMS','随后是 DMS LUT 和功耗数据','后续偏移按前一模块实际长度推进'])
f.arrow([(990,320),(990,380)]);f.arrow([(990,510),(990,570)])
f.arrow([(605,460),(660,460),(660,230),(720,230)])
f.text(40,827,'产品目录 offset：相对镜像起点；模块头 offset：相对所属 SKU 数据区起点。',24)
f.text(40,876,'4 KB 是 SKU 占用长度的取整步长；SKU 起址并非都相对镜像起点按 4 KB 对齐。',23)
f.text(40,925,'长度来自 Excel 字段声明与生成逻辑的静态推导，未运行原生成器或烧写设备。',23);f.save()

f=Figure('fig-03-crc','图 3  生成顺序与校验顺序的对应关系','三个 CRC 各有覆盖对象；上级保存下级的 CRC 与定位信息。',940)
f.text(40,154,'生成端  自下而上',28);f.text(720,154,'加载端  自上而下',28)
left=[('C3  全局目录 CRC',['跳过自身 4 B 字段','覆盖 12 B 固定字段与实际产品目录项']),('C2  模块头集合 CRC',['覆盖目标 SKU 的全部有效模块头','结果保存在该 SKU 的产品目录项']),('C1  模块数据 CRC',['覆盖各模块的实际数据字节','结果保存在对应模块头'])]
right=[('V1  验证全局目录副本',['通过后取得目标产品目录项','基础实现按 board_type 作为数组下标']),('V2  验证模块头集合副本',['通过后取得目标模块头','基础实现按 sheet_index 作为数组下标']),('V3  验证已读入 RAM 的数据',['先检查实际长度等于调用方要求','直接读入调用方 RAM，CRC 通过才成功'])]
for i in range(3):
 y=190+i*210
 f.box(40,y,565,160,*left[i]);f.box(720,y,540,160,*right[i],fill='#f0f4f7')
 if i<2:
  f.arrow([(320,y+207),(320,y+164)]);f.arrow([(990,y+164),(990,y+207)])
f.text(40,847,'本图描述现有代码；范围限界、版本判断和私有暂存区属于另述的增强实施方式。',23)
f.text(40,896,'CRC 校验链用于数据损坏检测，不等同于具有信任根的认证链。',23);f.save()

f=Figure('fig-04-load','图 4  基础实施例的设备端加载流程','每次调用请求一个模块；右侧汇总读取失败、校验失败和长度不匹配。',1330)
nodes=[('S1  核对目标分区',['固定槽位取分区表，检查 UUID 与分区表 CRC']),('S2  读取并验证全局目录',['读取目录副本，验证有效目录 CRC']),('S3  选择目标 SKU',['从启动参数取板型，按数组位置取得产品目录项']),('S4  读取并验证模块头集合',['集合 CRC 通过后，按模块下标取得目标模块头']),('S5  检查目标模块长度',['实际长度必须等于调用方要求的长度']),('S6  读取数据并验证 CRC',['数据直接进入调用方缓冲区，再执行 CRC 校验'])]
for i,(title,lines) in enumerate(nodes):
 y=145+i*165;f.box(40,y,835,120,title,lines)
 if i<5: f.arrow([(450,y+123),(450,y+162)])
 if i in [0,1,3,4,5]: f.arrow([(875,y+60),(950,y+60),(950,1150),(1010,1150)])
f.box(40,1150,835,110,'成功返回',['调用方仅在成功后使用配置'],fill='#f0f4f7')
f.arrow([(450,1093),(450,1147)])
f.box(1010,1050,250,210,'失败返回',['释放临时目录','调用方不得使用','缓冲区可能已写入'],fill='#f7f1f1',ts=26)
f.text(1000,150,'分支线表示失败。',21)
f.text(1000,204,'成功沿主线向下。',21)
f.text(1000,365,'本图不声称已有',21)
f.text(1000,402,'完整范围检查、',21)
f.text(1000,439,'版本协商或输出',21)
f.text(1000,476,'缓冲区回滚。',21)
f.save()

f=Figure('fig-05-rebuild','图 5  模块变化对布局和校验信息的影响','示例为便于说明的三模块配置，不是原 Excel 的实际数据。',1040)
f.box(40,155,560,230,'修改前  SKU A',['模块 0：offset 1024，长度 100','模块 1：offset 1124，长度 200','模块 2：offset 1324，长度 300','SKU 实际长度 1624，占用步长 4096'])
f.box(710,155,550,230,'模块 1 增长至 500 字节',['模块 0：offset 1024，长度 100','模块 1：offset 1124，长度 500','模块 2：offset 1624，长度 300','SKU 实际长度 1924，占用步长 4096'])
f.arrow([(600,270),(708,270)])
f.box(40,445,1220,160,'需要重建的元数据',['重算模块 1 的数据 CRC；更新模块 1 长度和模块 2 偏移。','重算 SKU A 模块头集合 CRC，并更新全局目录 CRC。','模块 2 数据内容不变，不代表其存储位置不变。'])
f.arrow([(985,385),(985,442)])
f.box(40,665,1220,160,'是否影响下一 SKU 的起始位置',['本例未跨过 4096 字节步长，下一 SKU 的起始位置保持不变。','若 SKU A 实际长度从 4090 增至 4100 字节，占用步长由 4096 变为 8192。','后续 SKU 起始位置相应后移；其目录偏移及相关全局 CRC 需要重算。'])
f.arrow([(650,605),(650,662)])
f.text(40,902,'基础生成器会重新生成整个 Entry Table；本图表示数据依赖关系，不表示增量写入算法。',23)
f.text(40,955,'独立配置镜像可单独形成更新文件；实际 Flash 擦写、掉电恢复和提交机制另行实现。',23);f.save()

with sync_playwright() as p:
 launched=launch_chromium(p)
 browser=launched[0] if isinstance(launched,tuple) else launched
 page=browser.new_page(viewport={'width':1340,'height':1500},device_scale_factor=1.4)
 for s in sorted(F.glob('*.svg')):
  page.goto(s.as_uri());page.locator('svg').screenshot(path=str(s.with_suffix('.png')))
 browser.close()
print('FIGURES_OK',len(list(F.glob('*.png'))))
