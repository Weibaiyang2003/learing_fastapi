r"""
第6章：表单、文件与请求体进阶——面试问答

启动：uvicorn 6:app --reload
测试：http://127.0.0.1:8000/docs

本章对应学习路线：普通表单、表单模型、File 与 UploadFile、大文件分块读取、
Form + File、多文件上传、内存与磁盘、大小限制，以及上传文档的实践。
下面是围绕这些知识点和本章实际疑问整理的面试练习，每题都给出回答。

一、表单与请求校验

1. 问：Form、File、Body 有什么区别？类型注解和它们分别负责什么？
   答：类型注解说明希望得到什么类型的数据，参数声明说明从哪里、按什么方式接收。
       Form 接收表单字段，File 接收上传文件，Body 声明请求体数据，通常用于 JSON。
       本章 title: str = Form(...) 接收表单文字，file: UploadFile = File(...)
       接收上传文件。表单和文件都在请求体中，所以错误位置也可能带 body。
   对应代码：/login、/documents/upload。

2. 问：普通表单、JSON、文件上传分别使用什么 Content-Type？
   答：普通表单常用 application/x-www-form-urlencoded，JSON 用 application/json，
       上传文件通常用 multipart/form-data。multipart 把文字和文件放在不同的部分中。
       同一个请求体不能同时按普通 JSON 请求体和 multipart 请求体这两种格式接收；
       可以把 JSON 序列化为表单中的一个文字字段，再自行解析。
       请求体与响应体各有自己的 Content-Type；上传表单后仍可以返回 JSON。
       curl 用 -F 会生成 multipart 和 boundary，通常不需要自己拼接这个请求头。
   对应代码：/documents/upload、/documents/metadata。

3. 问：怎样用 Pydantic 模型接收表单？Field 和 Form 的作用一样吗？
   答：本章写 data: LoginForm=Form()，由 Form 声明表单来源，模型组织字段和约束。
       Field(min_length=3) 约束字段长度，并不负责指定数据来自表单。
       仅写 data: LoginForm 时，这类模型参数通常按 JSON 请求体接收。
       /login/model 还保留了 before 校验器，因此 username 实际至少需要5个字符。
       before 接触未经字段校验的原始值，不能假定任意输入都能调用 len()。
   对应代码：LoginForm、/login/model。

4. 问：为什么用户名不合格时接口里的 print 没有执行？不传必填文件呢？
   答：FastAPI 先解析和校验请求参数，校验通过后才调用接口函数。
       所以缺少必填文件或表单字段不满足约束时，通常直接响应422，函数内的 print 不执行。
       loc=["body","username"] 指向请求体中的 username；缺少文件时通常指向 body/file。
       body 表示请求体位置，不代表请求体一定是 JSON。
       这是请求参数校验；后面在函数里手动校验 meta，发生阶段和错误路径会不同。
   对应代码：/login/model、/upload、/documents/metadata。

5. 问：model_dump() 返回哪些字段？登录接口直接返回它合适吗？
   答：默认会导出模型字段。本章 LoginForm 包含 username 和 password，所以都会返回。
       这里保留它用于观察模型；真实登录接口应明确控制响应字段，避免返回密码。
       只想返回用户名时，可以写 return {"username": data.username}。
   对应代码：/login 与 /login/model 的响应对比。

二、上传文件、编码与读取位置

6. 问：bytes 和 UploadFile 接收上传文件有什么区别？大文件选哪个？
   答：bytes 参数会拿到完整文件内容，适合小文件；文件越大，这份 bytes 的内存开销越大。
       UploadFile 提供 filename、content_type 和底层 file，还提供读取、定位、关闭方法，
       可以分块处理。底层临时文件能在内存与磁盘之间转存，因此更适合大文件处理。
       但选了 UploadFile 后仍调用不带大小的 read()，仍会把全部内容读成一份 bytes。
   对应代码：/upload/bytes、/upload、/upload/stream。

7. 问：UploadFile 的文件已经永久保存到 uploads 了吗？
   答：没有。它管理的是请求上传过程中使用的临时文件，较小内容可留在内存，
       超过临时文件阈值后可转存磁盘。这个临时位置不等于项目中的 uploads 目录。
       需要长期保留文件时，要自己确定目录和保存名，并把内容写入目标文件。
       用完应关闭上传文件，不能把临时文件当作长期存储。
   对应代码：/upload/stream 与 /documents/save。

8. 问：为什么上传 txt 后 read() 得到 bytes？字符数一定等于字节数吗？
   答：文件内容按字节读取，txt 后缀不会让 read() 自动解码为 str。
       len(content) 是字节数，解码后 len(text) 是 Python 字符串长度。
       例如“你好”在 UTF-8 中通常为6字节、2个字符串字符；ASCII 字符在 UTF-8 中为1字节。
       不能脱离编码、BOM、换行等条件比较整个文件的字节数与显示文字长度。
       encode 是文字到字节，decode 是字节到文字；本章不能把二者混为一谈。
   对应代码：/upload 中的 文件大小、字符数、内容数据类型。

9. 问：content.decode("utf-8") 为什么会报 UnicodeDecodeError？怎么处理？
   答：这批字节不能按当前指定的 UTF-8 规则解码，可能实际采用其他编码，也可能不是文本，
       或者数据不完整、已损坏。单凭报错中的某个字节，不能确定实际编码一定是 GBK。
       优先确认文件来源与编码约定，使用正确编码；也可以先统一转换为 UTF-8 再上传。
       接口应捕获解码失败，给出明确的400响应，而不是让预期输入问题变成未处理的500。
       errors="ignore" 会丢字节，errors="replace" 会替换字符，都不等于修复了原始编码。
   对应代码：/upload 中的 content.decode(encoding)。

10. 问：为什么检测到的编码可能是 None？chardet 能保证正确吗？
    答：文件通常没有一个必定存在、可直接读取的“编码类型”属性，chardet 是根据字节推测。
        None 表示它没有给出可用的文本编码判断，可能涉及非文本内容或样本特征不足等因素；
        具体结果也取决于检测器版本。None 不等于文件没有字节，更不等于无需编码。
        猜出一个名称也不保证正确：可能解码失败，也可能不报错却出现乱码。
        应结合文件来源、约定和检测结果判断；没有可靠依据时拒绝处理，不能盲目猜编码。
        本例遇到 None 返回400，不把 None 直接传给 decode。
    对应代码：detectd、encoding 与 encoding is None 分支。

11. 问：read() 连续读两次，为什么第二次长度是0？文件内容被清空了吗？
    答：没有清空。第一次从当前位置读到末尾后，读取位置留在末尾。
        第二次没有剩余内容，得到 b''，长度为0。file.file.tell() 查看当前字节位置，
        await file.seek(0) 回到开头后，可以再次读到相同内容。
        read(size) 也会移动位置，所以重复读取或交给另一个处理步骤前，要考虑当前位置。
    对应代码：/upload/read_position，第二次为0，第一次和第三次相同为 True。

12. 问：file.read() 与 file.file.read() 为什么写法不同？
    答：外层 file 是 UploadFile，await file.read(size) 调用它提供的异步方法；
        file.file 是底层同步文件对象，file.file.read(size) 直接同步读取，返回 bytes。
        两者操作同一份底层文件，共享读取位置；不是一份读内存、一份读另一个磁盘文件。
        本章同步保存函数在线程池中执行，因此里面使用 file.file.read()。
        在异步路由里读取 UploadFile 时，通常使用 await file.read()。
    对应代码：upload_stream 与 save_file_sync。

三、大文件分块、多文件与大小限制

13. 问：大文件如何避免一次性全部加载到内存？
    答：循环 read(chunk_size)，读一块、处理一块，再继续读，读到空 bytes 时退出。
        本例每块1024*1024字节，统计大小或直接写盘，不保留以前各块的完整内容。
        如果把每块追加到列表，最后 join，或者把全文放进响应，仍会积累整份文件的内容。
        分块限制的是业务循环的读取缓冲，不代表整个服务在并发上传时只占这一块内存。
    对应代码：/upload/stream、/documents/save。

14. 问：本章的“流式读取”是收到网络数据就立刻进入 while 吗？是流式响应吗？
    答：都不是。普通 UploadFile 参数先经过 multipart 接收和解析，随后接口函数才执行。
        本章 while 分块读取的是已接收的临时上传文件，返回的也是最终一次 JSON 响应。
        请求原始字节流的接收与 SSE/StreamingResponse 的流式输出属于另外的实现方式。
        学习路线第12章再学习流式输出，不能因为函数名含 stream 就把这些概念等同。
    对应代码：/upload/stream 与 upload_limited 后的原备注。

15. 问：chunk_size 与 max_size 有什么区别？1024*1024 是多少？
    答：chunk_size 决定一次最多读取多少字节，max_size 限制累计处理的整个文件大小。
        1024*1024字节严格称为1MiB；十进制1MB是1000*1000字节。
        保留原备注中的“1MB”便于对照，但本章表达式实际使用 MiB，响应也按 MiB 标注。
        /upload/limited 的上限是5MiB，/documents/save 的 MAX_UPLOAD_SIZE 是20MiB。
    对应代码：chunk_size、max_size、MAX_UPLOAD_SIZE。

16. 问：如何同时上传标题、分类和文件？如何上传多个文件？
    答：标题和分类使用 Form，文件使用 File，整个请求使用 multipart/form-data。
        多文件使用 list[UploadFile]，客户端以相同字段名重复发送多个文件，例如多个 files。
        外层 for 遍历文件，内层 while 分块读取；每个新文件的 size 都从0开始。
        结果列表只保存每个文件的信息，finally 中关闭所有上传文件。
    对应代码：/documents/upload、/upload/multiple。

17. 问：/docs 为什么把多文件显示成字符串数组？是后端不能接收文件吗？
    答：先检查实际参数类型和 /openapi.json，不能只凭页面控件判断后端。
        本次环境的文件数组 schema 与 Swagger UI 的识别存在兼容问题；
        为数组元素补充 type="string"、format="binary"，使文件控件能正确显示。
        json_schema_extra 调整文档描述，实际接收类型仍由 list[UploadFile] 决定。
        这是一处当前环境的兼容处理，不是所有版本都必须加的通用规则。
    对应代码：upload_multiple 的 File(...,json_schema_extra=...)。

18. 问：如何限制文件大小？正好等于上限时接收还是拒绝？
    答：每读一块就 total_size += len(chunk)，累计超过上限时抛出 HTTPException(413)。
        本章判断条件是 >，所以恰好等于上限可以接收；改成 >= 才会连等于也拒绝。
        超限后的正常 return 不再执行，finally 仍执行。80MiB 文件超过5MiB，返回413正常。
        保存时要先检查累计大小，再写当前块，并清理此前已经写出的不完整文件。
    对应代码：/upload/limited、save_file_sync。

19. 问：在接口内部设置5MiB限制，能保证服务器绝不接收80MiB请求吗？
    答：不能。这是在处理已接收的 UploadFile 时检查，multipart 解析可能已经接收了大文件。
        它能阻止业务继续处理、保存超限文件，但不等于接收层的请求体大小上限。
        要更早拒绝超大请求，还需在代理或请求接收层实施限制，并考虑整个请求的开销。
        文件大小与整个 multipart 请求体大小也不同，后者还含表单字段和分隔信息。
    对应代码：upload_limited 后的原备注。

四、同步、异步与线程池（结合本章疑问，后续对应路线第11章）

20. 问：文件保存接口只能写 def 吗？能不能用 async def？
    答：两种都可以，关键在于内部调用会不会阻塞事件循环。
        普通 open、底层 read 和 write 都是同步调用，直接放进 async def 不会自动变异步。
        普通 def 路由由 FastAPI 放在线程池执行；异步路由可以把同步读写整体交给线程池。
        本例采用 async def 路由，await run_in_threadpool(save_file_sync, file)。
        因此“用了同步文件操作”不等于“路由不能异步”，要说明同步工作在哪里执行。
    对应代码：save_file_sync、save_document。

21. 问：为什么 output.write(chunk) 不能加 await？会发生什么？
    答：普通二进制文件的 write(chunk) 返回写入字节数 int，不是可等待对象。
        await output.write(chunk) 会先调用 write，写入可能已经发生，然后因 await int 报错。
        await 不是把任意函数变为异步的开关。若用同步文件对象，可以在线程池执行写入，
        或像本章这样把整个同步保存循环放在线程池，避免逐块调度的额外开销。
    对应代码：save_file_sync 中的 f.write(chunk)。

22. 问：为什么线程池传 save_file_sync，而不是 save_file_sync(file)？
    答：run_in_threadpool(save_file_sync, file) 传入函数对象和参数，由工作线程调用函数。
        若写成 run_in_threadpool(save_file_sync(file))，Python 会先在当前线程执行函数，
        再把它的返回值当作函数传进去，既没有正确避开阻塞，也可能因为返回值不可调用报错。
        自己直接调用普通辅助函数时，FastAPI 不会自动把它移进线程池。
    对应代码：save_document 最后一行。

五、保存路径、open 与异常清理

23. 问：open 常用模式有哪些？为什么本章用 xb？
    答：r 读取，文件不存在报错；w 写入，存在时在打开阶段清空；a 追加；x 仅新建，存在报错。
        b 表示二进制模式，读写 bytes；文本模式读写 str，需要考虑 encoding。
        xb 组合“仅新建”和“二进制”，适合原样保存上传字节并拒绝覆盖重名文件。
        b 不代表把字节转为由0、1组成的字符串；二进制模式也不使用 encoding 参数。
        open 不会自动创建父目录，所以先 mkdir(parents=True, exist_ok=True)。
    对应代码：save_file_sync 中的 mkdir 和 with open(file_path, "xb")。

24. 问：为什么二进制写入后，打开 txt 仍看到原来的文字？编码怎么转变的？
    答：磁盘里保存的原本就是字节，f.write(chunk) 将上传字节原样写入，没有重新编码。
        编辑器打开时再按某种编码把这些字节解释成文字，所以看到的仍可能是原来的内容。
        比如 UTF-8 的“你”对应 E4 BD A0 这三个字节，二进制保存后这三个字节保持不变。
        修改后缀为 .txt 不会转换编码，也不会把图片等其他文件转换成文本。
    对应代码：save_file_sync 的 f.write(chunk) 和 save_name。

25. 问：为什么不直接用客户端 filename 保存？如何确定保存路径？
    答：filename 来自客户端，可能重名，也可能包含不应信任的路径内容。
        本章由服务器生成时间戳保存名，原始文件名只作为元信息返回。
        时间戳降低重名概率，但不严格保证唯一；xb 保证碰到已有文件时拒绝覆盖。
        Path(__file__).resolve().parent / "uploads" 相对代码所在目录定位；
        直接使用相对路径 uploads 则相对进程当前工作目录定位，两者可能不同。
    对应代码：UPLOAD_DIR、timestamp、save_name。

26. 问：with、finally、created 分别解决什么问题？with 会自动删除失败文件吗？
    答：with 保证离开代码块时关闭目标文件，不会自动删除已写出的文件。
        created 记录本次是否成功创建目标文件；发生异常时，只有为 True 才删除半成品。
        with 先关闭目标文件，except 再 unlink，finally 最后关闭上传临时文件。
        如果 xb 因重名报错，created 仍为 False，不能把原本就存在的文件误删。
        正常 return 和处理过程抛异常都要释放资源，因此统一在 finally 关闭上传文件。
    对应代码：save_file_sync 中的 created、with、except、finally。

27. 问：except Exception 会捕获 HTTPException 吗？为什么清理后要写 raise？
    答：会。HTTPException 也是 Python 异常，所以主动抛出的413、415也会进入这个 except。
        except 内裸 raise 重新抛出当前捕获的原异常，保留状态码，让上层生成对应响应。
        只清理而不 raise，异常就被吞掉；统一改抛500，则会把原本的413、415错误替换。
        finally 用于清理资源，不能在其中随意 return，否则可能覆盖正常返回或掩盖异常。
    对应代码：save_file_sync 的 except Exception as e 与裸 raise。

28. 问：检查 .txt 后缀和 text/plain，能证明文件内容真是文本吗？
    答：不能，二者都是客户端可控制的信息，只能作为本例的声明筛选条件。
        Path(...).suffix.lower() 取最后一个扩展名并统一大小写，guide.v1.txt 的后缀仍是 .txt。
        content_type 可能含参数，先按分号取主类型，如 text/plain; charset=utf-8。
        本章保存接口要求后缀 .txt 且声明 text/plain，否则415；它不鉴定真实内容。
        真实内容的格式解析、编码约定和更完整校验，需要按业务需求另行实现。
    对应代码：extension、declared_type 两处检查。

六、表单中的 JSON 与错误定位

29. 问：上传文件的同时，如何传带 title、tags 的结构化信息？
    答：将结构化信息序列化成 JSON 字符串，放在名为 meta 的 Form 字段中，文件仍用 File。
        例如 meta 填 {"title":"学习笔记","tags":["FastAPI","文件上传"]}。
        请求外层仍是 multipart/form-data，服务端先拿到 meta 字符串，
        再用 DocumentMeta.model_validate_json(meta) 解析 JSON 并按模型校验字段。
        不能直接把字符串当模型用；model_dump() 用于把校验后的模型导出为字典。
    对应代码：DocumentMeta、/documents/metadata。

30. 问：meta 的 JSON 写错，与 title 长度不足，是同一种错误吗？
    答：不是同一个原因。缺引号、括号等属于 JSON 语法错误；有效 JSON 中 title="笔记"
        则在模型字段校验时失败，因为2个字符达不到 min_length=3。
        两者都能产生 Pydantic ValidationError，本章捕获后统一转为 HTTP 422 并返回细节。
        这个模型是在接口函数内部手动调用的，若不处理异常，不能指望自动成为请求校验422。
        tags 使用 default_factory=list，未传时得到空列表，每个模型都有自己的默认列表。
    对应代码：DocumentMeta、model_validate_json、except ValidationError as e。

31. 问：为什么这次 loc 只有 ["title"]，没有 ["body","title"]？
    答：错误来自函数内部手动调用的 DocumentMeta，e.errors() 的路径从模型内部开始。
        它指向的是 meta 字符串解析后对象中的 title，所以本例返回 ["title"]。
        FastAPI 自动请求校验产生的路径才通常包含 body 等请求来源前缀。
        我们直接用 detail=e.errors() 返回，框架不会替这份自定义错误自动补上 body/meta。
    对应代码：/documents/metadata，本次“笔记”长度过小的实际返回。

32. 问：本章400、413、415、422分别表示什么？什么时候会出现500？
    答：本例400用于不能识别编码或不能按检测结果解码；413用于累计文件大小超限；
        415用于保存接口拒绝文件后缀或声明类型；422用于参数缺失、字段约束或 meta 校验失败。
        500通常来自未处理的服务器异常，不能把所有失败都统一当500，也不能吞掉异常。
        这些是本章各分支采用的响应约定，要能结合触发条件说明，而不是只背状态码名称。
    对应代码：各处 HTTPException 与 FastAPI 自动请求校验。

七、结合 AI 应用方向的综合题

33. 问：请讲一下你会如何实现一个 RAG 文档上传入口。
    答：先声明 Form 元信息与 UploadFile 参数，明确必填项和字段约束；
        按业务要求检查类型声明，分块统计大小，超限返回413；
        使用服务器生成的保存名和明确目录，分块保存，失败删除半成品并关闭资源；
        用模型校验结构化元信息，返回文档标识或已保存文件信息，避免返回整个大文件。
        文件保存是入口，后续还需要格式解析、切分、向量化和检索，本章没有实现这些流程。
        鉴权、数据库记录、后台处理等分别结合后续章节补齐，不能把上传成功当作完成 RAG。
    对应代码：/documents/upload、/documents/save、/documents/metadata。

34. 问：如何验证这个上传接口？只测试小文件成功是否足够？
    答：应覆盖成功与失败边界：正常文件、缺少必填参数、元信息过短或 JSON 错误、
        大小恰好等于上限、超过上限、后缀或声明类型不符合规则，以及保存中途失败。
        还应确认保存字节与上传一致、半成品被删除、已有同名文件没有被覆盖或误删。
        多文件要验证数量和每个文件的独立大小；/docs 控件异常时，还可检查 schema 并用 curl 验证。
        这些检查对应本章实际问题；更系统的自动化测试放到学习路线第15章继续学习。

"""

from fastapi import FastAPI,Form,File, HTTPException,UploadFile,status
from pydantic import BaseModel, Field, field_validator

app = FastAPI()

""" 普通表单 """
@app.post("/login")
async def login(
    username: str = Form(...,min_length=3),
    password: str = Form(...,min_length=6)
):
    return {"username": username}
""" 模型表单 """
class LoginForm(BaseModel):
    username: str = Field(...,min_length=3)
    password: str = Field(...,min_length=6)
    # 自定义数据效应，在模型效验前进行效验
    @field_validator("username",mode="before")
    # 这个自定义效验只是为了回顾知识点
    @classmethod
    def check_username(cls,name:str):
        if isinstance(name,str) and len(name) < 5:
            raise ValueError("用户名长度不能小于5")
        return name

@app.post("/login/model")
async def login(data: LoginForm=Form()):
    print("data的类型：",type(data).__name__)
    return data.model_dump()


""" 单文件上传 """
import chardet
@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    """实现单文件上传功能 File来自请求体中的文件，UploadFile是一个类，里面有filename、content_type、file等属性 """
    try:
        content = await file.read()
        print("file的类型：",type(file).__name__)
        # print("file的内容：",content.decode("utf-8"))
        # 根据文件字节内容推得出文件的编码类型----utf-8、gbk、gb2312、big5、iso-8859-1等
        detectd = chardet.detect(content)
        encoding = detectd["encoding"]
        if encoding is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                                 detail=f"无法识别文件编码类型,请检查文件内容，识别到的编码类型为：{encoding}")
        print("文件编码类型：",encoding)
        try:
            text = content.decode(encoding)
        except UnicodeDecodeError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                                detail="无法按检测结果解码，请确认文件的实际编码") from None
        result = {
            "文件名":file.filename,
            "文件编码":encoding,
            "文件类型":file.content_type,
            "文件大小":len(content),
            "文件内容":text,
            "字符数":len(text),
            "内容数据类型":type(text).__name__
        }
        return result
    finally:
        await file.close()

""" bytes接收小文件，与UploadFile对照 """
@app.post("/upload/bytes")
async def upload_as_bytes(file: bytes = File(...)):
    """FastAPI先读取完整内容，再把bytes交给函数；仅用于小文件对照。"""
    return {"文件大小":len(file),"内容数据类型":type(file).__name__}

@app.post("/upload/read_position")
async def read_position(file: UploadFile = File(...)):
    """记录文件的读取位置 read()方法会将文件的读取位置移动到文件末尾，tell()方法可以获取当前文件的读取位置,
    seek(0)方法可以设置文件的读取位置,0表示回到文件的开始地方,数字表示字节数"""
    try:
        # 读取文件内容
        first = await file.read()
        second = await file.read()
        # 获取文件的当前读取位置
        position = file.file.tell()

        # 设置文件的读取位置
        await file.seek(0)
        third = await file.read()

        result = {
            "第一次读取字节数":len(first),
            "第二次读取字节数":len(second),
            "第二次读取结果":repr(second),
            "当前读取位置":position,
            "第三次读取字节数":len(third),
            "第一次和第三次读取的内容是否相同":first == third
        
        }
        return result
    finally:
        await file.close()

@app.post("/upload/stream")
async def upload_stream(file: UploadFile = File(...)):
    """实现文件流式上传功能，适合大文件上传"""
    # 这里分块读取已接收的临时上传文件，最后一次返回JSON，不是流式响应。
    chunk_size = 1024 * 1024  # 每次读取1MB
    total_size = 0
    chunk_cnt = 0
    try:
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total_size += len(chunk)
            chunk_cnt += 1
            print(f"读取第{chunk_cnt}块数据，大小为{len(chunk)}字节")
        return {
                "文件名": file.filename,
                "文件类型": file.content_type,
                "总大小": f"{total_size/1024/1024} (MiB)",
                "块数": chunk_cnt
            }
    # 无论正常返回，还是处理过程中出现异常，都会执行关闭文件的代码。
    finally:
        await file.close()
    
""" File + Form 表单和文件混合使用 """
@app.post("/documents/upload")
async def upload_document(

    title: str = Form(...,min_length=3),
    category: str = Form("未分类"),
    file: UploadFile = File(...)
):
    """类型注解说明接收成什么类型，Form()、File() 说明从哪里接收。 """
    total_size = 0
    chunk_size = 1024 * 1024  # 每次读取1MB
    try:
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total_size += len(chunk)
        return {
            "标题": title,
            "分类": category,
            "文件名": file.filename,
            "文件类型": file.content_type,
            "总大小": f"{total_size/1024/1024} (MiB)"
        }
    finally:
        await file.close()

"""" 多文件上传 """
@app.post("/upload/multiple")
# files是一个列表，列表中的每个元素都是UploadFile对象，File(...)表示必须上传文件
async def upload_multiple(files: list[UploadFile] = File(...,
                          json_schema_extra={"items":{"type":"string","format":"binary"}}),
                          category: str = Form("未分类")):
    """ 实现多文件上传功能 """
    # json_schema_extra用于兼容本次/docs文件数组控件，实际接收类型仍是list[UploadFile]。
    results = []
    try:
        for file in files:
            size = 0
            chunk_size = 1024 * 1024  # 每次读取1MB
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break
                size += len(chunk)
            results.append({
                "文件名": file.filename,
                "文件类型": file.content_type,
                "文件大小": f"{size/1024/1024} (MiB)"
            })
        return {
            "分类": category,
            "文件数量": len(files),
            "文件信息": results
        }
    finally:
        for file in files:
            await file.close()

""" 文件大小上传限制 """
@app.post("/upload/limited")
async def upload_limited(file: UploadFile = File(...)):
    """实现文件大小上传限制功能"""
    max_size = 5 * 1024 * 1024  # 最大文件大小为5MB
    total_size = 0
    chunk_size = 1024 * 1024  # 每次读取1MB
    try:
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total_size += len(chunk)
            if total_size > max_size:
                raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                                    detail=f"文件大小超过限制，最大允许上传 {max_size/1024/1024} MiB")
        return {
            "文件名": file.filename,
            "文件类型": file.content_type,
            "总大小": f"{total_size/1024/1024} (MiB)"
        }
    finally:
        await file.close()
""" 对于这里的普通 UploadFile 接收方式，FastAPI 先接收并解析 multipart 表单，之后才执行接口函数。
文件由临时文件机制管理，较大内容可转存磁盘 """

from pathlib import Path
from datetime import datetime
from starlette.concurrency import run_in_threadpool

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
# 正式项目时这种应该写道配置文件里面
MAX_UPLOAD_SIZE = 20 * 1024 * 1024  # 最大上传文件大小为100MB
# 更正上一行原备注：表达式实际限制为20MiB，当前保留20MiB上限。

def save_file_sync(file:UploadFile):
    """保存文件到磁盘"""
    
    # 生成唯一时间戳，避免覆盖
    # 补充：时间戳不严格保证唯一，下面的xb负责拒绝覆盖已有文件。
    timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S-%f")
    save_name = f"{timestamp}.txt"
    # _filename = f"{timestamp}_{file.filename}"
    file_path = UPLOAD_DIR / save_name
    total_size = 0
    created = False
    try:
        # 限制文件类型
        # .suffix 用于获取文件名最后一个扩展名。
        extension = Path(file.filename or "").suffix.lower()

        if extension !=".txt":
            raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                                detail=f"不支持的文件类型: {extension}, 只允许上传 .txt 文件")
        # text/plain; charset=utf-8
        declared_type = (
            (file.content_type or "").split(";",1)[0].strip().lower()
        )
        if declared_type != "text/plain":
            raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                                detail ="文件声明类型必须为纯文本类型")


        # 检查上传目录是否存在，不存在则创建,存在就继续执行后面代码
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        with open(file_path, "xb") as f:
            # xb表示按二进制写入文件，如果文件已存在则抛出异常，因为我是以二进制形式读取的
            created = True
            while True:
                chunk = file.file.read(1024 * 1024)  # 每次读取1MB
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > MAX_UPLOAD_SIZE:
                    raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                                        detail=f"文件大小超过限制，最大允许上传 {MAX_UPLOAD_SIZE/1024/1024} MiB")
                f.write(chunk)
        return {
            "原始文件名": file.filename,
            "保存文件名": save_name,
            "文件大小": f"{total_size/1024/1024} (MiB)",
        }
    except Exception as e:
        if created:   # 这里应该为True，表示文件已经创建了，出现异常就删除文件，而不是not created
            file_path.unlink(missing_ok=True)  # 删除已创建的文件
        # 裸raise会重新抛出当前捕获的原异常；不重新抛出，异常就会被吞掉。
        raise   # 因为HTTPException也属于Python异常，所以进行到except时，异常已经被抛出，所以这里直接raise异常，交给上层处理
    finally:
        file.file.close()
@app.post("/documents/save")
async def save_document(file: UploadFile = File(...)):
    """异步保存文件到磁盘"""
    return  await run_in_threadpool(save_file_sync, file)



from pydantic import ValidationError

class DocumentMeta(BaseModel):
    title: str = Field(..., min_length=3)
    tags:list[str] = Field(default_factory=list)

@app.post("/documents/metadata")
async def upload_with_metadata(
    meta: str = Form(...),
    file: UploadFile = File(...)
):
    try:
        try:
            metadata = DocumentMeta.model_validate_json(meta)
        except ValidationError as e:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                                detail=e.errors()) from None
        return {
            "元信息":metadata.model_dump(),
            "文件名":file.filename,
        }
    finally:
        await file.close()
    