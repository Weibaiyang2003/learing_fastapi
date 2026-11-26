"""
第九章：认证与安全——复习总结（2026-10-23）
================================================

一、运行与文件分工
    HTTP 服务： uvicorn 9:app --reload
    接口文档：http://127.0.0.1:8000/docs
    JWT 实验：python -X utf8 9.py
    明确选择输出完整练习令牌：python -X utf8 9.py --show-token
    密码哈希实验：python -X utf8 password_hash.py

    9.py：模拟用户、JWT、认证/权限依赖、登录与刷新接口。
    password_hash.py：PBKDF2 生成与校验，兼容历史 bcrypt / bcrypt_sha256。
    .env：本机签名密钥与有效期；不提交、不在日志中输出。
    .env.example：配置名称与示例值，不包含实际密钥。
    本章使用内存字典，无需启动 PostgreSQL，不使用第八章数据库会话。

二、完整主流程
    准备：密码 → 随机盐 + PBKDF2 → 密码哈希记录 → 模拟用户表。
    登录：POST /login/token，表单提交 username、password、scope。
          查用户 → 在线程池校验密码 → 核对申请权限 → 签发两种 JWT。
          refresh token 的 jti 同时登记到 refresh_session。
    访问：客户端保存响应，下一次请求主动携带 Authorization: Bearer <access_token>。
          oauth_scheme 提取字符串 → 验证签名/过期/用途 → 查当前用户。
          按接口声明检查 token scopes；管理员接口另外检查当前用户角色。
    刷新：POST /login/refresh，JSON 提交 refresh_token。
          验证 JWT → 核对用途和 jti 登记 → 核对用户 → 原权限与当前权限取交集。
          签发新 access / refresh → 登记新 jti → 删除旧 jti → 客户端替换凭证。

三、密码哈希问答
    1. 问：密码哈希是加密吗？可以解密吗？
       答：哈希校验不恢复原密码。用输入密码和原盐重新计算，再比较结果。
    2. 问：盐是什么，为什么每次生成新的？
       答：盐是随机字节，使相同密码的不同存储记录通常不同；盐不要求保密。
    3. 问：验证时为什么不能直接 hash_password(输入密码) 再比较？
       答：生成函数会产生新盐；验证必须复用记录中的盐和迭代次数。
    4. 问：PBKDF2 的记录包括什么？
       答：pbkdf2_sha256$轮数$盐的Base64$结果的Base64；此处生成使用600000轮、
           16字节盐、32字节结果。数值是本项目配置，不是固定答案。
    5. 问：密码含中文，为什么 Base64 后用 ASCII 解码仍然成功？
       答：密码先 UTF-8 编码参与计算；Base64 输出只有 ASCII 字符。
           .decode('ascii') 得到字符串，b64decode 才恢复原始字节。
    6. 问：Base64 是加密吗，UTF-8 和 ASCII 可以互换吗？
       答：Base64 是可逆编码。对 Base64 输出，两种解码得到相同文本；
           中文密码本身不能用 ASCII 编码，因此密码仍用 UTF-8。
    7. 问：为什么用 hmac.compare_digest？
       答：它适合比较密码学结果，避免按内容提前结束比较而暴露额外时序信息。
    8. 问：新格式与旧 bcrypt 为什么可以并存？
       答：生成函数只生成 PBKDF2；验证函数按格式分支兼容旧记录。
           兼容验证不等于已经迁移数据库，也不等于自动重新保存密码。

四、登录与客户端问答
    9. 问：OAuth2PasswordRequestForm 接收 JSON 吗？
       答：此处接收表单。scope='note:read note:write' 会解析成 form_data.scopes 列表。
    10. 问：OAuth2PasswordBearer 会创建登录接口、验证密码或 JWT 吗？
        答：不会。tokenUrl 是获取令牌地址的声明；依赖从当前请求头提取 token。
    11. 问：为什么执行登录接口后，访问其他接口仍可能 401？
        答：客户端必须保存 access_token 并把它放进下一次请求的认证头。
            返回 JSON 不会自动变成后续请求头。
    12. 问：登录返回两个/三个字段，是返回多个值吗？
        答：返回一个字典。access_token 是访问凭证，refresh_token 是刷新凭证，
            token_type='bearer' 表示携带方式。
    13. 问：Swagger 的 Authorize 是否调用自己的登录接口？
        答：是，按 tokenUrl 调用 /login/token，并为后续请求保存和携带 access token。
            在路由下点 Execute 只展示该次响应；Swagger 不自动执行本例刷新逻辑。
    14. 问：Bearer 请求头格式是什么？
        答：Authorization: Bearer <access_token>。oauth_scheme 提取的是后面的字符串。
    15. 问：为什么 verify_password 不是 async，也放进线程池？
        答：哈希计算是同步工作。run_in_threadpool 让它在工作线程运行，当前请求
            await 结果，避免在事件循环线程直接完成长时间计算；单次计算不因此变快。

五、JWT 与身份问答
    16. 问：JWT 有哪三段，签名和加密是一回事吗？
        答：头部.载荷.签名。本例 HS256 JWT 的内容可读取，签名用于验证完整性；
            不要把密码或密码哈希放入载荷。
    17. 问：sub、exp、token_use、jti 分别做什么？
        答：sub 标识用户；exp 是到期时间；token_use 区分本例 access/refresh；
            jti 是刷新令牌编号，配合服务端状态检查和删除实现一次使用后的失效。
    18. 问：token_use 是告诉客户端还是服务端？
        答：双方都能读取。这里主要由服务端据此限制接口接受的凭证用途。
            字段是本项目约定，JWT 库不会自动检查它。
    19. 问：签名密钥和用户密码、盐是同一个东西吗？
        答：不是。服务端用签名密钥签发/验证 JWT；用户密码用于登录验证；盐用于哈希。
    20. 问：为什么验证签名后还要查用户？
        答：用户可能已经被删除；签名正确不代表账号仍存在。
    21. 问：改有效期配置，旧 token 的 exp 会改变吗？
        答：不会。新配置影响之后签发的 token；修改 .env 后应重新启动读取配置。
    22. 问：401、403、422 有什么区别？
        答：401 是身份/凭证问题；403 是角色或权限不允许；422 是请求数据不符合模型。

六、角色、scopes 与依赖问答
    23. 问：认证与授权的区别？
        答：认证回答你是谁；授权回答这次操作是否允许。
    24. 问：admin 角色自动包含全部 scope 吗？
        答：不会。角色与操作权限的对应规则由项目定义；管理员只领 read token，
            仍不能通过要求 write scope 的接口。
    25. 问：OAuth2PasswordBearer 的 scopes 字典会自动授权吗？
        答：它声明系统支持的权限及文档说明，不会给用户授权。
    26. 问：客户端勾选 scopes 就一定得到它们吗？
        答：只是申请；登录接口逐项检查是否属于用户允许范围，不允许则拒绝。
    27. 问：用户拥有的 scopes 与 token scopes 为什么不同？
        答：用户可以拥有较多权限，本次登录只批准申请的子集；token 记录这次授权。
    28. 问：Security 与 SecurityScopes 各自做什么？
        答：Security 声明接口要求，SecurityScopes 把要求提供给依赖；
            get_current_user 中的循环才执行实际比较。多个要求在本例中必须全部满足。
    29. 问：get_current_admin 为什么依赖 get_current_user？
        答：先完成身份检查，再按当前用户记录检查 admin 角色，避免重复 JWT 验证代码。
    30. 问：当前角色与 scopes 撤销是否立即生效？
        答：角色每次查当前用户；scope 接口检查 access token 的快照，旧 access token
            通常继续到期。刷新时才与当前 scopes 取交集；立即撤权需另外实现。

七、刷新与状态问答
    31. 问：刷新会延长原 token，或者让旧 access token 立即失效吗？
        答：刷新签发新 token，不修改旧 token；旧 access token 仍受原 exp 限制。
    32. 问：refresh token 可以直接访问业务接口吗？
        答：不可以。业务接口检查 token_use='access'；刷新接口检查 'refresh'。
    33. 问：刷新接口为什么不依赖 get_current_user？
        答：access token 已过期时仍应能用有效 refresh token 刷新；它独立验证刷新凭证。
    34. 问：JWT 有签名，为什么还查 refresh_session？
        答：签名验证内容可信，登记表管理是否仍允许使用；删除登记可使未到期旧刷新凭证失效。
    35. 问：有 jti 就能防止重放吗？
        答：编号本身不能。成功刷新后删除旧编号，新编号登记，旧凭证再次使用才会被拒绝。
    36. 问：为什么登记表不重复保存 scopes 和完整 token？
        答：验证成功的 JWT 已包含原批准权限；本例登记表只需用户和有效期管理状态。
    37. 问：登录时已经检查权限，刷新为什么再取交集？
        答：登录检查当时权限，刷新检查现在权限。原批准权限与当前权限取交集，
            既不补发本次未申请的权限，也不续发后来被收回的权限；角色同样读取当前记录。
    38. 问：服务重启后 refresh token 为什么失效，access token 却可能仍有效？
        答：内存刷新登记丢失；access token 不查该表，若密钥没变、用户仍在且未过期，
            仍可验证。python 9.py 与 Uvicorn 也是不同进程，登记不会共享。
    39. 问：刷新轮换演示覆盖了全部生产安全要求吗？
        答：没有。当前异步刷新函数在状态检查到替换间没有 await，仅用于单进程练习。
            多进程共享、数据库事务/Redis 原子操作、会话家族重放检测、绝对会话期限、
            撤销、客户端绑定、登录限流和客户端凭证存储策略待工程化补练。

八、其他认证与安全边界
    40. 问：API Key、HTTP Basic 与本例 JWT 是否串成同一条流程？
        答：是不同方案。API Key 随请求提交密钥；Basic 随请求提交用户名/密码的
            Base64；JWT 方案先登录再携带 token。本文件未新增 API Key/Basic 接口，待补练。
    41. 问：密码哈希和 JWT 签名可以代替 HTTPS 吗？
        答：不可以。哈希保护存储校验，签名保护令牌完整性；HTTPS 保护传输并验证服务端。
            本地回环 HTTP 用于实验，线上凭证请求使用 HTTPS；证书与代理实操留部署章。
    42. 问：.env、日志和响应有哪些注意事项？
        答：.env 是普通文本，不是加密保险箱；真实密钥不提交、不打印。响应不返回密码哈希，
            正常请求不输出完整 token。示例账号旁的原密码注释仅是本地练习笔记。
            .gitignore 不会删除已经提交的历史，泄露后需更换凭证。

九、复习范围与入口
    主线已实践：密码哈希、表单登录、JWT、身份依赖、角色/scopes、过期与刷新轮换。
    仅讲解/待补练：API Key、HTTP Basic；HTTPS 部署、安全客户端存储、持久化/并发刷新。
    /public 公开；/users/me/bearer 保留固定 study 令牌实验；其余按各自依赖检查 JWT。

"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import jwt
import os
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Security, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm,
    SecurityScopes,
)
from pydantic import BaseModel, Field

# 负责将同步函数交给工作线程池执行，避免阻塞事件循环
# 密码哈希需要进行大量计算，直接在 async def 中调用，会占用事件循环线程，
# 交给工作线程后，当前请求等待结果时，事件循环可以继续处理其他任务。
from starlette.concurrency import run_in_threadpool

from password_hash import verify_password


"""
2. OAuth2PasswordRequestForm 是什么？
它可以理解成 FastAPI 提供的一个登录表单依赖，用于接收登录用户的用户名和密码。

"""
"""
整个流程就是登录时领取令牌，后续访问接口时携带令牌进行认证。
1. 客户端向 /login/token 接口发送用户名和密码，服务器验证后返回一个 access_token。
2. 客户端在后续请求中，在请求头中携带 Authorization: Bearer <access_token>，服务器通过 HTTPBearer 解析请求头，获取令牌并验证。

"""

# 一、配置与认证方案
load_dotenv(dotenv_path=Path(__file__).with_name(".env"))  # 加载 .env 文件中的环境变量
app = FastAPI(title="第九章：认证与安全")
# 环境变量中读取签名密钥和算法
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not JWT_SECRET_KEY:
    raise ValueError("JWT_SECRET_KEY 环境变量未设置")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
if JWT_ALGORITHM not in {"HS256", "HS384", "HS512"}:
    raise ValueError("本章仅使用服务端配置的 HMAC 签名算法 HS256/HS384/HS512")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
if ACCESS_TOKEN_EXPIRE_MINUTES <= 0 or REFRESH_TOKEN_EXPIRE_DAYS <= 0:
    raise ValueError("访问令牌与刷新令牌的有效期必须大于 0")

# 从认证请求头中提取 Bearer 凭证
bearer_scheme = HTTPBearer()
# 请求头格式：Authorization: Bearer <token>
# Bearer 是认证类型，<token> 是认证令牌。HTTPBearer 会自动解析请求头，并将认证类型和令牌传给接口函数。

# 声明：客户端可以通过/login/token接口获取令牌，然后在后续请求中携带令牌进行认证
oauth_scheme = OAuth2PasswordBearer(
    tokenUrl="/login/token",   # 获取令牌的接口路径
    scopes={
        "note:read": "读取笔记",
        "note:write": "写入笔记",
        "note:delete": "删除笔记",
    },
)

# 二、请求模型与模拟数据

class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1, description="刷新令牌")

# 用字典模拟用户数据库---键是用户名 值是该用户信息
# 以下明文密码注释只属于本地演示账号，真实密码不写入源码或日志。
demo_users_db = {
    "张三": {
        "username": "张三",
        "role": "admin",
        "scopes": ["note:read", "note:write", "note:delete"],
        "hashed_password": (
            "pbkdf2_sha256$600000$4X/SFDbccfM5IqUDYmUDsQ==$"
            "Yw8N1s2TLnVT6rrRt+s4aTn4RaqOPbOyl8CuOaUDdPY="
        ),
        # plain_pwd:1234567#
    },
    "李四": {
        "username": "李四",
        "role": "user",
        "scopes": ["note:read"],
        "hashed_password": (
            "pbkdf2_sha256$600000$7AYF+ddVjI6jco+sWDkp/g==$"
            "yk1b/on8oyXvvifLazngXnn6SsHgmvWti+7V5HZtvnI="
        ),
        # plain_pwd:123456
    },
}

# 刷新令牌登记表：键为 jti，值为该令牌对应的服务端记录---用内存进行模拟
# 服务器重启后会自动清空，不是长久存储
refresh_session: dict[str, dict] = {}

# 三、JWT 生成函数

# 创建登录令牌
def create_access_token(username: str, role: str, scopes: list[str]) -> str:
    # 创建一个 JWT 令牌，包含用户名和过期时间
    # 创建过期时间---带时区信息
    expire_at = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    # 创建 JWT 令牌---用户名、角色、过期时间
    payload = {
        "sub": username,
        "role": role,
        "scopes": scopes or [],
        "token_use": "access",    # 表明这是一个访问令牌
        "exp": expire_at,
    }
    """
    token_type: bearer  → 告诉客户端如何携带凭证,也就是凭证格式
    token_use: access  → 告诉服务端这张凭证的用途---前端发起请求响应，后端要进行核验
    """
    # 使用指定算法和密钥生成带签名的 JWT 字符串
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

# 创建刷新令牌
def create_refresh_token(username: str, role: str, scopes: list[str]) -> str:
    expire_at = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)  
    # 创建一个随机的刷新令牌
    payload = {
        "sub": username,
        "role": role,
        "scopes": scopes or [],
        "token_use": "refresh",    # 表明这是一个刷新令牌
        "exp": expire_at,
        "jti": uuid4().hex  # 唯一标识符，用于防止重放攻击
        # # 唯一标识符：配合服务端状态检查和失效处理，控制重复使用
        # 勘误：仅生成编号不会防重放，必须核对并失效服务端登记。
    }
    refresh_token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    # 将刷新令牌登记到服务端状态表中---只保存必要信息
    # 完整 JWT 与 scopes 已在签名载荷中，不在登记表重复保存。
    refresh_session[payload["jti"]] = {
        "username": username,
        "expire_at": expire_at,
    }
    return refresh_token

# 四、认证与权限依赖
def read_token_scopes(payload: dict, error: HTTPException) -> list[str]:
    """JWT 可以承载任意 JSON；本章约定权限必须为字符串列表。"""
    scopes = payload.get("scopes", [])
    if not isinstance(scopes, list):
        raise error
    for scope in scopes:
        if not isinstance(scope, str) or not scope or any(c.isspace() for c in scope):
            raise error
    return scopes

# 编写依赖函数----用于访问需要授权的接口时，验证 JWT 令牌的有效性，并获取当前用户信息
def get_current_user(
    security_scopes: SecurityScopes,
    token: Annotated[str, Depends(oauth_scheme)],
) -> dict:
    # 准备统一的认证失败响应
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效或已过期的认证令牌",
        headers={"WWW-Authenticate": "Bearer"},
    )
    # 原调试实验保留为注释，正常请求不输出完整凭证。
    # print("收到的JWT令牌:", token)
    try:
        # 验证签名、过期时间、并要求必须包含用户身份信息和过期时间
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
    # 将登录凭证过期错误异常单独捕获，返回更友好的提示信息-----必须要放在前面
    except jwt.ExpiredSignatureError:
        # 签名验证通过，但令牌已超过有效期
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录凭证已过期，请重新登录",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError):
        # token格式错误 过期等情况
        raise credentials_exception
    # 业务接口只接受可访问的令牌
    if payload.get("token_use") != "access":
        raise credentials_exception
    username: str = payload.get("sub")
    if not isinstance(username, str) or not username:
        raise credentials_exception
    # 根据用户名查找用户信息
    user = demo_users_db.get(username)
    if user is None:
        raise credentials_exception
    # 从签名的JWT中获取用户的权限范围
    # ["note:read", "note:write"]
    token_scopes = read_token_scopes(payload, credentials_exception)
    # 检查用户是否具有所需的权限（接口要求的权限）
    for scope in security_scopes.scopes:
        if scope not in token_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"权限不足，缺少 {scope} 权限",
            )
    return user


# 编写管理员效验依赖
def get_current_admin(current_user: Annotated[dict, Depends(get_current_user)]) -> dict:
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，管理员才能访问",
        )
    return current_user

# 五、HTTP 接口

@app.get("/public")
async def public_info():
    return {"msg": "这是公开接口，无需认证"}

@app.get("/users/me/bearer")
async def read_current_user(
    auth: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
) -> dict:
    # credentials是认证类型后面的令牌字符串
    token = auth.credentials
    """
    auth.scheme 是认证类型，通常是 "Bearer"。
    auth.credentials 是认证类型后面的令牌字符串。
    """
    # 这里仅演示，实际应验证 token 的有效性
    if token != "study":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"msg": "认证成功"}

@app.get("/users/me/oauth2")
async def read_current_user_oauth2(
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    return {
        "username": current_user["username"],
        "role": current_user["role"],
    }

@app.get("/admin/dashboard")
async def read_admin_dashboard(
    current_admin: Annotated[dict, Depends(get_current_admin)],
) -> dict:
    return {
        "msg": f"欢迎管理员 {current_admin['username']} 访问仪表盘"
    }

# 权限接口
@app.get("/permission/read")
async def read_permission(
    current_user: Annotated[dict, Security(get_current_user, scopes=["note:read"])],
) -> dict:
    return {
        "msg": "读取权限检查通过",
        "username": current_user["username"],
        "role": current_user["role"],
    }
@app.get("/permission/write")
async def write_permission(
    current_user: Annotated[dict, Security(get_current_user, scopes=["note:write"])],
) -> dict:
    return {
        "msg": "写入权限检查通过",
        "username": current_user["username"],
        "role": current_user["role"],
    }

@app.post("/login/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]) -> dict:
    # 根据输入的用户名在模拟数据库查找信息
    user = demo_users_db.get(form_data.username)
    flag = False
    if user is not None:
        # 验证密码是否正确
        flag = await run_in_threadpool(
            verify_password, form_data.password, user.get("hashed_password")
        )
    if not flag:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    role = user.get("role") or "user"

    # 服务端记录的，该用户允许拥有的权限范围
    allowed_scopes = user.get("scopes", [])
    # 客户端本次申请的权限范围
    requested_scopes = form_data.scopes
    # 检查客户端申请的权限范围是否在服务端允许的范围内
    for scope in requested_scopes:
        if scope not in allowed_scopes:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"权限不足，无法申请 {scope} 权限",
            )
    # 创建JWT令牌
    access_token = create_access_token(user["username"], role, requested_scopes)

    # 用于之后申请新的令牌，同时完成服务端的登记
    refresh_token = create_refresh_token(user["username"], role, requested_scopes)
    # 后续访问接口时携带的令牌，告诉客户端使用 Bearer 方式携带令牌
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }

# 刷新接口
@app.post("/login/refresh")
async def refresh_token(request: RefreshTokenRequest) -> dict:
    refresh_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效或已过期的刷新令牌",
    )
    # 第一步：验证刷新令牌的签名和过期时间
    try:
        payload = jwt.decode(
            request.refresh_token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp", "jti", "token_use", "scopes"]},
        )
    except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError):
        raise refresh_exception
    # 第二步：只允许刷新令牌使用
    if payload.get("token_use") != "refresh":
        raise refresh_exception
    # 第三步：根据刷新令牌获取用户信息
    username = payload.get("sub")
    jti = payload.get("jti")
    if not isinstance(username, str) or not username:
        raise refresh_exception
    if not isinstance(jti, str) or not jti:
        raise refresh_exception
    # 第四步：检查信息是否在服务端状态表中登记
    if jti not in refresh_session or refresh_session[jti]["username"] != username:
        raise refresh_exception
    if refresh_session[jti]["expire_at"] <= datetime.now(timezone.utc):
        raise refresh_exception
    
    # 检查用户当前的权限与旧的刷新令牌中记录的权限是否一致
    user = demo_users_db.get(username)
    if user is None:
        raise refresh_exception
    old_scopes = read_token_scopes(payload, refresh_exception)
    current_scopes = user.get("scopes", [])
    new_scopes = [scope for scope in old_scopes if scope in current_scopes]
    # 第五步：创建新的访问令牌和刷新令牌
    access_token = create_access_token(username, user.get("role") or "user", new_scopes)
    new_refresh_token = create_refresh_token(username, user.get("role") or "user", new_scopes)

    # 此 async 函数从状态检查到轮换之间没有 await，适用于当前单进程演示。
    # 多进程/共享数据库必须使用事务或原子操作；这里只拒绝旧凭证，不追踪会话家族。
    # 第六步：将旧的刷新令牌从服务端状态表中删除，防止重复使用
    refresh_session.pop(jti, None)
    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }

# 六、保留的原始流程笔记

"""
登录 → 校验密码 → 签发 JWT
                      ↓
访问接口 → 提取 JWT → 验证签名和过期时间 → 查找用户 → 执行业务

"""

"""
① 客户端提交用户名和密码
   POST /login/token
          ↓
② 登录接口返回 JSON
   {"access_token": "xxx", "token_type": "bearer"}
          ↓
③ 客户端读取响应，保存 token
          ↓
④ 客户端访问 /users/me/oauth2，携带：
   Authorization: Bearer xxx
          ↓
⑤ oauth_scheme 提取出 "xxx"
          ↓
⑥ get_current_user(token="xxx") 验证 JWT

"""

# 七、独立运行实验

def demo_refresh_token(show_token: bool = False) -> None:
    """保留原有 JWT 实验；完整凭证只在显式指定选项时显示。"""
    # 测试JWT令牌
    # token = create_access_token("张三", "admin",["note:read"])
    refresh_token = create_refresh_token("张三", "admin", ["note:read"])
    # print(token)
    # print("JWT分段数量:", len(token.split('.')))
    if show_token:
        print(refresh_token)
    else:
        print("刷新令牌已生成（完整值默认不输出；使用 --show-token 查看练习凭证）")
    token = refresh_token

    # 解码JWT令牌
    decoded_payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    print("解码后的JWT负载:", decoded_payload)

if __name__ == "__main__":
    import argparse

    # 你可以通过python 9.py --help查看帮助信息
    parser = argparse.ArgumentParser(description="第九章 JWT 独立实验")
    # action="store_true" 表示如果指定了 --show-token 选项，则 show_token 为 True，否则为 False
    parser.add_argument("--show-token", action="store_true", help="输出本次实验的完整刷新令牌")
    demo_refresh_token(show_token=parser.parse_args().show_token)
