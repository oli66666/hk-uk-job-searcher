# HK UK Job Searcher

**Public Beta · v0.2.0**

在 Codex 里按自己的 CV、目标地区和工作条件筛选香港与英国岗位，用 Excel 查看 A/B/C 推荐、岗位链接、联系人和申请进度。第一次试用也检索真实公司、岗位及联系人，输出全英文 Excel；测试不实际发送或投递。

## 展示示例 / Sample

下面是用**虚构 HR 候选人 + 真实公司与岗位**生成的示例。岗位快照日期为 2026-11-24，来源页面复查日期为 2026-11-27；它是演示文件，不是实时招聘清单。

[下载示例 Excel](examples/hr-job-search/HR-Job-Search-Sample.xlsx?raw=true) · [查看完整示例与来源说明](examples/hr-job-search/README.md)

![HR 求职示例：真实岗位、推荐档位与模拟求职决定](examples/hr-job-search/jobs-preview.png)

预览为精选列的紧凑展示。Excel 包含完整岗位详情、编号待确认事项、真实来源链接，以及 Apply（待确认）、Defer、Decline 的示例选择。所有申请与联系均未执行。

## 安装为 Codex 插件

需要已安装支持 `codex plugin` 的 Codex CLI。在终端运行：

```sh
codex plugin marketplace add oli66666/hk-uk-job-searcher
codex plugin add hk-uk-job-searcher@hk-uk-career-tools
```

也可以在第一步后打开 Codex 桌面端的插件目录，选择来源 **HK & UK Career Tools**，找到 **HK UK Job Searcher** 并点击安装。若目录尚未刷新，退出并重新打开桌面应用。[打开插件详情](codex://plugins/hk-uk-job-searcher@hk-uk-career-tools)

也可以下载并解压本仓库，在包含本 README 的目录运行 `codex plugin marketplace add .`，再执行上面的安装命令。

## 单独安装为 skill

只需选择一种安装方式。独立 skill 在 `plugins/hk-uk-job-searcher/skills/hk-uk-job-searcher/`。把这个含有 `SKILL.md` 的完整文件夹复制到个人的 `~/.agents/skills/`，或某个项目的 `.agents/skills/`。在 Windows 上个人目录对应 `%USERPROFILE%\.agents\skills\`。

也可以把公开仓库链接交给 Codex，输入「请用 $skill-installer 安装这个 GitHub 仓库里 plugins/hk-uk-job-searcher/skills/hk-uk-job-searcher 的 skill」。

## 第一次试用

在 Codex 输入框键入 `$hk-uk`，从候选中选择 **HK UK Job Searcher**，然后输入「进入调试模式，用真实岗位测试从设置到生成英文 Excel 的流程」。正式使用时输入「开始设置我的求职偏好」。

正式联络和投递取决于当前 Codex 环境能访问的服务及你的授权。选择「联系」会先准备草稿，审阅和确认后才进入发送流程。

岗位表默认白底。Job Decision 只有 Defer / Apply / Decline：Defer 保持原样；Decline 灰化并划线。Apply 表示希望申请：保存后让 Codex 读取选择，在聊天中核对待申请岗位和拟提交资料，明确同意后再由助手进入招聘页面填写并提交。确认成功才写 Applied 并显示暗红文字；验证码、未知必填资料等需用户介入。测试模式只模拟，不真实投递。未公布的截止日期写 No deadline specified。

[Codex 技能安装与发现](https://learn.chatgpt.com/docs/build-skills) · [Codex 插件与本地来源](https://developers.openai.com/plugins/build/plugins)

## 可直接复制给 Codex 的安装提示语

```text
请帮我从 https://github.com/oli66666/hk-uk-job-searcher 安装 HK UK Job Searcher 插件及其包含的 skill。
检查仓库结构，使用当前 Codex 环境支持的安装方式，并确认安装结果。插件已包含 skill 时不要重复安装，也不要假定本机文件路径。
完成后告诉我如何启动，等待我提供简历并选择求职偏好；暂不搜岗、发送消息、提交申请或创建提醒。
```

## 运行环境与测试范围

- 本项目是供 Codex 调用的插件和 skill，不是独立运行的求职网站。需要联网检索能力；页面填写、发送和定时提醒分别依赖当前环境提供的浏览器、对应服务及自动化工具。
- 脚本使用 Python 3 和 Node.js。Excel 创建脚本依赖宿主提供的 `@oai/artifact-tool`；它不是本仓库附带的公共 npm 依赖。环境不具备该库时，应明确说明限制，不应声称已生成工作簿。
- 偏好表单需要支持 `window.openai` 桥接的宿主界面；普通浏览器无法单独完成向聊天提交。无此界面能力时，按 skill 的步骤在聊天中收集偏好。
- 已通过决策同步的 20 项自动化测试及偏好表单测试。实际招聘网站的端到端自动投递、新环境安装和定时运行仍需用户环境验证，因此当前按公开测试版发布。
- `sync_tracker.py` 负责读取和规划操作；实际页面操作由助手在用户明确同意后执行。保存 Excel 或选择 Apply 本身不会立即提交申请。

## 工作簿规则

Excel 内容全部使用英文，仅包含 Jobs、Contacts、Settings 三张表。未披露工作安排写 `Not disclosed`；未公布截止日期写 `No deadline specified`。`To Confirm` 在单元格内按 1、2、3 分行编号。`Position URL` 是岗位页面，`Source` 是实际证据链接，导出前核查真实性和可访问性，披露登录限制或无法确认之处。

常规行使用白底。Decline 灰化并划线；Defer 保持原样；Apply 经聊天确认并实际成功提交后，才以 Applied 状态显示暗红文字。提醒无需额外工作表，只有成功配置相应工具后才会执行。

## 本地测试

在仓库根目录运行：

```sh
python3 -m unittest discover -s plugins/hk-uk-job-searcher/skills/hk-uk-job-searcher/scripts -p test_workflow.py
node plugins/hk-uk-job-searcher/skills/hk-uk-job-searcher/scripts/test_intake.mjs
```

仓库包含源码、说明、空白模板和使用虚构候选人的公开示例，不包含个人简历、真实申请记录或登录凭据。
