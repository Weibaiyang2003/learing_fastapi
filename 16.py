# ============================================================================
# 第十六章：按职责划分工程项目——结合前十五章的架构学习说明
# ============================================================================
# 这是一份目标架构说明，当前文件下面仍保留已经写好的路由拆分实验。
# 本次只写注释，不创建整套目录、不搬迁旧代码、不连接数据库。
# task-service 是你提供的目标工程名；当前学习项目仍是 learing_fastapi。
# 前面一直使用“笔记”作为业务例子，所以这里用 notes.py 对应示例里的 tasks.py。
# 将来开发任务管理功能时，可以增加 tasks.py，并沿用同样的分层方式。
#
# 一、目标目录：一个文件放什么，和前面哪章有联系
#
# task-service/
# |-- app/
# |   |-- __init__.py
# |   |-- main.py                 # 应用组装入口：建 app、挂中间件、注册总路由
# |   |-- api/                    # HTTP 接入层：处理请求、依赖和 HTTP 响应
# |   |   |-- deps.py             # 公共依赖：数据库会话、当前用户、分页参数
# |   |   |-- exception_handlers.py # 结合第五、十章补充：领域异常转 HTTP 响应
# |   |   '-- v1/
# |   |       |-- router.py       # 汇总 v1 下的 auth / notes / users 子路由
# |   |       '-- endpoints/
# |   |           |-- auth.py     # 第九章：登录、刷新、退出等 HTTP 接口
# |   |           |-- notes.py    # 第八章：笔记列表、详情、创建、修改、删除接口
# |   |           '-- users.py    # 用户资料等 HTTP 接口；先沿用当前模拟用户
# |   |-- core/
# |   |   |-- config.py           # 第十六章待实践：Settings 统一读取、校验配置
# |   |   |-- security.py         # 第九章：密码哈希/校验、JWT 签发/解析工具
# |   |   |-- exceptions.py       # 领域异常，例如 NoteNotFound、PermissionDenied
# |   |   |-- lifespan.py         # 结合第十三章补充：应用资源的初始化与释放
# |   |   '-- logging.py          # 日志级别、格式、输出方式的统一配置
# |   |-- db/
# |   |   |-- base.py             # 第八章：DeclarativeBase 与共用 ORM 定义
# |   |   |-- session.py          # 异步 engine / sessionmaker / get_db 的唯一实现
# |   |   '-- models/
# |   |       |-- note.py         # Note ORM 模型：映射 PostgreSQL 的 notes 表
# |   |       '-- user.py         # 将来接入真实用户表
# |   |-- schemas/
# |   |   |-- note.py             # 第四、五、八章：NoteCreate / NoteUpdate / NoteResponse
# |   |   |-- user.py             # 用户请求/响应模型，不把密码哈希放入公开响应
# |   |   '-- auth.py             # 登录/令牌响应等模型
# |   |-- repositories/
# |   |   |-- note.py             # 只处理 Note 的数据库读写，不决定业务权限
# |   |   '-- user.py             # 用户数据库读写；未来真实用户表接入后实现
# |   '-- services/
# |       |-- note.py             # 笔记业务：查记录、判断权限、组织一次业务操作
# |       |-- user.py             # 用户业务规则，例如用户名冲突判断
# |       '-- auth.py             # 核验账号、批准权限、组织登录和刷新流程
# |-- tests/
# |   |-- conftest.py             # 第十五章：测试 fixture、替代依赖、资源清理
# |   |-- test_notes.py           # 笔记相关测试，具体测试哪层要明确
# |   '-- test_auth.py            # 登录和令牌相关测试
# |-- alembic/                   # 第八章：数据库表结构迁移及版本记录
# |-- .env.example               # 配置项名称和无真实密钥的示例
# |-- pyproject.toml             # 项目信息、依赖及工具配置；后续统一管理
# '-- Dockerfile                 # 第十七章：描述容器运行环境和启动命令
#
# 除 app/__init__.py 外，树中省略其他包的 __init__.py；采用常规包时在对应目录补齐。
# exception_handlers.py 和 lifespan.py 是为承接已学的异常处理、生命周期而补充的位置。
# 这个目录树是工程设计，不代表这些功能已经全部实现。
#
# 二、每一层负责什么：用“读取一篇笔记”理解
#
# 1. main.py：组装应用，不写笔记的查询、密码判断或 SQL。
#    建 app 时可以传入 lifespan 和异常处理器配置；这些实现从其他模块导入。
#    挂第十章的中间件、注册总路由，仍然属于应用组装工作。
#    第十三章的共享 HTTPX 客户端可在 lifespan 中创建并存入 app.state，退出时关闭。
#    AsyncSession 由请求级依赖提供，每个请求单独管理，不保存在全局供所有请求共用。
#
# 2. api/v1/router.py：汇总路由，不写业务判断。
#    例如 api_router = APIRouter(prefix="/v1")，再 include auth、notes、users 的 router。
#    main.py 通过 app.include_router(api_router, prefix="/api") 注册这一组接口。
#    notes 的 router 自己带 prefix="/notes"，接口路径写 "/{note_id}"。
#    三层拼起来就是 /api + /v1 + /notes + /{note_id}。
#    /v1 是我们设计的 API 版本路径，不是 HTTP 协议版本，也不会自动实现版本兼容。
#
# 3. api/v1/endpoints/notes.py：处理 HTTP 层的事情。
#    用 APIRouter 定义方法/路径，接收 note_id 或 Pydantic 请求模型。
#    通过 Depends 取得当前用户、数据库会话等依赖，再调用 service。
#    声明 response_model，让 FastAPI 校验、序列化和过滤返回的数据。
#    它知道 HTTP 状态码和接口参数；不在这里堆 SQL 和整段业务流程。
#
# 4. api/deps.py：把公共依赖集中提供给接口使用，衔接第七、九章。
#    current_user 依赖负责从请求中取令牌，调用安全工具/用户查询，取得当前用户。
#    pagination 依赖解析并校验 skip / limit，再把值交给业务函数。
#    get_db 在 db/session.py 只实现一次，deps.py 导入并暴露给接口使用即可。
#    也可以在这里定义 DBSession = Annotated[AsyncSession, Depends(get_db)]。
#    不在两个文件里各创建一个同名 get_db 或一套 engine，避免来源不清和重复连接池。
#
# 5. services/note.py：决定这次业务应该怎样完成，绝不 import fastapi。
#    例如先调用 repository 读笔记，再判断是否存在、当前用户能否查看。
#    接收普通参数、模型或会话，不接收 FastAPI Request / Depends / HTTPException。
#    业务失败时抛出 core/exceptions.py 定义的异常，例如 NoteNotFound。
#    “不存在笔记”是业务事实；“返回 HTTP 404”交给 API 层转换。
#    同一份业务函数因此也能被测试、后台任务等调用，不要求先构造 HTTP 请求。
#
# 6. repositories/note.py：只解决怎样存取数据，衔接第八章 SQLAlchemy。
#    例如 get_by_id(db, note_id)、list_notes(db, skip, limit)、add_note(db, note)。
#    在这里使用 select、db.get、db.add、flush 等操作，返回 ORM 对象或查询结果。
#    查不到一篇笔记时可以返回 None，再由 service 决定这意味着什么。
#    不在这里读取请求头、判断 HTTP 状态码、签发 JWT 或决定用户是否有业务权限。
#    当前选择：repository 使用上层传入的 AsyncSession，不自行创建或关闭会话。
#
# 7. db/models 与 schemas：都是“模型”，负责的事情却不同。
#    db/models/note.py 的 Note 继承 ORM Base，描述数据库表、列、约束及映射关系。
#    schemas/note.py 的 NoteResponse 继承 Pydantic BaseModel，描述接口输出结构。
#    NoteCreate / NoteUpdate 描述允许客户端提交什么，不直接决定数据库表如何修改。
#    数据库字段不一定全部对外公开；第九章的 password_hash 就不应进入用户公开响应。
#    ORM 对象作为响应来源时，按第五、八章配置 from_attributes 并准备所需字段。
#    在会话关闭前完成必要加载，避免序列化阶段意外触发异步数据库读取。
#
# 8. core：公共基础能力，不把各业务的全部代码都塞进来。
#    config.py：用 pydantic-settings 管理数据库地址、JWT 配置等，并进行类型校验。
#    security.py：提供密码哈希、密码校验、JWT 编解码等工具，业务批准权限由 service 决定。
#    exceptions.py：定义业务异常类；不在这里创建 JSONResponse 或引用 HTTPException。
#    API 层的 exception_handlers.py 将 NoteNotFound 转成 404，并统一错误响应格式。
#    logging.py：统一日志配置，各模块通过 logging.getLogger(__name__) 取得日志器。
#    第十章的请求计时日志可以继续由中间件记录，不在每个 endpoint 重复编写。
#
# 三、一次请求怎样经过这些文件
#
# 客户端 GET /api/v1/notes/2
#     ↓ main.py 注册的中间件与路由
# api/v1/endpoints/notes.py 接收参数
#     ├── api/deps.py：提供当前用户、数据库会话
#     └── 调用 services/note.py：执行读取笔记的业务
#               ↓
#         repositories/note.py：用传入的会话查 Note
#               ↓
#         SQLAlchemy 根据 db/models/note.py 的映射访问 PostgreSQL
#               ↓
#         ORM 对象或 None 返回 service，service 判断存在性、权限等规则
#               ↓
#         正常：endpoint 返回结果 → schemas 中的响应模型处理 → 客户端
#         异常：业务异常 → API 异常处理器 → 统一 HTTP 错误响应
#
# router.py 是注册时的汇总位置，不是每次请求都要调用一次的业务函数。
# schemas 是数据结构定义，也不是链路中必须手动调用的数据库访问步骤。
# 代码导入大体向下：API → services → repositories → db/models。
# services 可使用 core/security 和 core/exceptions；这些公共工具不反向导入 endpoint。
# 下层模块不导入 main.py 取得 app，以免产生循环导入和职责混乱。
#
# 四、事务和异步怎么安排：把第八、十一、十五章联系起来
#
# 本项目选择一种明确的事务约定：service 负责一次写业务的提交边界。
# 比如“创建笔记并新增关联记录”，两次 repository 操作使用同一会话，最后统一 commit。
# repository 可以 flush 以取得主键，但不各自 commit，避免前半段成功后半段失败。
# 写业务失败时回滚并继续抛出异常；get_db 对异常回滚、退出关闭会话，作为资源清理兜底。
# 正常的只读查询不需要为“保存查询结果”执行 commit。
# 每层都不应偷偷创建第二个会话，否则两次操作可能落在不同事务里。
#
# 使用异步 SQLAlchemy 时，repository 中的 execute / get / flush 等 IO 操作需要 await。
# service 调用异步 repository，也要按相应的 async def / await 组织；endpoint 同理。
# 纯密码计算、字典处理等不是加上 async 就自动变异步；普通辅助 def 也不会自动进线程池。
# 第十一章 gather 并发时，不把同一个 AsyncSession 交给多个并发任务共享使用。
#
# 第十五章已经验证的是：flush 写入后在当前事务查询，最后 rollback 撤销数据修改。
# 它不能直接撤销 service 已 commit 的记录；真实写接口的测试隔离方案仍需另外设计。
# 第八章接口与测试库联调、lifespan 专项测试之前已选择跳过，这里不把它们算成已完成。
#
# 五、现有学习代码将来分别放到哪里：这是迁移对应表，不是本次实际移动
#
# 16.py 中创建 app、include_router 的部分     → app/main.py 与 api/v1/router.py
# app/routers/notes.py / users.py             → app/api/v1/endpoints/notes.py / users.py
# app/schema/notes.py                        → app/schemas/note.py
# db.py 中的 Base、Note、engine、会话工厂     → db/base.py、db/models/note.py、db/session.py
# 8.py 中的 CRUD SQLAlchemy 操作             → repositories/note.py
# 8.py 中的业务判断、写操作提交边界          → services/note.py
# 9.py 中的登录、刷新等接口                  → api/v1/endpoints/auth.py
# 9.py 中的取令牌/当前用户依赖               → api/deps.py
# 9.py 与 password_hash.py 中的安全工具      → core/security.py
# 5.py / 10.py 中的统一异常响应              → api/exception_handlers.py
# 13.py 中的资源初始化和释放                → core/lifespan.py
# 15.py 与 conftest.py 中的测试经验          → tests/ 与测试配置
#
# 当前 schema 单数目录和 notes.py 文件名仍然有效；目标架构统一命名时同步修改导入路径。
# 旧章节继续保留作复习资料；以后迁移时逐项验证，不直接删掉旧代码和注释。
# Alembic env.py 将来改为引用新的 Base/模型位置，确保模型已导入到 metadata。
# 移动 Python 文件本身不需要修改数据库表；表结构发生变化时才通过迁移脚本处理。
# 第九章的用户和刷新会话目前有内存实验状态，搬文件不会自动让它们变成数据库持久化。
#
# 六、后续学习顺序与工程入口
#
# 1. 先认识职责、参数传递和调用方向，再按上面的目标结构逐层实现。
# 2. 整理 API 总路由与 endpoint；将请求/响应模型放入 schemas。
# 3. 复用第八章模型、会话知识，分清 repository 与 service，明确一次业务的事务边界。
# 4. 学本章的 Settings 和日志配置，再接入第九章认证、第五/十章异常处理。
# 5. 结合第十五章设计分层测试，清楚区分接口测试、业务测试、数据库测试的覆盖范围。
# 6. Dockerfile 和容器部署留给第十七章，不因目录树里出现就算已经学完。
#
# 当前实验启动方式仍为：python -m uvicorn 16:app --reload
# 将来真正创建 app/main.py 后，在目标工程根目录运行：
#     python -m uvicorn app.main:app --reload
# .env 保存真实配置，.env.example 只保留可分享的示例，不把密钥写在代码或架构注释中。
# pyproject.toml 是后续统一管理目标，当前 requestment.txt / pytest.ini 先保持实际可用。
# 本架构是本项目选定的分工约定；目录名本身不会自动完成依赖注入、提交事务或注册路由。

# ============================================================================
# 以下保留当前第十六章已经写好的代码与原始学习注释
# ============================================================================

from fastapi import APIRouter, FastAPI
from app.routers import notes
from app.routers import users
app = FastAPI(title="第十六章 项目结构与工程化")

# APIRouter：把相关组织接口成一组，方便之后拆到不同文件
# 与app的区别与关系是：这个路由组还是要通过应用app启动，而之前直接登记
# 到应用app上的接口，现在可以接到对应的路由组，方便分类
"""大致逻辑
笔记接口
    ↓ 登记
notes_router
    ↓ app.include_router(...)
app
    ↓
接收请求，执行对应接口

"""

# # 创建笔记路由组，统一配置路径前缀和文档分组
# notes_router = APIRouter(
#     prefix="/notes",  # 给路由组相关的路由统一加上路由前缀
#     tags = ['笔记管理']
# )

# @notes_router.get("/{note_id}")
# async def read_note(note_id:int):
#     """ 返回指定编号的模拟笔记，观察路由组如何注册接口 """
#     return {
#         "id":note_id,
#         "title":"学习APIRouter"
#     }
# # 路由组中的接口定义好后，再统一加入应用
app.include_router(notes.notes_router)
app.include_router(users.users_router)