r"""
第八章数据库对象：引擎、会话工厂、模型与独立建表实验。

阅读顺序：DATABASE_URL → engine / async_engine → async_session → Base → Note。
HTTP 接口使用 AsyncSession；8.py 的独立同步实验使用 Session(engine)。
导入本文件只定义对象，不自动连接数据库或修改表结构。

当前表结构由 Alembic 管理：python -m alembic upgrade head。
create_tables() / init_db() 保留用于理解同步/异步 create_all，正常启动 HTTP
不调用它们。直接 create_all 不会给已有表补列，也不会登记迁移版本。

notes 表当前字段：
    id：整数主键；title：VARCHAR(100)；content：TEXT；
    create_at / update_at：不带时区的时间，当前都不允许 NULL。

pool_size=5 是常规保留容量，临时连接上限还需结合 max_overflow；连接按需建立。
echo 打印 SQL；echo_pool=True 输出池的信息级日志，借出/归还详情用 "debug"。
expire_on_commit=False 保留提交后已加载属性，仍须留意回滚及关联延迟加载的隐式 IO。
每个请求新建会话，不在并发请求/任务之间共享一个 AsyncSession。

"""

""" docker命令查看数据库表中的数据 docker exec mypg psql -U postgres -d learning -c "SELECT * FROM notes ORDER BY id;"""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, create_engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# 数据库地址
DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/learning"
# 数据库类型+驱动://用户名:密码@主机:端口/数据库名

# 创建数据库同步引擎---管理数据库连接,连接管理处-----并未直接连接数据库
engine = create_engine(
    DATABASE_URL,
    echo=True,  # 打印执行的 SQL 日志
    pool_size=5,  # 连接池大小
)

# 创建数据库异步引擎---管理数据库连接,连接管理处-----并未直接连接数据库
async_engine = create_async_engine(
    DATABASE_URL,
    echo=True,  # 打印执行的 SQL 日志
    pool_size=5,  # 连接池大小,
    echo_pool=True,  # 打印连接池日志
)
print("1. 异步引擎已创建")

# 异步会话工厂：每调用一次，就创建一个新的异步会话对象
async_session = async_sessionmaker(bind=async_engine, expire_on_commit=False)
# async with async_engine.connect() as db:  # 向管理处接口申请数据库连接，返回一个连接对象
#     print("2. 数据库连接已创建")
#     # 发送查询：让数据库返回数字3
#     result = await db.execute(text("SELECT 1+2"))
#     # 从结果中取出唯一一行的第一个值
#     value = result.scalar_one()
#     print("3. 执行 SQL 查询，结果:", value)
# # 离开 with 时，没有提交的事务会被回滚。
# print("4. 数据库连接已关闭")

# 创建ORM模型共用的基类
class Base(DeclarativeBase):
    create_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, nullable=False, comment="创建时间",
    )
    # 更新时间：新建时提供默认值，更新时自动刷新
    update_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now,
        nullable=False,
        comment="更新时间",
    )


# 定义笔记表对应的ORM模型
class Note(Base):
    __tablename__ = "notes"  # 表名
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False, comment="标题")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="内容")

    def __repr__(self) -> str:
        return (
            f"Note(id={self.id}, title={self.title}, content={self.content}, "
            f"create_at={self.create_at}, update_at={self.update_at})"
        )


# 异步初始化数据库表
async def init_db():
    """异步建表实验入口；迁移阶段不在 HTTP 启动时自动执行。"""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("2. 异步数据库表已创建")




# 根据模型描述，在数据库中创建尚不存在的表（同步版供8.py中的main函数使用）
"""取出这个 Base 收集的表结构，通过 engine 在数据库中创建缺少的表。
metadata 保存的是表名、列、类型等结构信息
create_all() 默认会先检查表是否存在，已有的表会跳过；它不会自动把已有表修改成新的模型结构。"""
def create_tables():
    """同步建表实验入口；不会自动修改已有表，也不会登记 Alembic 版本。"""
    Base.metadata.create_all(engine)
    print("2. 数据库表已创建")

