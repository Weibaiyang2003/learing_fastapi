"""
第十一章：异步与并发——整理与复习

一、怎样运行与复习
    项目根目录、激活 .venv 后 uvicorn 11:app --reload
    也可运行 python 11.py；只启动本章 HTTP 服务，不会自动执行全部实验。
    文档：http://127.0.0.1:8000/docs
    本地查询与通知均为模拟，不连接 PostgreSQL，不真正保存笔记或发送邮件。
    只有 GET /queries/weather 会真实请求高德；本机 .env 配置 AMAP_API_KEY。。
    没有 Key 也能启动本地实验；调用天气接口时才返回配置缺失提示。

二、实验入口与默认观察值
    GET  /queries/serial                       A 两秒、B 一秒，串行约三秒。
    GET  /queries/concurrent                   gather 并发，通常约两秒，结果仍为 A、B。
    GET  /queries/tasks                        先建 Task，B 在被 await 前可能已经完成。
    GET  /queries/blocking                     故意在 async def 中 time.sleep，约三秒。
    GET  /queries/threadpool                   同步等待交给工作线程，容量足够时约两秒。
    GET  /queries/concurrent_with_exception     收集 A 成功结果和 B 的异常，通常约两秒。
    POST /notes/{username}                     先发 202，再依次通知作者、管理员，约八秒。
    POST /notifications/concurrent/{username}   先发 202，总任务中并发通知，约四秒。
    GET  /queries/weather?city_a=110101&city_b=310101

三、两种并发与后台处理的关系
    串行协程：创建 A、B 对象 → await A → await B。
    并发协程：gather(A, B) 或提前 create_task → 等待期间允许其他就绪任务推进。
    后台顺序：登记任务 → 发出响应 → 作者通知 → 管理员通知 → 打印处理耗时。
    后台并发：登记一个总任务 → 发出响应 → 总任务里 gather 两个通知 → 打印处理耗时。
    “异步”说明如何等待，“后台”说明何时执行；二者都不自动等于多线程。

四、复习问答

（一）协程、Task 与事件循环：01～08

01. 协程函数、协程对象分别是什么？
    async def 定义的是协程函数；调用函数得到协程对象，不是最终业务结果。

02. 创建协程对象就开始执行了吗？
    没有。普通调用只创建对象；还需要 await，或交给 create_task / gather 等安排执行。

03. 为什么直接打印协程对象看不到查询结果？
    打印的是待执行的对象描述；要等待它执行完成，才能取得 return 的值。

04. await 后面能跟什么？
    跟可等待对象，例如协程对象、Task、Future；普通字符串或 None 不能被 await。

05. 每个 await 都会切换任务吗？
    不一定。只有确实需要等待时才会暂停让出机会；结果已就绪时可以直接继续。

06. 事件循环做什么？
    在所在的线程中推进已就绪任务；某个任务等待 I/O 时，可以继续推进其他任务。

07. Task 与协程对象有什么区别？
    Task 包装协程并参与事件循环调度，还能观察 done() 等状态。仅创建协程对象不等于已调度。

08. create_task 后会立即执行吗？
    它安排协程运行；本章默认调度下，当前任务让出执行机会后，其他任务才有机会推进。

（二）串行、gather 与异常：09～18

09. 两个协程对象都提前创建，为什么依次 await 仍是串行？
    B 没被安排为独立任务；直接 await A 不会顺便启动 B，必须等执行到 await B。

10. 为什么先创建两个 Task，再依次 await，可以并发？
    A、B 已提前安排好。等待 A 时 B 也有机会运行；并发的关键是提前安排。

11. gather 收到协程对象后做什么？
    把协程安排为 Task，并提供等待和收集结果的入口。正常完成时要等所有项结束。

12. B 先完成，为什么列表仍然是 A 在前？
    gather 按传入顺序排列结果，不按完成时间排列。

13. 并发耗时一定等于最长任务吗？
    只有本例主要是非阻塞等待、资源充足时接近较长一项；调度、连接和外部服务都会影响耗时。

14. 默认 return_exceptions=False 时，有一项失败会怎样？
    第一个异常会向等待 gather 的代码传播；没有捕获时，当前函数因异常退出。

15. gather 抛出异常，会自动取消其他项吗？
    不会因某一项普通异常自动取消其他项；它们在事件循环仍运行、未另行取消时可继续。
    独立脚本退出 asyncio.run 时可能清理剩余任务，不能误认为那是 gather 自动取消。

16. 其他项后来完成，当前函数会回到 gather 下一行吗？
    不会。已因异常退出的函数不会自动恢复；用 try/except 处理时会进入对应分支。

17. return_exceptions=True 有什么用？
    将普通异常对象与成功值放进结果列表。异常对象需要整理后再放入 JSON 响应。
    这是收集结果，不是修复失败；取消操作另有语义，不等同普通异常。

18. except RuntimeError 与 except Exception 有什么区别？
    前者只捕获 RuntimeError 及子类；后者捕获大多数普通异常，注意大写 E。
    asyncio.CancelledError 属于 BaseException，不会被 except Exception 捕获。

（三）阻塞与线程池：19～26

19. 为什么学协程还要提线程？
    事件循环要在线程中运行；理解哪个线程被卡住，才能判断其他异步任务能否继续。

20. async def 能把内部同步代码自动变成非阻塞吗？
    不能。直接调用 time.sleep 或阻塞网络函数，仍会阻塞执行它的线程。

21. asyncio.sleep 与 time.sleep 的区别？
    await asyncio.sleep 暂停当前任务，让事件循环推进其他任务；time.sleep 阻塞当前线程。

22. run_in_threadpool 解决什么问题？
    将同步 I/O 阻塞函数交给工作线程，事件循环线程异步等待结果。

23. 为什么传函数名和参数，而不是先加括号调用？
    run_in_threadpool(simulate_sync_query, name, delay) 把调用工作交出去；
    若先写 simulate_sync_query(name, delay)，函数会先在当前线程执行，已经造成阻塞。

24. 每次请求都会新建两个工作线程吗？
    不保证。线程池管理和复用线程，并受容量限制；线程编号和数量都不是固定承诺（所以也会出现排队等待的情况出现）。

25. 线程池能保证 CPU 计算更快吗？
    不能。纯 Python CPU 密集工作通常考虑进程或独立服务，本章重点是同步 I/O 等待。

26. 在 async def 里直接调用普通 def，会自动进线程池吗？
    不会，直接调用仍在当前线程；只有明确交给线程池或由框架相应机制调度才会换线程。

（四）后台任务、计时与通知异常：27～38

27. 为什么需要 BackgroundTasks？
    保存等主要工作完成后，客户端可以先收到结果；发送通知等附加工作在响应发出后执行。

28. 异步函数中 await 通知，能让当前响应提前返回吗？
    不能。当前路由仍要等待该行完成后才能 return，只是等待期间可处理其他就绪任务。

29. add_task 为什么不用 await，为什么不先调用函数？
    它登记函数及参数，不在此处执行工作。调用形式是 add_task(func, arg)，不传 func(arg) 的结果。

30. 同一次响应登记多个后台任务，会自动并发吗？
    不会，框架默认依次等待登记项。两个四秒通知正常执行，通常共约八秒。

31. 怎样使两个后台通知并发？
    登记一个总任务，在总任务内部 await gather 两个通知；本例正常时约四秒。

32. 后台通知一定运行在其他线程吗？
    不一定。框架调用 async def 时在事件循环推进；登记普通 def 时通过线程池执行。

33. 响应中的“耗时”为什么是 0.0，而后台还在运行？
    返回字典构造时就计算好了，只覆盖路由执行到该处；三位小数可能四舍五入为 0.0。
    不包含后续通知，也不等于客户端完整接收响应的网络耗时。

34. 怎么测量后台全部处理结束的时间？
    串行实验最后登记 report_background_completion；并发实验在 gather 返回后调用它。
    从路由的 start 起算，会包含路由处理和后台工作。最终时间打印到终端，不能补进已发响应。

35. report_background_completion 是 async def 时怎么调用？
    普通代码中用 await；仅调用会创建协程对象，函数体不会因此执行。登记给框架时传函数名。

36. 如果把它改成 def，还能 await 吗？
    本例 def 返回 None，await 会先执行函数再因 await None 报错。直接调用可以打印，仍在当前线程。

37. 后台任务异常能把已发出的 202 改成 500 吗？
    不能。响应已经发送；服务端仍会记录错误。同一后台队列中，未处理异常会阻止后续项开始。
    gather 内已安排的其他任务是否继续，要按第 15 问区分。

38. 捕获异常以后，为什么下一个通知还能执行？
    包装函数记录 RuntimeError 后正常返回，没有重抛；框架因此继续下一项。
    “处理结束”不是“发送成功”。202 表示已受理，不保证后台一定成功，也没有自动重试保证。

（五）HTTPX 与天气接口：39～46

39. 后端为什么也要使用 HTTP 客户端？
    后端接收浏览器请求，也会向高德等第三方服务发请求；此时相对于高德，它就是客户端。


40. async with AsyncClient 有什么用？
    管理客户端的生命周期；离开时关闭其连接池。当前每个区域查询创建自己的客户端。
    后续第十三章学习在应用生命周期中复用客户端；当前没有在循环中反复创建它。

41. 为什么 client.get 要 await，response.json 不需要？
    前者是异步网络操作；普通 get 返回后响应体已读入，json() 是同步解析已有内容。

42. params=params 是请求体吗？
    不是，它是 URL 查询参数，由 HTTPX 负责拼接和编码。JSON 请求体使用另一种参数。

43. HTTP 200 与 JSON 中 status='1' 是同一种状态吗？
    不是。raise_for_status 检查 HTTP 状态；高德 JSON 的 status 检查业务是否成功。
    Key 无效等业务错误也可能通过 HTTP 200 返回，需保留两层检查。

44. 为什么对预期失败用 HTTPException，而不是直接 ValueError？
    HTTPException 能表达选定状态与 detail；未处理的 ValueError 默认是服务端 500。
    当前天气业务失败返回 502，Key 未配置返回 500；本章未注册统一错误格式处理器。

45. HTTPX 默认有没有超时？timeout=5 是整个请求最多五秒吗？
    默认已有五秒网络等待超时。超时按连接、读取、写入、连接池等待等阶段控制，不是全程硬截止。
    TimeoutException 映射 504 的示例已讲解，本文件尚未加入处理分支。

46. 捕获 HTTPX 异常时为什么先写 TimeoutException？
    它属于 RequestError；先写较宽泛的 RequestError 会使超时也走该分支。
    HTTPStatusError 来自 HTTP 状态检查，是另一分支。具体转换、JSON 格式异常处理仍待补练。


"""


# 第十一章： 异步与并发
# 1. 认识三个角色
"""
a. 协程函数：使用 async def 定义；调用它会返回一个协程对象。协程函数可以使用 await 等待其他可等待对象，从而组织异步操作。
也就是它不必一口气全是执行完，同时调用它的时候，返回的是一个协程对象，而不是函数的返回值，它不会自动执行

b. await: await 是一个关键字，用于在协程函数中等待可等待对象的结果。如果确实需要等待，当前任务暂停并让出执行机会；结果已就绪时可以直接继续。普通 Python 文件里在 async def 的函数体中使用 await。
且后面只能跟可等待对象，如协程，Task，Future 等。

c. 事件循环：事件循环就是一个调度总管，它维护一个任务队列，不停循环做这几件事：
1. 从队列取出一个就绪的协程任务
2. 执行它，碰到确实需要等待的 await 时，任务暂停并让出执行机会，事件循环可以处理其他就绪任务
3. 资源就绪之后，这个任务变回就绪状态，放回队列
4. 循环往复；独立脚本的入口结束时会清理剩余任务，HTTP 服务的事件循环随服务器生命周期运行
""" 

import asyncio
import logging
import os
import threading
import time
from collections.abc import Sequence

import httpx
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool


# ==================== 一、应用、配置与响应工具 ====================
load_dotenv()  # 从 .env 文件加载环境变量
api_key = os.getenv("AMAP_API_KEY", None)  # 从环境变量中获取高德地图 API Key
# 本地模拟实验不需要 Key；配置缺失只在请求天气时提示，避免整个应用无法启动。
app = FastAPI(
    title="第十一章：异步与并发",
    description="协程、Task、阻塞与线程池、后台通知均为本地模拟；天气接口真实请求高德。",
)

QUERY_A_DELAY_SECONDS = 2.0
QUERY_B_DELAY_SECONDS = 1.0


def build_query_response(
    mode: str, results: Sequence[object], started_at: float
) -> dict[str, object]:
    """组装接口结果：返回实验模式、查询结果、处理耗时和事件循环所在的线程编号。"""
    return {
        "mode": mode,
        "results": results,
        "elapsed_seconds": round(time.perf_counter() - started_at, 3),
        "event_loop_thread_id": threading.get_ident(),
    }


# ==================== 二、协程串行、gather 与显式 Task ====================
async def simulate_async_query(name: str, delay: float) -> str:
    """模拟非阻塞查询：等待期间让出执行机会，完成后返回结果"""
    print(f"{name}: 开始执行, 线程编号：{threading.get_ident()}")

    # 模拟等待数据库/网络结果
    await asyncio.sleep(delay)   # 在等待过程中，事件循环可以去执行其他任务----异步等待
    # 而time.sleep(delay)会阻塞当前线程，导致事件循环无法执行其他任务
    print(f"{name}: 执行完成")
    return f"{name}的结果"

@app.get("/queries/serial", summary="依次等待两个异步查询")
async def query_sequentially() -> dict[str, object]:
    """串行实验：先完成 A 再执行 B；A 等两秒、B 等一秒，通常总耗时约三秒。"""
    print("query_sequentially: 开始执行(事件循环调度), 线程编号：", threading.get_ident())
    start = time.perf_counter()
    coro_a = simulate_async_query("查询 A", QUERY_A_DELAY_SECONDS)  # 创建协程对象a
    coro_b = simulate_async_query("查询 B", QUERY_B_DELAY_SECONDS)  # 创建协程对象b


    # A 完成并返回结果后，才会执行下一行。这里只创建了协程对象，没有提前把 B 安排成独立任务；直接 await A 不会自动启动 B，所以二者依次执行。
    result_a = await coro_a

    # 此时才开始 B
    result_b = await coro_b

    duration = time.perf_counter() - start

    print("查询结果：", [result_a, result_b])
    print(f"总耗时：{duration:.2f} 秒")
    return build_query_response("serial", [result_a, result_b], start)

# 整个 query_sequentially 函数是一个协程函数，它的执行流程是：
# 开始 A → 等 A 两秒 → 得到 A 的结果
#                               ↓
#                           开始 B → 等 B 一秒 → 得到 B 的结果
# 虽然 A 等待时可以让出执行机会，但这段代码还没有把 B 安排为另一个可运行的任务。B 要等前一行完成后才开始。

"""  并发等待"""

@app.get("/queries/concurrent", summary="使用 gather 并发查询")
async def query_with_gather() -> dict[str, object]:
    """并发实验：gather 安排两个异步查询；通常约两秒，结果按传入的 A、B 顺序排列。"""
    print("query_with_gather: 开始执行(事件循环调度), 线程编号：", threading.get_ident())
    start = time.perf_counter()

    # 安排两个任务并发进行，并等待它们正常完成；本例主要是异步等待，耗时接近较长的一项，并非任何任务都如此。
    results = await asyncio.gather(
        simulate_async_query("查询 A", QUERY_A_DELAY_SECONDS),
        simulate_async_query("查询 B", QUERY_B_DELAY_SECONDS),
    )
    # 把多个异步操作一起安排好，正常情况下等待它们全部完成，再收集结果。（仔细理解这句话）

    duration = time.perf_counter() - start

    print("查询结果：", results)
    print(f"总耗时：{duration:.2f} 秒")
    return build_query_response("concurrent", results, start)
# 上面的执行流程：
# A 开始 → 等待两秒 ─────────→ A 完成
#            ↓ 等待期间让出执行机会
# B 开始 → 等待1秒 ────→ B 完成


""" 显式创建 Task，再依次等待已经安排好的任务。 """
@app.get("/queries/tasks", summary="先创建 Task，再依次取得结果")
async def query_with_created_tasks() -> dict[str, object]:
    """Task 实验：先安排 A、B 再等待，返回 B 在被 await 前是否已经结束的观察结果。"""
    print("query_with_created_tasks: 开始执行(事件循环调度), 线程编号：", threading.get_ident())
    start = time.perf_counter()

    task_a = asyncio.create_task(simulate_async_query("查询 A", QUERY_A_DELAY_SECONDS))  # 创建任务对象a  而不仅仅是协程对象
    task_b = asyncio.create_task(simulate_async_query("查询 B", QUERY_B_DELAY_SECONDS))  # 创建任务对象b

    # 等待任务a的完成，在这个等待期间：b任务也有机会执行
    res_a = await task_a
    print("查询 A 的结果：", res_a)
    b_finished_before_await = task_b.done()
    print("此时任务b是否已经完成？", b_finished_before_await)
    
    res_b = await task_b  # 等待任务 b 完成---若已经完成则直接可以拿到结果
    print("查询 B 的结果：", res_b)

    duration = time.perf_counter() - start
    print(f"总耗时：{duration:.2f} 秒")
    response = build_query_response("tasks", [res_a, res_b], start)
    response["b_finished_before_await"] = b_finished_before_await
    return response

""" 为什么两个await仍然可以并发 """
# 第一个函数实验是因为只是创建了协程对象，并没有提前把 B 安排为任务，所以在等待 A 执行的过程中，B 还不会开始执行，只能等 A 完成后再执行。
# 而当下这个实现，不仅提前创建了两个协程对象，还通过 create_task() 将它们安排为任务，所以在等待任务 A 的过程中，B 也有机会执行。
# 等待的东西不同：前者是等待协程对象的结果，后者是等待任务对象的结果。任务对象是协程对象的一个封装，会被事件循环调度执行。
# 能够并发的关键是提前安排了任务，而不只是等待的对象不同。



# ==================== 三、阻塞反例与线程池 ====================
async def simulate_blocking_async_query(name: str, delay: float) -> str:
    """故意的阻塞反例：虽然是 async def，time.sleep 仍会卡住事件循环所在的线程。"""
    print(f"{name}: 开始执行，线程编号：{threading.get_ident()}")
    time.sleep(delay)  # 阻塞当前线程，导致事件循环无法执行其他任务
    print(f"{name}: 执行完成")
    return f"{name}的结果"

@app.get("/queries/blocking", summary="反例：在异步任务中直接阻塞")
async def query_with_blocking_calls() -> dict[str, object]:
    """阻塞实验：提前安排任务仍不能避免内部 time.sleep 阻塞；通常约三秒，期间同一事件循环的其他请求也会受影响。"""
    print("query_with_blocking_calls: 开始执行(事件循环调度), 线程编号：", threading.get_ident())
    start = time.perf_counter()

    # 提前安排两个任务
    task_a = asyncio.create_task(simulate_blocking_async_query("查询 A", QUERY_A_DELAY_SECONDS))
    task_b = asyncio.create_task(simulate_blocking_async_query("查询 B", QUERY_B_DELAY_SECONDS))

    res_a = await task_a
    res_b = await task_b
    duration = time.perf_counter() - start
    print("查询结果：", [res_a, res_b])
    print(f"总耗时：{duration:.2f} 秒")
    return build_query_response("blocking", [res_a, res_b], start)


""" 使用线程池来运行阻塞函数，避免阻塞事件循环 """
# 普通的同步函数
def simulate_sync_query(name: str, delay: float) -> str:
    """模拟同步阻塞查询：本身不会自动进入线程池，由调用方决定在哪个线程执行。"""
    print(f"{name}: 开始执行，线程编号：{threading.get_ident()}")
    # 仍然是同步阻塞等待
    time.sleep(delay)  
    print(f"{name}: 执行完成")
    return f"{name}的结果"

@app.get("/queries/threadpool", summary="使用线程池执行同步查询")
async def query_with_threadpool() -> dict[str, object]:
    """线程池实验：把两个同步查询交给工作线程，异步等待结果；容量足够时通常约两秒。"""
    print("事件循环调度开始，线程编号：", threading.get_ident())
    start = time.perf_counter()

    # 使用线程池运行同步函数，避免阻塞事件循环
    results = await asyncio.gather(
        # 在事件循环中安排两个操作，线程池容量足够时通常用两个工作线程处理，加上事件循环线程可观察到三个线程；数量不固定，也不是每次请求新建三个线程。
        # 用事件循环安排工作，让工作线程执行同步等待，两段等待可以重叠；线程池不保证让纯 Python 的 CPU 计算并行加速。
        run_in_threadpool(simulate_sync_query, "查询 A", QUERY_A_DELAY_SECONDS),
        run_in_threadpool(simulate_sync_query, "查询 B", QUERY_B_DELAY_SECONDS),
    )
    duration = time.perf_counter() - start  
    print("查询结果：", results)
    print(f"总耗时：{duration:.2f} 秒")
    return build_query_response("threadpool", results, start)
"""
事件循环安排 A、B
    ↓
工作线程分别执行同步查询---两个不同的线程
    ↓
A 等两秒，B 等一秒，两段等待可以重叠
    ↓
事件循环异步等待它们的结果

"""      

# ==================== 四、gather 的异常与结果收集 ====================
""" 模拟并发任务中，如果一个任务出现异常会如何  """
async def simulate_query(name: str, delay: float) -> str:
    """模拟一个会失败的查询：异步等待一段时间后抛出异常。"""
    print(f"{name}: 开始执行, 线程编号：{threading.get_ident()}")
    await asyncio.sleep(delay)
    if name == "查询 B":
        raise ValueError(f"{name}失败：模拟数据源异常")
    print(f"{name}: 执行完成")
    return f"{name}的结果"

@app.get("/queries/concurrent_with_exception", summary="并发查询中一个任务失败")
async def query_with_concurrent_exception() -> dict[str, object]:
    """并发实验：gather 安排两个异步查询，其中一个会失败；通常约两秒，结果按传入的 A、B 顺序排列。"""
    print("query_with_concurrent_exception: 开始执行(事件循环调度), 线程编号：", threading.get_ident())
    start = time.perf_counter()

    results = await asyncio.gather(
        simulate_query("查询 A", QUERY_A_DELAY_SECONDS),
        simulate_query("查询 B", QUERY_B_DELAY_SECONDS),
        return_exceptions=True  # gather 会收集异常而不是立即抛出；否则遇到第一个异常就会抛出，后续任务可能仍在运行。
    )
    # gather 返回的结果列表中，既有正常返回值，也有异常对象
    query_res = []
    for res in results:
        if isinstance(res, Exception):
            query_res.append(
                {"success": False, "error": str(res)}
            )
        else:
            query_res.append({
                "success": True, "result": res
            })

    return build_query_response("concurrent_with_exception", query_res, start)

"""
情况一：return_exceptions=False（默认值）
某个任务失败时，gather 向外抛出异常。

A、B 开始执行
    │
    ├── A：等待两秒
    │
    └── B：等待一秒 → 抛出 ValueError
                          ↓
                 await gather(...) 向外抛出异常
                          │
                          ├── 如果没有捕获异常：
                          │   当前函数因异常退出，
                          │   gather 后面的结果整理代码不会执行
                          │
                          └── A 不会被 gather 自动取消
                              仍可以继续执行
                                  ↓
                              约两秒时，A 完成

注意：
A 后续完成，并不会让当前函数回到 gather 后面继续执行。
如果用 try/except 捕获异常，则会进入对应的异常处理流程。


情况二：return_exceptions=True
某个任务失败时，gather 将异常对象收集到结果列表中。

A、B 开始执行
    │
    ├── A：等待两秒 ─────────────────→ 返回正常结果
    │                                     │
    └── B：等待一秒 → 抛出 ValueError       │
                          │               │
                     收集异常对象          │
                          └───────┬───────┘
                                  ↓
                     约两秒时，两项任务都已结束
                                  ↓
                     await gather(...) 返回列表
                                  ↓
                     继续执行后面的结果整理代码

注意：
结果按传入的 A、B 顺序排列，不按完成先后排列。
异常对象仍然是异常对象，整理响应时才用 str() 转为文字。
"""

# ==================== 五、后台通知：顺序、并发、计时与异常 ====================
# Background Tasks: 响应发出后，再执行一些收尾工作（这些工作往往是耗时的）
# 为什么需要它？-----举个例子假设用户提交了一篇笔记，我们需要：
# 1. 保存笔记。
# 2. 发送通知，耗时三秒。
# 保存成功后，就可以告诉用户“笔记已保存”。发送通知可以稍后完成，用户不必等这三秒。响应时间缩短
# 用户提交了一个请求，服务器需要做一些耗时的处理，比如发送邮件、写日志等。如果这些操作在请求处理过程中执行，会增加响应时间，影响用户体验。
# 使用 Background Tasks 可以先给这些操作进行登记，在响应发出后再异步执行，从而提高响应速度，用户体验感更好。 
# 整理补充：上面“三秒”是概念例子；下面通知函数实际等待四秒。
# 后台工作在响应发送后执行；async def 在事件循环中运行，普通 def 交给框架时由线程池运行。
# “后台”描述执行时机，不保证自动并发，也不保证一定使用其他线程。
async def report_background_completion(started_at: float) -> None:
    """在前面的后台任务正常完成后，打印从路由开始到此刻的总耗时。"""
    elapsed = time.perf_counter() - started_at
    # 捕获并记录失败后，流程仍可结束；这里不把“处理结束”说成“全部发送成功”。
    print(f"通知处理流程结束，总耗时：{elapsed:.3f} 秒")

async def simulate_notification(name:str)-> None:
    """模拟发送通知的耗时操作"""                                                                            
    print(f"{name}: 开始发送通知，线程编号：{threading.get_ident()}")
    await asyncio.sleep(4)  # 模拟发送通知的耗时操作
    if name == "模拟测试失败":
        raise RuntimeError(f"邮件服务器出现异常，无法发送{name}的邮件通知")
    print(f"给{name}的邮件通知已发送完成")
async def notify_with_error_handling(name: str) -> None:
    """模拟发送通知的耗时操作，带异常处理"""
    try:
        await simulate_notification(name)
    except RuntimeError:
        logging.exception("发送%s的通知时发生异常", name)


@app.post("/notes/{username}",summary="保存笔记并响应",status_code=202)
async def schedule_notification(
    username: str, background_tasks: BackgroundTasks
) -> dict[str, object]:
    """保存笔记并响应，后台发送通知"""
    start = time.perf_counter()
    print(f"保存{username}的笔记成功，线程编号：{threading.get_ident()}")
    # 将发送通知的任务添加到后台任务中
    background_tasks.add_task(notify_with_error_handling,username)
    background_tasks.add_task(notify_with_error_handling,"管理员")  # 添加第二个后台任务
    # 第三个任务：前两个任务正常完成后，打印总耗时。
    # 整理补充：这里的“正常完成”指包装函数返回；被捕获的发送失败不影响后续任务。
    background_tasks.add_task(report_background_completion, start)
    """
    注意：这里登记的两个后台任务会依次执行，不会自动并发执行。
    登记作者通知
        ↓
    登记管理员通知
        ↓
    发出 HTTP 响应，客户端可以收到结果
        ↓
    开始给作者发送通知
        ↓
    等待约四秒，作者通知完成
        ↓
    开始给管理员发送通知
        ↓
    再等待约四秒，管理员通知完成
    """

    print("通知任务已登记，准备返回响应")
    # 仅打印模拟保存成功，没有连接数据库；“耗时”在构造字典时计算，不包含后台工作。
    return {"message":f"{username}的笔记已保存成功，后台正在发送通知","耗时":round(time.perf_counter()-start,3)}


async def send_notifications_concurrently(username: str, started_at: float) -> None:
    """ 并发发送两个通知 """

    # 使用 asyncio.gather 并发执行两个通知任务
    await asyncio.gather(
        notify_with_error_handling(username),
        notify_with_error_handling("管理员"),
    )
    # 两个通知都完成后才会执行到这里
    # 整理补充：包装函数可能已记录某次 RuntimeError；两个包装调用结束不代表两次发送都成功。
    await report_background_completion(started_at)  # 打印总耗时

@app.post("/notifications/concurrent/{username}",summary="在后台并发发送两个通知",status_code = 202)
async def schedule_concurrent_notifications(
    username: str, background_tasks: BackgroundTasks
) -> dict[str, object]:
    """ 登记通知总任务，先返回响应，再执行后台任务"""

    start  = time.perf_counter()
    print(f"保存{username}的笔记成功，线程编号：{threading.get_ident()}")
    # 登记函数以及参数，此时还未执行
    background_tasks.add_task(
        send_notifications_concurrently,username,start)
    
    return {"message":f"{username}的笔记已保存成功，后台正在并发发送通知","耗时":round(time.perf_counter()-start,3)}


# ==================== 六、HTTPX 与真实高德天气请求 ====================
async def query_weather(city: str) -> dict[str, object]:
    """通过http调用高德查询接口"""
    # 本函数没有路由装饰器，是 query_city_weather 调用的业务辅助函数。
    # 当前 city 接收 adcode（如 110101），不接受城市中文名；名称转换只讲解过，当前未保留。
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="请在 .env 文件中设置 AMAP_API_KEY 环境变量",
        )
    url = "https://restapi.amap.com/v3/weather/weatherInfo"
    # url的查询参数
    params = {
        "key":api_key,
        "city":city.strip(),
        "extensions": "base",
        "output": "JSON",
    }

    async with httpx.AsyncClient() as client:
        """  创建一个异步HTTP客户端请求 离开时会自动关闭连接池 """
        response = await client.get(url,params=params)
        # 第一层检查：非 2xx HTTP 状态抛出 HTTPStatusError，与下面高德的业务状态不同。
        response.raise_for_status()
        data = response.json()
    # HTTPX 自带默认超时；TimeoutException / RequestError 到 504 / 502 的转换仍为待补练。
    # 当前网络、HTTP 状态与 JSON 格式异常未在本章捕获，不把它们说成已返回友好错误。
    # 第二层检查：高德是否成功完成了天气查询。
    if data.get("status") != "1":
        raise HTTPException(
            status_code=502,
            detail={
                "message": "高德天气查询失败",
                "info": data.get("info"),
                "infocode": data.get("infocode"),
            },
        )

    return {
        "message": "天气查询成功",
        "data": data.get("lives", []),
    }

@app.get("/queries/weather",summary="并发查询多个城市天气")
async def query_city_weather(city_a: str, city_b: str) -> dict[str, object]:
    """并发查询两个城市的天气"""
    start = time.perf_counter()
    results = await asyncio.gather(
        query_weather(city_a),
        query_weather(city_b),
    )
    duration = time.perf_counter() - start
    # 这里保留独立计算的 duration 供观察；响应工具会再次从 start 计算耗时。
    return build_query_response("weather", results, start)


# ==================== 七、原始线程与事件循环总结 ====================
# 小总结

"""
    一个线程
        │
        └── 运行事件循环
                ├── 推进任务 A
                └── 推进任务 B

    所以当我们执行 await asyncio.sleep(...) 异步等待时，
    当前任务暂停，并让出执行机会，事件循环仍然可以推进其他已就绪的任务。

    而当我们执行 time.sleep(...) 时，执行它的线程被阻塞，
    这个线程里的事件循环也无法继续推进其他任务。
    如何解决同步阻塞函数给异步程序带来的阻塞问题呢？
    同步 I/O 等待可交给线程池；耗时的纯 Python CPU 计算通常考虑进程池或独立计算服务。
    
"""
"""
    run_in_threadpool() 
    线程池：管理、复用一组工作线程的地方

    例子：
    运行事件循环的线程
        └── 执行 time.sleep() → 这个线程被阻塞
    
    使用线程池后：

    运行事件循环的线程
    ├── 安排工作、异步等待结果
    └── 仍然可以推进其他任务

    工作线程
        └── 执行同步函数，包括其中的 time.sleep()
    尽管time.sleep()仍然会阻塞线程 但是这次阻塞的是工作线程，而不是运行事件循环的线程，所以事件循环仍然可以继续推进其他任务。
    这就是线程池-----复用线程
    
"""


# ==================== 八、HTTP 服务启动入口 ====================
if __name__ == "__main__":
    # 原独立脚本通过以下步骤启动，这里保留为学习对照：
    # main_coro = main_threadpool()  # 创建协程对象
    # print("main_coro:", main_coro)
    # asyncio.run(main_coro)  # asyncio.run 创建事件循环，直到 main 协程执行完成
    # 接口模式改由 Uvicorn 管理事件循环，异步路由里直接 await。
    import uvicorn

    uvicorn.run("11:app", host="127.0.0.1", port=8000,reload=True)
