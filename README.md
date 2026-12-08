# StudyMate AI

面向学习场景的 ChatGPT MCP 工具服务。用户可将学习通题目截图或文字发到 ChatGPT 对话中，由 ChatGPT 负责视觉识别、推理和讲解；本服务提供课程资料检索、错题整理等可调用工具。

## 当前能力边界

- MCP 服务不能直接读取安卓手机上另一个 App 的实时屏幕。
- 本项目不接管学习通账号、不自动提交答案、不绕过考试监考或平台安全机制。
- 不使用 ChatGPT 私有会话或登录态作为 API。题目分析由 ChatGPT 当前对话完成；MCP 工具负责资料与学习记录。
- 不要求把 API 密钥提交到 Git 仓库。

## 本地运行

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python server.py
```

默认通过标准输入/输出运行 MCP。部署为远程 HTTPS MCP 服务器时，还需要配置支持 Streamable HTTP 的托管环境。

## 工具

- `search_course_notes`: 在用户提供并导入的课程资料索引中检索。
- `save_mistake`: 保存题目、用户确认的答案与解析。
- `list_mistakes`: 查询错题记录。

## 隐私

默认使用本地 SQLite 文件保存数据。不要提交个人身份信息、学习通账号密码、API Key 或私人课程资料。
