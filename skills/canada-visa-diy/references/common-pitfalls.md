# 异常材料与核验依据

社区条目的原始线索见[经验来源](community-resources.md)。下列实测范围限匿名历史观察，不能推断个案结果。

| 情形与来源 | 核对动作 | 验收信号 |
| --- | --- | --- |
| 户籍旧信息 · 本地观察，集体户为社区经验 | 保留登记时的职业和学历，当前状态另附日期明确的证明；集体户按保管单位要求借阅 | 原登记与现状分列，差异可追到原页 |
| 同一笔钱多处显示 · 社区经验及本地工具模拟 | 对照转出、赎回、重新存入与期末持有，使用同一 economic_id，运行 `visa-diy validate CASE` | 同一时点只计一次，预算与可用额分别可追溯 |
| 父母或导师资助 · 社区经验，未实办 | 核亲属关系、资金来源、资金权限、预付和事后报销。对照[父母](../assets/parent-sponsorship.template.md)、[导师](../assets/supervisor-funding.template.md)与[资金来源](../assets/source-of-funds.template.md)模板 | 每项费用有承担人，无重复及未确认承诺 |
| 实习及助研 · 社区经验，助研解释有本地观察 | 将[收入证明](../assets/employment-income.template.md)、合同、个税和流水按服务期间与入账日分列 | 差异有原始依据，身份和单位名称可核实 |
| 要求提交照片 · [IRCC 规格](https://www.canada.ca/en/immigration-refugees-citizenship/services/application/application-forms-guides/temporary-resident-visa-application-photograph-specifications.html)，未实办验证 | 核要求的纸质或电子类型。该规格页列近六个月、画幅至少 35 × 45 mm、头部 31–36 mm，另核在线栏像素及格式 | 尺寸与时效合格，原始容貌清楚 |
| 单栏多件或旧版残留 · [IRCC 单栏说明](https://ircc.canada.ca/english/helpcentre/answer.asp?qnum=1160&top=23)及本地观察 | 先用 `visa-diy pdf inspect` 判断结构，普通文件按索引 merge、render；XFA 或签名件保留原件并核渠道。运行 `visa-diy uploads CASE` | 页序、画面、散列及上传后回读分别核实 |
| 暂缺材料 · [IRCC 缺件说明](https://ircc.canada.ca/english/helpcentre/answer.asp?qnum=1323&top=4)，未实办 | 记录真实原因、尝试获取的收据及时间，按要求附[说明](../assets/missing-document.template.md)和证据，追踪期限 | 区分已解释、已补交、获准延期；说明仍可能被拒绝 |
