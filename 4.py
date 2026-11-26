"""第 4 章：Pydantic 数据校验   HTTP 请求体更新patch与put的区别示例见 4_1.py"""
"""
运行全部实验：python -X utf8 4.py
每个 demo_* 函数对应一个知识点，可在 main() 中只保留想复习的实验。
模型和函数定义放在顶层，实验只在 main() 中执行；导入文件不会打印实验输出。
。

【六个问题的通俗解答：先理解，再对照后面的实验】

问题 1：为什么要使用 Pydantic 模块？它与普通的 Python 类型注解有什么区别？

答：普通类型注解像写在变量或参数旁边的说明，告诉读代码的人和编辑器：
“这里应该是整数”。Python 本身通常不会因为你写了 int，就自动检查或转换输入。
例如，下面这个普通函数只有类型说明，没有检查输入的代码：

    def echo_count(value: int) -> int:
        return value

    result = echo_count("100")

它仍然会返回字符串 "100"。即使编辑器可能提示类型不匹配，运行时也不会仅因为
这个注解就报错。必须在函数里写 isinstance、int() 等代码，才能检查或转换输入。

Pydantic 则会根据你在 BaseModel 中写的类型和规则，实际检查数据。
可以把模型理解为一张填写要求明确的表格：需要哪些字段，各自是什么类型，
有什么限制。创建模型时，Pydantic 按这张表格检查输入，补上默认值，并进行
它支持的类型转换；不符合要求的数据会得到具体的错误信息。

    note = NoteRequest(
        title="数学笔记",
        content="学习方程",
        tag="Math",
        view_cnt="100",
    )

本例中 note.view_cnt 最终是整数 100。如果写成 "一百"，就不能解析成整数，
会抛出 ValidationError；开启严格模式后，数字字符串 "100" 也会被拒绝。
它的价值是让你集中声明数据要求，减少重复写 isinstance、长度检查、缺字段检查
等代码。FastAPI 会在解析模型请求体时使用这些要求，并用模型生成接口文档。
注意：Pydantic 并不是一直监控对象。默认直接赋值、model_copy(update=...)
不会重新校验，这就是后面专门学习 validate_assignment 和更新后校验的原因。
对应实验：demo_basics()、demo_strict_and_assignment()。

问题 2：Field 的作用是什么？为什么要使用 Field？

答：类型说明“这是什么数据”，Field 可以进一步说明“这个数据有哪些要求”。
例如，title: str 只表达字符串类型，不会要求标题至少有两个字符。
下面这个字段定义把标题的要求集中写在一起：

    title: str = Field(
        ...,
        min_length=2,
        max_length=50,
        description="笔记标题",
        examples=["数学笔记"],
    )

其中 ... 表示必须提交；min_length 和 max_length 会实际检查字符串长度。
description 是给人看的解释，examples 是文档示例；它们不是默认值，
也不会要求标题必须等于 "数学笔记"。

Field 还可以设置默认值和数字范围，例如：

    view_cnt: int = Field(default=0, ge=0, description="浏览次数")

default表示默认view_cnt 为 0；ge=0 表示>=0。gt是大于，lt 是小于，
le 是小于或等于。

    created_at: datetime = Field(default_factory=datetime.now)

default_factory 表示“需要默认值时调用这个函数”，因此每次创建笔记都能取到
当时的时间。这里传的是 datetime.now 函数，没有加括号。
Field(default=datetime.now()) 则是在定义类时就调用函数，把那一次的时间作为
默认值；它不是每次创建对象时重新取时间。
Field 不是必需的：name: str 就能声明必填字符串，view_cnt: int = 0 就能声明
默认值。需要额外约束、默认值工厂或文档说明时，使用 Field 会更清楚。
对应实验：demo_basics()、demo_required_and_nullable()、demo_schema_examples()。

问题 3：如何将 Pydantic 类对象转换为 JSON、字典？

答：先区分类和对象。NoteRequest 是模型类，规定笔记的结构；note 是根据这个
类创建的模型对象，里面装着某一条笔记的具体数据。通常要转换的是 note 对象。
可以把类理解为表格模板，把对象理解为填写好的某一张表格。

    python_dict = note.model_dump()
    json_dict = note.model_dump(mode="json")
    json_text = note.model_dump_json()

这三种结果不同：
1. model_dump() 返回 Python 字典。可以通过 python_dict["title"] 取标题。
   本例中的 created_at 仍可为 datetime 对象，tag 仍可为 Tags 枚举对象。
2. model_dump(mode="json") 也返回字典，但会将时间、枚举等转换成适合 JSON
   的值。本例中时间变成日期时间字符串，标签变成 "Math"。
3. model_dump_json() 返回 JSON 字符串，适合传输或写进文本文件。

字典是 Python 中的数据容器；JSON 是一种文本格式。它们看起来都可能有大括号，
但不是同一种东西。JSON 中的字符串和键使用双引号，空值写 null；Python 字典
中的空值写 None。mode="json" 只改变字典里的值，不会让字典变成字符串。
另外，model_dump() 负责导出，不负责重新检查数据；对象中存在不合法的值时，
它不会自动把值修好，可能会给出序列化警告。
对应实验：demo_serialization()、demo_copy_and_validation()。

问题 4：如何将 JSON、字典转换为 Pydantic 类对象？

答：准确地说，是“根据模型类，把数据转换成模型对象”。根据数据创建的是
一条笔记对象，不是一个新的模型类。字典和 JSON 字符串分别使用不同的入口：

    data = {
        "title": "数学笔记",
        "content": "学习方程",
        "tag": "Math",
        "view_cnt": "100",
    }
    note_from_dict = NoteRequest.model_validate(data)

    json_text = '{"title":"数学笔记","content":"学习方程","tag":"Math"}'
    note_from_json = NoteRequest.model_validate_json(json_text)

model_validate() 接收这里的 Python 字典，model_validate_json() 接收 JSON 文本。
它们都需要执行模型校验，不是单纯换一个外壳。第一个例子的浏览次数会转换成
整数 100；第二个例子省略了浏览次数，会补上默认值 0。
Tags 枚举、datetime 和嵌套模型等字段，也会按各自的类型规则解析。

如果字典缺少必填的 tag，或者值无法满足要求，就抛出 ValidationError，
不会返回一个校验成功的模型对象。可用 try / except 捕获，再查看 exc.errors()。
本文件的 print_errors() 会逐条打印错误位置、类型和信息。
JSON 文本还必须先符合 JSON 语法：末项后多一个逗号，解析时就会失败，
还没有进入字段检查。JSON 字符串用 model_validate_json()，不要和字典混用。
对应实验：demo_serialization()、demo_nested_models()。

问题 5：Pydantic 的校验机制是什么？如何自定义校验规则？

答：可以把校验理解为“按模型要求检查和整理输入”。基本要求来自字段类型，
通用限制来自 Field，自己的业务要求则由自定义校验器补充。
以本文件 ValidatedNoteRequestWithModelValidator 的标题为例，处理顺序是：

    原始输入 " 数学笔记 "
        → title 的 before 字段校验器，先去掉首尾空格
        → 检查标题的字符串类型和 Field 长度约束
        → 其他字段也完成各自的校验
        → after 模型校验器，检查标题和内容是否相同
        → 全部通过后返回模型对象

如果字段失败，本例的 after 模型校验器就不会执行。其他字段的检查仍可能产生
自己的错误，因此一次 ValidationError 可能包含多条错误，而不是只有一条。
上面的顺序针对本文件的写法，不表示所有模式的校验器都固定放在同一个位置。

要检查一个字段，在继承 BaseModel 的类中定义方法，使用 field_validator：

    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("标题不能为空")
        return cleaned

这段方法需要写在模型类内部。成功时 return 返回处理后的值；失败时用
raise ValueError("原因") 表达业务错误，Pydantic 会把它收集成 ValidationError。
before 接收到的是原始输入，可能为 None、数字等，所以不能无条件调用 strip()。
非字符串返回给后续字段类型检查即可。本文件的完整版本还要求清理后的标题
至少四个字符；请看 ValidatedNoteRequest.clean_title()。
若使用 mode="after"，字段类型和 Field 约束已经通过，可以针对解析后的值检查。
对应实验：test_custom_field_validation()、test_custom_model_validation()。

问题 6：为什么需要自定义字段校验和模型校验？它们的区别和作用是什么？

答：Pydantic 知道怎样检查字符串、整数、长度、范围等通用要求，但它不知道
你自己的业务约定。例如，“标题要去掉首尾空格”“标题不能和内容相同”，
这些规则需要由你告诉它。把规则写在模型里，可以在每次使用这个模型校验时
复用规则，避免每个接口都重复写同样的检查，也能得到统一的错误信息。

字段校验器 field_validator：重点看某个字段的值。
- 标题需要去首尾空格：看 title，用字段校验器。
- 浏览次数不能小于 0：看 view_cnt，可以直接用 Field(ge=0)，也可以用
  字段校验器表达。本文件的 NoteWithValidatedViews 用 after 演示这种检查。
- before 适合在类型和约束检查之前整理原始输入；after 适合检查解析后的值。

模型校验器 model_validator：重点看整条数据，适合多个字段之间的关系。
- 标题和内容不能相同：同时看 title 与 content，用模型校验器更清楚。
- 若将来有 start_time 和 end_time，要检查结束时间晚于开始时间，
  也是需要比较两个字段的规则，适合模型校验器。

本文件使用 mode="after" 的模型校验器，方法参数 self 就是完成字段校验后的
对象。通过 self.title、self.content 读取值，检查成功后要 return self。
字段错误的位置一般像 ('title',)；整条模型的业务规则失败时，位置通常是 ()。
这些位置是在说明“哪里不满足要求”，不是成功时返回的数据。

优先用类型和 Field 表达简单规则；需要自己整理或判断一个值时用字段校验器；
需要检查字段之间的关系时用模型校验器。它们分工不同，可以配合使用。
校验器写在哪个模型里，就随哪个模型的校验过程执行。例如本文件的跨字段
规则写在 ValidatedNoteRequestWithModelValidator 中，单独调用基础 NoteRequest
不会自动执行子类的规则。model_copy(update=...) 也不会自动执行这些校验器。
更新后需要检查完整笔记时，应合并完整字典，再调用正确模型的 model_validate()。
对应实验：test_custom_field_validation()、test_custom_model_validation()、demo_partial_update()。


【按知识点速查：与上面六个问题配合复习】

一、BaseModel、类型与 Field
普通类型注解主要帮助阅读和静态检查，不会自动校验普通函数的输入。
BaseModel 在创建、model_validate() 等校验入口检查数据，并进行支持的类型转换。
Field(...) 表示必填；min_length、gt、lt 等声明值的约束；description、examples
描述字段。default 提供默认值，default_factory 在每次需要默认值时调用工厂。
tag 是字段名，Tags 是枚举类型，Math 是 JSON 中提交的枚举值，三者不要混淆。

二、必填、允许 None 与默认值是不同的事
name: str                  必填，不允许 None。
name: str | None           必填，允许 None（v2 不会因允许 None 而自动补默认值）。
name: str | None = None    可以省略，也允许明确提交 None。
name: str = "小明"          可以省略，省略时补默认值，但不允许明确提交 None。
缺少必填字段报 missing；字段存在但值类型不符，报相应的类型错误。

三、嵌套模型与列表
模型字段可以是另一个模型，或 list[模型]。传入嵌套字典后会得到模型对象。
错误 loc 是完整位置，如 ('author', 'age') 或 ('comments', 0, 'author')。
列表用 Field(default_factory=list)，表达每个对象获得独立列表的意图。

四、自定义校验
field_validator(mode="before") 接收原始输入；本例先去标题首尾空格，
再执行字段类型和 Field 约束。原始值不一定是 str，不能无条件调用 strip()。
field_validator(mode="after") 接收已通过字段类型及约束校验的值。
model_validator(mode="after") 检查完整对象，如标题和内容不能相同，成功时返回 self。
本例顺序：标题 before 校验器 → 字段类型/约束 → 模型 after 校验器。
字段失败时模型 after 校验器不会执行；跨字段错误的 loc 通常为 ()。

五、模型、字典与 JSON
model_validate(dict) / model_validate_json(JSON字符串)：校验输入并生成模型。
model_dump()：Python 字典，datetime、枚举等可保持 Python 对象。
model_dump(mode="json")：仍是字典，但值已转换成适合 JSON 的类型。
model_dump_json()：JSON 字符串；Python 的 None 在 JSON 中写作 null。
model_dump() 是导出操作，不会重新校验或修复对象中不合法的字段。

六、PUT、PATCH 与更新后校验
PUT 通常用新数据替换已有数据；未提交的有默认值字段可能回到默认值。
PATCH 通常只修改明确提交的字段；HTTP 方法不会自动替你实现替换或合并。
model_fields_set 记录明确设置的字段；exclude_unset=True 排除未设置的字段，
不排除明确提交的 0、None 等值。exclude_none 排除 None；exclude_defaults
排除等于默认值的字段，它们不能替代 exclude_unset 表达局部更新意图。
model_copy(update=字典) 返回副本，不校验更新数据，也不会重新运行校验器。
需要更新后校验：原对象 model_dump() → 字典 update() → 同一模型 model_validate()。
先合并完整数据，才能保留省略字段，并检查更新后的跨字段业务规则。

七、配置与文档示例
model_config 配置模型行为。extra 默认 ignore（忽略额外字段），forbid 拒绝，
allow 保留。strict 控制类型转换规则，validate_assignment 控制直接赋值时的校验。
这两个配置都不会让 model_copy(update=...) 自动校验更新数据。
json_schema_extra 的 examples 提供完整模型示例；Field(examples=[...]) 提供字段示例。
示例写进 JSON Schema，供 /docs 展示，不会变成默认值，也不限制允许的值。
JSON 文本必须能先被解析，才能进入 Pydantic 校验；末项后不能有尾随逗号。


"""

from datetime import datetime
from enum import Enum
import warnings

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


# 1. 基础模型：保留原来的笔记、枚举和字段约束。
class Tags(str, Enum):
    math = "Math"
    science = "Science"
    chinese = "Chinese"
    english = "English"
    biology = "Biology"
    geography = "Geography"


class NoteRequest(BaseModel):
    title: str = Field(..., min_length=2, description="笔记名", examples=["数学笔记"])
    content: str = Field(..., description="笔记内容")
    view_cnt: int = Field(default=0, description="浏览次数")
    tag: Tags = Field(..., description="笔记标签")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"title": "数学笔记", "content": "学习方程", "view_cnt": 10, "tag": "Math"}
            ]
        }
    }


# 2. 嵌套模型与列表模型。
class Author(BaseModel):
    name: str = Field(..., min_length=2, description="作者名")
    age: int = Field(..., gt=10, lt=120, description="作者年龄")


class NoteDetail(BaseModel):
    note: NoteRequest
    author: Author


class Comment(BaseModel):
    text: str = Field(..., min_length=1, description="评论内容")
    author: str = Field(..., min_length=2, description="评论作者")


class NoteWithComments(BaseModel):
    note: NoteRequest
    comments: list[Comment] = Field(default_factory=list, description="评论列表")


# 3. 字段校验与模型校验：保留你写的两级继承，便于分别观察。
class ValidatedNoteRequest(NoteRequest):
    @field_validator("title", mode="before")
    @classmethod
    def clean_title(cls, value: object) -> object:
        # before 接收到数字、None 等输入时，交给后续 str 类型校验报告错误。
        if not isinstance(value, str):
            return value
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("标题不能为空")
        if len(cleaned) < 4:
            raise ValueError("标题长度不能小于4个字符")
        return cleaned


class ValidatedNoteRequestWithModelValidator(ValidatedNoteRequest):
    @model_validator(mode="after")
    def check_title_content(self) -> "ValidatedNoteRequestWithModelValidator":
        # 本行是实验观察点：字段失败时，不会打印这句话。
        print("进入模型校验，标题是：", repr(self.title))
        if self.title == self.content:
            raise ValueError("标题和内容不能相同")
        return self


class NoteWithValidatedViews(NoteRequest):
    @field_validator("view_cnt", mode="after")
    @classmethod
    def check_view_count(cls, value: int) -> int:
        # after 接收到的是通过类型校验的整数；数字字符串已经转换。
        print("进入字段 after 校验，类型是：", type(value).__name__)
        if value < 0:
            raise ValueError("浏览次数不能小于 0")
        return value


# 4. PATCH 请求允许省略字段；明确提交 None 时，能否写入由完整模型再检查。
class UpdateNoteRequest(BaseModel):
    title: str | None = None
    content: str | None = None
    view_cnt: int | None = 0
    tag: Tags | None = None

    model_config = {"extra": "forbid"}


# 5. 必填、默认值与允许 None 的四种组合。
class FieldRequirements(BaseModel):
    required_text: str
    required_nullable: str | None
    optional_nullable: str | None = None
    optional_text: str = "默认文本"


# 6. 把类型转换、赋值校验分开定义，避免两个开关混在一起看不清原因。
class NormalCounter(BaseModel):
    cnt: int


class AssignmentCounter(BaseModel):
    cnt: int
    model_config = {"validate_assignment": True}


class Counter(BaseModel):
    cnt: int
    model_config = {"strict": True, "validate_assignment": True}


class IgnoreExtra(BaseModel):
    view_cnt: int = 0


class ForbidExtra(IgnoreExtra):
    model_config = {"extra": "forbid"}


class AllowExtra(IgnoreExtra):
    model_config = {"extra": "allow"}


def print_errors(exc: ValidationError) -> None:
    """统一展示完整错误位置，既适用于字段错误，也适用于模型级错误。"""
    for error in exc.errors():
        print(f"位置: {error['loc']}, 类型: {error['type']}, 信息: {error['msg']}")


def make_note_data() -> dict:
    """每个实验使用自己的数据，避免前一个实验改变后一个实验的结果。"""
    return {"title": "数学笔记", "content": "这是数学笔记", "view_cnt": 100, "tag": "Math"}


def demo_basics() -> None:
    data = make_note_data()
    data["view_cnt"] = "100"
    note = NoteRequest.model_validate(data)
    print("正常输入：", note)
    print("数字字符串转换后：", note.view_cnt, type(note.view_cnt).__name__)

    default_data = make_note_data()
    default_data.pop("view_cnt")
    default_note = NoteRequest.model_validate(default_data)
    print("省略浏览次数时：", default_note.view_cnt)
    print("创建时间类型：", type(default_note.created_at).__name__)

    for label, value in [("缺少标签", None), ("错误枚举值", "math"), ("标题过短", "短")]:
        invalid_data = make_note_data()
        if label == "缺少标签":
            invalid_data.pop("tag")
        elif label == "错误枚举值":
            invalid_data["tag"] = value
        else:
            invalid_data["title"] = value
        print(label)
        try:
            NoteRequest.model_validate(invalid_data)
        except ValidationError as exc:
            print_errors(exc)


def demo_required_and_nullable() -> None:
    inputs = [
        {"required_text": "已提供"},
        {"required_text": "已提供", "required_nullable": None},
        {"required_text": None, "required_nullable": None},
    ]
    for data in inputs:
        print("输入：", data)
        try:
            print("结果：", FieldRequirements.model_validate(data).model_dump())
        except ValidationError as exc:
            print_errors(exc)

    class DefaultNotChecked(BaseModel):
        cnt: int = "不是整数"

    class DefaultChecked(BaseModel):
        cnt: int = Field(default="不是整数", validate_default=True)

    # 故意使用错误默认值，展示默认值校验配置，不是推荐写法。
    print("默认不校验错误默认值：", type(DefaultNotChecked().cnt).__name__)
    try:
        DefaultChecked()
    except ValidationError as exc:
        print("启用默认值校验后：")
        print_errors(exc)


def demo_serialization() -> None:
    note = NoteRequest.model_validate(make_note_data())
    python_dict = note.model_dump()
    json_dict = note.model_dump(mode="json")
    json_text = note.model_dump_json()
    print("Python 字典：", python_dict)
    print("JSON 兼容字典：", json_dict)
    print("JSON 字符串：", json_text)
    print("三者类型：", type(python_dict).__name__, type(json_dict).__name__, type(json_text).__name__)
    restored_dict = NoteRequest.model_validate(python_dict)
    restored_json = NoteRequest.model_validate_json(json_text)
    print("字典还原是否相同：", restored_dict == note)
    print("JSON 还原后的字段类型：", type(restored_json.tag).__name__, type(restored_json.created_at).__name__)


def demo_nested_models() -> None:
    detail = NoteDetail.model_validate({
        "note": make_note_data(), "author": {"name": "小明", "age": "20"}
    })
    print("嵌套模型类型：", type(detail.note).__name__, type(detail.author).__name__)
    print("作者年龄转换后：", detail.author.age, type(detail.author.age).__name__)
    try:
        NoteDetail.model_validate({
            "note": make_note_data(), "author": {"name": "", "age": 150}
        })
    except ValidationError as exc:
        print_errors(exc)

    conversation = NoteWithComments.model_validate({
        "note": make_note_data(),
        "comments": [
            {"author": "小明", "text": "讲得清楚"},
            {"author": "小王", "text": "谢谢分享"},
        ],
    })
    print("列表与元素类型：", type(conversation.comments).__name__, type(conversation.comments[0]).__name__)
    print("嵌套列表导出：", conversation.model_dump(mode="json"))
    try:
        NoteWithComments.model_validate({
            "note": make_note_data(), "comments": [{"author": "王", "text": ""}]
        })
    except ValidationError as exc:
        print_errors(exc)

    first = NoteWithComments(note=detail.note)
    second = NoteWithComments(note=detail.note)
    first.comments.append(Comment(author="小明", text="第一条评论"))
    print("两个对象各自的列表长度：", len(first.comments), len(second.comments))


def test_custom_field_validation() -> None:
    for title in [" 数学笔记 ", "   ", "数学", 123]:
        data = make_note_data()
        data.update(title=title, content="测试自定义校验")
        print("原始标题：", repr(title))
        try:
            print("清理后标题：", repr(ValidatedNoteRequest.model_validate(data).title))
        except ValidationError as exc:
            print_errors(exc)

    for value in ["100", "-1"]:
        data = make_note_data()
        data["view_cnt"] = value
        print("字段 after 实验，原始输入：", repr(value))
        try:
            print("浏览次数：", NoteWithValidatedViews.model_validate(data).view_cnt)
        except ValidationError as exc:
            print_errors(exc)


def test_custom_model_validation() -> None:
    cases = [
        (" 数学笔记 ", "不同的内容"),
        (" 数学笔记 ", "数学笔记"),
        ("  ", "数学笔记"),
    ]
    for title, content in cases:
        data = make_note_data()
        data.update(title=title, content=content)
        print("输入标题和内容：", repr(title), repr(content))
        try:
            note = ValidatedNoteRequestWithModelValidator.model_validate(data)
            print("校验通过：", repr(note.title), note.content)
        except ValidationError as exc:
            print_errors(exc)


def demo_partial_update() -> None:
    old_data = make_note_data()
    old_data["content"] = "这是原来的内容"
    old_note = NoteRequest.model_validate(old_data)
    patch = UpdateNoteRequest.model_validate({"title": "新的数学笔记"})
    print("全部字段：", patch.model_dump())
    print("明确设置的字段：", patch.model_fields_set)
    update_data = patch.model_dump(exclude_unset=True)
    print("局部更新字典：", update_data)

    # 对照实验：完整导出含未提交的默认值，复制后会覆盖内容、浏览次数、标签。
    unsafe_note = old_note.model_copy(update=patch.model_dump())
    print("错误用法的内容/浏览次数/标签：", unsafe_note.content, unsafe_note.view_cnt, unsafe_note.tag)
    try:
        NoteRequest.model_validate(unsafe_note.model_dump())
    except ValidationError as exc:
        print("重新校验后发现不合法字段：")
        print_errors(exc)

    copied_note = old_note.model_copy(update=update_data)
    print("只复制明确提交的字段：", copied_note.title, copied_note.content, copied_note.view_cnt)
    print("原笔记没有改变：", old_note.title, old_note.content, old_note.view_cnt)

    # 需要完整校验时，直接合并字典，再生成新模型。
    merged_data = old_note.model_dump()
    merged_data.update(update_data)
    validated_note = type(old_note).model_validate(merged_data)
    print("合并后重新校验：", validated_note.model_dump(mode="json"))

    explicit_patch = UpdateNoteRequest.model_validate({"view_cnt": 0, "content": None})
    print("明确提交 0 和 None 时：", explicit_patch.model_dump(exclude_unset=True))
    print("exclude_none 的结果：", explicit_patch.model_dump(exclude_unset=True, exclude_none=True))
    print("exclude_defaults 的结果：", explicit_patch.model_dump(exclude_defaults=True))
    merged_data = old_note.model_dump()
    merged_data.update(explicit_patch.model_dump(exclude_unset=True))
    try:
        NoteRequest.model_validate(merged_data)
    except ValidationError as exc:
        print("更新模型允许 None，但完整笔记的 content 不允许：")
        print_errors(exc)

    # PUT 的替换意图：省略 view_cnt，完整模型使用默认值 0，不自动保留原来的 100。
    replacement = NoteRequest.model_validate({
        "title": "新的数学笔记", "content": "新的内容", "tag": "Math"
    })
    print("完整替换省略浏览次数：", replacement.view_cnt)

    business_note = ValidatedNoteRequestWithModelValidator.model_validate(old_data)
    merged_business_data = business_note.model_dump()
    merged_business_data.update({"title": "这是原来的内容"})
    try:
        type(business_note).model_validate(merged_business_data)
    except ValidationError as exc:
        print("合并后的整条笔记还需要通过跨字段校验：")
        print_errors(exc)


def demo_extra_fields() -> None:
    for model in [IgnoreExtra, ForbidExtra, AllowExtra]:
        print("模型：", model.__name__)
        try:
            obj = model.model_validate({"view_count": 20})
            print("拼错字段后的导出：", obj.model_dump())
            print("模型认识的 view_cnt：", obj.view_cnt)
        except ValidationError as exc:
            print_errors(exc)


def demo_strict_and_assignment() -> None:
    for model in [NormalCounter, Counter]:
        for value in [100, "100", 10.0, 10.5, "一百"]:
            print(model.__name__, "输入：", repr(value))
            try:
                counter = model.model_validate({"cnt": value})
                print("结果：", counter.cnt, type(counter.cnt).__name__)
            except ValidationError as exc:
                print_errors(exc)

    unchecked = NormalCounter(cnt=10)
    unchecked.cnt = "两百"
    print("默认不做赋值校验：", unchecked.cnt, type(unchecked.cnt).__name__)
    for model in [AssignmentCounter, Counter]:
        counter = model(cnt=10)
        for value in [200, "200", "两百"]:
            print(model.__name__, "尝试赋值：", repr(value))
            try:
                counter.cnt = value
                print("赋值成功：", counter.cnt, type(counter.cnt).__name__)
            except ValidationError as exc:
                print_errors(exc)
                print("这个仅有字段校验的实验中，失败后保留原值：", counter.cnt)


def demo_copy_and_validation() -> None:
    counter = Counter(cnt=10)
    updated_counter = counter.model_copy(update={"cnt": "30"})
    print("复制后：", updated_counter.cnt, type(updated_counter.cnt).__name__)
    # 故意导出不合法的副本，捕获并展示预期警告，避免误以为校验已通过。
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        copied_data = updated_counter.model_dump()
    for warning in caught:
        print("预期的序列化警告：", warning.message)
    try:
        Counter.model_validate(copied_data)
    except ValidationError as exc:
        print("副本转字典后重新校验，严格模式拒绝数字字符串：")
        print_errors(exc)

    for value in ["30", 30]:
        merged_data = counter.model_dump()
        merged_data.update({"cnt": value})
        try:
            validated_counter = Counter.model_validate(merged_data)
            print("先合并再校验成功：", validated_counter.cnt, type(validated_counter.cnt).__name__)
        except ValidationError as exc:
            print("先合并再校验失败：", repr(value))
            print_errors(exc)
    print("原对象仍然是：", counter.cnt)


def demo_schema_examples() -> None:
    schema = NoteRequest.model_json_schema()
    print("字段示例：", schema["properties"]["title"]["examples"])
    print("完整模型示例：", schema["examples"])
    print("必填字段：", schema["required"])
    data = make_note_data()
    data.pop("view_cnt")
    print("示例写 10，省略字段仍使用默认值：", NoteRequest.model_validate(data).view_cnt)


def main() -> None:
    demos = [
        ("1. BaseModel、Field、默认值与枚举", demo_basics),
        ("2. 必填、允许 None 与默认值校验", demo_required_and_nullable),
        ("3. 模型、字典与 JSON 转换", demo_serialization),
        ("4. 嵌套模型与列表模型", demo_nested_models),
        ("5. before/after 字段校验器", test_custom_field_validation),
        ("6. after 模型校验器与执行顺序", test_custom_model_validation),
        ("7. PUT/PATCH、exclude_unset 与完整数据校验", demo_partial_update),
        ("8. extra：ignore、forbid、allow", demo_extra_fields),
        ("9. strict 与 validate_assignment", demo_strict_and_assignment),
        ("10. model_copy 与重新校验", demo_copy_and_validation),
        ("11. json_schema_extra 与字段 examples", demo_schema_examples),
    ]
    for title, demo in demos:
        print(f"\n{'=' * 12} {title} {'=' * 12}")
        demo()


if __name__ == "__main__":
    main()
