from fastapi import APIRouter

# 用户相关接口统一放在这个路由组中
users_router = APIRouter(
    prefix="/users",
    tags = ['用户管理']
)

@users_router.get("/{user_id}")
async def read_user(user_id:int):
    """ 返回指定编号的模拟用户 """
    return {
        "id":user_id,
        "username":"小明"
    }