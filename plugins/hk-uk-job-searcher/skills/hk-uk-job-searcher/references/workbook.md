# 工作簿与同步

所有产出的 Excel 均用英文。仅保留 `Jobs`、`Contacts`、`Settings` 三张工作表，不创建单独的 Reminders 或隐藏提醒表。正文、设置、备注、匹配理由、草稿与状态均为英文；官方名称和 URL 保留真实拼写。测试也只填核实的真实招聘数据。

## 英文 schema（生成及写回必须遵循）

Jobs: Job ID | Tier | Role | Job Type | Company | City / Country | Work Arrangement | Salary Range | Match Rationale | Position URL | Job Decision | Application Status | Application Deadline | Essential Requirements | To Confirm | Date Found | Application Date | Source

Contacts: Contact ID | Linked Job IDs | Linked Roles | Name | Title and Company | Contact Rationale | LinkedIn URL | Public Work Email | Channel | Contact Decision | Draft Status | Draft Link or ID | Email Subject | Draft Body | Send Decision | Scheduled Send Time | Send Time Zone | Send Status | Sent At | Evidence Source | Draft Version | Approved Version | Sending Account

- Job Decision: Defer / Apply / Decline (default: Defer; migrate legacy Undecided to Defer)
- Application Status: Not applied / Awaiting approval / Preparing / Information required / User action required / Verification required / Applied / Closed
- Contact Decision: Undecided / Contact / Do not contact
- Draft Status: Not drafted / Local draft / Email draft / Platform draft / Revision required
- Send Decision: To confirm / Confirm send / Cancel send
- Send Status: Not sent / To confirm / Awaiting scheduling / Scheduled / Sending / Sent / Cancelled / Verification required

下文中文仅解释语义，不是写入 Excel 的字段值。脚本兼容读取旧中文工作簿；新增与重新交付的工作簿统一采用上述英文 schema。同步计划的 cell_updates 使用当前工作簿语言。不要把候选人、岗位标题、草稿或邮箱等自由文本当作枚举翻译。


模板 `assets/hk-uk-job-tracker.xlsx` 无宏、无外部连接，不含真实候选人/岗位。复制到活动目录后填真实检索结果。

## 岗位清单

每行一个岗位，列顺序为岗位ID、等级、岗位、岗位类型、公司、城市/国家、工作方式、薪资范围、匹配理由、岗位链接、岗位选择、申请进度、申请截止日、JD硬性要求、待确认事项、发现日期、申请日期、来源。

新活动用`JOB-001`、`CONTACT-001`这样的稳定编号。岗位名只写职能名称，如 `Accounting Assistant`。岗位类型使用 full-time、part-time、internship、volunteer；无薪志愿工作标 volunteer。实习即使按兼职工时安排仍标 internship，工时可放入岗位说明。Work Arrangement 用 in person、hybrid、remote；招聘信息未说明时写 Not disclosed，不留空，不根据办公地址或岗位类型推断。仅空白预留行保持空白。城市写`Nottingham / UK` 或 `Hong Kong`。薪资原文、匹配理由和待确认事项分别保留。

Position URL（旧表 Job URL 兼容读取）直接打开具体招聘说明或申请页面。Source 仅放实际来源页面的完整、可点击 URL：来自雇主官网就用官网具体页面，来自 LinkedIn 就用 LinkedIn 具体页面，不写网站名称、日期或文字说明。两列可相同，不为避免重复而编造其他链接。Contacts 的 Evidence Source 同样只放来源 URL。核查日期、方法、限制及原有说明移入活动 evidence/link-verification.json，重要限制在交付说明中明确告知。

每次生成或重新交付表格前，按 sourcing.md 的链接检查要求核查全部链接（包括联系人及证据链接）。链接真实性、可访问性和岗位仍开放分别判断，不将登录页或搜索摘要当作实时有效的证明。

等级单元格仅使用 A、B、C。真实岗位链接直接显示并打开已核验的具体 JD 地址。测试也必须使用真实且已核验的岗位链接；禁止虚构 JD、公司、人物、邮箱或用本地示例页冒充招聘来源。硬性要求每条以「• 」另起一行，只摘自该 JD 的必备技能、学历或工作背景。匹配理由每岗写 1–3 条，最有说服力的放首条。每条用「• 」开头，在同一单元格另起一行，用一句短话把 CV 中的具体经历或技能和岗位职责对应起来。有一条充分依据就只写一条。未核实的要求放在`To Confirm`。

所有可见工作表默认白底，包括表头、输入格和等级栏；禁用表格交替行色。Job Decision=Apply 且 Application Status=Applied 时整行暗红文字（#800020），白底；仅选择 Apply 或待批准/正在准备时保持默认字色。Decline 灰底灰字并加删除线；Defer 保持默认样式，即使提醒到期也不变色。保留筛选、冻结窗格与下拉选择。

To Confirm 在同一个单元格内按 1.、2.、3. 连续编号，每项另起一行，每个岗位从 1 开始。将不同待确认事项拆开，保留原有事实、限定条件与不确定性，不新增没有依据的要求；不要改成复选框或连续长段落。保持英文、自动换行和顶部对齐，按内容调整行高，确保编号与全文可见。

Apply 表示希望申请。读取保存的决定后，未申请岗位写 Awaiting approval，在聊天中汇总具体岗位及 CV/附件和拟提交资料，请求批次确认；用户明确同意后才进入页面自动填写、上传批准材料并提交，按 actions.md 处理例外。批准后记 Preparing，缺资料或需本人操作分别记 Information required / User action required；成功凭据确认后才写 Applied、真实申请日期和 verified_receipt。结果不明记 Verification required，不直接重试。旧 user_reported/Applied 记录保留，不重新排入队列；只有用户另外明确说已自行投递时才创建新的 user_reported 记录。测试中的确认和状态变化仅模拟，不产生真实申请，不能伪造回执或成功状态。

Application Deadline 有明确日期时保留可排序的真实日期值；未公布时写 No deadline specified，不留空、不推测日期。这个文本不会触发截止提醒。Defer 合并“未决定”和“暂缓”；首次同步起算三天，提醒仍按已启用安排执行，但不改变表格颜色。联系人 Contact Decision 的 Undecided 不受此合并影响。

## 联系人

每行一人，联系人ID、关联岗位ID、关联岗位（名称）并列。多岗按相同顺序列 ID 和名称。然后列姓名、职位与公司、联系理由、LinkedIn链接、公开职业邮箱、渠道、是否联系、草稿状态、草稿链接或ID、邮件主题、草稿正文、发送选择、计划发送时间、发送时区、发送状态、已发送时间、证据来源、草稿版本、确认版本、发送账号。

联系理由用 1–3 条简短的「• 」分行列出。先写对方与岗位的具体关联，再按证据补充共同院校或对方可提供的具体建议。只有双方教育经历可核实时才列校友关系。

是否联系：待选择／联系／不联系。发送选择：待确认／确认发送／取消发送。草稿状态：未起草／本地草稿／邮箱草稿／平台草稿／待修改。发送状态：未发送／待确认／待排程／已排程／发送中／已发送／已取消／待核实。

草稿版本绑定内容、收件人、渠道、账号、附件和时间。用户修改后重新生成版本并重新确认。确认版本由真实批准写入，不用公式自动批准。链接用核实的职业个人页，不用搜索页冒充。

## 求职设置

编号步骤与地区、岗位/行业、两地薪资、工时、入职、身份/担保、频率/时间/时区、选择检查方式、提醒状态、实际任务ID和上次同步。缺失事实留空。

## 同步

用户保存后再读。写入前备份并检查文件摘要/修改时间，发生并发修改就重读合并。按ID更新，保留排序、选择、批注，追加新岗。

```
python3 SKILL_DIR/scripts/sync_tracker.py --workbook CAMPAIGN/tracker.xlsx --state CAMPAIGN/state.json --output CAMPAIGN/action-plan.json --timezone Asia/Hong_Kong --mode test --commit
```

`--commit` 将已观察选择、提醒时间与轮次按稳定岗位 ID 保存到活动 state.json，计划保存到 action-plan.json；不修改工作簿，也不创建提醒工作表。用户在 Jobs 的 Job Decision 管理暂缓、已申请和不考虑，并查看 Application Deadline；实际提醒在已启用的 Codex 聊天安排中发出，不能把静态 Excel 或保存操作称为自动通知。排序不会改变状态与岗位 ID 的对应关系。助手把 `cell_updates` 用表格工具写入。`--mode test` 是默认值，计划动作标记不可对外执行；仅在用户已授权正式活动且 profile 允许时使用 `--mode live`，并在实际执行前重读授权。脚本本身始终只规划。

提醒实际发出后才把 `state.jobs[岗位ID].reminded_round` 设为当前 `defer_round`，创建计划不等于发出。再次暂缓增加轮次。脚本拒绝缺失/重复ID、未知选项和不存在的岗位关联。

CV 路径和版本仅保存在 profile/申请回执中，资料不明确时在窗口询问。附件在活动审阅清单维护；收件人状态的 attachments_manifest 记录附件标识与内容摘要，变更后重算草稿版本。

取消请求保存在 `state.pending_cancellations`，直到助手核实平台取消完成后才按幂等键移除。执行失败保留请求，下次继续；不要因脚本已保存状态就当作外部动作成功。完成的回执另存证据日志。把 `cell_updates` 中 ISO 日期按指定时区转换为 Excel 数值日期；更新按 ID 重新定位，row 只作当次定位提示。外部文本以文字写入，防止以 `=` 等开头的 JD/邮件内容被当公式执行。

脚本只列“审阅后发送候选”，发送还需 `actions.md` 的完整版本审批，不可只凭一个单元格绕过。

## 维护

`create_tracker.mjs` 用宿主提供的 `@oai/artifact-tool` 生成新空模板，不打包 node_modules。创建或更新活动表后调用 `tracker_style.mjs` 的 applyTrackerStyle(wb, lastRow)，统一白底、三选项和无截止日期说明。`patch_strike.py` 在导出后补上条件删除线、关闭原生表格条纹；每次导出后运行。不要给空白预留行填截止说明，以免误认作缺失 ID 的岗位。

新增超过预留行数时扩展表格、下拉、公式、条件格式。不要用空模板生成器覆盖活动数据；日常导入原文件做增量更新。
