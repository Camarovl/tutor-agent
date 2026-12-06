# app 目录职责划分

| 文件 | 职责 |
|---|---|
| `llm_client.py` | 全项目唯一发网络请求的文件（模型与视觉调用） |
| `prompts.py` | 所有提示词集中在这里 |
| `qa.py` | 功能① 知识点问答 |
| `intake.py` | 功能② 错题录入与归类（含 `commit()` 落库入口、学科范围判定） |
| `schemas.py` | 校验大模型返回的 JSON 是否合规（含 `in_scope` 范围判定） |
| `knowledge.py` | 知识点的查找 / 相似度查重 / 新建挂靠 |
| `db.py` | 业务代码里唯一碰数据库的文件，SQL 一律 `?` 参数化（测试脚本会直接建临时库） |
| `profile.py` | 功能③④ 掌握度估计、出题选池、判分回写 |
| `stubs.py` | 统一入口 + 示例实现：无模型时也能离线演示界面 |
| `ui_theme.py` | 视觉层：CSS 注入与纸张风格主题，只做外观 |

根目录 `.streamlit/config.toml` 也是视觉层（Streamlit 主题色）。

