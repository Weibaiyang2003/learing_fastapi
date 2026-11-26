from pydantic import BaseModel

class NoteResponse(BaseModel):
    """ 规定笔记接口返回的数据结构 """
    id: int
    title: str
