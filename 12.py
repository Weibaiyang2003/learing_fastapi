r"""
第十二章：流式输出、SSE 与 WebSocket——整理与复习

一、运行与实验入口
    在项目根目录、激活 .venv 后运行：python -m uvicorn 12:app --reload
    本文件通过 Uvicorn 启动 HTTP/WebSocket 服务。
    GET /stream：四段纯文本，默认每隔一秒提供一段，总共约四秒。
    GET /sse：四条 data JSON 消息，最后发送一条自定义 done 事件。
    GET /sse-demo：浏览器页面，同源 EventSource 接收并显示文字。
    WS  /ws/echo：只给发送者回复，观察同一连接上的多次交流。
    WS  /ws/chat：登记连接并广播给所有聊天室连接，包括发送者。

    终端观察：curl.exe -N http://127.0.0.1:8000/stream
              curl.exe -N http://127.0.0.1:8000/sse
    页面观察：http://127.0.0.1:8000/sse-demo
    -N 关闭 curl 的输出缓冲，便于观察逐段到达；不要把显示时刻当成网络精确时限。
    WebSocket 不显示在普通 /docs 的 HTTP 接口列表中，可用页面 F12 控制台测试。

    打开两个 /sse-demo 标签页，分别在控制台执行：
        var roomSocket = new WebSocket("ws://127.0.0.1:8000/ws/chat");
        roomSocket.onopen = () => console.log("连接成功");
        roomSocket.onmessage = (event) => console.log(event.data);
    等连接成功后：roomSocket.send("大家好");
    两个页面都收到消息后，在其中一个页面执行 roomSocket.close()，观察连接数减少。
    回声实验将地址改为 /ws/echo；关闭旧连接后再连接，避免重复登记多个测试连接。

二、本章实际学习范围
    已覆盖异步生成器、StreamingResponse、SSE 格式、JSON 编码和解析、EventSource、
    自定义 done 与 onerror/重连、HTTP 握手与 WebSocket、双向回声、多客户端广播、
    列表快照、try/except/finally 和断开清理。下方保留原始笔记及 SSE/WebSocket 对比表。


三、复习问答

（一）流式响应与异步生成器：01～06

01. 为什么需要流式输出？
    不必等完整结果准备好才展示；内容生成一段就可以提供一段，例如逐段显示回答。

02. return 与 yield 有什么区别？
    return 结束本次函数执行；yield 交出一份数据并暂停，调用方下次取数据时继续。
    普通生成器用 next() 或 for 读取，异步生成器用异步迭代方式读取。

03. async def 中有 yield，调用后得到什么？
    得到异步生成器对象，不是普通协程对象。这里直接交给 StreamingResponse，不对它写 await。

04. await asyncio.sleep 与 yield 分别做什么？
    前者等待下一段内容准备好，并允许其他就绪任务执行；后者向读取方提供当前一段内容。

05. 路由已经 return，为什么还会继续生成内容？
    路由返回响应对象，响应对象随后读取生成器并发送响应体；路由不必先收集完整文本。
    整个过程仍是同一次 HTTP 请求和响应，不是每个 yield 都发起新请求。

06. 每次 yield 都保证客户端立刻收到一个独立网络包吗？
    不保证。框架发送内容块，实际网络传输、代理和客户端输出可能合并或缓冲数据。
    本地直连用 curl -N 观察；文本中的换行与网络分包不是同一回事。

（二）SSE、JSON 与浏览器事件：07～18

07. SSE 与 StreamingResponse 是同一个东西吗？
    不是。StreamingResponse 是发送流式响应的工具；SSE 规定文本事件的格式与处理方式。
    本章用同一个响应工具分别发送 text/plain 和 text/event-stream。

08. data: 和空行分别表示什么？
    data: 后面是消息内容；空行结束一条事件消息，本例使用 \n\n 分隔。

09. 只改成 text/event-stream 就够了吗？
    不够。响应类型和实际事件格式要配套，例如 data: 你好\n\n。

10. SSE 为什么称为单向？用户还能提交问题吗？
    这条事件流由服务端向客户端发送；客户端可以另用 HTTP 请求提交问题或操作。
    打字机效果也能用普通 HTTP 文本流或 WebSocket 实现，SSE 只是常见方式之一。

11. Python 字典怎样放进 SSE 消息？
    json.dumps 把字典转为 JSON 字符串，再放进 data:。ensure_ascii=False 保留中文直接可读。
    payload 中的 id 是当前内容的业务序号，本例没有使用 SSE 协议的 id: 字段。

12. EventSource 会自动把 JSON 变成 JavaScript 对象吗？
    不会。event.data 仍是字符串，页面用 JSON.parse(event.data) 解析后再读取 text、id。

13. 为什么普通消息走 onmessage，done 走 addEventListener？
    没有指定 event: 的消息默认按 message 事件处理；event: done 指定了自定义事件名。

14. done 是 SSE 协议内置的结束符吗？
    不是，是本例前后端约定的业务事件名。页面收到后执行 source.close()，结束接收。

15. 为什么删掉 done，最后反而显示“连接异常”？
    生成器结束使本次 SSE 响应结束，但 EventSource 仍期待持续事件流，进入错误/重连流程。
    页面把 onerror 统一显示成“连接异常”；正常流结束也可能进入它，不一定是服务器故障。

16. onerror 里的三行代码分别做什么？
    source.close 停止连接和重连，button.disabled=false 恢复按钮，追加文字提示用户重试。
    本页面选择手动重试；原生 EventSource 默认支持自动重连。

17. source.close 与后端发送 done 有什么关系？
    后端发送业务信号，浏览器监听器收到后主动关闭 EventSource；只发送名字不会自动执行关闭。
    后端随后结束生成器。保留 done 可以让这个有限内容实验区分正常完成与提前中断。

18. 为什么 /sse-demo 用相对路径 /sse 就能连接？
    页面由当前 FastAPI 服务返回，事件地址与页面同源。此实验不需要另起前端服务或配置 CORS。

（三）WebSocket 与双向回声：19～26

19. WebSocket 不是 HTTP 连接吗？
    常见 HTTP/1.1 方式先借助 HTTP 握手，成功后使用 WebSocket 协议在底层连接上传输消息。
    不能把之后的每一条 WebSocket 消息理解成一次 HTTP 请求。

20. accept() 与 101 Switching Protocols 是什么关系？
    accept 表示接受连接；本地 HTTP/1.1 握手由服务器返回 101，表示协议切换成功。

21. 浏览器为什么使用 ws:// 地址？
    表示建立 WebSocket 连接；加密连接使用 wss://。本章本地 HTTP 页面使用 ws://。

22. 为什么 receive_text 放在 while True 中不会一直空转？
    await receive_text 没有消息时异步等待，让事件循环处理其他就绪任务；收到后再进入下一轮。

23. send_text 会给所有客户端发送吗？
    不会。它只向当前 WebSocket 对象代表的连接发送；广播需要遍历多条连接分别调用。

24. 两个页面连接 /ws/echo，会共用一次处理函数调用吗？
    不会，每条连接对应一次处理调用和自己的接收循环。A 的回复只会发到 A。

25. A 关闭连接，B 为什么还能继续发送？
    A、B 的连接对象和处理调用不同。A 的断开结束 A 的循环，不会自动结束 B 的循环。

26. WebSocketDisconnect 表示什么？
    读取连接时发现客户端断开，可以抛出这个异常；捕获后记录断开，再清理当前连接。
    原生浏览器 WebSocket 不像 EventSource 那样自带自动重连。

（四）广播、快照与 finally：27～36

27. 为什么需要 chat_connections？
    保存聊天室已接受的连接对象，收到某条连接的消息时，才能找到其他接收者。

28. 广播是怎样实现的？发送者自己能收到吗？
    遍历连接表并逐个 await send_text。本例包含发送者，因此自己与其他页面都能收到。

29. 为什么遍历 chat_connections.copy()？
    发送期间其他处理调用可能清理连接，广播自身也可能移除失败项；快照避免影响当前列表遍历。
    只复制列表，元素仍是原来的连接对象，不会创建新网络连接。

30. 广播遇到某个连接发送失败会怎样？
    本例捕获 WebSocketDisconnect 或 OSError，移除该登记，再继续遍历其他项。
    没有捕获所有异常，也没有自动重试或保证每个接收者都一定收到。

31. try 正常结束，为什么还要执行 finally？
    finally 用于离开整个处理流程时收尾，既覆盖正常结束，也覆盖异常退出；它不是只在失败时执行。

32. 每处理一条消息，就会执行一次 finally 吗？
    不会。while True 在 try 内，下一轮循环仍属于同一个 try；只有整个处理流程退出才收尾。

33. “退出 while 通常表示某个连接断开”准确吗？
    应说当前连接的接收循环结束；可能因断开、主动 break 或其他异常退出。
    单独 break 不会自动调用 websocket.close()，不能把退出循环和显式关闭连接完全等同。

34. except、finally 与未捕获异常是什么关系？
    匹配的 except 处理异常，随后执行 finally；未匹配的异常也经过 finally 收尾，再继续向外传播。

35. finally 为什么先判断连接还在不在列表里？
    广播发送失败时可能已删除登记，重复 remove 会报错。判断后再移除可避免重复清理的问题。
    清理的是当前连接；连接表长度统计连接数，服务重启后登记清空。

36. 本章完成到哪里？下一步是什么？
    本章主线到单进程广播与清理；昵称实验按用户要求不保留，没有接入登录认证或真实大模型。
    SSE 心跳、断线续传，多进程共享广播、慢连接队列等为后续工程化内容，本章未实现。
    下一章学习 lifespan 与 app.state，衔接第十一章客户端复用以及资源启动/关闭管理。

四、与前面章节的衔接
    第五章：响应对象可以返回 HTML、普通文本、JSON 或流式内容；协议格式仍需正确。
    第七章：yield 依赖用于资源管理；本章异步生成器用 yield 分次提供响应内容。
    第十章：普通响应计时不代表流式响应全部发送完成；不同源页面连接仍需考虑浏览器规则。
    第十一章：await 让出机会、gather 并发与线程池概念继续适用；本章广播先逐个发送。
    保留原有五条协议入口（3 个 HTTP、2 个 WebSocket）和原始注释、HTML/JS 笔记。

五、官方资料
    https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse
    https://fastapi.tiangolo.com/advanced/websockets/
    https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events
    https://www.rfc-editor.org/rfc/rfc6455.html

下面按实验分组，保留原始学习笔记；容易误解的说法在旁边补充勘误。
"""

import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, StreamingResponse

app = FastAPI(title="第十二章：流式输出")

# ==================== 一、普通文本流 ====================
# 异步生成器函数
async def generate_text() -> AsyncIterator[str]:
    """ 模拟逐步生成文字"""
    parts = ["你好", "世界", "！", "欢迎使用 FastAPI。"]
    for part in parts:
        # 模拟等待下一段内容，期间允许其它任务执行
        await asyncio.sleep(1)  # 模拟耗时操作
        print(f"生成了部分内容: {part}")
        # 向读取这个生成器的调用方交出一段文字
        yield part + "\n"

# ==================== 二、SSE 消息生成 ====================
# SSE：让流式内容按"事件消息"的格式发送
"""
**SSE 是基于普通 HTTP 的【服务端单向推流】，一次请求建立长连接，后端不断分段发数据给前端，
前端打字机效果（大模型流式输出），只能后端→前端单向，不能双向通信，不是websocket（双向通信）
SSE会给每条消息规定格式：data: 这里是消息内容\n\n
"""
# SSE 单向描述这一条事件流；客户端仍可另外发送 HTTP 请求提交问题。
async def generate_sse() -> AsyncIterator[str]:
    """ 模拟逐步生成 SSE 消息 """
    parts = ["你好", "世界", "！", "欢迎使用 FastAPI。"]
    for idx, part in enumerate(parts, start=1):
        await asyncio.sleep(1)  # 模拟耗时操作
        payload = {
            "id": idx,
            "text": part
        }
        # 字典转化为JSON字符串，方便前端解析
        message = json.dumps(payload, ensure_ascii=False)
        print(f"生成了 SSE 消息: {message}")
        # 按照 SSE 格式发送消息
        yield f"data: {message}\n\n"
    # 告诉前端消息流结束了，可以关闭连接
    """ 相当于一个结束标记符（业务约定），若没有它，浏览器的 EventSource 默认会尝试在连接断开后重连，导致前端一直等待，无法知道消息流已经结束。"""
    
    yield "event: done\ndata: 完成\n\n"

# ==================== 三、HTTP 流式接口 ====================
@app.get("/stream",summary="流式输出文字", description="演示如何使用 StreamingResponse 流式输出文字")
async def stream_text() -> StreamingResponse:
    """ 流式输出文字 """
    # StreamingResponse 会在每次迭代时发送数据给客户端
    return StreamingResponse(generate_text(), media_type="text/plain")

@app.get("/sse",summary="流式输出 SSE 消息", description="演示如何使用 StreamingResponse 流式输出 SSE 消息")
async def stream_sse() -> StreamingResponse:
    """ 流式输出SSE消息"""
    # StreamingResponse 会在每次迭代时发送数据给客户端
    return StreamingResponse(generate_sse(), media_type="text/event-stream")

# ==================== 四、同源 EventSource 演示页面 ====================
@app.get("/sse-demo", response_class=HTMLResponse)
async def show_sse_demo() -> str:
    """演示页面，通过 EventSource 接收并显示 SSE 消息。"""
    return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>SSE 学习实验</title>
</head>
<body>
    <button id="start" onclick="startStream()">开始接收</button>
    <pre id="output"></pre>

    <script>
        const button = document.getElementById("start");
        const output = document.getElementById("output");

        // 建立连接，接收消息，并在完成或出错时关闭连接。
        function startStream() {
            button.disabled = true;
            output.textContent = "";
            // 创建 EventSource 对象，连接到 SSE 接口
            const source = new EventSource("/sse");
            // 持续接收消息
            source.onmessage = (event) => {
                // event.data 是后端发送的消息内容，仍然是 JSON 字符串，需要解析后才能使用
                const message = JSON.parse(event.data);
                // 取出文字
                output.textContent += message.text;

                // 在浏览器控制台观察这一段的序号
                console.log("收到第", message.id, "段消息:", message.text);

            };

            // 遇到标记符，结束连接
            source.addEventListener("done", () => {
                source.close();
                button.disabled = false;
                output.textContent += " [完成]";
            });

            source.onerror = () => {
                source.close();
                button.disabled = false;
                output.textContent += " [连接异常，请重试]";
            };
        }
    </script>
</body>
</html>
"""


# ==================== 五、WebSocket 双向回声 ====================
# 添加一个最小的 WebSocket 处理器，演示如何使用 WebSocket 进行双向通信。
@app.websocket("/ws/echo")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """WebSocket 双向通信示例"""
    await websocket.accept()  # 服务器接受 WebSocket 连接
    print(f"新连接建立：{websocket.client}")
    try:
        while True:
            # 等待客户端发送消息
            data = await websocket.receive_text()
            print(f"收到客户端消息: {data}")
            # 回复客户端消息
            response = f"服务器收到: {data}"
            await websocket.send_text(response)
    except WebSocketDisconnect:
        print("客户端断开Websocket连接")

# ==================== 六、连接登记、广播与断开清理 ====================
""" 聊天室扩展----- 某个连接的服务端发送的消息，其它连接也能收到，类似广播。 """
# 实现步骤
"""
连接建立 → 登记连接
收到消息 → 遍历连接，分别发送
连接断开 → 删除登记
"""
# 保存聊天室中已经接受的websocket连接
chat_connections: list[WebSocket] = []

# 广播函数
async def broadcast_message(message: str) -> None:
    """向所有已连接的客户端广播消息"""
    for connection in chat_connections.copy():  # 使用 copy() 避免在迭代时修改列表
        try:
            await connection.send_text(message)
        except (WebSocketDisconnect, OSError):
            print(f"客户端 {connection.client} 已断开，移除连接")

            if connection in chat_connections:
                # 因为这里有一个删除操作，所以在迭代时使用 copy() 避免修改原列表
                chat_connections.remove(connection)

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket) -> None:
    """WebSocket 聊天室示例"""
    await websocket.accept()  # 接受连接
    chat_connections.append(websocket)  # 登记连接
    print(f"加入到聊天室中，当前连接数: {len(chat_connections)}")
    try:
        while True:
            # 等待客户端发送消息
            data = await websocket.receive_text()
            print(f"收到聊天室消息: {data}")
            # 广播消息给所有已连接的客户端

            await broadcast_message(f"客户端 {websocket.client} 说: {data}")
        # 退出这个while 循环通常表示当前断开了或者出现了异常
        # 补充：这里指当前连接；每条消息处理完只会继续循环，不会马上执行 finally。
    except WebSocketDisconnect:
        print(f"客户端 {websocket.client} 断开聊天室连接")
    finally:
        # 连接可能在广播函数中已经被移除，所以这里需要检查是否还在列表中
        if websocket in chat_connections:
            chat_connections.remove(websocket)  # 删除登记
        print(f"清理完成，当前连接数：{len(chat_connections)}")

# ==================== 七、保留 SSE 与 WebSocket 对比表 ====================
"""
| 对比项 | SSE | WebSocket |
|---|---|---|
| **核心用途** | 服务端持续向客户端发送事件 | 客户端和服务端持续双向交流 |
| **通信方向** | 服务端 → 客户端 | 客户端 ↔ 服务端 |
| **使用的协议** | 始终通过 HTTP 传输 | 通常经 HTTP 握手，之后使用 WebSocket 协议 |
| **连接建立** | 浏览器发送 HTTP 请求，服务端返回持续输出的响应 | 常见 HTTP/1.1 方式下，通过 `101` 响应切换协议 |
| **客户端怎样发业务消息** | 另外发送 HTTP 请求，例如 `POST` | 可以直接通过同一条 WebSocket 连接发送 |
| **数据类型** | UTF-8 文本，可以在文本中放 JSON | 支持文本和二进制消息 |
| **消息格式** | 使用 `data:`、`event:` 等字段，空行分隔消息 | 使用 WebSocket 消息格式，不需要 `data:` 前缀 |
| **浏览器工具** | `EventSource` | `WebSocket` |
| **自动重连** | 原生 `EventSource` 默认支持 | 原生 `WebSocket` 不自带，需要自己实现 |
| **FastAPI 写法** | `@app.get()` + `StreamingResponse` | `@app.websocket()` + `accept()`、接收和发送 |
| **客户端主动关闭** | `source.close()` | `socket.close()` |
| **常见用途** | 生成回答、进度通知、实时状态推送 | 双向聊天、在线协作、实时游戏 |


"""
