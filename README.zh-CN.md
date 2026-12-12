# 加拿大访客签证自助 Skill

[English](README.md) · [官方来源](skills/canada-visa-diy/references/official-sources.md) · [项目验收报告](PROJECT_AUDIT.md)

面向自己办理加拿大访客签证的申请人，覆盖真实旅游或学术参会目的。适合需要处理中国出具的证件、财务证明或学籍材料的学生及研究人员。核心是一个私密本地案件目录。它把事实、证据、当前附件和门户保存状态连起来，下一次会话可以继续原草稿。

```mermaid
flowchart LR
  A[官方原件与本人确认] --> B[私密事实库]
  A --> C[工作译件与 PDF 检查]
  B --> D[门户草稿对照]
  C --> D
  D --> E[本人终审、签署与提交]
  E --> F[按官方凭证恢复进度]
```

## 常用办理入口

[申请准备](skills/canada-visa-diy/references/ircc-channel-selection.md) → [原始材料获取](skills/canada-visa-diy/references/document-acquisition-cn.md) → [译件及PDF处理](skills/canada-visa-diy/references/document-translation.md) → [在线申请](skills/canada-visa-diy/references/portal-workflow.md) → [指纹采集](skills/canada-visa-diy/references/biometrics-and-vfs.md) → [申请进度及护照递送](skills/canada-visa-diy/references/post-submission.md)

- IRCC · [申请](https://www.canada.ca/en/immigration-refugees-citizenship/services/visit-canada/apply-visitor-visa.html) · [登录](https://www.canada.ca/en/immigration-refugees-citizenship/services/application/ircc-accounts.html) · [官费](https://ircc.canada.ca/english/information/fees/fees.asp) · [审理时间](https://www.canada.ca/en/immigration-refugees-citizenship/services/application/check-processing-times.html) · [Web表单](https://www.canada.ca/en/immigration-refugees-citizenship/corporate/contact-ircc/web-form.html)
- VFS China · [预约](https://visa.vfsglobal.com/chn/en/can/book-an-appointment) · [到场清单](https://visa.vfsglobal.com/chn/en/can/attend-centre/what-to-bring) · [护照递送](https://visa.vfsglobal.com/chn/en/can/passport-submission)
- 中国大陆 · [出入境](https://s.nia.gov.cn/) · [个税](https://etax.chinatax.gov.cn/) · [社保](https://si.12333.gov.cn/) · [学籍](https://www.chsi.com.cn/xlcx/bgcx.jsp)
- [社区经验与出处](skills/canada-visa-diy/references/community-resources.md) · [参会](skills/canada-visa-diy/references/conference-travel.md) · [资源索引与核验状态](skills/canada-visa-diy/references/resource-index.json)

## 安装及开始

安装 Python 3.10+ 和 Git。在项目根目录创建虚拟环境，使用 PowerShell 的 `.\.venv\Scripts\Activate.ps1`，或 macOS/Linux 的 `. .venv/bin/activate` 激活。之后运行以下命令。

```sh
python -m venv .venv
```

```sh
python -m pip install -e ".[dev]"
python -m pytest
visa-diy init ../my-visa-case
visa-diy status ../my-visa-case
```

将 `skills/canada-visa-diy` 整个目录复制到用户主目录的 `.agents/skills/`，或项目下的 `.agents/skills/`。新开 Codex 会话并调用 `$canada-visa-diy`。在 Claude Code 中将整个目录放入 `~/.claude/skills/` 或项目的 `.claude/skills/`，调用 `/canada-visa-diy`。其他兼容 Agent 可按其 Skill 搜索路径安装。CLI 须能在 Agent 使用的终端运行。 [Codex 安装位置](https://developers.openai.com/codex/skills) · [Claude Code 安装位置](https://code.claude.com/docs/en/skills)

## 使用场景

- **刚开始**。请 Skill 建立私密案件，依据真实旅行目的和当前官方条件核对申请通道，并列出待取证材料。
- **已有原件**。请 Skill 处理工作译件、核对数字及负数、按现行上传槽位做文件检查，并保留原始材料。
- **填写了一半**。请 Skill 根据本地状态恢复同一草稿，核实实际保存的值和附件，停在本人终审处。

可先运行完整的虚构模拟流程。以下路径应当在 Git 外且尚不存在。

```sh
python examples/run_demo.py ../visa-diy-sample
visa-diy validate ../visa-diy-sample
visa-diy pdf inspect ../visa-diy-sample/03_Upload/sample-packet.pdf
visa-diy translation examples/synthetic-translation.json
visa-diy uploads ../visa-diy-sample
visa-diy status ../visa-diy-sample
```

## 能力与限制

本地工具支持事实及证据状态、按月时间线、资金重复计算检查、结构化译文校验、附件格式及版次检查、普通 PDF 合并旋转、无损压缩、逐页渲染和对比。实际操作流程及空白模板见 [Skill 目录](skills/canada-visa-diy/)。CLI 不接入真实账户。门户操作依赖当前 Agent 的浏览器能力。

个人材料只保存在私密目录。需人工核验文件来源、翻译凭证和视觉质量。账号验证、法律声明、正式签署、付款及递交由本人完成。此项目没有 IRCC 授权或关联，不提供移民法律服务、不认证翻译、不承诺结果。 [安全说明](SECURITY.md)

[Yuwangzhi/canada-conference-visa-skill](https://github.com/Yuwangzhi/canada-conference-visa-skill/tree/5f25aa292183ca9bd74cbefa759530bfc227c40e) 提供面向备案会议和 GCKey 的 DIY 指引，也支持中介交付核查。其上传检查、交付包和隐私扫描是独立比较的参考。本项目集中在原始材料处理、事实库和新版 Portal 续办，代码与文档独立编写。

[MIT 许可证](LICENSE)
