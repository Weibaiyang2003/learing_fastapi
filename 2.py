r"""第 2 章：类型注解与 async 基础。

运行：uvicorn 2:app --reload
访问 /docs 查看 FastAPI 根据类型注解生成的接口文档。

一、类型注解与 FastAPI 校验
写下 number: int，是在说明“希望 number 是整数”。普通 Python 会保存这条
类型信息，编辑器和类型检查工具也可以据此提示问题，但 Python 不会只因为
传入了错误类型就自动拒绝调用。真正执行到不支持该类型的运算时，程序仍
可能报错；那是运算导致的错误，不是类型注解主动校验的结果。

FastAPI 会读取接口函数的参数注解。访问 /square/4 时，路径里的 "4" 原本
是文本，FastAPI 根据 number: int 将它转换为整数 4，再调用 square()。
访问 /square/abc 时，"abc" 无法转换成整数，FastAPI 不调用 square()，而是
向客户端返回状态码 422 和说明错误位置的 JSON。这是框架处理过的校验
错误响应，不是把一段未处理的 Python 异常直接抛给客户端。

二、同步接口、异步接口与线程
普通 def 接口的函数体由 FastAPI 安排在线程池的工作线程中执行。线程池
有多个可复用的工作线程，但数量有限。工作线程执行 time.sleep(2) 时，
这个线程要等 2 秒才能继续处理自己的工作；其他工作线程和事件循环仍能
处理别的请求。函数如果很快执行完，就不会出现明显的等待。

事件循环不是线程本身，而是运行在某个线程中的调度器。它负责安排许多
异步任务。async def 接口的函数体由事件循环调度执行。执行到真正会暂停
的异步操作，例如 await asyncio.sleep(2)，当前协程暂时让出执行机会；
事件循环便可以运行其他任务。这里的 asyncio.sleep 模拟等待网络或数据
库等 I/O 的过程。

写了 async def 或 await，不代表代码一定非阻塞。如果在 async def 中调用
time.sleep(2)、同步网络请求或耗时计算，这些代码运行期间不会主动让出
事件循环，其他请求需要等待这个请求完成后才会被处理，也就是其他请求会被阻塞。即使外层写了 await，被等待的函数内部
若使用阻塞代码，也仍可能卡住事件循环。反过来，一个没有 await、但能
立刻返回的 async def 接口通常也不会造成明显卡顿。关键是耗时操作是否
真的以非阻塞方式等待，而不是只看函数声明里有没有 async 或 await。

三、什么时候使用异步
I/O 密集：大部分时间在等待外部结果，如网络请求或数据库查询。如果所用
库提供异步方法，可以在 async def 中 await 它；等待时事件循环就有机会
处理其他请求。如果库只有同步方法，使用普通 def 接口通常更合适，但是同步并不适用于大量的I/O操作。

CPU 密集：程序一直在计算，如处理大图像或做复杂运算。计算期间没有外部
结果可等，加上 async 不会让它自动变快。少量计算可以直接做；耗时很长
的计算通常要交给独立进程或计算服务，避免拖慢请求处理。
"""

import asyncio
import time
from typing import Optional, Union

from fastapi import FastAPI

app = FastAPI()


@app.get("/types")
def type_examples() -> dict:
    """展示常见类型注解；这些局部变量的注解不会自行执行运行时校验。"""
    user_id: int = 1
    name: str = "Alice"
    tags: list[str] = ["FastAPI", "Python"]
    scores: dict[str, int] = {"python": 90}
    nickname: Optional[str] = None  # 等同于 str | None
    identifier: Union[int, str] = "A001"  # 等同于 int | str
    return {
        "user_id": user_id,
        "name": name,
        "tags": tags,
        "scores": scores,
        "nickname": nickname,
        "identifier": identifier,
    }


@app.get("/square/{number}")
def square(number: int) -> dict[str, int]:
    """路径中的文本会被 FastAPI 转为整数；无法转换时返回 422。"""
    return {"number": number, "square": number**2}


@app.get("/sync")
def sync_route() -> dict[str, str]:
    """普通 def 接口由 FastAPI 放到线程池执行。"""
    return {"type": "sync"}


@app.get("/async")
async def async_route() -> dict[str, str]:
    """async def 是协程函数；这个简单示例暂时不需要 await。"""
    return {"type": "async"}


@app.get("/async_wait")
async def async_wait() -> dict[str, str]:
    await asyncio.sleep(2)  # 非阻塞等待：当前任务让出事件循环
    return {"type": "async", "message": "Waited for 2 seconds"}


@app.get("/sync_wait")
def sync_wait() -> dict[str, str]:
    time.sleep(2)  # 阻塞执行此函数的工作线程
    return {"type": "sync", "message": "Waited for 2 seconds"}


@app.get("/blocking_async")
async def blocking_async() -> dict[str, str]:
    """反例：同步阻塞操作会卡住事件循环。"""
    time.sleep(2)
    return {"type": "blocking", "message": "Waited for 2 seconds"}
