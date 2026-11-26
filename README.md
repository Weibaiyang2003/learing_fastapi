# FastAPI 学习项目

按章节整理的 FastAPI 学习代码，包含请求参数、数据校验、数据库、身份认证、异步请求、WebSocket、自动化测试和项目结构等示例。

## 项目内容

- `1.py` 至 `16.py`：各章节的学习示例。
- `app/`：路由、数据模型和应用配置。
- `db.py`、`alembic/`：数据库模型与迁移脚本。
- `cors_demo/`：跨域请求演示页面。
- `FastAPI学习路线.md`、`FastAPI学习手记.html`：学习路线与笔记。
- `requestment.txt`：Python 依赖清单。

## 本地使用

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requestment.txt
python -m pip install pydantic-settings
Copy-Item .env.example .env
```

在 `.env` 中填写所需配置；数据库章节还需配置本地 PostgreSQL。不同章节可独立阅读和运行，第十六章的启动命令为：

```powershell
python -m uvicorn 16:app --reload
```

启动后访问 `http://127.0.0.1:8000/docs` 查看接口文档。

真实配置 `.env`、虚拟环境、缓存、本地上传文件和大文件测试样本已通过 `.gitignore` 排除。
