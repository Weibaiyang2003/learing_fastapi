r"""第 1 章：FastAPI 入门与环境。

在项目目录的终端中运行：
    python -m venv .venv     ---- 创建虚拟环境
    .venv\Scripts\activate.bat ---- 激活虚拟环境
    pip install fastapi uvicorn ---- 安装依赖
    set APP_MODE=dev ---- 设置环境变量
    uvicorn 1:app --reload  ---- 启动服务，这里的1表示 1.py

访问 http://127.0.0.1:8000/ 和 http://127.0.0.1:8000/docs。
HTTP 请求由方法和路径定位接口；响应包含状态码、Header 和正文。
可以用 curl.exe -i http://127.0.0.1:8000/ 查看 200、Content-Type 和 JSON。
GET /unknown 会得到404；POST/会得到405，因为根路径只注册了GET。
Uvicorn 是监听服务器地址的端口的 ASGI 服务器；下面的app是处理请求http请求的 FastAPI 应用，
具体来说根据服务器发来的请求路径，寻找对应的路由处理函数，最后完成json响应。
ASGI 支持异步通信；传统 WSGI 主要处理同步 HTTP 请求。
ASGI 是 服务器与 Python 应用之间的接口约定。它规定：服务器用什么形式把请求交给应用，应用又怎样把响应交还给服务器。
.venv 隔离依赖，APP_MODE 是传给程序的环境变量，两者用途不同。
"""

import os

from fastapi import FastAPI

app = FastAPI()


# GET /：路径为 /，成功时默认返回 200 和 JSON 响应。
@app.get("/")
def root():
    return {
        "message": "Hello World",
        "mode": os.getenv("APP_MODE", "unset"),
    }


# 同一个路径可以根据请求方法执行不同的处理函数。
@app.get("/methods")
def get_example():
    return {"method": "GET"}


@app.post("/methods")
def post_example():
    return {"method": "POST"}


@app.put("/methods")
def put_example():
    return {"method": "PUT"}


@app.delete("/methods")
def delete_example():
    return {"method": "DELETE"}
