# StudyMate-AI

一个免费优先的学习辅助 MCP 服务。当前版本已提供课程资料检索、课程资料保存和错题管理工具。

## 当前 MCP 工具

- `search_course_notes`：搜索 `course_notes/` 中的 Markdown / TXT 资料（支持中文双字词检索）。
- `save_course_note`：通过 MCP 直接保存课程笔记，之后可搜索。
- `save_mistake`：保存题目、答案、解析和学科。
- `list_mistakes`：列出错题，可按学科筛选。
- `search_mistakes`：搜索错题。
- `delete_mistake`：按编号删除错题。
- `parse_chaoxing_page`：解析用户从学习通复制的课程/题目文字，提取题干和选项；只读，不登录、不提交、不签到。
- `save_assignment_draft`：保存 ChatGPT 生成的作业初稿、课程名、原始要求和备注。
- `list_assignment_drafts` / `get_assignment_draft`：列出草稿并读取指定草稿全文。
- `delete_assignment_draft`：删除指定草稿。

题目截图和题目文字可以直接发给 ChatGPT 当前对话，由当前模型识别、分析和讲解。此服务不调用 OpenAI API，也不会把 ChatGPT 登录态或会话当作 API 使用。

## 本地运行

需要 Python 3.11+：

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements.txt
python server.py
```

默认通过 MCP stdio 运行。错题数据库默认位于 `.studymate/studymate.sqlite3`；课程资料默认保存在 `course_notes/`。可用环境变量 `STUDYMATE_DATA_DIR`、`STUDYMATE_DB_PATH` 和 `STUDYMATE_NOTES_DIR` 修改路径。

## 远程 HTTP 部署

远程模式使用 Streamable HTTP，MCP 地址为 `https://你的域名/mcp`，健康检查地址为 `/health`。

必须设置 `STUDYMATE_ACCESS_TOKEN`。服务会校验 `Authorization: Bearer <token>`，没有令牌时不会启动 HTTP 服务。不要关闭鉴权，也不要把令牌提交到 GitHub。

Render Blueprint 可参考仓库中的 `render.yaml`。免费 Web Service 不提供持久化磁盘，重启/回收后 SQLite 和笔记可能丢失；长期保存需要持久化存储，可能产生费用。

## ChatGPT 连接限制

ChatGPT 自定义 MCP 连接需要从网页端配置，且受套餐与工作区权限限制。当前官方说明列出的完整自定义 MCP 支持面向 Business、Enterprise 和 Edu；Pro 目前仅支持 read/fetch 权限。移动端不能添加自定义 MCP 服务器。**Free 账号不能按此项目 README 所述直接把这个自建 MCP 接入 ChatGPT。** 这不是代码能绕过的限制。

## Android 辅助端（首版骨架）

仓库已加入 Android 原生辅助端源码：用户主动开启无障碍权限后，服务只缓存包名为 `com.chaoxing.mobile` 的前台页面可访问文字，缓存仅在设备内存中，不上传服务器；用户切回 StudyMate 后可查看、复制或分享给 ChatGPT。用户也可以从相册主动选择题目截图，使用随 APK 打包的 ML Kit 中文 OCR 在本机识别。特殊控件、模糊截图和不同学习通版本仍需真机测试。当前版本没有自动点击、自动提交或自动签到功能。

Android APK 通过 GitHub Actions 的 `Android APK` 工作流构建；只有构建成功并生成 artifact 后，才能下载并安装测试。该源码尚未经过真机验证。

## 隐私与安全

- 不要把学习通密码、Cookie、短信验证码、个人身份信息或真实访问令牌写进仓库。
- 课程资料和错题默认本地保存；远程托管时请确认数据存储与访问权限。
- 不要把未加鉴权的 HTTP MCP 服务公开到互联网。
