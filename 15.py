r"""
第十五章：测试——整理与复习

一、运行入口与实际范围
    在项目根目录、已激活 .venv 的终端运行：
        python -m pytest 15.py -v
        python -m pytest 15.py -v -s
        python -m pytest 15.py::test_insert_and_query_note -v -s
    -v 显示每个用例；-s 显示 print；文件名后用 :: 指定一个测试。
    15.py 是练习用的数字文件名，需显式指定；默认发现通常匹配 test_*.py / *_test.py。
    python 15.py 只执行模块顶层语句，不会自动运行这些 test_ 函数。
    现有 7 个 test_ 函数，经参数化展开后是 9 个用例：7 个接口用例、2 个数据库用例。
    接口用例通过第十四章 app 在进程内运行，不需要启动 Uvicorn。
    数据库用例会实际连接本机 PostgreSQL：127.0.0.1:5432/learning_test。
    PostgreSQL 容器已创建时可启动：docker start mypg
    检查测试库：docker exec mypg psql -U postgres -d learning_test -c "SELECT current_database();"
    测试库不存在时才创建：docker exec mypg createdb -U postgres learning_test
    仅检查接口用例：python -m pytest 15.py -v -k "not database_con and not insert_and_query_note"

二、阅读顺序与跨章联系
    导入与模块定位 → 测试数据/客户端 fixture → 同步断言与参数化 → 异步请求
    → 引擎 fixture 与测试库连接 → 建表和会话 fixture → flush、查询、rollback。
    数据库资源分工：test_engine 管引擎的创建/释放，test_db 管表准备和会话的交接/回滚，
    测试函数只负责执行操作并断言结果；清理顺序是回滚 → 关闭会话 → 释放引擎。
    第七章 Depends 提供替换入口；第八章会话和事务支撑真实数据库实验；
    第十四章的 get_notes 提供内存数据依赖，本章验证调用结果与测试隔离。
    conftest.py 为本机 Windows + Psycopg 选择 SelectorEventLoop；pytest.ini
    明确异步测试/fixture 使用 function 范围的事件循环，保留 strict 模式。


三、复习问答：36 题，先预测结果，再说明依据

（一）测试目标、断言与运行：01～06

01. 接口返回 200，但把笔记 2 的标题返回成笔记 1 的标题，测试应该通过吗？
    考点：业务结果与 HTTP 状态是两层证据。
    答：不应该。只检查 200 只能说明这次响应状态符合预期，还要检查 id、title 等约定。
    当前 test_read_existing 同时比较状态和完整字典，能发现“成功返回了错误内容”。
    预期值应来自需求或明确的测试数据，不能直接照抄本次响应来制造通过。

02. 为什么 /notes/9999 是 404，而 /notes/abc 是 422？都查不到就断言 404 行不行？
    考点：参数校验与业务查找的先后。
    答：9999 能转成整数，进入业务查询后没有对应笔记，返回 404；abc 无法通过
    note_id: int 的参数校验，框架返回 422，通常尚未进入该接口函数的查询语句。
    两者触发的规则不同，分开测试才能区分“输入不合法”和“合法编号没有资源”。

03. 写 errors[0]['loc'] 是靠背框架结构吗？有多个错误时还能总看第一个吗？
    考点：根据接口约定定位错误，避免依赖无关顺序。
    答：先查看响应 JSON，确认 detail 是列表、每项是错误字典，再读取 loc。
    本例只有 note_id 一个错误，可以检查第一项；多个字段同时失败时，应寻找包含
    目标 loc 的那一项，不能把某种错误排列顺序误当成业务保证。

04. 直接 python 15.py 没显示测试结果，或者只运行 pytest 没找到本文件，是测试坏了吗？
    考点：执行 Python 文件与 pytest 收集规则。
    答：不一定。普通 Python 不会自动调用 test_ 函数；pytest 默认按文件命名规则发现测试，
    15.py 不匹配常见的默认规则。运行 python -m pytest 15.py -v 明确指定文件；
    七个 test_ 函数中 test_missing_note 展开三组参数，所以当前收集九个用例。

05. import_module('14') 为什么还可能报 ModuleNotFoundError？写绝对路径能直接替代它吗？
    考点：模块名、文件路径与搜索路径的区别。
    答：import_module 接收模块名，要在 sys.path 中找到对应文件，不能把完整文件路径
    当成模块名传入。当前先用 __file__ 找项目目录，再加入 sys.path；这也解释了为什么
    IDE 能看见文件不代表运行进程能导入它。python -m pytest 还会把当前目录加入搜索路径。

06. pytest 出现 ERROR、FAILED、warning 时，排查顺序有什么不同？
    考点：收集、准备、执行与提示的边界。
    答：收集阶段导入失败时，测试体还没执行；fixture 准备出错时，依赖它的测试体也无法开始。
    FAILED 常见于测试体断言或执行异常。先看失败阶段、最后的异常和自己代码位置，
    再分析堆栈。warning 需要理解，但不能直接等同失败；看最终通过/失败统计。

（二）fixture、共享与清理：07～12

07. 测试参数名 client 是普通变量吗？写了 client.get(...) 却没声明参数会发生什么？
    考点：fixture 的请求方式。
    答：pytest 根据测试函数的参数名寻找同名 fixture，运行后把结果传入；它不会因为
    函数体写了 client.get 就自动注入客户端。不声明参数时可能得到 NameError，或引用到
    名为 client 的 fixture 函数而非客户端对象。先检查签名是否写了 client。

08. 测试同时请求 client 和 note_data，而 client 自己又请求 note_data，会创建两份字典吗？
    考点：依赖图与单次测试内的 fixture 缓存。
    答：当前默认 function 范围下，同一个测试对同一 fixture 的请求共享准备结果。
    note_data 先创建字典，client 和测试体拿到的是同一份；换到下一个测试才重新准备。
    因此测试体改标题，客户端调用的替代依赖也能读到这个改动。

09. 每个测试都重新创建 TestClient，为什么还不能保证数据隔离？
    考点：客户端对象和应用状态不是同一个东西。
    答：多个客户端仍可指向同一个模块中的 app，app 又可读取同一份全局字典。
    只换客户端不会自动重置业务数据；当前由 note_data 创建新字典，再覆盖数据依赖，
    实现每个测试的数据独立，monkeypatch 在结束时恢复依赖配置。

10. 把 note_data 的 scope 改成 session 能省时间，是不是一定更好？
    考点：资源复用的代价与 fixture 范围匹配。
    答：不是。共享可变字典会让前一个测试的临时标题泄漏到后一个测试。
    而当前 note_data 还依赖 function 范围的 monkeypatch，直接扩大范围会出现 ScopeMismatch。
    小字典保持每测试独立更直接；扩大范围前先判断依赖范围和可变状态归谁管理。

11. 测试中的 assert 失败后，yield 后的清理还会执行吗？yield 前就失败又怎样？
    考点：fixture 交接点与异常清理。
    答：已经成功执行到 yield 的 fixture，pytest 仍会进行 teardown；test_db 的 finally
    会尝试回滚。若准备阶段尚未到 yield 就失败，不能指望 pytest 执行未到达的后半段，
    已获取的资源要靠包住准备过程的 try/finally 或上下文管理器清理。

12. 能不能直接调用 client()、test_db() 来运行这两个 fixture？客户端关闭后打印一定出现吗？
    考点：fixture 由 pytest 管理，以及资源清理与普通日志的差别。
    答：不要把 fixture 当普通辅助函数直接调用，应通过测试参数请求；pytest 负责建立
    依赖图和清理顺序。client 中 with 能负责退出上下文，但其后普通 print 不在 finally 中，
    遇到退出阶段异常可能不打印。是否看见日志不能单独证明资源是否关闭。

（三）依赖覆盖与隔离证据：13～18

13. dependency_overrides 里为什么放 get_notes，而不是 get_notes()？
    考点：登记函数对象，而不是提前执行函数。
    答：字典键是原依赖函数，值是替代函数；FastAPI 处理请求时才据此调用替代函数。
    加括号会提前得到返回数据，不再是在登记依赖函数，可能出现不可哈希或不可调用错误。
    当前 override_get_notes 是闭包，读取本次 fixture 创建的 data。

14. monkeypatch.setattr 和 setitem 都叫替换，它们在本章分别改了哪一层？
    考点：模块变量替换与依赖映射替换。
    答：原注释保留的 setattr(chapter_14, 'demo_notes', data) 会临时换模块变量；
    当前 setitem(app.dependency_overrides, get_notes, override_get_notes) 修改依赖映射，
    原字典仍在原位置。调用方必须经 Depends(get_notes) 取数据，才能用上当前覆盖。

15. 接口内部直接写 get_notes()，或者直接读 chapter_14.demo_notes，覆盖还生效吗？
    考点：FastAPI 依赖系统的作用范围。
    答：覆盖只作用于框架解析的依赖调用，不会拦截普通 Python 函数调用和变量访问。
    接口应声明 Depends(get_notes) 并使用得到的数据；同一 app 下的其他路由如果
    没使用这个依赖，也不会因为字典里登记了一项就自动改用测试数据。

16. 只断言临时标题能读到，就足以证明原始字典没被改过吗？
    考点：替换有效与原状态保留需要分别验证。
    答：不足。临时标题能读到只证明接口用了修改后的数据。当前测试还检查
    chapter_14.demo_notes[2]['title'] 仍是原始标题；另一测试再次读取默认标题，
    两种证据共同检查隔离。测试顺序改变后仍通过，比依赖前一个测试恢复更可靠。

17. 依赖覆盖忘记恢复会怎样？为什么这里不在每个测试末尾手动 clear()？
    考点：异常路径的恢复和精确修改。
    答：同一 app 会继续保存替代依赖，使后续测试或请求读错数据；断言失败还可能跳过
    普通末尾清理。monkeypatch.setitem 在 teardown 恢复原有值或删除本次新项，
    比清空整个字典更精确，不会顺便移除其他地方原本登记的覆盖。

18. 内存替代依赖的接口测试全过，能宣布数据库查询和第八章接口也正确了吗？
    考点：每种测试的证据边界。
    答：不能。它验证第十四章路由、参数处理、依赖替换和响应约定，没有验证真实 SQL、
    数据库约束或第八章 CRUD。本章另外两个数据库用例验证连接和一次写入查询，
    仍不是“第八章接口已联调”。该联调以及 lifespan 专项测试按要求跳过。

（四）异步测试与进程内请求：19～24

19. async def 测试里为什么仍要加 @pytest.mark.asyncio？只装插件就够了吗？
    考点：严格模式下的异步执行入口。
    答：当前 pytest-asyncio 使用 strict 模式，标记让插件负责运行该异步测试。
    async def 定义了协程函数，但 pytest 还需要执行它的机制；有 await 的 fixture
    使用 @pytest_asyncio.fixture。不要把某些 auto 模式示例直接当成当前配置。

20. AsyncClient.get 要 await，response.json() 为什么不用？await 越多越安全吗？
    考点：异步 IO 与本地解析的区别。
    答：请求过程是可等待操作；当前普通 get 完成后，响应体已读取，json() 在本地
    把 JSON 解析为 Python 对象，是同步方法。await 只能用于可等待对象；
    不该等待的方法强加 await 会报错。AsyncSession.add 同样只登记对象，不直接执行 SQL。

21. base_url 从 http://testserver 换成 http://server 为什么可以？还能随便改成任意 URL 吗？
    考点：完整 URL、Host 与传输层的分工。
    答：配置 ASGITransport 后，请求直接交给指定 app，不通过 DNS/TCP 查找这个主机。
    base_url 仍参与补全地址、Host、协议和路径；本例两种地址都可用，但 Host 校验、
    HTTPS 跳转、Cookie 或路径前缀等逻辑可能受影响，不能说所有应用中怎么改都等价。

22. 进程内请求没有网络，是不是也绕过了路由、参数校验和依赖？应用再请求天气呢？
    考点：客户端传输与应用处理链的区别。
    答：没有绕过，这些仍由 ASGI 应用执行；省去的是客户端到被测 app 的真实网络传输。
    若接口内部另外用普通 HTTP 客户端访问天气服务，那条出站请求仍可能走网络。
    因此测试时要分别确认被测入口和它依赖的外部资源。

23. 把所有 fixture 改成 module 范围会更快吗？异步引擎能随便跨事件循环复用吗？
    考点：缓存范围、事件循环范围和资源兼容性。
    答：不能只看创建次数。跨循环复用带连接池的异步资源可能触发“绑定到其他循环”等问题。
    当前异步 fixture 和测试均采用 function 范围，每个数据库测试创建并释放自己的引擎。
    若扩大 fixture 缓存范围，还需检查 loop_scope，不能让循环范围小于 fixture 缓存范围。

24. Windows 下数据库存在、密码正确，为什么仍可能连接失败？改成同步测试才行吗？
    考点：驱动与事件循环的兼容性。
    答：当前 Psycopg 异步实现不兼容 Windows 的 ProactorEventLoop，要使用 Selector 循环。
    conftest.py 中的 pytest_asyncio_loop_factories 按已安装插件接口提供循环工厂，
    它不负责创建数据库，也不会修改正式应用的启动逻辑；不要把所有连接错误都归因于循环。

（五）数据库连接、建表与事务：25～30

25. 变量叫 TEST_DATABASE_URL，就一定连到测试库了吗？5432 与 learning_test 分别决定什么？
    考点：配置名称与实际连接目标。
    答：变量名没有隔离作用。主机和端口定位服务，URL 最后的数据库名选择该服务里的数据库。
    SELECT current_database() 检查实际连接目标；fixture 在建表前断言 learning_test。
    数据库必须先存在，create_all 创建的是缺失的表，不会替你创建 learning_test 数据库。

26. 同样写了 create_all，为什么用 connect() 后反而报 notes 表不存在？
    考点：PostgreSQL 的事务性建表，以及连接上下文和事务上下文的差别。
    答：默认事务模式下执行语句会开始事务；connect() 退出时不会自动提交未提交的工作，
    建表也可能被回滚。begin() 正常退出提交，异常退出回滚；当前表准备用 begin()。
    connect() 不是禁止提交，手动 await conn.commit() 也可以明确提交。

27. 建表要提交，测试数据却要回滚，会不会互相抵消？
    考点：分开管理表结构和测试数据的事务。
    答：本例先在连接事务中创建缺失的表并提交，再创建会话进行数据实验，是两段事务。
    测试结束的 session.rollback() 撤销本次会话未提交的数据修改，不会撤销先前已提交的表。
    create_all 不修改已有表结构，也不验证 Alembic 迁移链是否能正确执行。

28. add 后 id 是 None，flush 后有 id 且能查到，为什么还不能说已经永久保存？
    考点：对象登记、发送 SQL、提交事务的三个阶段。
    答：add 只把对象放进会话；flush 执行 INSERT，并把数据库返回的 id 填回对象。
    当前事务能查询到自己的插入，但它尚未提交，rollback 仍能撤销记录。
    所以“拿到主键”和“同一事务读到数据”都不等于其他连接已能看到或数据已持久提交。

29. res = await session.execute(stmt) 后，scalar()、scalar_one() 和 scalars().all() 怎么选？
    考点：结果形状与数量约定。
    答：scalar 取第一行第一列，没有行返回 None，不检查是否还有多行；scalar_one 要求
    恰好一行，否则抛错；scalars().all 收集每行第一列，本例 select(Note.title) 得标题列表，
    select(Note) 则得到 Note 列表。当前按唯一主键查标题，使用 scalar 是可行的。

30. 测试中加 commit() 后，fixture 最后的 rollback() 还能把这篇笔记清掉吗？
    考点：回滚边界，识别不适用的清理方案。
    答：不能撤销已经提交的事务；rollback 只能影响当时尚未提交的事务。
    当前方案适用于 flush 后回滚的实验，不能原样套到内部 commit 的创建接口上。
    外部事务配合保存点等隔离方案尚未实践，本章不把它当作已实现能力。

（六）排查、反例与测试可信度：31～36

31. 测试运行后 notes 表还在，或者下次 id 跳号，是回滚失败了吗？
    考点：表结构、数据行和序列各自的生命周期。
    答：不一定。表已经在准备阶段提交，应该保留；PostgreSQL 序列取过的值通常不会
    因事务回滚而归还，所以主键可能跳号。应检查本次插入的数据是否仍存在，
    不要用表是否存在或 id 是否连续来判断数据回滚，也不要固定断言新笔记 id 必须等于 1。

32. ORM 模型从 db.py 导入，会不会自动把本次测试写到 learning？
    考点：模型定义与会话绑定对象。
    答：导入当前 db.py 会创建引擎对象并打印提示，但没有因此执行连接或建表。
    实际目标取决于使用哪个连接或会话；本例 create_all 使用测试连接，session_factory
    绑定测试引擎。若误用 db.py 的全局 async_session 或 init_db，才可能指向原学习库。

33. finally 都写了，还可能遗留数据库资源吗？AssertionError 会不会被 finally 吞掉？
    考点：清理顺序与异常传播。
    答：正常异常路径会尝试先回滚，再退出会话，最后 dispose 引擎；finally 本身不吞掉
    原异常。若清理也失败，异常链会变复杂；强制终止进程不保证 Python 清理代码执行。
    dispose 主要释放池中空闲连接，不能代替正确关闭已经借出的会话和连接。

34. 测试失败位置显示在 flush()，为什么不能只修改断言或把异常捕获后忽略？
    考点：执行异常与业务断言失败需要分开诊断。
    答：flush 处的异常可能是表不存在、连接失败或字段约束错误，尚未执行后面的断言。
    先读异常类型和 SQL，再定位准备阶段；此前 notes 不存在的根因就是建表事务未提交。
    把异常吞掉只会掩盖未执行成功的操作，无法证明数据库行为符合预期。

35. 九个测试全过，就能保证线上没有问题、接口测试已覆盖真实数据库了吗？
    考点：根据实际调用链表达验证结论。
    答：只能说明这些输入、环境和断言对应的行为通过。七个接口用例读取替代的内存数据；
    两个数据库用例分别验证连接目标与未提交的写入查询，没走第八章 HTTP CRUD。
    未覆盖并发、迁移、故障恢复或线上部署；说清范围，才能发现下一步真正需要的测试。

36. 如何判断测试真的能发现问题，而不是“运行一次总是绿”？
    考点：反例、独立性与有效断言。
    答：先说明哪种错误应让哪个断言失败，例如返回错误标题、删掉必填字段、让错误编号
    返回 200；临时替换依赖构造反例，并确保替换能恢复。另检查修改数据的用例后面
    原始读取仍通过，且测试换顺序或单独运行也通过。不要靠清空原学习库来追求绿灯。


五、参考资料（结合实际代码复习）
    pytest fixture：https://docs.pytest.org/en/stable/how-to/fixtures.html
    monkeypatch：https://docs.pytest.org/en/stable/how-to/monkeypatch.html
    导入路径：https://docs.pytest.org/en/stable/explanation/pythonpath.html
    FastAPI 依赖覆盖：https://fastapi.tiangolo.com/advanced/testing-dependencies/
    FastAPI 异步测试：https://fastapi.tiangolo.com/advanced/async-tests/
    HTTPX 传输：https://www.python-httpx.org/advanced/transports/
    pytest-asyncio fixture：https://pytest-asyncio.readthedocs.io/en/stable/reference/decorators/index.html
    SQLAlchemy 异步：https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
    Psycopg 异步与 Windows：https://www.psycopg.org/psycopg3/docs/advanced/async.html
"""

import sys
from collections.abc import AsyncIterator, Iterator
from importlib import import_module
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine


# 1. 定位项目模块；数字文件名按模块名动态导入
import sys
# 获取当前目录--
project_dir = Path(__file__).resolve().parent
# 加入模块搜索路径，再导入 14.py。
sys.path.insert(0, str(project_dir))
# 从db文件中导入Note笔记的ORM模型
from db import Base, Note

# 因为14.py是数字文件名，所以通过import_module导入
# 既能取得应用，也能访问模块里的数据。
chapter_14 = import_module("14")
app = chapter_14.app

NoteData = dict[int, dict[str, int | str]]

# 使用pytest管理多个测试
"""
| 工具 | 职责 |
|---|---|
| `TestClient` | 请求 FastAPI 接口，取得响应 |
| `assert` | 判断响应是否符合预期 |
| `pytest` | 找到并运行测试，汇总通过和失败情况 |

"""
# pytest和fixture一起用，可以为每个测试函数复用一些功能，如：客户端，测试数据，数据库会话等等重复用的一些功能

# 2. 内存数据与同步客户端 fixture：创建、交接和恢复
# 添加准备数据的fixture
@pytest.fixture
def note_data(monkeypatch: pytest.MonkeyPatch) -> NoteData:
    """ 每次测试准备一份新的笔记数据 """
    data = {
        1: {"id": 1, "title": "学习接口文档"},
        2: {"id": 2, "title": "理解OpenAPI"},
    }
    def override_get_notes() -> NoteData:
        """ 测试专用的数据提供函数 """

        return data
    # 临时让被测接口使用这份数据---替换模块变量
    #把 chapter14 模块中的 demo_notes 换成 data,测试结束后会恢复原来的值
    # monkeypatch.setattr(chapter_14,"demo_notes",data)

    # 临时登记：原依赖 -> 替代依赖
    monkeypatch.setitem(
        app.dependency_overrides,
        chapter_14.get_notes,
        override_get_notes,
    )

    return data


@pytest.fixture
def client(note_data: NoteData) -> Iterator[TestClient]:
    """ 为需要它的测试函数准备客户端，测试结束后关闭资源 """
    print("准备测试客户端资源")
    with TestClient(app) as client:
        # 把准备好的客户端对象交给测试函数使用
        yield client
    print("退出后自动关闭客户端资源")

"""
测试需要 client
        ↓
client 需要 note_data
        ↓
先准备新数据，再创建客户端

每次调用 note_data，函数里的字典都会重新创建，因此不同测试得到不同的数据(独立的)。

"""
# 补充：这里指不同测试分别请求 fixture；同一次测试内重复请求会复用缓存的同一份结果。

# 总结：
"""
fixture 不仅能减少重复代码，还能管理测试数据，
让测试可以单独运行、换顺序运行，而不依赖前一个测试留下的状态。

"""
# 3. 同步接口测试：内容、隔离、404、422 和参数化
def test_read_modified_note(client: TestClient, note_data: NoteData) -> None:
    """ 修改本次测试的数据，验证接口能够读到 """
    note_data[2]["title"] = "临时标题"

    response = client.get("/notes/2")

    assert response.status_code == 200
    assert response.json().get("title") == "临时标题"
    # 分析测试数据被改了，但模块里的原始数据有没有被修改？ ---- 没有
    assert chapter_14.demo_notes[2]["title"] == "理解OpenAPI"


def test_read_existing(client: TestClient) -> None:
    """ 存在的笔记应返回 200，内容符合预期 """
    # 请求应用里的接口，不需要填写服务器的地址
    response = client.get("/notes/2")
    assert response.status_code == 200
    """
    assert 条件, "失败时的说明"
    条件成立：继续执行。
    条件不成立：抛出 AssertionError，指出检查失败。
        
    """
    assert response.json() == {
        "id": 2,
        "title": "理解OpenAPI"
    }, "返回的笔记内容不符合预期"

    print("单篇笔记测试通过")

@pytest.mark.parametrize("note_id", [-1, 0, 9999])
# 固定值参数化 可以同时用一组函数测试多组数据，注意装饰器写法
def test_missing_note(client: TestClient, note_id: int) -> None:
    ''' 不存在的笔记应返回404，说明失败的原因 '''

    response = client.get(f"/notes/{note_id}")
    assert response.status_code == 404
    assert response.json() == {
        "detail": "笔记不存在"
    }

def test_read_note_with_invalid_id(client: TestClient) -> None:
    """ 编号无法解析为整数时，应返回422 """
    response = client.get("/notes/abc")

    assert response.status_code == 422
    data = response.json()
    errors = data.get("detail")
    assert isinstance(errors, list)
    assert errors, "应该返回至少一条校验错误"
    """确认出错的位置 """
    first_error = errors[0]
    location = first_error["loc"]
    assert location == ["path", "note_id"]

# 4. 异步接口测试：请求交给 ASGITransport，数据仍由 note_data 准备
@pytest.mark.asyncio  # 让插件负责运行这个异步测试
async def test_read_existing_async(note_data: NoteData) -> None:
    """ 通过异步客户端读取笔记 ， 并检查结果 """

    # 让请求直接交给应用处理
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://server",
        # 为下面的客户端请求补齐完整路经，这里客户端并不会去寻找一个名叫server的服务器
        # 因为ASGITransport ASGITransport 会把请求转换成应用可以处理的 ASGI 请求，交给你指定的 app
        # 补充：base_url 仍影响完整 URL 和 Host；这里省去的是客户端到 app 的真实网络请求。

    ) as async_client:
        response = await async_client.get("/notes/2")
    assert response.status_code == 200
    assert response.json() == {
        "id": 2,
        "title": "理解OpenAPI"
    }


""" Depends 与 测试结合起来 --正常请求使用原依赖；测试时，让 FastAPI 调用我们指定的替代依赖。"""

"""
异步测试：例如请求接口后，需要等待一次异步数据库查询时，就适合用异步函数


"""

# 5. 数据库连接测试：访问真实 PostgreSQL，确认实际数据库名称
# 测试异步数据库连接

TEST_DATABASE_URL = "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/learning_test"

@pytest_asyncio.fixture
async def test_engine() -> AsyncIterator[AsyncEngine]:
    """ 为每个数据库测试准备异步引擎，测试结束后释放连接资源 """
    # 创建本次测试使用的是异步引擎
    engine = create_async_engine(TEST_DATABASE_URL)

    try:
        yield engine
    finally:
        # 测试结束后释放连接资源
        await engine.dispose()


@pytest.mark.asyncio
async def test_database_con(test_engine: AsyncEngine) -> None:
    """ 连接测试库，并检查实际数据库名称 """
    # 引擎由 fixture 准备和清理；这里专注于连接与查询结果。
    # 获取数据库连接
    async with test_engine.connect() as con:
        # 访问数据库----当前的连接是哪个数据库
        res = await con.execute(text("select current_database()"))

        database_name = res.scalar_one()
    print("实际连接的数据库为：", database_name)

    assert database_name == "learning_test", "请连接测试数据库"

# 6. 数据库 fixture：先提交表结构，再交出未提交的数据事务
@pytest_asyncio.fixture
async def test_db(test_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """ 准备测试表和会话，测试结束后回滚数据库 """
    # 说明：回滚的是会话尚未提交的数据修改；表和序列计数不因此还原。

    # 第一步：确认连接目标，在独立事务中准备表结构。
    async with test_engine.begin() as conn:  # 不要写成connect()了
        # 二者区别在于connect，只连接，不提交事务
        # 补充：connect() 不自动提交，但可以手动 commit；begin() 正常退出自动提交。
        res = await conn.execute(text("select current_database()"))
        assert res.scalar_one() == "learning_test"

        # 用当前的测试连接在测试数据库中创建没有的表
        await conn.run_sync(Base.metadata.create_all)
    # 第二步：表结构已提交，再为本次测试创建会话。
    # 会话工厂绑定异步引擎
    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)

    async with session_factory() as session:
        try:
            # 把准备好的会话交给测试函数
            print("执行测试函数")
            yield session
        finally:
            # 第三步：撤销未提交的数据修改；退出 with 时关闭会话。
            await session.rollback()
    # 引擎的释放由 test_engine fixture 统一负责。

# 7. 数据库写入查询测试：仅 flush，最终由 fixture 回滚
# 使用刚刚创建的会话进行写入并查询
@pytest.mark.asyncio
async def test_insert_and_query_note(test_db: AsyncSession) -> None:
    """ 验证笔记能够正确写入到数据库，并通过查询得到正确标题 """
    note = Note(title="测试笔记", content="练习数据库测试")

    test_db.add(note)
    # 先刷新，但不提交---好处是已经发送到数据库，且当前事务内可以重新再次查询到这篇笔记
    # 但修改尚未提交-----因此后续可以用回滚操作进行撤销
    await test_db.flush()

    assert note.id is not None

    # 检查数据库中的标题，以及写入值
    stmt = select(Note.title).where(Note.id == note.id)
    res = await test_db.execute(stmt)
    saved_title = res.scalar()
    assert saved_title == "测试笔记"


# 8. 保留早期直接调用测试函数的草稿；当前统一用 pytest 解析 fixture
# if __name__ == "__main__":
#     test_read_existing()
#     test_missing_note()
#     test_read_note_with_invalid_id()
