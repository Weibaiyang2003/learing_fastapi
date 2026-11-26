r"""
第十四章：OpenAPI 与接口文档定制——整理与复习

一、运行与检查入口
    激活项目 .venv，在根目录运行：python -m uvicorn 14:app --reload
    Swagger UI：http://127.0.0.1:8000/docs
    ReDoc：http://127.0.0.1:8000/redoc
    OpenAPI 描述：http://127.0.0.1:8000/openapi.json
    当前仍使用默认文档地址；地址修改/关闭已讲解，未写入当前应用配置。
    GET /notes：返回两篇模拟笔记；GET /users：返回两个模拟用户。
    GET /notes/1、/notes/2：200；/notes/999：404；/notes/abc：422。
    GET /users/old：文档标记弃用，但仍可请求并返回 200。


二、本章阅读顺序
    先读原始笔记，再看应用元数据、模型/模拟数据、四条接口、全局 OpenAPI 定制及原流程图。
    第五章响应模型/异常处理解释“实际怎样返回”，本章补齐“怎样把行为描述准确”。
    保留默认 HTTPException 的 detail 错误格式
    404 用 ErrorResponse 声明；422 仍使用框架自动生成的默认校验错误描述和响应。
    实际采用保存原 app.openapi 的包装方式；get_openapi 的直接调用方式仅作原理对照。

三、复习问答：30 题，每题先给结论，再解释依据

（一）接口、描述和页面：01～05

01. OpenAPI、/openapi.json 和 /docs 分别是什么？改其中一个等于改了接口吗？
    考点：规范、描述数据、展示页面与业务行为的层次。
    答：OpenAPI 是描述接口的规范；/openapi.json 提供符合规范的描述数据；/docs 是读取
    描述并提供交互测试的 Swagger UI 页面。修改说明文字不会自动修改业务判断，
    但改变参数类型、response_model 等配置可以同时影响运行行为和生成的描述。

02. Swagger UI 点 Execute 后得到的结果，是读取文档示例还是执行了接口？
    考点：静态描述与真实调用。
    答：Execute 发起实际 HTTP 请求；下方 Server response 展示实际响应。
    文档中的 Example Value/Schema 是示例或结构说明，不能当成接口已经执行成功的证据。

03. 应用 description、接口 description、response_description 分别介绍谁？
    考点：同类配置的作用范围。
    答：FastAPI(...) 的 description 介绍整个 API；装饰器 description 或函数 docstring
    介绍单个接口；response_description 解释该接口的正常响应。看参数位于哪一层，
    再判断它应显示在文档首页、接口说明还是成功响应描述中。

04. version='1.0.0' 是 FastAPI 的版本吗？会自动生成 /v1/notes 吗？
    考点：应用版本标签与路由地址。
    答：它是这个 API 自己的版本信息，不是 FastAPI 包版本、OpenAPI 规范版本或 Python 版本。
    它不会自动给路由增加 /v1；URL 版本前缀需要另外定义。

05. docs_url=None 与 openapi_url=None 会关闭什么？/notes 还能访问吗？
    考点：文档配置的实际边界。
    答：前者关闭 Swagger UI 页面，但可保留描述数据和 ReDoc；后者关闭描述数据入口，
    FastAPI 自带的 Swagger UI/ReDoc 页面也不再提供。业务接口不会因此自动停止，
    所以隐藏文档不能替代第九章的认证和权限检查。当前代码没有设置这两个参数。

（二）文档配置与展示：06～10

06. tags=['笔记管理'] 与 openapi_tags 中的 name 有什么关系？
    考点：接口归组与分组元数据。
    答：tags 把接口归到相应标签；openapi_tags 为同名标签补充说明，并指定这些标签的顺序。
    标签名称不一致时，说明不会对应到预期分组。修改标签不会自动修改路径或新增权限。

07. summary 和 docstring 如何分工？为什么普通 # 注释没显示到文档中？
    考点：Python 注释与函数文档字符串。
    答：summary 是简短摘要；函数开头的字符串可被 FastAPI 读取为接口详细说明，并支持
    Markdown。普通 # 注释不会被自动当作接口描述。写了文字还要保证它与实际代码一致。

08. 同时填写非空 description 和函数 docstring，文档会自动把它们拼起来吗？
    考点：接口描述来源的优先级。
    答：不会。显式填写的非空 description 优先；没有有效的显式描述时才从 docstring 取得。
    长说明可集中写 docstring，避免在两个地方维护不同版本的接口行为。

09. response_description='返回404' 能使成功响应变成 404 吗？
    考点：文字说明、响应数据与状态码。
    答：不能，它只是描述文字。正常状态码由 status_code 等实际响应配置决定；
    错误由 HTTPException 或响应对象等实际控制流产生。文字写成 404 而代码返回 200，
    只是文档与行为不一致，不是实现了错误处理。

10. deprecated=True 后旧接口会自动拒绝请求或在某天删除吗？
    考点：弃用声明与接口移除。
    答：不会。它标记“不建议新调用方继续使用”，不自带停止服务或定时删除功能。
    当前 /users/old 仍返回 200。何时移除需要结合调用方迁移计划决定，不能把这个标记
    理解为客户端已经完成迁移，也不能理解为框架安排了删除时间。

（三）成功、错误与模型：11～15

11. response_model=NoteResponse 和 responses 中的 model=ErrorResponse 都会自动校验返回吗？
    考点：运行时响应处理与额外响应文档。
    答：普通 return 的成功结果经过 response_model 校验、过滤、序列化；responses 中的
    model 用于生成额外响应结构说明，不自动把错误数据套进这个模型。
    当前 HTTPException 由默认处理器生成响应，404 声明要与实际 detail 格式一致。

12. 只写 responses={404: ...}，/notes/999 就会返回 404 吗？
    考点：声明不等于实现。
    答：不会。当前先用 demo_notes.get 查找，结果为 None 才 raise HTTPException(404)。
    删除这个分支可能让实际结果改变，而描述中仍保留 404；判断是否实现要看请求结果与代码路径。

13. /notes/1、/notes/999、/notes/abc 在哪一步分开？
    考点：参数校验、业务判断和正常响应。
    答：1 先解析为整数，查到数据并返回 200；999 解析成功，但查询为空，业务代码触发 404；
    abc 在参数解析时失败，得到默认 422，函数体尚未执行。422 不是“查不到这篇笔记”。

14. 第五章统一错误用 message 等字段，为什么这里 ErrorResponse 却是 detail？
    考点：处理器注册在具体应用上。
    答：当前 14.py 没有注册第五章的统一错误处理器，默认 HTTPException 响应是 detail。
    仅复制 ErrorResponse 的字段不会改变实际处理器。如果以后接入统一处理器，
    应一起更新错误模型、responses 和验证结果；当前没有导入或启动第五章应用。

15. ErrorResponse(detail: str) 能直接用于当前的 422 描述吗？
    考点：同名字段不等于同一种结构。
    答：不能直接套用。默认 404 的 detail 是字符串；默认 422 的 detail 是错误列表，
    包含位置、类型、消息等信息。当前保留框架自动生成的 422 描述，未把它覆盖为字符串模型。

（四）get_openapi 与生成方法：16～20

16. get_openapi(...) 输入什么、返回什么？会执行 list_notes 或访问数据库吗？
    考点：读取定义生成描述，与执行业务的区别。
    答：输入标题、版本、路由、分组等信息，读取路由及模型定义，返回 OpenAPI 描述字典。
    它不会为了生成笔记接口描述而调用 list_notes/read_note，也不会替这些函数执行数据库查询。
    后续由描述数据入口把字典作为 JSON 响应发送。

17. get_openapi(...) 与框架原来的 app.openapi() 相同吗？
    考点：工具函数与应用入口的职责。
    答：前者负责根据显式输入生成描述；后者读取应用自己的配置，复用有效缓存或调用前者
    生成后保存。使用原方法还能保留应用已有的元数据与默认生成机制，不必手工逐项重传。

18. app.openapi、app.openapi()、app.openapi_schema 应怎样区分？
    考点：可调用对象、调用结果与缓存位置。
    答：第一个是当前生成方法；第二个是调用它取得描述字典；第三个用于保存生成结果。
    当前 custom_openapi 替换了第一个；default_openapi 保存原方法，仍通过原机制使用缓存。

19. 为什么 default_openapi = app.openapi 没有括号？加括号会怎样？
    考点：保存方法与提前取得数据。
    答：无括号保存可调用的原方法；有括号会立即生成/取得描述字典。
    若把后者仍命名 default_openapi 并写 default_openapi()，就会把字典当函数调用而报错。
    本章保存的是方法，不是描述内容的独立副本。

20. custom_openapi 中改用 schema = app.openapi() 为什么会递归？
    考点：替换方法后的名字查找。
    答：执行 app.openapi = custom_openapi 后，该属性已经指向新函数。新函数再通过
    app.openapi() 调用的就是自己，反复进入直到报错。当前通过提前保存的 default_openapi()
    进入原方法，避免这个循环；这里定义普通 def 即可，不需要为字典处理使用 async def。

（五）扩展、缓存与修改时机：21～25

21. openapi_extra 和全局 custom_openapi 分别修改哪里？
    考点：Operation 与整份描述的范围。
    答：当前 openapi_extra 把 x-learning-chapter 放到单篇笔记 GET 的描述中；
    custom_openapi 把 x-project 放到整份描述的 info 中。接口分组、额外响应等已有配置
    应优先用专用参数，低层扩展用于补充确有需要的信息。

22. 为什么自定义扩展叫 x-learning-chapter？原来的 x-learning=chapter 是语法错误吗？
    考点：扩展命名与名称一致性。
    答：OpenAPI 自定义扩展使用 x- 前缀；后面的名称由约定决定。包含等号不等于 Python
    字符串或这种扩展键自动非法，但与约定的字段名不一致，按另一名字搜索或读取就找不到。
    当前统一为 x-learning-chapter；字段不会因为名字含 chapter 就自动产生业务逻辑。

23. 添加 x-project 后，为什么 /notes/1 的响应里没有这个字段？
    考点：描述数据与业务响应的区别。
    答：它放在 OpenAPI 描述的 info 中，只有读取描述时会看到；业务响应仍由 return 和
    response_model 等决定。Swagger UI 是否显示某种扩展由展示工具决定，优先去 JSON 验证。

24. 连续打开两次 /openapi.json，custom_openapi 和 get_openapi 都一定执行两次吗？
    考点：包装函数执行与真正重新生成的区别。
    答：两次请求都会调用当前 custom_openapi；原方法有有效缓存时可直接返回，
    不一定两次都调用 get_openapi。x-project 的赋值仍会再次执行，赋同一个值不会重复追加字段。
    当前复用了原方法的缓存机制，没有自己写第二套缓存管理。

25. schema = default_openapi() 取得的是独立副本吗？修改元数据后只刷新页面一定更新吗？
    考点：字典引用、缓存与失效。
    答：有效缓存命中时返回的是缓存字典本身，修改 schema 会修改同一份缓存对象。
    在进程内修改 app.title 等元数据后，仅刷新页面不保证重建描述；需要适当清空
    app.openapi_schema = None 再生成，或重新启动。当前 --reload 保存文件后会重启服务。

（六）排错与取舍：26～30

26. 声明 NoteResponse 有 id/title，但成功分支漏返回 title，会得到文档中的 404 吗？
    考点：成功响应校验错误与业务错误。
    答：不会。请求可能查到了数据，但返回结果不满足成功模型，属于响应校验错误，
    默认表现为服务端 500；不会自动改走 ErrorResponse 或“笔记不存在”的分支。
    应修正返回的数据，而不是通过添加一条错误描述掩盖实现问题。

27. 直接返回 JSONResponse 后，response_model 会自动过滤它的额外字段吗？
    考点：第五章直接响应对象的处理路径。
    答：不会。直接响应对象绕过普通返回值的模型处理，应自行保证状态、内容与文档一致。
    当前成功分支返回普通字典，404 使用 HTTPException；没有新增 JSONResponse 业务分支。

28. 文档说查不到笔记返回 404，/notes/999 实际却是 200，应先检查哪里？
    考点：按现象定位描述还是实现问题。
    答：先确认请求确实发给当前章节服务，再看查询结果与 raise 分支是否执行；
    若返回正确而文档缺少 404，再补 responses。文档的 Example Value 不是实际执行结果，
    修改 description 也不会修复漏掉的业务判断。

29. 改 tags、deprecated、文档 URL、自定义扩展，哪些能当作登录权限控制？
    考点：元数据与安全机制的区别。
    答：都不能。它们分别控制描述、标记或文档入口，不能替代身份校验和权限判断。
    需要第九章那样在请求执行路径中检查凭证。当前四条学习接口没有新增登录认证。

30. 本章是否已经把所有讲过的方案都写进当前代码？怎样做一次有效验收？
    考点：区分讲解、实现和验证。
    答：没有。文档地址修改/关闭和直接 get_openapi 方案已讲解，当前仍用默认地址与
    原方法包装方案；未自定义 422 格式。验收既检查描述里的分组、模型、扩展、弃用标记，
    也请求 200/404/422 分支，确认业务结果与声明相符，不只看文档能否打开。

四、集中复习实验
    A. 比较 /docs 和 /openapi.json 中的标题、分组、摘要及响应结构。
    B. 请求 /notes/1、/notes/999、/notes/abc，解释各自在哪一阶段决定状态码。
    C. 请求 /users/old，验证弃用标记没有停止服务。
    D. 在描述中搜索 x-learning-chapter 与 x-project，分别定位接口级和项目级扩展。
    E. 遮住答案解释 get_openapi / app.openapi / default_openapi / app.openapi_schema 的关系。
    异常与缓存等分支由备份目录中的隔离验证检查，不向当前应用添加故障路由。

"""

from typing import Any
from typing import Annotated
from fastapi import Depends
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


# ==================== 1. 原始学习笔记 ====================

"""
- 应用级的 description 介绍整个系统；
- 装饰器中的 description 或函数 docstring 介绍某一个接口：应该怎么调用和，有哪些行为
- 装饰器中的summary：这个接口是做什么的
response_description: 接口成功响应会返回什么
- 定义应用服务中的title，version，description是描述整个应用
openapi_tags:给分组添加说明，设置这些分组的展示顺序，其中的name字段值要和接口上的tags的标签一致
- 接口中的参数deprecated为true时，表示这个是即将废弃的接口，随时移除，不建议调用
- openapi_extra:给某一个接口补充描述信息
"""

# deprecated 标记不会自动删除接口或安排移除时间；实际下线需另行决定。

# ==================== 2. 应用元数据与分组说明 ====================

app = FastAPI(
    title="第十四章: 接口文档定制",
    version="1.0.0",
    description="用于学习FastAPI的笔记与用户接口。",
    #   为已有分组添加说明，并指定这些分组的展示顺序。
    openapi_tags=[
        {"name": "笔记管理", "description": "查看笔记列表和单篇笔记。"},
        {"name": "用户管理", "description": "查看模拟用户信息"},
    ],
)


# ==================== 3. 模型与内存模拟数据 ====================

class NoteResponse(BaseModel):
    """ 成功时返回的笔记结构 """
    id: int
    title: str


class ErrorResponse(BaseModel):
    """描述默认 HTTPException 的字符串 detail，当前用于 404 文档。"""
    detail: str


# 进程中的模拟数据

demo_notes = {
    1: {"id": 1, "title": "学习接口文档"},
    2: {"id": 2, "title": "理解OpenAPI"},
}


# ==================== 4. 接口文档：列表、弃用、响应模型与扩展 ====================

@app.get("/notes", tags=["笔记管理"], summary="获取笔记列表")
async def list_notes() -> list[dict[str, str | int]]:
    """ 返回模拟笔记列表,观察接口在文档中的分组 """

    return [
        {"id": 1, "title": "学习接口文档"},
        {"id": 2, "title": "理解OpenAPI"},
    ]

@app.get("/users/old", tags=["用户管理"], summary="获取用户列表", deprecated=True)
async def get_user() -> dict[str, str]:
    """ 已经要废弃的旧接口，不建议使用   
    用 deprecated=True 标记旧接口，这个接口目前仍然存在，但不建议新的调用方继续使用，后续可能移除
    """
    return {"message": "旧接口不建议用"}

def get_notes()->dict:
    """ 提供正常请求使用的笔记数据 """
    return demo_notes

@app.get(
    "/notes/{note_id}",
    tags=["笔记管理"],
    summary="获取单篇笔记",
    response_description="成功返回包含笔记编号和标题的模拟笔记对象",
    response_model=NoteResponse,
    responses={
        404: {"model": ErrorResponse, "description": "指定编号的笔记不存在"},
    },
    openapi_extra={"x-learning-chapter": 14},
)
async def read_note(note_id: int,notes:Annotated[dict,Depends(get_notes)]) -> dict[str, str | int]:
    """
    根据编号查询内存中的模拟笔记，不连接数据库。

    **调用方式**

    - 使用 GET 请求。
    - 将笔记编号放在路径中，例如 `/notes/2`。

    **当前行为**

    - 根据整数编号查询内存中的模拟笔记。
    - 编号存在时返回对应的笔记。
    - 编号不存在时返回404 not found。
    """
    note = notes.get(note_id)

    if note is None:
        raise HTTPException(status_code=404, detail="笔记不存在")
    return note



@app.get("/users", tags=["用户管理"], summary="获取用户列表")
async def list_users() -> list[dict[str, str]]:
    """返回模拟用户列表，观察另一个文档分组。"""
    return [
        {"username": "小明"},
        {"username": "小红"},
    ]

# ==================== 5. 全局 OpenAPI 定制：复用原生成方法和缓存 ====================

# 2. 自定义app.openapi(): 修改整份接口描述
# 给整个项目增加统一信息，就可以调整生成 OpenAPI 描述的过程。

# 先保存框架原来的生成方法
default_openapi = app.openapi

def custom_openapi() -> dict[str, Any]:
    """取得原有接口描述，再补充项目级信息。"""

    # 原方法负责生成描述和管理缓存。
    # 需要重新生成时，原方法内部调用 get_openapi；这里无需再显式导入或重复调用。
    schema = default_openapi()

    # 添加属于整个 API 的扩展信息。
    schema["info"]["x-project"] = "fastapi-learning"

    return schema

# 后续读取 OpenAPI 时，调用我们的函数。
app.openapi = custom_openapi


# ==================== 6. 原始 OpenAPI 调用流程图 ====================
"""
保存原来的 app.openapi
        ↓
定义自己的 custom_openapi
        ↓
将 app.openapi 指向新函数
        ↓
访问 /openapi.json
        ↓
新函数调用原方法 → 补充信息 → 返回描述,框架把字典作为 JSON 响应发送出去

"""
