
from fastapi import APIRouter
from app.schema.notes import NoteResponse
# 创建笔记路由组，统一配置路径前缀和文档分组
notes_router = APIRouter(
    prefix="/notes",
    tags = ['笔记管理']
)

@notes_router.get("/{note_id}",response_model=NoteResponse)
async def read_note(note_id:int):
    """ 返回指定编号的模拟笔记，观察路由组如何注册接口 """
    return {
        "id":note_id,
        "title":"学习APIRouter",
        "internal_remark":"仅供内部使用"
    }