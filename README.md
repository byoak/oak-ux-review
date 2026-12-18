<h1 align="center">
  <img src="./assets/readme/hero.gif" width="100%" alt="Oak UX Review 首图：橡树林插画，红笔圈出 UX，副标题是产品体验评审与改进。">
</h1>

<p align="center">
  <strong>沿着真实任务，找出让人犹豫、绕路或返工的地方，按影响排序，并给出能验收的改法。</strong>
</p>

<p align="center">
  <a href="./SKILL.md"><img src="./assets/readme/badge-version.svg" alt="Version v1.5.0"></a>
  &nbsp;
  <a href="./SKILL.md"><img src="./assets/readme/badge-skill.svg" alt="Agent Skill"></a>
  <br>
  <a href="#示例对比"><strong>示例对比</strong></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#快速开始"><strong>快速开始</strong></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="#评审标准"><strong>评审标准</strong></a>
</p>

<img src="./assets/readme/overview.svg" width="100%" alt="四种走法。只诊断，交付 diagnosis.md。改代码并复审，交付 report.html。截图速评只指出可见问题，不计完整总分。指标与术语：19 项打分，并审查全部文案。">

<p align="center">只诊断 → <code>diagnosis.md</code> · 授权后改版复审 → <code>report.html</code> · 截图只评可见问题 · 每次都做 19 项和术语审查</p>

<h2 id="示例对比">示例对比</h2>

同一张 1.7 MB、2400×1600 的示例照片，默认设置。改版前像开发者参数面板；改版后能力都在，画质、大小和隐私放在前面。

![图片压缩页改版前后对比。改版前是质量系数 Q、输出编码、开始编码；改版后是压缩程度三档、默认清除位置信息、开始压缩，并显示 1.7 MB 到 822 KB、省了 54%。](./assets/readme/compress-compare-hd.png)

| 编号 | 改版前 | 改版后 |
| --- | --- | --- |
| ① 说明 | 基于 MozJPEG / libwebp 的编码工具 | 把照片变小，文件只在本机处理 |
| ② 参数 | 质量系数 Q、输出编码、色度抽样 | 压缩程度三档，其余收进高级设置 |
| ③ 隐私 | 默认保留 EXIF | 默认清除位置和拍摄信息 |
| ④ 按钮 | 开始编码 | 开始压缩 |
| ⑤ 底部 | 透明通道与 CMYK 转换说明 | 原图不会被修改 |
| ⑥ 结果 | 编码完成，按钮叫导出 | 省了 54%，1.7 MB → 822 KB |

同一张样图压到 822 KB，下载成功；默认去掉位置信息。自评 **91.35 / 100**（改版前 70.35）。这是界面走查分，不是真实用户测试。

![压缩结果：1.7 MB 缩短到 822 KB，主按钮是下载压缩图。](./assets/readme/receipt.gif)

<h2 id="快速开始">快速开始</h2>

用支持 Agent Skills 的工具。目录还不存在时，克隆到个人技能目录；已有本地改动，升级前先备份。

```bash
git clone https://github.com/byoak/oak-ux-review.git ~/.agents/skills/oak-ux-review
```

打开项目，新建会话，任选一段发送。

**只做诊断** · 交付 `diagnosis.md`

```text
使用 $oak-ux-review 只做诊断，不改代码。
以复核员身份筛选「待复核」，再返回全部记录。
列出优先问题、逐页文案建议和验收步骤。
```

**实施并复审** · 交付 `report.html`

```text
使用 $oak-ux-review 优化新用户确认订单的流程。
在测试环境先给初评，再修改结算页前端代码。
保留现有计价规则，不提交真实订单。
复测桌面和移动端，目标为评审分 95 分。
用前后标注图说明改动。
```

只有截图也可以开始：说明谁想完成什么。静态画面只评可见问题，不计完整总分。

<h2 id="评审标准">评审标准</h2>

<img src="./assets/readme/rubric-workflow.svg" width="100%" alt="评审闭环四步：走查、诊断定级、授权改版、复测对比。默认权重视觉 30%、交互 25%、认知 30%、情感 15%。通过门槛 90/100，且零未解 P0。">

| 项目 | 标准 |
| --- | --- |
| 步骤 | 走查 → 按 P0–P3 定级 → 授权后改版 → 同条件复测 |
| 级别 | P0 关键任务受阻或数据风险 · P1 高频绕路或重要误判 · P2 局部障碍 · P3 细节打磨 |
| 权重 | 视觉 30% · 交互 25% · 认知 30% · 情感 15% |
| 通过 | 默认 90/100，且没有未解决的 P0。改动未验证，或主流程回归失败，也不通过 |

分数是走查自评。任务成功率和耗时要另行实测。

本地标注需要 Python 3.9+ 和 Pillow 10.1+。脚本不连接外部服务。

[场景检查](./references/ux-checks.md) · [评分标准](./references/rubric.md) · [执行指南](./references/runbook.md)

Oak · v1.5.0
