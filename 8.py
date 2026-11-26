r"""
第八章：数据库集成——复习总结
================================================

一、运行入口与当前进度
    HTTP 服务：python -m uvicorn 8:app --reload --loop asyncio
    接口文档：http://127.0.0.1:8000/docs
    同步只读复习：python -X utf8 8.py
    历史完整 CRUD 实验：python -X utf8 8.py --legacy-crud
        此选项保留原练习，会修改 id=2、删除 id=3 和指定标题的笔记；
        仅对专门的练习数据使用。默认入口不执行这些写入。

    数据库：Docker 容器 mypg，PostgreSQL 16，数据库 learning，表 notes。
    已完成：同步/异步 CRUD、依赖会话、分页、事务、时间字段、Alembic。
    表关系：仅介绍了分类与笔记的一对多、外键概念；建表与接口未进行。

二、文件分工
    db.py：引擎、连接池、异步会话工厂、Base、Note、独立建表实验函数。
    8.py：Pydantic 模型、会话依赖、HTTP CRUD、同步复习与历史实验。
    alembic.ini：迁移连接地址与配置；本机为兼容 locale 读取，使用 GBK 保存。
    alembic/env.py：读取 Base.metadata，只比较当前模型中的表。
    alembic/versions/：不可随意重写的迁移历史。
        dd74f0cb65fb：初始 notes 表，当时 update_at 允许 NULL。
        5d7ebd061584：先补旧空值，再将 update_at 改成 NOT NULL，并设置列注释。

三、引擎、连接、会话与模型
    1. 问：创建 engine 就连接数据库了吗？
       答：通常没有。引擎管理连接池，真正执行操作时才按需建立/借出连接。
    2. 问：Session 和数据库连接是同一回事吗？
       答：不是。会话跟踪 ORM 对象和事务，执行操作时再向连接池借连接。
           新建会话不等于立即新建一条到数据库的连接。
    3. 问：为什么每个请求新建会话？
       答：避免不同请求混用对象状态与事务。工厂可复用，会话按请求创建；
           并发任务也不能随意共享同一个 AsyncSession。
    4. 问：Note 和 NoteRequest / NoteResponse 有什么区别？
       答：Note 映射数据库表；请求模型检查输入；响应模型约束输出。
           from_attributes=True 允许响应模型读取 ORM 对象的属性。

四、add、flush、commit、refresh 与 rollback
    6. 问：为什么 add() 后 id 和时间可能还是 None？
       答：add 只把新对象登记到会话，INSERT 尚未执行。
           主键和这里的 Python 列默认值通常到执行 INSERT 时才产生。
    7. 问：flush() 和 commit() 有什么区别？
       答：flush 把变化发送给数据库，但不提交事务；commit 先执行必要的 flush，
           然后提交。flush 后即使有 id，也不代表数据已正式提交。
    8. 问：为什么修改查询得到的对象后不必再 add？
       答：当前会话session正在跟踪这个对象，提交时会处理真正发生变化的字段。
    9. 问：rollback() 会撤销上次成功提交的数据吗？
       答：只撤销当前事务中尚未提交的变化；更早的成功提交不会因此被撤销。
    10. 问：为什么 commit 或 rollback 后打印对象，又出现 SELECT？
        答：同步 Session 默认提交后会让属性过期，读取时可能重新查询。
            回滚同样可能使已有对象属性过期。本章异步会话配置了
            expire_on_commit=False，减少提交后读取属性时的隐式数据库访问。
    11. 问：refresh() 做什么？
        答：显式重新查询并刷新对象属性；异步写法为 await db.refresh(note)。
    12. 问：为什么只查询，退出时也可能看到 ROLLBACK？
        答：SELECT 也可能启动事务；退出时清理未提交的读取事务是正常现象，
            并不表示一定发生了业务错误。

五、查询结果与分页
    13. 问：为什么用 get(Note, id)？
        答：按主键取得一个对象，找不到返回 None；接口再明确返回 404。
    14. 问：execute(stmt).all() 和 scalars().all() 有什么区别？
        答：select(Note) 的每行包含一个 Note；前者得到 Row 列表，形如
            [(Note(...),), ...]；scalars 提取每行第一列，得到 [Note(...), ...]。
            同步 session.scalars(stmt).all() 是常用的简写。
    15. 问：异步查询为什么分成两句？
        答：result = await db.execute(stmt) 需要等待数据库；
            result.scalars().all() 整理已经缓冲的结果，不再加 await。
            这里讨论 execute，不是另一套异步流式 stream 结果接口。
    16. 问：skip 是编号吗？为什么要排序？
        答：skip 是跳过的条数；limit 是最多返回的条数。
            用唯一 id 排序，让数据不变时的分页顺序明确。
            列表没有结果返回 200 和 []，单篇不存在返回 404。
    17. 问：日志里的 cached since 表示读了旧结果吗？
        答：这里通常指 SQL 编译缓存，不是查询结果缓存，数据库查询仍会执行。

六、同步与异步的易错点
    18. 问：async def 就代表数据库调用也异步了吗？
        答：还需要异步引擎与 AsyncSession，并正确 await 异步方法。
            同步 Session 的操作不会因为写在 async def 中就自动变成非阻塞。
    19. 问：哪些操作加 await？
        答：AsyncSession 的 get、execute、flush、commit、refresh、rollback、
            delete、close 都要 await；add 和普通属性赋值不用。
    20. 问：add 和 delete 都是登记操作，为什么 delete 需要 await？
        答：add 在内存登记；delete 可能需要查询未加载的关联数据来处理级联，
            因此被设计为异步方法。真正 DELETE 通常在 flush 时发送。
    21. 问：漏写 await db.get(...) 会怎样？
        答：拿到协程对象，不能当成 Note 使用；协程对象也不是 None，
            所以原本的不存在判断同样会失效。
    22. 问：同步练习和异步接口能共用 Note 吗？
        答：可以。模型可共用，引擎与会话要分别使用匹配的同步/异步版本。
    23. 问：为什么 Windows 上使用 --reload --loop asyncio？
        答：当前 Psycopg 异步连接需要 Selector 事件循环；本项目已验证这组
            开发启动参数能满足要求。这是当前环境的开发用法。

七、yield 依赖、连接池与应用清理
    24. 问：为什么异常时 rollback 后还要 raise？
        答：回滚清理事务，raise 保留原异常，让 FastAPI 正确处理 404 等结果。
    25. 问：为什么不在 yield 后统一提交？
        答：默认依赖清理可能在响应发送后发生；此时提交失败就太晚。
            写接口在返回前显式 commit，依赖负责回滚与清理。
    26. 问：async with 和 close 都需要吗？
        答：async with 已负责退出时关闭会话；不必再重复 close。
            本文件把关闭日志放在 async with 退出后，异常时也会打印。
    27. 问：关闭会话会关闭整个数据库吗？
        答：不会。事务结束/会话清理时会归还连接供复用；应用关闭时再
            await async_engine.dispose() 清理池内空闲连接。
    28. 问：pool_size=5 表示只能同时有五条连接吗？
        答：这是连接池常规保留容量，还要结合 max_overflow 看临时连接上限。
            连接按需创建，不会一开始就建好五条。同步/异步引擎的池彼此独立。
            echo=True 打印 SQL；echo_pool="debug" 可观察借出、归还等详细日志。

八、请求校验、PUT 与 PATCH
    29. 问：省略、null、空字符串一样吗？
        答：不一样。PATCH 的 {} 表示不改字段；{"title": null} 明确提交空值；
            {"title": ""} 明确提交空字符串；"string" 是普通文本，不是空值。
            本项目允许省略，但拒绝提交 null、空白文本与不满足长度的标题/内容。
    30. 问：exclude_unset=True 会删除显式传入的 None 吗？
        答：不会。它只排除未提供的字段，因此需要另外拒绝显式 null。
            PATCH 字段的默认 None 用来支持省略，字段校验器检查实际提交值。
    31. 问：为什么 PATCH 还要比较新旧字段合并后的结果？
        答：只传标题时，新标题可能等于旧内容，请求模型不知道数据库旧值。
            因此接口取得旧笔记后，再检查合并结果，拒绝标题与内容相同。
    32. 问：为什么标题要加 max_length=100？
        答：数据库是 VARCHAR(100)，请求先返回 422，可避免超长数据到提交时
            才被数据库拒绝。有效长度内仍不能只包含空白字符。
    33. 问：docs 中自动出现的 string 是默认值吗？
        答：通常是文档示例；执行时若保留它，就会发送字面文本 string。
            PATCH 要省略字段，应从 JSON 中移除该键；本文件提供单字段示例。

九、时间字段与 Alembic
    34. 问：default=datetime.now 为什么没有括号？
        答：传入函数，留到 INSERT 时调用；写 datetime.now() 会提前求值。
            onupdate=datetime.now 在 ORM 实际发出 UPDATE 时提供时间，
            并不是 PostgreSQL 触发器，psql 直接 UPDATE 不会自动套用这条规则。
    35. 问：模型改了，create_all 会修改已有列吗？
        答：不会。create_all 只创建缺少的表。当前 HTTP 启动不再自动建表，
            表结构通过 Alembic 管理；db.py 的同步/异步建表函数留作独立实验。
    36. 问：Alembic 的 revision、upgrade、stamp、current 分别是什么？
        答：revision 创建迁移文件；--autogenerate 比较模型与真实数据库；
            upgrade 执行迁移；stamp 只登记版本；current 查看数据库版本。
            head 是迁移链最新版本，不是字段名。自动生成后必须阅读脚本。
    37. 问：已有表如何开始记录迁移？
        答：先写好对应初始结构，核对真实表后 stamp 到该版本；stamp 不会
            检查结构也不执行建表。以后结构变化新增迁移，不重写已登记的历史。
    38. 问：为什么先 UPDATE 补空值，再设置 NOT NULL？
        答：旧空值会阻止约束建立。本章用 create_at 补齐缺失的 update_at，
            这是补齐策略，不代表找回了真实历史更新时间。
            downgrade 可以放宽约束，但不会自动还原补齐前的 NULL。
    39. 问：为什么 env.py 限定表范围？
        答：learning 中还有 books、users，当前模型仅管理 notes。
            include_name 避免自动生成这些其他表的删除操作；以后如要删除模型
            对应的整张表，需要明确审查过滤规则与迁移，不能盲目依赖自动生成。

十、后续补练
    表关系：一对多、外键、relationship、异步加载关联数据的实操尚未完成。

十一、常用命令（在项目根目录执行）
    docker start mypg
    docker exec mypg psql -U postgres -d learning -c "SELECT * FROM notes ORDER BY id;"
    docker exec mypg psql -U postgres -d learning -c "\d notes"
    python -m alembic current
    python -m alembic history
    python -m alembic check
    python -m alembic revision --autogenerate -m "describe_change"
    python -m alembic upgrade head
    生成迁移不会自动执行；downgrade 会执行撤销脚本，删除字段/表可能丢失数据。
"""

import argparse
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from db import Note, async_engine, async_session, create_tables, engine, init_db


# 1. 应用生命周期与请求级数据库会话

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 在应用启动时先执行数据库初始化，然后在开始处理请求
    # 上面保留建表阶段的原始说明；现在结构已交给 Alembic，启动不再调用 create_all。
    print("应用启动，数据库表结构由 Alembic 管理")
    # 异步初始化数据库表
    await init_db()  
    try:
        yield  # 让 FastAPI 继续启动应用，处理请求
    finally:
        # 在应用关闭时执行的代码
        # 关闭池内空闲的数据库连接
        await async_engine.dispose()
        print("应用关闭，清理资源")

app = FastAPI(title="第八章 数据库集成", lifespan=lifespan)
# 定义接口数据库会话依赖
async def get_db():
    try:
        async with async_session() as session:
            # 创建数据库会话；实际连接通常到数据库操作时才借出。
            print("1. 创建数据库会话")
            try:
                # 将对象交给接口使用
                yield session
                # await session.commit()  # 提交事务，将对象写入数据库
                # 写接口自己在返回前 commit，依赖不在响应清理阶段统一提交。
            except Exception as e:
                await session.rollback()  # 回滚事务
                print("发生异常，回滚事务:", e)
                # 这里的raise表示将捕获到的异常原封不动的重新抛出，以便上层调用者可以处理它
                raise
    finally:
        # async with 已退出：正常和异常请求都清理会话后，再打印关闭日志。
        print("3. 数据库会话已关闭")
#             await session.close() 可要可不要，async with 会自动关闭会话


# 复用第七章学过的 Annotated 依赖别名；提供的对象实际为 AsyncSession。
DBSession = Annotated[AsyncSession, Depends(get_db)]


# 2. 接口输入与输出模型
class NoteResponse(BaseModel):
    id: int
    title: str
    content: str
    create_at: datetime
    update_at: datetime
    model_config = {
        "from_attributes": True,  # 允许从 ORM 模型对象中创建响应
    }

# 定义请求体参数模型
class NoteRequest(BaseModel):
    title: str = Field(..., description="笔记标题", min_length=4, max_length=100)
    content: str = Field(..., description="笔记内容", min_length=4)
    # 定义模型字段的效验规则
    @field_validator("title","content")
    @classmethod
    def reject_blank(cls, v: str) -> str:
        if v is None or v.strip() == "":
            raise ValueError("标题和内容不能为空")
        return v
    
    # 自定模型字段间的效验规则
    @model_validator(mode="after")
    def validate(self):
        if self.title == self.content:
            raise ValueError("标题和内容不能相同")
        # 一定要注意，这里必须返回 self，否则会创建笔记失败
        return self
# 定义请求体更新参数模型
class NoteUpdateRequest(BaseModel):
    title: str | None = Field(None, description="笔记标题", min_length=4, max_length=100)
    content: str | None = Field(None, description="笔记内容", min_length=4)

    # 未提交字段使用默认 None；显式提交 null 时才会进入字段校验并被拒绝。
    # 默认值不启用 validate_default，才能区分“省略”和“提交 null”。
    @field_validator("title", "content")
    @classmethod
    def reject_null_or_blank(cls, v: str | None) -> str:
        if v is None or not v.strip():
            raise ValueError("已提交的标题和内容不能为 null 或空白文本")
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [{"title": "修改后的笔记标题"}],
        },
    }
    # 自定模型字段间的效验规则
    @model_validator(mode="after")
    def validate(self):
        if self.title is not None and self.content is not None and self.title == self.content:
            raise ValueError("标题和内容不能相同")
        return self


# 3. 异步 HTTP CRUD：路径和原有成功状态码保持一致
# 分页查询笔记列表：例如 GET /notes?skip=0&limit=2。
# list[NoteResponse] 表示返回列表，每篇笔记都按响应模型处理。
@app.get("/notes", response_model=list[NoteResponse])
async def list_notes(
    db: DBSession,
    skip: int = Query(default=0, ge=0, description="跳过的条数"),
    limit: int = Query(default=10, ge=1, le=100, description="本次最多返回的条数"),
):
    print("2. 执行笔记列表查询接口")
    print("当前会话类型：", type(db).__name__)
    # skip 是跳过的记录数，不是笔记 id；limit 是最多返回多少条。
    # 按唯一的 id 升序排列，让数据不变时的分页顺序明确。
    stmt = (
        select(Note)
        .order_by(Note.id)
        .offset(skip)
        .limit(limit)
    )

    # 数据库先执行排序和分页；scalars() 取出每行中的 Note 对象，
    # all() 再把本次查询结果收集成列表，并非读取整张表后在 Python 中分页。
    res = await db.execute(stmt)
    notes = res.scalars().all()

    # 这里只查询，不需要 commit()；会话由 get_db 依赖负责清理。
    # 没查到数据时，返回 200 和空列表 []。
    return notes


# 查询接口
@app.get("/notes/{note_id}", response_model=NoteResponse)
async def read_note(note_id: int, db: DBSession):
    print("2. 执行查询笔记接口")
    # 在数据库中查询主键为 note_id 的笔记对象
    note = await db.get(Note, note_id)
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="笔记不存在")
    return note

# 创建接口
@app.post("/notes/create", response_model=NoteResponse)
async def create_note(note: NoteRequest, db: DBSession):
    print("2. 执行笔记创建接口")
    # 创建一个笔记对象
    new_note = Note(title=note.title, content=note.content)
    db.add(new_note)  # 将对象添加到会话中，这里不需要等待
    await db.commit()  # 提交事务，将对象写入数据库
    # 显式刷新：确保返回对象包含数据库中的最新字段值。
    await db.refresh(new_note)
    return new_note
# 修改接口---全量更新
@app.put("/notes/{note_id}",response_model=NoteResponse)
async def update_note(note_id: int, note: NoteRequest, db: DBSession):
    print("2. 执行笔记修改接口 ")
    # 修改时要先查询出要修改的对象是否存在
    note_to_update = await db.get(Note, note_id)
    if note_to_update is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="笔记不存在，无法修改")
    # 修改对象的属性
    note_to_update.title = note.title
    note_to_update.content = note.content
    await db.commit()  # 提交事务，将修改写入数据库
    await db.refresh(note_to_update)  # 刷新对象，确保返回的是最新的数据库状态
    return note_to_update

# 修改接口----部分更新
@app.patch("/notes/{note_id}",response_model=NoteResponse)
async def partial_update_note(note_id: int, db: DBSession, data: NoteUpdateRequest):
    print("2. 执行笔记部分修改接口 ")
    # 修改时要先查询出要修改的对象是否存在
    note_to_update = await db.get(Note,note_id)
    if note_to_update is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="笔记不存在，无法修改")
    # 只保留客户端明确提交的字段
    changes = data.model_dump(exclude_unset=True)  # 获取请求体中实际传入的字段
    # 业务逻辑处理----因为如果我们只修改标题，未修改内容，那么新标题可能与旧内容相同，但这样并不会
    # 触发 NoteUpdateRequest 中的模型间效验规则，所以我们需要在这里手动检查标题和内容是否相同
    title = changes.get("title", note_to_update.title)  
    content = changes.get("content", note_to_update.content) 
    if title == content:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="标题和内容不能相同")
    # 更新对象的属性
    for key, value in changes.items():
        setattr(note_to_update, key, value)
    
    await db.commit()  # 提交事务，将修改写入数据库
    await db.refresh(note_to_update)  # 刷新对象，确保返回的是最新的数据库状态
    return note_to_update

# 删除接口
@app.delete("/notes/{note_id}")
async def delete_note(note_id: int, db: DBSession):
    print("2. 执行笔记删除接口 ")
    # 删除前应该先查询出要删除的对象--确认其存在
    note = await db.get(Note,note_id)
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="笔记不存在，无法删除")
    await db.delete(note)  # 删除对象,这里还没有正式删除，只是将对象标记为删除状态
    await db.commit()  # 提交事务，将删除操作写入数据库
    note = await db.get(Note,note_id)  # 查询一下是否删除成功
    if note is not None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,detail="笔记删除失败")
    return {"msg":f"已删除笔记，编号为：{note_id}"}


# 4. 同步复习与历史实验：HTTP 导入时不执行
def demo_sync_readonly() -> None:
    """默认实验：只观察对象、连接和查询结果，不修改已有笔记。"""
    note = Note(title="我的第一篇笔记", content="今天复习数据库集成")
    print("刚创建的 Python 对象：", note)
    print("此时没有执行 INSERT，主键和列默认时间尚未生成。")

    with engine.connect() as connection:
        value = connection.execute(text("SELECT 1")).scalar_one()
        print("SELECT 1 的结果：", value)

    with Session(engine) as session:
        stmt = select(Note).order_by(Note.id).limit(5)
        notes = session.execute(stmt).scalars().all()
        print("按 id 排序的前五篇笔记：", notes)
        print("查询结果类型：", type(notes).__name__)
        print("本次查询数量：", len(notes))
        if notes:
            found = session.get(Note, notes[0].id)
            print("按现有主键查询：", found)
        else:
            print("当前没有笔记，可通过 POST /notes/create 创建后再运行。")


def demo_sync_legacy_crud() -> None:
    """保留原始学习实验；显式选择 --legacy-crud 时才执行，其中会修改现有数据。"""
    """ 下面的代码可以通过python 8.py直接运行，测试数据库操作 """
    create_tables()  # 创建数据库表
    # 前面是通过连接直接执行 SQL 语句，这里使用 ORM 的方式操作数据库
    # 创建一个Python笔记对象，此时还没有写入数据库
    note = Note(
        title="我的第一篇笔记",
        content="今天学习使用 SQLAlchemy 保存数据",
    )

    print("6. 刚创建对象：", note)
    # with  Session(engine) as  Session:
    #     session.add(note)  # 将对象添加到会话中
    #     print("7. add() 后对象：", note)
    #     session.commit()  # 提交事务，将对象写入数据库
    #     print("8. commit() 后对象：", note, "\n\n")
    # 使用新的会话，按主键查询笔记
    with Session(engine) as session:
        # 在哪个模型中查询主键为 2 的笔记对象
        note_from_db = session.get(Note, 2)
        if note_from_db is None:
            # print("9. 查询到的对象：None")
            print("没有找到这篇笔记")
        else:
            print("查询结果:", note_from_db)
            print("结果对象：",type(note_from_db).__name__)
            print("笔记标题：",note_from_db.title)
        # print("9. 查询到的对象：", note_from_db)


    """ 按标题进行查询 """
    from sqlalchemy import select
    # 按标题查询所有符合条件的笔记
    with Session(engine) as session:
        # 构造查询语句
        stmt = select(Note).where(Note.title == "我的第一篇笔记")
        result = session.execute(stmt).scalars()  # scalars() 返回的是一个可迭代对象
        """ 上面语句执行后得到的结构为
        [
        Note(...),
        Note(...),
    ]
        而rows = session.execute(stmt).all()
        [
        (Note(...),),
        (Note(...),),
        ] 之后需要用for row in rows: note = row[0] 取出 Note 对象
        """
        notes = result.all()  # all() 将可迭代对象转换为列表
        """ 对应的sql语句是: SELECT * FROM notes WHERE title = '我的第一篇笔记' """
        print("按标题查询结果：", notes)
        print("查询结果类型：", type(notes).__name__)
        print("查询到的笔记篇数：", len(notes))

        # 逐步读取笔记内容
        for item in notes:
            print("元素类型：", type(item).__name__)
            print("编号：", item.id, "标题：", item.title, "内容：", item.content, "创建时间：", item.create_at)

    """ 分页查询"""
    skip = 1000  # 跳过的记录数  skip = (page-1)*page_size
    limit = 4  # 本次最多返回的记录数
    with Session(engine) as session:
        # 按编号从小到大排序
        """为什么要排序
        数据库没有“默认保证按插入顺序返回”的规则。
        分页时使用唯一的 id 排序，才能在数据不变时明确哪几条属于这一页。
        所以通常分页查询时会加上 order_by() 排序，避免出现重复或遗漏的记录。
        """
        stmt = select(Note).order_by(Note.id).offset(skip).limit(limit)
        """
        SELECT *
        FROM notes
        ORDER BY id
        LIMIT 2
        OFFSET 0;
        
        """
        result = session.execute(stmt).scalars()
        notes = result.all()
        print("分页查询结果：", notes)
        print("查询结果类型：", type(notes).__name__)
        print("查询到的笔记篇数：", len(notes))


    """ 更新笔记 """

    with Session(engine) as session:
        # 查询主键为 2 的笔记对象
        note_to_update = session.get(Note, 2)
        if note_to_update is None:
            print("没有找到这篇笔记，无法更新")
        else:
            print("原始笔记：", note_to_update)
            # 修改标题和内容
            note_to_update.title = "我的第一篇笔记（已修改）"
            note_to_update.content = "今天学习使用 SQLAlchemy 更新数据"
            session.commit()  # 提交事务，将修改写入数据库
            print("更新后的笔记：", note_to_update)
    # 为什么更新笔记对象的标题和内容后，可以直接调用commit() 提交事务，而不需要显式地调用 add() 将对象添加到会话中呢？
    # 因为这个对象是通过当前会话查询出来的，会话正在跟踪它。修改相关字段后，数据可会记录这个变化。
    # 补充：更准确地说，是会话跟踪 Python 对象变化；数据库到 flush 时才接收 UPDATE。
    # 在这段实验中，执行 commit() 时，它会先发送相应的 UPDATE，然后提交事务。


    """ 删除笔记 """
    tmp_note_id = 3
    with Session(engine) as session:
        # 删除前应该先查询出要删除的对象--确认其存在
        note = session.get(Note, tmp_note_id)
        if note is None:
            print("没有找到这篇笔记，无法删除")
        else:
            print("要删除的笔记：", note)
            session.delete(note)  # 删除对象,这里还没有正式删除，只是将对象标记为删除状态
            session.commit()  # 提交事务，将删除操作写入数据库
            print("已删除笔记，编号为：", tmp_note_id)
    # 检查一下时候删除成功
    with Session(engine) as session:
        note = session.get(Note, tmp_note_id)
        if note is None:
            print("删除成功，编号为", tmp_note_id, "的笔记已不存在")
        else:
            print("删除失败，编号为", tmp_note_id, "的笔记仍然存在：", note)

    """ 批量删除 """
    with Session(engine) as session:
        # 构造查询语句，查询所有标题为“我的第一篇笔记”的笔记
        stmt = select(Note).where(Note.title == "我的第一篇笔记")
        result = session.execute(stmt).scalars()
        notes_to_delete = result.all()
        print("要删除的笔记：", notes_to_delete)
        # 批量删除
        for note in notes_to_delete:
            session.delete(note)
        session.commit()  # 提交事务，将删除操作写入数据库
        print("已批量删除笔记，标题为“我的第一篇笔记”的笔记已不存在")
    # 检查一下是否删除成功
    with Session(engine) as session:
        stmt = select(Note).where(Note.title == "我的第一篇笔记")
        result = session.execute(stmt).scalars()
        notes = result.all()
        if not notes:
            print("批量删除成功，标题为“我的第一篇笔记”的笔记已不存在")
        else:
            print("批量删除失败，标题为“我的第一篇笔记”的笔记仍然存在：", notes)


    """ sql执行成功 不等于事务已经提交"""
    # flush() 和 rollback() 的区别
    """
    | 操作 | 含义 |
    |---|---|
    | `session.flush()` | 把待处理的变化发送给数据库，但不提交事务 |
    | `session.commit()` | 先执行必要的 `flush()`，再提交事务 |
    | `session.rollback()` | 回滚当前事务，撤销其中尚未提交的修改 |
    三者之间的关系如下：
    修改 Python 对象
        ↓
    flush：让数据库执行修改，事务仍未提交
        ↓
    选择 commit 保存，或 rollback 撤销

    """
    # 回滚实验

    with Session(engine) as session:
        note_to_rollback = session.get(Note, 2)
        if note_to_rollback is None:
            print("没有找到这篇笔记，请换成现有笔记编号")
        else:
            original_title = note_to_rollback.title
            # 修改python对象
            note_to_rollback.title = "临时标题"
            # note_to_rollback.content = "今天学习使用 SQLAlchemy 更新数据"
            # 发送修改到数据库，但事务仍未提交
            session.flush()  
            print("flush() 后的笔记标题：", note_to_rollback.title)
            session.rollback()  # 回滚事务，撤销修改
            print("rollback() 后的笔记标题：", note_to_rollback.title)
            print("rollback() 后的笔记标题是否恢复为原始标题：", note_to_rollback.title == original_title)
    # 为什么回滚之后又有select？
    # 答：回滚后。sqlalchemy会让这个对象的属性过期，再次访问时会重新从数据库中查询最新的值，所以又有select语句执行。

    # rollback（）的作用是撤销当前事务中尚未提交的修改，并将会话恢复到事务开始时的状态。已经提交的修改无法被回滚。
    # 补充：上面是初学时的概括；不是所有 Python 对象都简单恢复为开始时的快照。
    # 已存在对象可能被置为过期并重新查询，新加但未提交的对象可能退出会话。


def main() -> None:
    parser = argparse.ArgumentParser(description="第八章同步复习实验，默认只读")
    parser.add_argument(
        "--legacy-crud",
        action="store_true",
        help="执行保留的历史 CRUD：会修改 id=2、删除 id=3 及指定标题的笔记",
    )
    args = parser.parse_args()
    try:
        if args.legacy_crud:
            demo_sync_legacy_crud()
        else:
            demo_sync_readonly()
    finally:
        # 独立同步程序使用完毕后，清理同步引擎连接池。
        engine.dispose()


if __name__ == "__main__":
    main()
