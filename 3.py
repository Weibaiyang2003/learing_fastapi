r"""第 3 章：路由与请求参数。

运行：uvicorn 3:app --reload
打开 http://127.0.0.1:8000/docs，可查看参数来源、校验规则并发送请求。

一、参数从哪里来
- Path：写在 URL 路径中，如 /notes/7 的 note_id。路径中声明了同名参数，
  FastAPI 就从路径取值；缺少这段路径时，通常匹配不到该路由。
- Query：写在 ? 后面，如 ?skip=0&limit=10。简单类型的参数如果不在
  路径中，通常作为查询参数。带默认值时，请求时可以不传。
- Body：请求正文，如 POST /notes/ 的 JSON。Pydantic 模型参数会从
  请求体读取；Body() 可明确声明请求体参数（特别是对单一标量值）并附加说明或校验规则。
- Header：请求头，如 X-Note-Client。Cookie：Cookie 请求头中的键值，
  如 Cookie: theme=dark。二者要分别用 Header()、Cookie() 声明。

二、类型、必填与校验
URL 中的数据原本是文本，FastAPI 根据 int、bool、UUID、datetime 等
类型注解解析和校验。Path(..., gt=0) 表示必填且大于 0；
Query(10, ge=1, le=10) 表示默认 10，范围为 1～10。
Field(...) 用在 Pydantic 模型字段上。校验失败通常返回 422；
错误的loc会指出 path、query 或 body 中的具体位置。

三、一个请求体与多个函数参数
create_note 只有一个模型参数，JSON 直接写 title、content。
update_note_tags 有 note 和 tags 两个请求体参数，仍然只有一份 JSON，
但需要使用参数名作为外层键，例如：
{"note": {"title": "学习", "content": "FastAPI"}, "tags": ["Python"]}
若要让 int 等单个标量值来自请求体而非查询参数，可显式使用 Body()。

四、预设值与参数模型
NoteCategory 枚举限制路径中的分类只能是 study、work 或 life，输入其他
值会得到 422；/docs 会列出可选值。
NoteFilterParams 把一组查询参数放在同一个模型里；NoteHeaders 和
NoteCookies 分别把一组请求头、Cookie 放在模型里。模型定义字段和校验，
接口上的 Query()、Header()、Cookie() 则指定从请求的哪个位置取值。

五、额外数据类型
UUID 和 datetime 分别演示路径及查询参数的解析。NoteExtraTypesRequest
演示请求体里的 Decimal（十进制数）、bytes（字节串）和 frozenset
（不可变且不重复的集合）。JSON 没有这些 Python 类型，请求中使用
字符串或数组；示例响应显式转成字符串、字符串和排序后的数组。
这些接口只回显、转换输入，并不查询或保存笔记。
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Body, Cookie, FastAPI, Header, Path, Query
from pydantic import BaseModel, Field

app = FastAPI()


# 1. 基础路径与查询参数：沿用学习路线的 items 示例。
# /items/7?skip=0&limit=10 中，item_id 来自路径，其余两个值来自查询。
@app.get("/items/{item_id}")
async def read_item(item_id: int, skip: int = 0, limit: int = 10):
    return {"item_id": item_id, "skip": skip, "limit": limit}


# 2. 参数校验：Path 和 Query 可以声明默认值、描述和范围。
@app.get("/notes/{note_id}")
async def read_note(
    note_id: int = Path(..., gt=0, description="笔记编号"),
    skip: int = Query(0, ge=0, description="笔记跳过的数量"),
    limit: int = Query(10, ge=1, le=10, description="笔记返回的数量"),
):
    return {"note_id": note_id, "skip": skip, "limit": limit}


class NoteRequest(BaseModel):
    title: str = Field(..., description="笔记标题", min_length=1, max_length=100)
    content: str = Field(..., description="笔记内容", min_length=1)


# 3. 单个模型参数：JSON 中直接填写 title 和 content。
@app.post("/notes/")
async def create_note(note: NoteRequest):
    return {"title": note.title, "content": note.content, "msg": "笔记创建成功"}


# 4. 路径、请求体和查询参数同时使用。
# 必填的 note 放在带默认值的 note_id、notify 之前，是 Python 语法要求。
@app.put("/notes/{note_id}")
async def update_note(
    note: NoteRequest,
    note_id: int = Path(..., gt=0, description="笔记编号"),
    notify: bool = Query(False, description="是否发送通知"),
):
    return {
        "note_id": note_id,
        "title": note.title,
        "content": note.content,
        "notify": notify,
        "msg": "笔记更新成功",
    }


# 5. 多个请求体参数：note 和 tags 是同一份 JSON 的两个外层键。
@app.put("/notes/{note_id}/tags")
async def update_note_tags(
    note: NoteRequest,
    note_id: int = Path(..., gt=0, description="笔记编号"),
    tags: list[str] = Body(..., description="笔记标签列表"),
):
    return {
        "note_id": note_id,
        "title": note.title,
        "content": note.content,
        "tags": tags,
        "msg": "笔记标签更新成功",
    }


# 6. 请求头与 Cookie：X-Note-Client 和 Cookie: theme=dark。
@app.get("/request-info")
async def request_info(
    x_note_client: str | None = Header(
        default=None, alias="X-Note-Client", min_length=3
    ),
    theme: str | None = Cookie(default=None, min_length=3),
):
    return {"x_note_client": x_note_client, "theme": theme}


# 7. 额外数据类型：UUID 来自路径，必填的 datetime 来自查询。
# JSON 没有对应的原生类型，响应里会将二者表示为字符串。
@app.get("/notes/by-uuid/{note_uuid}")
def inspect_note_reference(
    note_uuid: UUID = Path(..., description="笔记的UUID"),
    before: datetime = Query(..., description="查询笔记的时间点"),
):
    return {"note_uuid": note_uuid, "before": before}


# 8. Enum：路径参数只能从预设分类中选择。
class NoteCategory(str, Enum):
    study = "study"
    work = "work"
    life = "life"


@app.get("/notes/category/{category}")
def inspect_note_category(category: NoteCategory):
    return {"category": category.value}


# 9. 查询参数模型：相关的筛选条件集中声明。
# 示例：/notes/search/filters?keyword=api&skip=0&limit=5&category=study
class NoteFilterParams(BaseModel):
    keyword: str | None = Field(default=None, min_length=2, max_length=50)
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=50)
    category: NoteCategory | None = None


@app.get("/notes/search/filters")
def inspect_note_filters(filters: Annotated[NoteFilterParams, Query()]):
    return filters


# 10. Header 参数模型：字段名中的下划线对应请求头中的连字符。
# curl.exe -H "X-Note-Client: learner" -H "X-Trace-Id: demo" \
#   http://127.0.0.1:8000/request-info/headers
class NoteHeaders(BaseModel):
    x_note_client: str | None = Field(default=None, min_length=3)
    x_trace_id: str | None = None


@app.get("/request-info/headers")
def inspect_note_headers(headers: Annotated[NoteHeaders, Header()]):
    return headers


# 11. Cookie 参数模型：浏览器的 /docs 不一定能发送填入的 Cookie，可用 curl。
# curl.exe -b "theme=dark; reader=alice" \
#   http://127.0.0.1:8000/request-info/cookies
class NoteCookies(BaseModel):
    theme: Literal["light", "dark"] | None = None
    reader: str | None = None


@app.get("/request-info/cookies")
def inspect_note_cookies(cookies: Annotated[NoteCookies, Cookie()]):
    return cookies


# 12. Decimal、bytes、frozenset：通过 JSON 请求体体验解析与校验。
# {"score": "0.125", "preview": "hello", "tags": ["api", "api", "study"]}
class NoteExtraTypesRequest(BaseModel):
    score: Decimal = Field(..., ge=0, le=1, description="0 到 1 之间的评分")
    preview: bytes = Field(..., description="JSON 字符串转换成 UTF-8 字节")
    tags: frozenset[str] = Field(..., description="去重后的笔记标签")


@app.post("/notes/extra-types")
def inspect_note_extra_types(payload: NoteExtraTypesRequest):
    return {
        "score": str(payload.score),  # 用字符串保留 Decimal 的十进制形式
        "preview": payload.preview.decode("utf-8"),
        "tags": sorted(payload.tags),  # frozenset 无序；排序便于观察
        "python_types": {
            "score": type(payload.score).__name__,
            "preview": type(payload.preview).__name__,
            "tags": type(payload.tags).__name__,
        },
    }
