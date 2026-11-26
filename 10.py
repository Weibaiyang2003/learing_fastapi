"""
第十章：中间件与 CORS——整理与复习（2026-10-29）

一、运行与复习入口
    后端：python -m uvicorn 10:app --reload
    前端：python -m http.server 3000 --bind 127.0.0.1 --directory cors_demo
    浏览器：http://127.0.0.1:3000/index.html

    GET /notes：普通响应、日志和计时。
    GET /notes/large：一万条笔记，观察 gzip。
    GET /demo/error：HTTPException，返回统一格式的 400。
    GET /does-not-exist：框架产生的 404，也使用统一格式。
    GET /demo/crash：故意除零，观察日志、finally 和统一格式的 500。


二、沿着当前应用走一遍
    框架的 ServerErrorMiddleware（最外层的未处理错误兜底）
      → outer_middleware（后注册，先进入）
      → log_request
      → TrustedHostMiddleware
      → GZipMiddleware
      → CORSMiddleware
      → 框架的 ExceptionMiddleware（处理 HTTPException 等已登记异常）
      → 依赖、参数校验、路由
    正常响应按相反方向返回。中间件也可以直接生成响应，提前结束向内传递。

四、常见问题复习
1. 中间件是什么？没有它会怎样？
    它在应用外面处理公共逻辑。不使用也能写接口，但每个路由可能重复记录日志、计时。
    依赖适合表达某个接口或某组接口的需要；中间件适合跨接口的公共处理。
2. call_next(request) 是什么？
    把当前请求交给下一层处理。返回时通常拿到响应对象，也可能向外抛出异常。
3. 为什么必须 return response？
    当前中间件也要把响应交还给外层。只调用下一层、不返回，不能完成正常响应链。
4. 后注册先进入，为什么响应顺序又相反？
    后注册的层包在外面；请求从外到内，响应从内到外，这就是洋葱模型。
5. time.perf_counter() 测到了什么？
    适合测量经过的时间。本例测到 call_next 返回或抛出为止，
    不是浏览器完整下载时间，也不保证覆盖整个流式响应的发送过程。
6. 为什么 response.body 报 AttributeError？
    call_next 返回的对象可能是流式响应包装，没有 body 属性。
    hasattr(response.body, 'message') 也会先访问 response.body，仍然可能报错。
    JSON 的 message 是数据字段，不是响应对象的同名属性。本例只记录状态码、路径、耗时。
7. Origin 由什么组成？
    协议、主机名、端口。localhost 与 127.0.0.1 不是同一个源，端口不同也会跨域。
8. 浏览器跨域报错，为什么后端有时仍然返回 200？
    不需要预检的普通请求可以先到达后端；浏览器检查响应的 CORS 许可后，
    决定是否把响应开放给页面 JavaScript。CORS 不是后端身份认证。
9. 什么时候有 OPTIONS 预检？
    比如跨域请求携带自定义 X-Study、Authorization 请求头，或者发送 application/json。
    GET 也可能触发；不是所有 POST 都触发。是否预检取决于方法、头及其值等条件。
10. OPTIONS 是谁写的？为什么没有进入 /notes 路由？
    浏览器自动发出；带 Origin 和 Access-Control-Request-Method 的预检由 CORS 中间件处理。
    外面的日志中间件仍然运行。预检通过后浏览器才发送正式请求。
11. 预检失败后发生什么？
    CORS 中间件通常返回 400；浏览器不发送正式 GET。失败的请求条目不等于后端收到 GET。
12. allow_headers 和 expose_headers 的区别？
    前者允许跨域正式请求携带哪些请求头；后者允许页面 JavaScript 读取哪些响应头。
    Process-Time 是响应头，因此用 expose_headers 开放。
15. GZip 为什么不改变前端看到的 JSON？
    客户端声明 Accept-Encoding 包含 gzip，满足条件时后端压缩，浏览器自动解压。
    响应头 Content-Encoding: gzip 是压缩方式，不是字符串 UTF-8 编码。
17. Host 与 Origin 的区别？
    Host 声明请求访问的目标主机，Origin 说明浏览器页面来自哪个源。
    Host 不是客户端 IP。allowed_hosts 填主机名/IP，不带协议、端口和路径。
18. curl 的连接地址为什么能与 Host 不同？
    URL 决定连接地址，-H 可以改声明的请求头。
    curl.exe -v -H "Host: unknown.example" http://127.0.0.1:8000/notes
    仍然连接本机，但 Host 不获允许，TrustedHost 直接返回 400，路由不执行。
19. curl.exe -i 和 -v 的区别？
    -i 显示响应头；-v 显示详细过程，其中 > 是发出的请求，< 是收到的响应，* 是连接信息。
20. 为什么不能按“主动抛出/意外发生”判断中间件是否继续？
    raise ValueError(...) 也是主动抛出。关键是异常传到当前中间件之前，
    是否已经由内部处理器转换成响应。
22. HTTPException(400) 与除零错误走哪条路？
    HTTP 异常在内部转换成响应，call_next 能返回；除零错误向外传到日志中间件，
    except 记录并 raise，finally 计时，最外层兜底处理器才生成 500。
23. finally 会消除异常吗？
    不会。它保证本例正常返回或抛出异常时都记录耗时。
    不要在其中假设 response 已赋值，也不要用 return 意外压掉异常。
24. logger.exception 与 raise 分别做什么？
    前者记录消息和 traceback，后者继续抛出原来的错误。Uvicorn 也可能再次输出 traceback；
    日志重复不意味着路由执行了两次。logger.exception 在 except 中使用。
25. @app.exception_handler(Exception) 为什么返回 Internal Server Error？
    它登记未处理程序错误的兜底处理器，并由代码明确返回 HTTP 500。
    Internal Server Error 是 500 的名称，不是按字符串匹配的 Python 异常类型。
26. HTTP 状态码与正文 code 是同一件事吗？
    不是。JSON 中 code 只是数据；JSONResponse(status_code=...) 才设置实际 HTTP 状态。


"""

# 1. 原始概念笔记：保留学习时的推理过程。
"""
中间件是什么：包在应用处理流程外面的一层公共逻辑，请求正式进入时，它可以先做一些事情；后续请求处理完毕后，它也可以做一些事情。
中间件的作用是对请求前和响应后进行统一处理，常见的用途包括：记录请求方法，路径，响应状态码，
大致流程：
客户端发出请求
      ↓
中间件前半段：记录请求、开始计时……
      ↓
后续处理：依赖、参数校验、路由函数……
      ↓
生成响应
      ↓
中间件后半段：统计耗时、添加响应头……
      ↓
客户端收到响应
为什么需要它？在记录每次的请求路径，请求耗时，响应状态码等信息时，如果没有中间件，每个路由函数都需要重复写这些逻辑，代码冗余且不易维护。

"""


"""  
多个中间件的执行顺序：
规则：
1. 中间件的注册顺序决定了它们的执行顺序，后注册的中间件先执行请求，后执行响应。
先注册的中间件后执行请求，先执行响应。
2. 中间件的请求执行顺序是从外到内，响应执行顺序是从内到外.
以上简称：洋葱模型---请求从外向里走，响应从里向外返回。
见图片：.visualizations\middleware-onion.svg 

"""
import logging
import time
from typing import Any

from fastapi.encoders import jsonable_encoder
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
# 获取当前模块的日志记录器
logger = logging.getLogger(__name__)

# 2. 共用响应格式：复用第五章的约定，避免两个处理器各维护一份字段。
def build_error_response(
    request: Request,
    status_code: int,
    message: Any,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """只负责组装响应，不负责捕获异常，也不负责认证或写日志。"""
    return JSONResponse(
        status_code=status_code,
        headers=headers,
        content=jsonable_encoder({
            "success": False,
            "code": status_code,
            "message": message,
            "path": request.url.path,
        }),
    )


# 3. 应用和异常处理器：HTTP 异常在内部处理，Exception 在更外层兜底。
app = FastAPI(title="第十章：中间件")

# 衔接第五章：统一HTTP异常的响应格式
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    code = exc.status_code
    detail = exc.detail
    # 保留异常附带的响应头信息，便于客户端处理（如认证提示）
    headers = exc.headers
    # 沿用5章的错误响应格式，返回JSON数据
    return build_error_response(request, code, detail, headers=headers)
"""
上面的代码可以按照下面的理解
登记：哪一类异常交给这个函数？（HTTP异常）
    ↓
取值：从异常中取状态码、说明和响应头
    ↓
返回：生成约定格式的 JSON 响应
"""


# 兜底处理未被其他处理器处理的程序异常，返回统一的 HTTP 响应
@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception):
    # exc 是捕获到的异常对象,详细错误已经被中间件进行捕获,这里只返回响应
    return build_error_response(
        request,
        status_code=500,
        message="服务器内部错误，请稍后再试。",
    )
# 两种异常处理分工：

# 1. 主动抛出 `StarletteHTTPException`（包括 FastAPI 的`HTTPException`）：属于业务可控的 HTTP 错误（404、401、403、422 等），会被它对应的异常处理器捕获，统一包装返回格式。
# 2. 代码运行意外报错（除零、数据库异常、空指针等普通 Exception）：属于不可预期的程序错误，不会匹配到 StarletteHTTPException 处理器，会被全局 `Exception` 兜底处理器捕获，统一返回 500 错误响应。



# 除零接口示例:
"""
/demo/crash 执行 1 / 0
        ↓
log_request 的 except 记录异常
        ↓
raise 继续抛出
        ↓
finally 统计耗时
        ↓
外层中间件的 finally 打印请求结束
        ↓
框架调用统一异常处理器
        ↓
返回 500 和 JSON 提示

"""



# 4. 内置中间件与配置：此处的注册顺序决定进入顺序。
"""  什么叫跨域  """
# 1. 先理解‘源’   ----三部分组成：协议，主机名，端口号
# 主机＋端口 组成 Host
# http://127.0.0.1:5500
#  │          │      │
# 协议       主机    端口
# 2. 浏览器的同源策略：协议，主机名，端口号都相同的两个URL才是同源的，否则就是跨域的。
# 3。当我的前端页面运行在http://127.0.0.1:3000上，而我的后端接口运行在http://127.0.0.1:8000上时，
#    前端页面里的js请求这个后端时，就会发生跨域问题。

"""
跨域请求流程：
前端 JavaScript        浏览器             后端
      │                  │                 │
      ├── 发起请求 ─────→│                 │
      │                  ├── GET /notes ──→│
      │                  │                 ├─ 执行路由
      │                  │←── 返回数据 ────┤
      │                  │                 │
      │                  ├─ 检查跨域许可
      │                  │  发现没有获准
      │←── 报告请求失败 ─┤
跨域请求其实是后端已经处理成功了，但是浏览器为了安全，阻止了前端js访问响应数据。

"""



# 添加CORS跨域配置
app.add_middleware(
    CORSMiddleware,
    # allow_origins=["http://localhost:3000"],  # 允许的源，可以是具体的域名或IP地址
    allow_origins=["http://127.0.0.1:3000"],
    allow_credentials=True,
    # 允许的跨域请求方法---*表示允许所有方法
    # 本章路由都是 GET，凭据配置下明确列出实际需要的方法。
    allow_methods=["GET"],
    # 是否允许正式请求携带自定义请求头---*表示允许所有请求头
    # 默认让现有前端实验成功；拒绝实验时临时删去 X-Study，完成后恢复。
    allow_headers=["Content-Type", "X-Study"],   # 管前端发给后端的请求头
    expose_headers=["Process-Time"]  # 允许前端js读取这个响应头，前端能读取的响应头
)
# 对满足条件的响应数据进行 GZip 压缩
app.add_middleware(GZipMiddleware, 
                   minimum_size=500,  # 只有响应体大于等于500字节才会进行压缩
                   compresslevel=5 # 压缩级别，范围是1-9，数字越大压缩率越高，即最后所占字节数越少，但CPU消耗也越大
                   )


# 检查请求访问的目标主机名
app.add_middleware(
    TrustedHostMiddleware,
    # 只有主机名或IP地址在允许列表中的请求才会被处理
    allowed_hosts=["127.0.0.1", "localhost"]
)

# 5. 自定义日志与计时：保留 except 记录、raise 重抛、finally 计时的完整路径。
@app.middleware("http")
# 将下面的函数注册为中间件，"http"表示处理HTTP请求
async def log_request(request: Request, call_next):
    """
    request: 请求对象，包含请求的所有信息,如请求方法、路径、请求头等
    call_next: 调用下一个中间件或路由函数的异步函数
    上面两个参数基本属于固定写法
    """
    print(" 1. 中间件前半段：记录请求信息")
    # 记录请求方法和路径
    print(f"请求方法：{request.method}, 请求路径：{request.url}")
    # 记录请求开始时间
    start_time = time.perf_counter()
    # 调用下一个中间件或路由函数，获取响应对象
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("处理请求时发生异常:%s %s", request.method, request.url.path)
        raise  # 继续抛出异常
    finally:
        # 记录请求结束时间
        end_time = time.perf_counter()
        # 计算请求耗时
        duration = end_time - start_time
        print(f"请求耗时：{duration:.4f}秒")

    print(" 3 . 中间件后半段：记录响应信息")
    response.headers["Process-Time"] = str(duration)  # 将耗时添加到响应头中
    # 记录响应状态码
    print(f"响应状态码：{response.status_code}")
    # 加入了中间件后，这里的响应是最后返回给客户端
    return response


@app.middleware("http")
async def outer_middleware(request: Request, call_next):
    print(" 外层：请求进入")
    try:
        response = await call_next(request)
    finally:
        print(" 外层：请求结束")
    return response



# 6. 实验路由：正常返回、小数据、大数据、HTTP 异常与程序错误。
@app.get("/notes")
async def read_notes():
    print(" 2. 执行笔记请求接口逻辑")
    return {
        "notes": ["笔记1", "笔记2", "笔记3"],
        "message": "这是一个笔记列表接口"
    }

""" 注意这个接口返回的数据量很大，如果超过了500字节，就会被GZip中间件压缩后再返回给前端。
但是前端js会自动解压缩，而且不需要添加解压代码，所以前端js获取到的仍然是原始数据。
"""
@app.get("/notes/large")
async def read_large_notes():
    print(" 2. 执行大型笔记数据请求接口逻辑")
    return {
        "notes": ["笔记" + str(i) for i in range(1, 10001)],
    }


# 路由报错时，中间件后半段还会不会执行？----
# 结论:异常在传到中间件之前有没有被转换成HTTP响应，而程序意外错误的报错不会执行中间件后半段逻辑
# 补充：本例未处理的程序错误会跳过普通后半段，但 finally 中的代码仍然执行。
@app.get("/demo/error")
async def read_error():
    # 抛出HTTP异常
    print(" 2. 执行主动抛出异常接口逻辑")
    raise HTTPException(status_code=400, detail="主动抛出异常，返回HTTP响应")
@app.get("/demo/crash")
async def read_crash():
    # 程序意外错误，导致程序崩溃
    # 这里故意让当前请求失败，服务器仍可继续接收后续请求。
    print(" 2. 执行程序异常崩溃接口逻辑")
    result = 1 / 0
    return {"result": result}





"""
上述代码的执行结果：
 外层：请求进入
 1. 中间件前半段：记录请求信息
请求方法：GET, 请求路径：http://127.0.0.1:8000/notes
 2. 执行笔记请求接口逻辑
请求耗时：0.0019秒
 3 . 中间件后半段：记录响应信息
响应状态码：200
 外层：请求结束


"""


"""






预检OPTIONS请求：
当浏览器发现前端页面发出的请求是跨域请求，并且请求方法不是简单方法（GET、POST、HEAD）或者请求头中包含自定义请求头时，浏览器会先发出一个OPTIONS请求，这个请求叫做预检请求（Preflight Request）。
预检请求的目的是询问服务器是否允许实际请求的跨域操作。服务器需要在响应中返回适当的CORS头信息，告诉浏览器是否允许实际请求。
浏览器                               后端
  │                                   │
  ├── OPTIONS：允许这样请求吗？ ──────→ CORS 中间件
  │                                   │
  ←──────── 返回允许的信息 ────────────┤
  │                                   │
  ├── GET：正式获取笔记 ──────────────→ /notes 路由
  │                                   │
  ←──────── 返回笔记数据 ──────────────┤

如果返回的是不允许的信息，浏览器就会阻止后续的正式请求，前端js也就无法获取响应数据。
"""
