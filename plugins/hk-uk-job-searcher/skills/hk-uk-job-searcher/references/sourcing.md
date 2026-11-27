# 来源与匹配

入口核验日期：2026-11-23。运行时重新检查入口/岗位。403、登录墙、限流是“当前不可读”，不等于没有岗位。

雇主、高校和机构官网的 JD、岗位编号、截止日及申请入口优先。平台用于发现，官网用于核验。

| 地区/方向 | 来源 | 入口与用途 |
| --- | --- | --- |
| 两地 | LinkedIn | 岗位与职业联系人：https://www.linkedin.com/jobs/ |
| 香港 | JobsDB | 综合招聘：https://hk.jobsdb.com/ |
| 两地 | Indeed | https://uk.indeed.com/ 和 https://hk.indeed.com/ |
| 英国行业岗位 | Glassdoor Jobs | 英国职位入口 https://www.glassdoor.co.uk/Job/index.htm ，同时可参考公司信息；平台估算薪资不能当作雇主公布薪资 |
| 英国科学与技术行业 | New Scientist Jobs | https://jobs.newscientist.com/ ，适用于与 CV 匹配的科学、技术、工程、医学及相关研发方向，检索时限定英国 |
| 英国备用来源 | Monster Jobs | https://www.monster.co.uk/ ，本次访问跳转至 https://www.monster.com/resume/；仅在运行时确认可搜索英国职位后使用 |
| 香港 | 劳工处 iES | 政府就业服务 https://www.jobs.gov.hk/；说明 https://www1.jobs.gov.hk/0/en/information/ourservices/EmpServices/ |
| 香港 | CTgoodjobs | 本地综合平台 https://www.ctgoodjobs.hk/ |
| 香港公共部门 | 公务员事务局 | 官方空缺 https://www.csb.gov.hk/english/recruit/7.html ，逐岗核实资格 |
| 英国 | GOV.UK Find a job | https://www.gov.uk/find-a-job ，覆盖英格兰/苏格兰/威尔士，北爱使用该页的 JobApplyNI |
| 英国 | Reed | 综合招聘 https://www.reed.co.uk/ |
| 英国公益/政策 | CharityJob | https://www.charityjob.co.uk/ |
| 英国公共部门 | Civil Service Jobs | 官方入口 https://www.gov.uk/government/organisations/civil-service/about/recruitment |
| 两地高教/科研 | jobs.ac.uk | https://www.jobs.ac.uk/；介绍 https://www.jobs.ac.uk/about ，学术/研究/高校专业服务 |
| 两地高教/科研 | THE UniJobs | https://www.timeshighereducation.com/unijobs/ ，按地区过滤，别误用 THE 公司自身 Careers 页面 |
| 两地高教/科研 | Academic Positions | https://academicpositions.com/ ，按国家过滤 |
| 两地科研补充 | ResearchGate Jobs | https://www.researchgate.net/jobs ，再次核实地区和专业 |

商业平台不称作政府认证。官网优先来自原始证据，不来自“权威”标签。根据候选方向增加香港高校和英国高校官方招聘页面。

英国行业岗位来源包含用户指定的 LinkedIn Jobs、Indeed、Glassdoor Jobs、New Scientist Jobs 和 Monster Jobs。LinkedIn/Indeed 不重复登记；跨平台仍按职位ID与雇主官网去重。根据候选人方向选专业站，不因截图列出 New Scientist 就将所有候选人限定为 STEM。

本次核验：Glassdoor 英国搜索入口可读；New Scientist Jobs 招聘入口被搜索工具的 robots.txt 限制，不能据此宣称其停止服务或已完成站内搜岗，其官方介绍见 https://experience.newscientist.com/mediacentre/ 。运行时使用正常可访问的公开页面/浏览器，仍不可读则记录未覆盖。Monster 只确认到上述跳转，尚未确认英国岗位搜索可用，因此保留为需复核的备用来源，不把简历工具页面当作职位列表。

**Guardian Jobs 已关闭**，旧站跳转官方关闭公告，不纳入活跃来源：https://www.theguardian.com/help/insideguardian/2026/sep/02/an-update-on-guardian-jobs （页面显示 2026-10-16 更新）。截图中的来源建议不代表网站持续有效。

## 生成表格前的链接检查

导出前提取所有拟写入单元格、超链接和公式的 URL，去重后逐一打开；核对域名、跳转后的目标、页面标题、公司/岗位编号/地点或联系人身份。不能只检查 URL 格式或 HTTP 200（也可能是错误页/登录页）。记录时间、原始与最终 URL、检查方式、页面匹配结果和访问限制到 evidence/link-verification.json。

404、失效、无关跳转或无法证实真实身份的地址不作为有效链接交付；寻找有证据的正确替代链接，不能猜造路径。403、限流和登录墙可用正常浏览器或同一来源的可读页面核查，无法解决时明确标记核验受限，不能声称全部通过。已证实真实但需要登录的链接须向用户说明。岗位详情存在不等于仍开放，另查关闭提示和申请入口；无法核验开放状态的新增岗位留在 evidence，不放入推荐。联系人历史证据失效时删除失效链接并保留核查记录。测试也执行同样检查。

## 搜索与匹配

从认可的岗位族生成同义职位名、中英文词和合理职级。两地分别检索并报告覆盖。首轮从近30天和仍开放岗位开始，适当扩展旧帖；增量从上次成功检查补查。不是只给三条，不强制各档等量。

每条推荐读完整 JD，记录 CV 对应经历/成果、差距、薪资原文、工时、入职、担保表述、截止时间、链接和核验时间。明确无法满足关键要求的岗位不进入推荐；未知的写具体待确认事项。学历在读不等于取得，实习不自动计为全职年限。

A/B/C 按主文件定义，不给伪精确录用百分比。关键必备资格未核实可暂列 B/C；未披露薪资本身不应一刀切降低其他方面高度匹配的职位。

判重先比较雇主与 requisition ID，再比标题/地点/团队。标题相似不足以合并不同地点、岗位编号或团队。原ID永久保留，多来源链接补充到同条记录。

搜索日志保存地区、来源、关键词、时间窗、完成/部分/不可读、游标与原因。不无限重试，不绕过验证码或变换身份避限流。

## 联系人

优先：JD 指定联系人 → 对应 recruiter/TA → 有招聘关联的 hiring manager → 有合理联系依据的团队成员/校友。每岗通常1–3位，找不到则留空。一个人关联多个岗位时合并联系人，关联ID用英文逗号分隔。

用 LinkedIn 职业页/雇主公开人员页核实姓名、当前职位和关联依据，保存证据与核验时间。邮箱必须公开可核实或由用户提供，不猜地址。没有邮箱可用 LinkedIn 文案；没有核实人选不凑数。

LinkedIn 消息/加备注/InMail 的可用性以当前账号和界面为准；联系人存在不代表当前可发送。

## 测试与来源核验

测试与正式模式使用同一真实性标准：公司、岗位、联系人及关联关系均须有真实来源；逐条核验具体 JD、开放申请入口及联系人当前职业身份，记录 URL 和核验时间。不得用虚构机构、example.com 邮箱、本地编造 JD 或搜索页代替真实数据。公司存在不代表职位在招；不能确认开放状态时，记入 evidence 的未核实线索，不进入推荐表。无合适职位或联系人时可以为零，并说明检索范围与限制。所有 Excel 摘要、理由和待确认项用英文。
