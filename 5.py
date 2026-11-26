r"""
第 5 章：响应处理——代码整理与学习总结

运行方式（在当前项目目录执行）：
    .\.venv\Scripts\python.exe -X utf8 5.py
        只运行文件底部的 Python 实验，不会启动 HTTP 服务。
    .\.venv\Scripts\python.exe -m uvicorn 5:app --reload
        启动接口，浏览器打开 http://127.0.0.1:8000/docs 进行测试。

一、响应模型：服务端决定“哪些数据可以交给客户端”
    请求模型 NoteRequest：检查客户端提交什么。
    响应模型 NoteOut：检查服务端返回什么，并控制输出字段。
    两者分开，客户端不必提交服务端生成的浏览次数、内部备注等信息。

    普通字典或 ORM 对象 → 按 response_model 校验和过滤 → 序列化 → HTTP 响应。
    NoteOut 没有声明 id、internal_memo、created_at，因此它们不会出现在响应里。
    内部备注类似密码等敏感字段，真实接口应明确使用合适的输出模型。
    /notes/raw 和 /notes/json_response 故意返回完整数据，仅用来做对比。

    return NoteOut(**note_data)：先在函数内创建并校验模型，再交给 FastAPI。
    return note_data：交给 FastAPI 按 response_model 校验并生成响应。
    数据合法时，两种写法得到相同的 JSON

二、ORM 对象如何转成字典？
    ORM 对象是带属性的 Python 对象，不是字典；dict(obj) 通常不能直接转换它。
    obj.__dict__ 可能含有 SQLAlchemy 的 _sa_instance_state，不适合直接响应。
    NoteOut.model_validate(obj)：配置 from_attributes=True 后，从对象属性读值。
    再用 model_dump() 导出字典，只包含 NoteOut 中声明的字段。
    想读取全部已映射的列，可使用下面的 orm_to_column_dict()。
    它不会导出 ORM 内部状态或关联对象，也不会按 NoteOut 过滤敏感字段。
    查询结果中访问尚未加载的属性可能触发数据库查询，本例的属性都已赋值。

    本章只创建内存中的 ORM 对象，没有连接数据库或执行 INSERT。
    普通 mapped_column(default=...) 的列默认值通常在 INSERT 时生成，
    不是本例这种普通 ORM 构造方式一创建对象就自动填好。
    因此创建接口显式设置 view_cnt、internal_memo、created_at。

三、Python 字典、JSON 字符串与 jsonable_encoder
    Python 字典：{'title': '数学笔记'}，类型为 dict，可以按键取值。
    JSON 文本：'{"title": "数学笔记"}'，在 Python 中类型为 str。
    json.dumps(对象)：转换为 JSON 字符串；json.loads(字符串)：解析成 Python 数据。
    对 JSON 对象调用 loads 得到 dict；JSON 数组得到 list，JSON 字符串得到 str。
    dump/load 操作文件；dumps/loads 操作字符串。

    字典里有 datetime 时，默认 json.dumps() 无法直接处理它。
    jsonable_encoder() 会把 datetime 等值转为 JSON 兼容数据。
    输入本例字典时，整体仍是 dict，只是 created_at 变成 ISO 格式的 str。
    再调用 json.dumps() 才得到 JSON 文本。
    loads 不会自动把时间字符串还原为 datetime，可用 Pydantic 模型解析。
    Pydantic 的 model_dump() 导出 Python 字典；model_dump_json() 导出 JSON 字符串。
    model_dump(mode="json") 则直接导出 JSON 兼容字典。

    datetime.now：拿到可调用的方法对象；datetime.now()：现在调用，拿到时间值。
    Field(default_factory=datetime.now)：由 Pydantic 在需要默认值时调用它。
    此时是服务端创建模型对象时的时间，不是客户端设备的时间。
    Field(default=datetime.now())：定义模型时就取了一次时间作为默认值。

四、状态码与三类错误：看“问题发生在哪一步”
    200：普通成功响应。201：创建成功。204：成功但没有响应体。
    400：本例用来表示不合理的业务参数，如编号不能小于等于 0。
    404：目标不存在。422：请求参数不符合类型或必填字段等要求。
    500：服务端处理失败，包括返回的数据不符合响应模型。
    某些框架对 JSON 语法错误返回 400；FastAPI 默认通常返回 422。
    业务规则应由接口自己判断，并选择适合的状态码。

    status_code=201 配置正常成功响应；status.HTTP_201_CREATED 是具名常量。
    错误响应由 HTTPException 或异常处理器返回的响应对象决定状态码。
    响应体中的 {"code": 404} 只是数据，不会把 HTTP 状态码改成 404。

    1. 请求校验失败：RequestValidationError，默认 HTTP 422。
       loc 为 ('body', 'content') 表示请求体中缺少 content。
    2. 响应校验失败：ResponseValidationError，默认 HTTP 500。
       loc 为 ('response', 'content') 表示函数返回的数据缺少 content。
       /notes/broken 故意演示这种错误，客户端通常看到 Internal Server Error，
       具体原因需要查看服务端终端。本章没有为这种异常注册自定义处理器。
    3. 在函数中执行 NoteOut(**bad_data) 就失败：Pydantic ValidationError。
       这是函数内部创建对象时的错误，也会导致未处理的服务端 500。

    响应模型能过滤没有声明的 created_at，却不能替你生成必填的 content。
    “过滤额外字段”和“必填字段校验”都要满足，响应才能成功。
    datetime 也不是永远不能响应：FastAPI 可以将它序列化成字符串。

五、为什么接口写了 return note_orm，失败时却调用异常处理器？
    成功流程：请求 → 校验 NoteRequest → 调用 create_note() → 返回 ORM 对象
              → 按 NoteOut 校验和过滤 → 生成正常的 201 响应。
    缺少 content：请求 → 请求校验失败 → 抛出 RequestValidationError
                 → 对应处理器生成 422 响应。
    第二种情况下，create_note() 尚未执行，其中的 return 也不会执行。

    @app.exception_handler(...) 是注册“遇到某种异常，用哪个函数处理”的规则。
    处理器不按源码先后顺序挨个运行，而是根据异常类型选择。
    raise HTTPException(...) 会立即中断当前函数，交给对应处理器生成错误响应。
    注册 StarletteHTTPException 能同时处理 FastAPI 的 HTTPException 和路由 404。
    它不会自动处理 RequestValidationError 或 ResponseValidationError。
    HTTP 处理器保留 exc.headers，避免丢失异常附带的响应头。

六、自定义响应与默认 JSON 响应
    普通 return dict/list/str：默认生成 JSON 格式的 HTTP 响应。
    return "你好"：响应体是 JSON 字符串，含 JSON 的双引号。
    PlainTextResponse：纯文本，Content-Type 为 text/plain; charset=utf-8。
    HTMLResponse：HTML，Content-Type 为 text/html; charset=utf-8，浏览器会渲染。
    JSONResponse(content=兼容字典)：响应类负责把数据编码为 JSON 响应体。
    Response(content=文本或字节, media_type=...)：直接使用已经准备好的内容。
    media_type 只是声明格式，不会把普通文本变成合法 JSON。

    JSONResponse 接收已经 dumps 的字符串，会再次编码成 JSON 字符串，
    不会得到原来的 JSON 对象；下面的终端实验会演示两者的区别。
    直接 return Response/JSONResponse 时，FastAPI 原样使用该响应对象，
    不会再按 response_model 自动校验、过滤或转换；内容需由自己准备。
    response_class=... 后返回普通数据，则由 FastAPI 使用指定响应类生成响应。

七、Header 与 Cookie：区分“读取请求”和“设置响应”
    第 3 章的 Header(...)、Cookie(...)：读取客户端发来的请求头和 Cookie。
    本章 response.headers[...]、response.set_cookie(...)：设置发给客户端的内容。
    注入 response: Response 后返回普通字典，仍会执行响应模型校验和过滤，
    FastAPI 同时把临时 response 上设置的 Header/Cookie 加进最终响应。

    服务端发送 Set-Cookie → 浏览器保存 → 后续匹配的请求携带 Cookie 请求头。
    max_age=3600 表示有效期 3600 秒，即一小时。
    path="/"：匹配该主机下所有路径。
    path="/notes"：匹配 /notes 和 /notes/...，不匹配 /note 或 /notes2。
    Path 决定浏览器向哪些路径发送 Cookie，不是访问权限控制机制。
    同名 Cookie 的 Domain、Path 不同可以并存；修改 Path 不会删除旧的根路径值。
    所以以前设置过 path="/" 时，/note 仍可能收到旧 Cookie。
    Cookie 参数名必须与保存的名称一致：本例统一使用 last_tag。
    DELETE /notes/cookie 同时删除 /notes 和旧 / 路径下的 last_tag。
    删除 Cookie 的名称、Domain、Path 要与原值一致；本例均未指定 Domain。
    手动清理可在开发者工具 Application/应用 → Cookies 中进行，
    Network/网络中的 Cookie 明细主要用于查看，不是保存记录的管理界面。

八、exclude_unset 与额外响应文档
    response_model_exclude_unset=True：省略未显式提供、靠默认值补上的字段。
    未提供 view_cnt：普通响应补上 0；exclude_unset 响应省略它。
    显式提供 view_cnt=0：即使等于默认值，也仍然输出。
    它根据“有没有提供”判断，不是根据“是否等于默认值”判断。

    responses={404: {"model": ErrorOut, ...}}：在 /docs 中描述可能的额外响应。
    它不会自动抛出 404、设置实际状态码，也不会校验处理器直接返回的 JSONResponse。
    实际错误仍要使用 raise HTTPException 或异常处理器返回相应响应。
    修改了 422 响应格式的接口，也应在文档中声明相应的 ValidationErrorOut。

建议复习顺序：
    /notes/raw、/notes/filtered、/notes/orm：比较字段过滤。
    POST /notes/status_demo：合法请求 201；缺少 content 的请求 422。
    /notes/broken：故意缺少响应必填字段，得到 500。
    /notes/by-id/1、/notes/by-id/0、/notes/by-id/999、/notes/by-id/abc：200/400/404/422。
    /notes/text_default、/notes/text_custom、/notes/html_custom：比较内容和 Content-Type。
    /notes/response_with_headers：查看两个自定义响应头。
    /notes/cookie → /notes/read_cookie → /note：比较 Cookie 的路径范围。
    DELETE /notes/cookie：204、无响应体，并清理两种路径的 Cookie。
    /notes/default_fields、/notes/exclude_unset、/notes/explicit_default：比较默认字段。
"""

import json
from datetime import datetime
from enum import Enum
from typing import Any

from fastapi import Cookie, FastAPI, HTTPException, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import DateTime, Integer, String, inspect
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from starlette.exceptions import HTTPException as StarletteHTTPException


# 1. 数据模型：请求、响应和 ORM 各有职责。
class Tags(str, Enum):
    math = "Math"
    science = "Science"
    chinese = "Chinese"
    english = "English"
    biology = "Biology"
    geography = "Geography"


class NoteRequest(BaseModel):
    title: str
    content: str
    tag: Tags


class NoteOut(BaseModel):
    model_config = {
        "from_attributes": True,  # 支持从 ORM 对象属性读取值
    }

    title: str
    content: str
    view_cnt: int = 0
    tag: Tags



class ORMBase(DeclarativeBase):
    pass

# ORM模型
class NoteORM(ORMBase):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String)
    content: Mapped[str] = mapped_column(String)
    view_cnt: Mapped[int] = mapped_column(Integer, default=0)
    tag: Mapped[str] = mapped_column(String(50))
    internal_memo: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


def orm_to_column_dict(instance: NoteORM) -> dict[str, Any]:
    """导出已映射的列属性，不包含 SQLAlchemy 内部状态或关联对象。"""
    return {
        column.key: getattr(instance, column.key)
        for column in inspect(instance).mapper.column_attrs
    }


# 2. 共用样本：不连接数据库；接口中复制字典后再修改，避免污染其他实验。
note_orm = NoteORM(
    id=1,
    title="数学笔记",
    content="学习一元二次方程",
    view_cnt=10,
    tag=Tags.math.value,
    internal_memo="这是内部笔记，不会返回给客户端",
    created_at=datetime.now(),
)
note_data = orm_to_column_dict(note_orm)
COOKIE_NAME = "last_tag"
COOKIE_PATH = "/notes"
HTML_CONTENT = """<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>笔记详情</title></head>
<body><h1>数学笔记</h1><p>三角形的两边之和大于第三边。</p></body>
</html>"""


# 3. 注册应用和异常处理器：处理器统一错误响应，接口负责发现具体问题。
app = FastAPI(title="第 5 章：响应处理")


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content=jsonable_encoder({
            "success": False,
            "code": exc.status_code,
            "message": exc.detail,
            "path": request.url.path,
        }),
    )


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(
    request: Request, exc: RequestValidationError
):
    # 保留错误类型、位置和说明，便于定位；不回传完整请求输入。
    errors = [
        {"type": error["type"], "loc": error["loc"], "msg": error["msg"]}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=jsonable_encoder({
            "success": False,
            "code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "请求参数校验失败",
            "path": request.url.path,
            "errors": errors,
        }),
    )


# 4. 响应模型：比较字典、ORM 对象以及缺少必填字段的情况。
@app.get("/notes/raw", tags=["响应模型"])
async def get_note():
    # 仅作完整数据对比，包含内部备注；实际对外接口应控制输出字段。
    return note_data


@app.get("/notes/filtered", response_model=NoteOut, tags=["响应模型"])
async def get_note_out():
    return note_data
    # 可单独改为 return NoteOut(**note_data) 比较

@app.get("/notes/orm", response_model=NoteOut, tags=["响应模型"])
async def get_note_orm():
    # NoteOut 配置了 from_attributes=True，支持从 ORM 对象属性读取值，会自动解析ORM对象
    return note_orm


@app.get(
    "/notes/broken",
    response_model=NoteOut,
    tags=["响应模型"],
)
async def get_broken_note():
    bad_data = note_data.copy()
    bad_data.pop("content")
    return bad_data  # 故意触发 ResponseValidationError，客户端得到 500。


# 5. 创建成功的状态码；不保存到数据库，仅构造一个对象并响应。
@app.post(
    "/notes/status_demo",
    response_model=NoteOut,
    status_code=status.HTTP_201_CREATED,
    tags=["状态码与错误处理"],
)
async def create_note(note: NoteRequest):
    created_note = NoteORM(
        title=note.title,
        content=note.content,
        tag=note.tag.value,
        view_cnt=0,
        internal_memo="",
        created_at=datetime.now(),
    )
    return created_note


# 6. 响应类：普通返回值由 FastAPI 包装；直接返回响应对象则原样发送。
@app.get("/notes/json_response", response_class=JSONResponse, tags=["自定义响应"])
async def custom_json():
    # 包含全部字段：自己构造响应，自己负责编码和字段筛选。
    return JSONResponse(content=jsonable_encoder(note_data))


@app.get("/notes/text_default", tags=["自定义响应"])
async def text_default():
    return "笔记本服务运行正常"  # JSON 字符串，响应体中有双引号。


@app.get("/notes/text_custom", response_class=PlainTextResponse, tags=["自定义响应"])
async def text_custom():
    return "笔记本服务运行正常"  # 纯文本，没有 JSON 的双引号。


@app.get("/notes/html_custom", response_class=HTMLResponse, tags=["自定义响应"])
async def html_custom():
    return HTML_CONTENT


@app.get("/notes/response", response_class=HTMLResponse, tags=["自定义响应"])
async def custom_response():
    return Response(content=HTML_CONTENT, media_type="text/html")


@app.get("/notes/response_json", response_class=JSONResponse, tags=["自定义响应"])
async def custom_response_json():
    json_text = json.dumps(jsonable_encoder(note_data), ensure_ascii=False)
    return Response(content=json_text, media_type="application/json")


# 7. 注入临时 Response：设置 Header/Cookie，普通返回值仍按 NoteOut 处理。
@app.get("/notes/response_with_headers", response_model=NoteOut, tags=["Header 与 Cookie"])
async def response_with_headers(response: Response):
    response.headers["X-Note-Source"] = "memory"
    response.headers["X-API-Version"] = "1.0"
    return note_data


@app.get("/notes/cookie", response_model=NoteOut, tags=["Header 与 Cookie"])
async def response_with_cookie(response: Response):
    response.set_cookie(
        key=COOKIE_NAME,
        value=note_data["tag"],
        max_age=3600,
        path=COOKIE_PATH,  # /notes 及 /notes/...，不含 /note。
    )
    return note_data


@app.get("/notes/read_cookie", tags=["Header 与 Cookie"])
async def read_cookie(last_tag: str | None = Cookie(default=None)):
    if last_tag is None:
        return {"message": "没有找到 last_tag cookie"}
    return {"last_tag": last_tag}


@app.delete(
    "/notes/cookie",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    tags=["Header 与 Cookie"],
)
async def delete_cookie(response: Response):
    response.delete_cookie(key=COOKIE_NAME, path=COOKIE_PATH)
    response.delete_cookie(key=COOKIE_NAME, path="/")  # 清理以前实验留下的根路径值。
    response.status_code = status.HTTP_204_NO_CONTENT
    return response  # 204 不返回响应体。


# 8. 业务异常
@app.get(
    "/note",
    tags=["状态码与错误处理"],
)
async def get_cookie(last_tag: str | None = Cookie(default=None)):
    if last_tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="没有找到 last_tag cookie",
        )
    return {"last_tag": last_tag}


@app.get(
    "/notes/by-id/{note_id}",
    response_model=NoteOut,
    tags=["状态码与错误处理"],
)
async def get_note_by_id(note_id: int):
    if note_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="笔记编号必须大于 0",
        )
    if note_id != note_data["id"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="笔记不存在",
        )
    return note_data


# 9. 默认字段：未提供与显式提供默认值是两种不同情况。
@app.get("/notes/default_fields", response_model=NoteOut, tags=["默认字段"])
async def default_fields():
    data = note_data.copy()
    data.pop("view_cnt")
    return data  # 补上默认值 view_cnt=0。


@app.get(
    "/notes/exclude_unset",
    response_model=NoteOut,
    response_model_exclude_unset=True,
    tags=["默认字段"],
)
async def get_note_exclude_unset():
    data = note_data.copy()
    data.pop("view_cnt")
    return data  # 不输出未提供的 view_cnt。


@app.get(
    "/notes/explicit_default",
    response_model=NoteOut,
    response_model_exclude_unset=True,
    tags=["默认字段"],
)
async def get_note_explicit_default():
    data = note_data.copy()
    data["view_cnt"] = 0
    return data  # 明确提供了 0，因此仍然输出 view_cnt。


# 10. 独立的终端实验：导入应用时不执行，只在直接运行 5.py 时执行。
def demo_orm_conversion():
    print("\n【实验 1：ORM → Pydantic → 字典 / JSON】")
    print("ORM __dict__（包含内部状态）：", note_orm.__dict__)
    note = NoteOut.model_validate(note_orm)
    note_dict = note.model_dump()
    note_json = note.model_dump_json()
    print("响应模型字典：", note_dict, "类型：", type(note_dict).__name__)
    print("响应模型 JSON：", note_json, "类型：", type(note_json).__name__)
    print("全部映射列：", orm_to_column_dict(note_orm))


def demo_json_encoding():
    print("\n【实验 2：datetime 与 JSON 编码】")
    data = {"title": "数学笔记", "created_at": datetime.now()}
    print("原始 created_at 类型：", type(data["created_at"]).__name__)
    try:
        json.dumps(data, ensure_ascii=False)
    except TypeError as exc:
        print("直接 dumps 的预期错误：", exc)
    encoded = jsonable_encoder(data)
    text = json.dumps(encoded, ensure_ascii=False)
    restored = json.loads(text)
    print("encoder 后：", encoded)
    print("encoder 的整体类型：", type(encoded).__name__)
    print("encoder 后 created_at 类型：", type(encoded["created_at"]).__name__)
    print("dumps 后类型：", type(text).__name__, "内容：", text)
    print("loads 后类型：", type(restored).__name__)
    print("loads 后 created_at 仍是：", type(restored["created_at"]).__name__)


def demo_unset_fields():
    print("\n【实验 3：未提供字段 vs 显式提供默认值】")
    data = {"title": "数学笔记", "content": "学习一元二次方程", "tag": "Math"}
    for label, values in (
        ("未提供 view_cnt", data),
        ("显式提供 view_cnt=0", {**data, "view_cnt": 0}),
    ):
        note = NoteOut.model_validate(values)
        print(label)
        print("普通导出：", note.model_dump(mode="json"))
        print("exclude_unset：", note.model_dump(mode="json", exclude_unset=True))
        print("显式提供的字段：", sorted(note.model_fields_set))


def demo_response_content():
    print("\n【实验 4：JSONResponse 与 JSON 字符串】")
    data = {"title": "数学笔记"}
    text = json.dumps(data, ensure_ascii=False)
    cases = (
        ("字典 → JSONResponse", JSONResponse(content=data)),
        ("JSON 文本 → Response", Response(content=text, media_type="application/json")),
        ("JSON 文本 → JSONResponse（再次编码）", JSONResponse(content=text)),
    )
    for label, response in cases:
        body = response.body.decode("utf-8")
        print(label, "响应体：", body, "解析后类型：", type(json.loads(body)).__name__)


def main():
    demo_orm_conversion()
    demo_json_encoding()
    demo_unset_fields()
    demo_response_content()


if __name__ == "__main__":
    main()
