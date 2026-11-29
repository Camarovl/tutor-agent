# app 目录职责划分

| 文件 | 职责 |
|---|---|
| `llm_client.py` | 全项目唯一发网络请求的文件（模型与视觉调用） |
| `prompts.py` | 所有提示词集中在这里 |
| `qa.py` | 功能① 知识点问答 |
| `intake.py` | 功能② 错题录入与归类（含 `commit()` 落库入口） |
| `schemas.py` | 校验大模型返回的 JSON 是否合规 |
| `knowledge.py` | 知识点的查找 / 相似度查重 / 新建挂靠 |
| `db.py` | 全项目唯一碰数据库的文件，SQL 一律 `?` 参数化 |
| `profile.py` | 功能③④ 掌握度估计、出题选池、判分回写 |
| `stubs.py` | 统一入口 + 示例实现：无模型时也能离线演示界面 |
| `ui_theme.py` | 视觉层：CSS 注入与纸张风格主题，只做外观 |

根目录 `.streamlit/config.toml` 也是视觉层（Streamlit 主题色）。

工程约束：

- 🔴 `streamlit_app.py`（界面层）不写 SQL、不发网络请求，只通过 `app/stubs.py` 暴露的统一入口调用后端。
- 🔴 `ui_theme.py` 不碰业务逻辑、SQL、网络与 `session_state`，只产出 CSS。
- 删除 `ui_theme.py` 与 `.streamlit/config.toml` 后界面回到原生样式，功能不受影响。
