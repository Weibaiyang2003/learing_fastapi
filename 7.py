r"""
第七章：依赖注入——复习总结与可运行实验
====================================

启动）：
     uvicorn 7:app --reload

文档：
    http://127.0.0.1:8000/docs

当前配置：
    所有业务接口都有全局口令检查，请在 x-study-key 请求头中填写 study。
    缺少或错误口令返回 403；/docs 和 /openapi.json 不受这个依赖保护。
    这是学习用的固定口令检查，正式登录认证留到第九章学习。

一、什么是依赖注入，为什么需要它？
    接口声明“我需要什么”，FastAPI 负责调用依赖并把结果交给接口。
    例如多个接口都需要分页数据，可以共同依赖 common_params。
    相比在每个接口里分别写参数提取和校验规则，这样更方便复用和维护。
    Depends 也能用于资源管理、条件检查，不仅仅是公共参数。

二、Depends 的基本写法
    commons: dict = Depends(common_params)
    dict 描述参数类型；Depends 告诉 FastAPI 这个值由哪个依赖提供。
    common_params 后面不加 ()：传入的是函数，处理请求时才由框架调用。
    接口参数可以叫 commons、params 等，不必与依赖函数同名。
    FastAPI 会解析并校验依赖声明的请求参数，再调用依赖。
    有参数校验错误时，接口函数不会执行；不能因此推断所有其他依赖都没执行。
    例如当前全局口令检查可能已先执行成功，随后分页参数才校验失败。

三、依赖嵌套
    /search 需要 search_param，search_param 又需要 common_params。
    先取得分页结果，再执行搜索参数逻辑，最后执行搜索接口。
    依赖返回的字典不会因为放进另一个字典就失去原本的数据结构。

四、类作为依赖
    commons: PagesParams = Depends(PagesParams)
    FastAPI 根据 __init__ 的声明提取、校验参数，然后创建实例。
    commons 是 PagesParams 对象，用 commons.skip、commons.limit 访问属性。
    普通函数依赖在本例返回字典，使用 commons["skip"] 访问，两者要区分。

五、yield 依赖：准备资源 → 提供资源 → 清理资源
    get_db 先创建 FakeDB，通过 yield 把对象交给接口使用。
    yield 不等于 return：依赖暂停后，FastAPI 会在收尾阶段恢复它。
    try/finally 让正常请求和接口抛出异常的请求都执行清理逻辑。
    当前环境默认的请求作用域在响应发送后执行清理，不应理解成
    “接口 return 的下一行立刻关闭”；其他 scope 的具体时机可在进阶时了解。
    接口里读取 db.closed 时还是 False，稍后终端打印关闭日志并置为 True。
    FakeDB 只是模拟对象，没有真正连接数据库或保存笔记。
    真正的数据库会话在第八章学习，会话和物理连接也不是同一个概念。

六、依赖也能做检查
    raise HTTPException(...) 会中断当前处理，FastAPI 返回对应的错误响应。
    依赖只 return False 不会自动阻止接口执行。
    检查通过可以不写 return，此时默认返回 None。
    装饰器写法：@app.get("/路径", dependencies=[Depends(verify_access)])
    用于要求执行检查、但接口不需要接收返回值的情况。
    即使这个依赖有返回值，装饰器写法也不会把值传给接口参数。

七、全局依赖
    app = FastAPI(dependencies=[Depends(verify_access)])
    让注册在这个 app 上的业务路径操作统一使用检查。
    每次处理这些接口的请求都要检查，不是启动时检查一次。
    全局依赖和接口自己的分页、搜索等依赖可以共同工作。
    当前文件使用全局依赖，因此 protected 接口无需再单独声明同一个检查。
    只保护某一个接口时，可把检查移到该接口的装饰器中。

八、Annotated 与依赖别名
    Annotated[类型, 附加说明] 把类型与框架需要的附加信息放在一起。
    commons: Annotated[dict, Depends(common_params)]
    在这里表示“接收字典，值由 common_params 依赖提供”。
    PaginationDep = Annotated[dict, Depends(common_params)]
    commons: PaginationDep 可以复用整份声明。
    PaginationDep 不是本次分页字典，也不是新的字典类；
    创建别名不会执行 common_params，commons 的实际类型仍是 dict。
    Annotated 自身不会调用依赖，FastAPI 会识别其中的 Depends。

九、请求头声明
    x_study_key 默认对应 HTTP 请求头 x-study-key（下划线转换为连字符）。
    str | None 表示允许字符串或 None；默认 None 表示可以省略。
    本例省略后由依赖主动返回 403；若改成必填 Header()，
    缺少请求头通常会先触发请求参数校验，默认返回 422。


手动复习（业务请求均填写口令 study，口令实验除外）：
    1. /notes?skip=5&limit=2：200，分页为 5 和 2，commons 类型为 dict。
    2. /documents?skip=-1：422，文档接口函数不执行。
    3. /search?keyword=fastapi&skip=2&limit=3：观察嵌套依赖的打印顺序。
    4. /class_notes：commons 类型是 PagesParams，返回分页默认值。
    5. /notes/yield：200，响应中会话未关闭，终端随后出现关闭日志。
    6. /notes/yield?fail=true：400，同样执行 finally 中的关闭操作。
    7. /notes/protected 缺少或填写错误口令：403，接口函数不执行。
    8. /notes/protected 填写 study：200，先认证再执行接口。

官方参考：
    https://fastapi.tiangolo.com/zh/tutorial/dependencies/
    https://fastapi.tiangolo.com/zh/tutorial/dependencies/classes-as-dependencies/
    https://fastapi.tiangolo.com/zh/tutorial/dependencies/sub-dependencies/
    https://fastapi.tiangolo.com/zh/tutorial/dependencies/dependencies-in-path-operation-decorators/
    https://fastapi.tiangolo.com/zh/tutorial/dependencies/global-dependencies/
    https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/
"""

from typing import Annotated
from fastapi import Depends, FastAPI,Query
from fastapi import Header
# 认证头认证
async def verify_access(
        x_study_key:str | None = Header(None,description="学习秘钥")
):
    print("1. 执行认证逻辑")
    if x_study_key != "study":
        print("2. 认证失败")
        raise HTTPException(status_code=403,detail="学习秘钥不正确")
    print("2. 认证成功")
app = FastAPI(title="第七章学习", dependencies=[Depends(verify_access)])
""" 为什么需要depends进行依赖注入 """
# 核心原因：接口函数重复调用一个函数，接收其返回值
# 举例：在接口函数中需要获取当前用户信息，通常需要调用一个函数来获取当前用户信息，如果每个接口函数都需要调用这个函数，那么就会出现重复代码
# 通过依赖注入，可以将这个函数作为依赖注入到接口函数中，从而避免重复代码，提高代码的可维护性和可读性。




""" 1. 用 Depends 复用公共参数处理逻辑。"""
""" 公共分页参数 """
async def common_params(
        skip:int=Query(0,ge=0,description="跳过的条数"),
        limit:int=Query(10,gt=0,description="每页的条数")
):
    print("执行公共分页逻辑")
    return {"skip":skip,"limit":limit}

# 使用Anotated来对依赖注入的参数进行类型提示和文档说明，以及复用（以给整份声明起一个名字）
PaginationDep = Annotated[dict, Depends(common_params)]
""" 笔记列表 """
@app.get("/notes")
async def read_notes(commons:PaginationDep):
    print("参数commons类型:", type(commons).__name__)
    print("执行笔记列表逻辑")
    return {
        "接口":"笔记列表",
        "分页参数":commons
    }
@app.get("/documents")
# Anotated的复用
async def read_documents(commons:PaginationDep):
    print("参数commons类型:", type(commons).__name__)
    print("执行文档列表逻辑")
    return {
        "接口":"文档列表",
        "分页参数":commons
    }
# 两个接口都要复用相同的参数，那么如果我们不使用依赖注入，那么就需要在两个接口中都写一遍分页参数的逻辑，这样就会出现重复代码，增加了维护成本。
# 我们可以把它们放进一个函数，让 FastAPI 为接口调用这个函数，并把返回值传进来。这就是这里的“依赖注入”。

""" 2. 依赖嵌套 """
async def search_param(commons:PaginationDep,keyword:str | None=Query(None,description="搜索关键词")):
    print("执行搜索参数逻辑")
    return  {
            "keyword":keyword,
            "分页参数":commons
        }   
@app.get("/search")
async def search(commons:dict=Depends(search_param)):
    print("执行搜索逻辑")
    return {
        "接口":"搜索笔记",
        "搜索条件":commons
    }

""" 3. 类依赖注入"""
class PagesParams:
    def __init__(self,
                 skip:int=Query(0,ge=0,description="跳过的条数"),
                 limit:int=Query(10,gt=0,description="每页的条数")):
        print("执行类依赖注入逻辑")
        self.skip = skip
        self.limit = limit 

@app.get("/class_notes")
async def read_notes_class(commons:PagesParams=Depends(PagesParams)):
    """ 处理请求时，FastAPI 会读取、校验 __init__ 声明的查询参数，然后创建对象,并将其传入接口函数中 """
    print("执行笔记列表逻辑")
    print("参数commons类型:", type(commons).__name__)
    return {
        "接口":"类笔记列表",
        "分页参数":{"skip":commons.skip,"limit":commons.limit}
    }

# 上面都是参数复用，通过函数依赖注入来实现的
""" 4. yeild 依赖注入 ----复用资源"""
# 带 yield 的依赖：准备资源 → 交给接口使用 → 最后释放资源。
from fastapi import HTTPException
class FakeDB:
    def __init__(self):
        self.closed = False
        print("1. 创建数据库会话连接（模拟）")
    def close(self):
        self.closed = True
        print("3. 关闭数据库会话连接（模拟）")
async def get_db():
    # 连接数据库---准备资源
    db = FakeDB()
    try:
        # 将对象交给接口使用
        yield db
    finally:
        # 释放资源
        db.close()
        
@app.get("/notes/yield")
async def read_notes_yield(db:FakeDB=Depends(get_db),
                           fail:bool=Query(False,description="是否模拟处理失败")):
    print("2. 执行笔记接口")
    if fail:
        raise HTTPException(status_code=400,detail="模拟处理失败")
    return {
        "接口":"yield接口依赖",
        "使用时会话是否已经关闭":db.closed
    }
# yield依赖注入执行流程：
# 1. FastAPI 调用 get_db() 函数
# 2. get_db() 函数创建 FakeDB 实例并 yield
# 3. FastAPI 将 yield 的 db 实例传入 read_notes_yield() 函数
# 4. read_notes_yield() 函数使用 db 实例
# 5. 函数执行完毕后，FastAPI 确保 get_db() 中的 finally 块被执行，从而关闭数据库连接

""" 5. 接口依赖：先检查，再决定是否执行接口函数 """

# from fastapi import Header
# # 认证头认证
# async def verify_access(
#         x_study_key:str | None = Header(None,description="学习秘钥")
# ):
#     print("1. 执行认证逻辑")
#     if x_study_key != "study":
#         print("2. 认证失败")
#         raise HTTPException(status_code=403,detail="学习秘钥不正确")
#     print("2. 认证成功")

# @app.get("/notes/protected",dependencies=[Depends(verify_access)])
@app.get("/notes/protected")
async def read_notes_protected():
    print("3. 执行受保护的笔记列表逻辑")
    return {
        "接口":"受保护的笔记列表",
        "认证状态":"认证成功"
    }
""" 6. 全局依赖 -- 让应用里的所有业务接口都执行同一个检查。"""
# 须将依赖注入放在 FastAPI() 构造函数中
# app = FastAPI(title="第七章学习", dependencies=[Depends(verify_access)])
# 由于python中使用一个函数时，需要提前定义，所以就将 verify_access 函数放在了前面
# 定义了全局依赖后，上面的每一个接口请求都会先执行 verify_access 函数，如果认证失败，则不会执行接口函数，直接返回 403 错误。
"""
请求某个业务接口
      ↓
执行认证依赖
      ↓
失败 → 返回 403
成功 → 继续处理接口所需的其他依赖和接口逻辑
"""
""" 7. 学习Annotated（注解）：对依赖注入的参数进行类型提示和文档说明 以及复用"""
# commons: Annotated[dict, Depends(common_params)]  -----Annotated[类型, 附加说明]
# 上述表示commons参数的类型为dict，它的值由common_params依赖提供
# 它的一个实用之处，是可以给整份声明起一个名字：PaginationDep = Annotated[dict, Depends(common_params)]
# 以后注入依赖时就只需要写commons: PaginationDep，而不需要每次都写Depends(common_params)了
# 综上：commons: Annotated[dict, Depends(common_params)]  《=======》PaginationDep = Annotated[dict, Depends(common_params)]，commons: PaginationDep


