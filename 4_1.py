"""第 4 章接口实验：请求模型、PUT/PATCH 与文档示例。

启动：uvicorn 4_1:app --reload
文档：http://127.0.0.1:8000/docs
这个文件可以独立运行；4.py 负责更完整的 Pydantic 总结与对照实验。

一、两个模型对应两种请求意图
NoteRequest 表示完整笔记：title、content、tag 必填，view_cnt 默认 0。
UpdateNoteRequest 表示局部更新：字段可以省略，须使用 exclude_unset=True
只提取明确提交的字段。tag 是字段名，Tags 是类型，Math/Science 是提交的值。
模型中可以加入额外配置信息：model_config = {"extra": "forbid", "json_schema_extra": {...}}。
extra="forbid" 拒绝拼错或未声明的字段，例如 view_count 写成view_cnt,模型效验就会出错。

二、更新流程
GET 读取当前笔记，方便观察更新是否保存。
PUT 用完整模型替换原记录；省略 view_cnt 时使用默认值 0。
PATCH 读取原记录 → 导出完整字典 → 合并明确提交的字段 → 重新校验完整笔记
→ 校验成功后保存。字段校验器和模型校验器都在完整数据校验阶段执行。
更新模型允许 None，但这里完整笔记不允许这些字段为 None，明确提交 null 会失败。

三、文档示例
Field(examples=[...]) 描述单个字段；json_schema_extra 中的 examples 描述完整模型。
示例不是默认值、不是允许值列表，也不会让必填字段变成可省略字段，不填仍然会报错。

四、建议按这个顺序在 /docs 复习
1. GET /notes/1：初始标题是数学笔记，浏览次数是 100。
2. PATCH /notes/1，提交 {"title": "新的数学笔记"}：仅标题改变；再次 GET 验证。
3. PATCH，提交 {"tag": "Science", "view_cnt": 0}：标签改变，明确提交的 0 被保留。
4. PATCH，提交 {"view_count": 20}：422，extra_forbidden，字段名拼错。
5. PATCH，提交 {"content": null}：请求模型接受 null，但完整笔记校验失败；原记录不变。
6. PATCH，把 title 改成当前 content：模型级校验失败，原记录不变。
7. PUT，提交完整的 title、content、tag，但省略 view_cnt：替换成功，浏览次数变为 0。
8. PUT 只提交 title：缺少 content 和 tag，请求校验失败。
9. PATCH，提交 {}：沿用原数据，不改字段。

"""

from enum import Enum

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

app = FastAPI(title="第 4 章：Pydantic 请求体更新实验")


class Tags(str, Enum):
    math = "Math"
    science = "Science"
    chinese = "Chinese"
    english = "English"
    biology = "Biology"
    geography = "Geography"


class NoteRequest(BaseModel):
    title: str = Field(..., min_length=2, description="笔记名", examples=["数学笔记"])
    content: str = Field(..., description="笔记内容", examples=["学习一元二次方程"])
    view_cnt: int = Field(default=0, ge=0, description="浏览次数", examples=[10])
    tag: Tags = Field(..., description="笔记标签", examples=["Math"])

    model_config = {
        "extra": "forbid",
        "json_schema_extra": {
            "examples": [
                {"title": "数学笔记", "content": "学习一元二次方程", "view_cnt": 10, "tag": "Math"}
            ]
        },
    }

    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value: object) -> object:
        # 先清理字符串；非字符串交给类型校验，避免 strip() 引发程序错误。
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_title_content(self) -> "NoteRequest":
        if self.title == self.content:
            raise ValueError("标题和内容不能相同")
        return self


class UpdateNoteRequest(BaseModel):
    title: str | None = Field(default=None, description="本次需要修改的标题")
    content: str | None = Field(default=None, description="本次需要修改的内容")
    view_cnt: int | None = Field(default=0, description="本次需要修改的浏览次数")
    tag: Tags | None = Field(default=None, description="本次需要修改的标签")

    model_config = {
        "extra": "forbid",
        "json_schema_extra": {"examples": [{"title": "新的数学笔记"}]},
    }


# 用模型对象模拟内存记录：在完整校验成功后替换字典中的对象。
notes: dict[int, NoteRequest] = {
    1: NoteRequest(title="数学笔记", content="这是数学笔记", view_cnt=100, tag="Math")
}


def get_note(note_id: int) -> NoteRequest:
    note = notes.get(note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="笔记不存在")
    return note


@app.get("/notes/{note_id}")
async def read_note(note_id: int):
    return {"note_id": note_id, "note": get_note(note_id)}


@app.put("/notes/{note_id}")
async def update_note(note_id: int, note: NoteRequest):
    """整体替换：请求模型已完成字段和模型级校验。"""
    get_note(note_id)
    notes[note_id] = note
    return {"note_id": note_id, "note": note}


@app.patch("/notes/{note_id}")
async def patch_note(note_id: int, patch: UpdateNoteRequest):
    """只更新明确提交的字段，并校验更新后的完整笔记。"""
    old_note = get_note(note_id)
    update_data = patch.model_dump(exclude_unset=True)
    merged_data = old_note.model_dump()
    merged_data.update(update_data)

    try:
        updated_note = NoteRequest.model_validate(merged_data)
    except ValidationError as exc:
        # 这是函数内部的第二次校验，避免因为修改的字段或者字段值不合法而导致原记录被覆盖。
        # loc 补上 body，与 FastAPI 自动请求校验时的位置格式保持一致。
        details = exc.errors(include_context=False)
        for error in details:
            error["loc"] = ("body",) + error["loc"]
        raise HTTPException(status_code=422, detail=details) from exc

    notes[note_id] = updated_note
    return {"note_id": note_id, "old_note": old_note, "updated_note": updated_note}

