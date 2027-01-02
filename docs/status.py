"""Run python docs/status.py after editing modules.psv. Documentation only."""
from pathlib import Path
import re

base = Path(__file__).resolve().parent
tables = ['| Area | Share | Progress |','| 项目模块 | 权重 | 功能进度 |']
detail = """# Development status · 项目进度

[v0.1.0](https://github.com/jacobswin/xc3-ns2-recomp/releases/tag/v0.1.0) · [Windows CI](https://github.com/jacobswin/xc3-ns2-recomp/actions/runs/53224932526) · [Next milestones](NEXT.md)

One tester reported smooth play on Windows 11 with an RTX 5080 using RC1. The final release keeps the same runtime and setup engine. Scores reflect engineering evidence across branches. They do not predict frame rates or story completion.

实机依据来自一次 RC1 测试，覆盖本机构建、进入游戏、菜单与游玩。正式版沿用同一运行时和安装引擎。未推断通关、所有 DLC、多显卡覆盖或实测帧率。着色器评分仅指安装和首个可玩场景。更新签名校验尚未完成签名实包验收，发布包本身未签名。跨目录增量升级仍在调研。

权重按 250 等效人日估算，尚未按实耗校准。每组内六项等权，按单项成熟度求平均，再按模块权重求和。未四舍五入的数值参与总分。0 表示未计分，可能缺少证据。提交链接指向评估快照，未开发或不完整的功能是后续工作。

| Score | Evidence / 依据 |
|---:|---|
|0|No credit / 暂无依据|
|10|Research / 调研|
|25|Partial implementation / 初步实现|
|50|Build or upstream run / 构建或上游运行记录|
|65|Targeted tests / 对应测试通过|
|80|Windows hardware / 实机通过|
|90|Multiple scenarios / 多场景验证|
|100|Acceptance and regression / 验收及回归通过|

Sources · [Architecture](ARCHITECTURE.md) · [Known issues](../TODO-XC3.md) · [Input and settings](SETTINGS.md) · [Source data](modules.psv)

"""
rows = ['| --- | ---: | :---: |\n'] * 2
total = weight = 0

def bar(file, value, label, w=220, h=20):
    (base/'assets'/file).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><rect width="100%" height="100%" fill="#637180"/><rect width="{value}%" height="100%" fill="#358444"/><text x="50%" y="{h//2+5}" fill="white" text-anchor="middle" font-family="sans-serif" font-size="13" font-weight="bold">{label}</text></svg>\n')

lines = (base/'modules.psv').read_text().splitlines()
assert len(lines)==18
for i,line in enumerate(lines,1):
    en,zh,days,ref,features=line.split('|')
    days=int(days)
    points=[int(x.split()[0]) for x in features.split(',')]
    assert len(points)==6 and set(points)<={0,10,25,50,65,80,90,100}
    score=sum(points)/6
    total+=score*days
    weight+=days
    file=f'module-{i:02}.svg'
    bar(file,round(score,2),f'{score:.1f}%')
    for lang,title in enumerate([en,zh]):
        rows[lang]+=f'| {title} | {days/2.5:.1f}% | ![{score:.1f}%](docs/assets/{file}) |\n'
    detail+=f'## {en} · {zh}\n\n{days} d · {score:.1f}% · [{ref}](https://github.com/jacobswin/xc3-ns2-recomp/commit/{ref})\n\n'
    for item in features.split(','):
        n,feature=item.split(' ',1)
        detail+=f'- {feature} — {n}%\n'
    detail+='\n'
assert weight==250
(base/'STATUS.md').write_text(detail.rstrip()+'\n')
for lang,name in enumerate(['README.md','README.zh-CN.md']):
    p=base.parent/name
    s=p.read_text()
    label=f'{total/weight:.1f}% · '+['Development progress','开发进度'][lang]
    bar(['progress.svg','progress-zh.svg'][lang],round(total/weight,2),label,420,28)
    s=re.sub(r'(assets/progress(?:-zh)?.svg" width="420" alt=")[^"]+',lambda m:m[1]+label,s)
    start=s.index(tables[lang])
    note=['[Scoring and evidence](docs/STATUS.md) · v0.1.0 · Includes development branches and one Windows play report.','[评分与依据](docs/STATUS.md) · v0.1.0 · 含开发分支及一份 Windows 实机游玩反馈。'][lang]
    p.write_text(s[:start]+tables[lang]+'\n'+rows[lang]+'\n'+note+s[s.index('\n\n', s.index('](docs/STATUS.md)', start)):])
