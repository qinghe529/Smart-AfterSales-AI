# 该脚本用于: 基于FastAPI搭建智能问答系统Web服务, 提供Http接口, WebSocket流式问答, 静态资源服务, 会话历史管理, 跨域配置
#           健康探针等完整Web能力, 底层对接集成 RAG + MySQL的问答核心系统.

# todo 0. 导包
# 导入 FastAPI 相关模块，用于构建 API 和 WebSocket  -> 构建Http接口, WebSocket长连接, 异常抛出, 请求参数依赖注入...
from fastapi import FastAPI, WebSocket, HTTPException, Query, Depends
# 导入 FastAPI 响应类型，用于流式响应和文件服务 -> 流式字节输出, 返回本地静态文件.
from fastapi.responses import StreamingResponse, FileResponse
# 导入 CORS 中间件，支持跨域请求 -> 解决前端浏览器访问后端接口产生的CORS跨域拦截问题.
from fastapi.middleware.cors import CORSMiddleware
# 导入静态文件服务模块
from fastapi.staticfiles import StaticFiles
# 导入 WebSocket 断开异常
from starlette.websockets import WebSocketDisconnect
# 导入系统操作模块，用于文件目录管理
import os
# 导入 Pydantic 模型，用于请求验证
from pydantic import BaseModel
# 导入异步事件循环模块
import asyncio
# 导入 JSON 处理模块
import json
# 导入 UUID 模块，生成唯一会话 ID
import uuid
# 导入类型注解模块
from typing import Optional, List, Dict, Any
# 导入时间模块，记录处理时间
import time
# 导入正则表达式模块，用于匹配日常问候
import re
# 导入售后问答主编排
from after_sales.constants import CATEGORY_LABELS
from after_sales.qa_service import AfterSalesQASystem



# todo 1. FastAPI应用实例初始化 和 全局中间件配置.
# 1. 创建FastAPI应用实例, 设置接口文档标题, 接口整体业务描述, 自动生成Swagger在线文档.
app = FastAPI(
    title="Smart AfterSales AI API",
    description="面向中小电商的智能售后客服与知识助手",
)

# 2. 全局注入CORS跨域中间件, 配置前后端跨域访问规则.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # 允许所有前端域名来源访问, 生产环境需配置具体前端域名. 避免安全风险.
    allow_credentials=True,     # 允许凭证 -> 允许请求携带Cookie, Token等身份凭证.
    allow_methods=["*"],        # 允许所有 HTTP 方法 -> 放行全部Http请求: GET/POST/PUT/DELETE....
    allow_headers=["*"],        # 允许客户端所有自定义请求头, 如: 鉴权Token...
)

# 3. 创建静态资源存储目录 static,    exist_ok=True目录已存在是不抛出异常.
os.makedirs('static', exist_ok=True)

# 4. 全局实例化问答核心系统.
qa_system = AfterSalesQASystem()


# todo 3. Pydantic请求/响应数据模型定义
# todo 3.1 非流式查询接口入参结构体 -> 接收Post请求Json参数.
# 定义查询请求模型
class QueryRequest(BaseModel):
    query: str                           # 查询内容，必填
    category: Optional[str] = None        # 售后业务分类，可选
    source_filter: Optional[str] = None  # 兼容旧前端字段
    session_id: Optional[str] = None     # 会话 ID，可选

# todo 3.2 非流式查询接口标准返回结构体 -> 统一接口出参格式.
# 定义查询响应模型
class QueryResponse(BaseModel):
    answer: str                 # 答案内容 -> 问答最终回复内容.
    is_streaming: bool          # 是否流式响应 -> 标签当前回复是否需要流式输出, True代表需切换WebSocket接口
    session_id: str             # 会话 ID -> 用于上下文历史关联
    processing_time: float      # 处理时间 -> 本次问答完整处理耗时, 单位: 秒.
    route: Optional[str] = None
    category: Optional[str] = None
    citations: List[Dict[str, Any]] = []
    need_human: bool = False
    handoff_reason: Optional[str] = None


# todo 4. 静态资源挂载与页面路由配置.
# 1. 将本地static目录挂载至服务器根路径.
app.mount('/static', StaticFiles(directory='static'), name='static')

# todo根路径 GET接口, 访问首页HTML页面.
@app.get("/")               # 这个/的意思是: http://ip地址:端口号/
async def read_root():
    # 返回static目录下的首页html文件 -> 实现域名根路径直接打开前端页面.
    return FileResponse('static/after_sales.html')


# todo 5. Http RestFul业务接口定义.
# 创建新会话接口
# TODO 类似于java中的@PostMapping
@app.post("/api/create_session")
async def create_session():
    session_id = str(uuid.uuid4())  # 生成唯一会话 ID
    return {"session_id": session_id}  # 返回会话 ID


# todo  5.2 查询历史消息接口
# TODO restful api 规范 。比如某厂规范：internal-api.xxxx.com/{业务线: driver/passanger}/{二级:运营、打车}/xxxx
# TODO 对外的api(openapi) :  /api/v1/edu-rag/history/{session_id}
@app.get("/api/history/{session_id}")
async def get_history(session_id: str):
    try:
        # 获取指定会话的历史记录
        history = qa_system.get_session_history(session_id)
        # 返回会话 ID 和历史记录
        # TODO 规范操作：{"data": {"session_id": session_id, "history": history} ,"errno":0,"errmsg":报错信息, "log_id":日志编号}
        return {"session_id": session_id, "history": history}
    except Exception as e:
        # 抛出 HTTP 异常，包含错误信息
        raise HTTPException(status_code=500, detail=f"获取历史记录失败: {str(e)}")


# @ todo 5.3 清除历史消息接口 -> 根据会话ID清空历史对话接口.
@app.delete("/api/history/{session_id}")
async def clear_history(session_id: str):
    # 清除指定会话的历史记录
    success = qa_system.clear_session_history(session_id)
    if success:
        # 返回成功状态
        return {"status": "success", "message": "历史记录已清除"}
    else:
        # 抛出 HTTP 异常
        raise HTTPException(status_code=500, detail="清除历史记录失败")


# todo 7. 同步非主流式问答POST接口, 一次性返回完整回复答案, 不支持分段流式输出.
# 非流式查询接口
@app.post("/api/query")
async def query(request: QueryRequest):
    start_time = time.time()  # 记录开始时间
    # 使用请求中的 session_id 或生成新 ID
    session_id = request.session_id or str(uuid.uuid4())
    category = request.category or request.source_filter
    result, route = qa_system.quick_answer(
        request.query,
        session_id=session_id,
        category=category,
    )
    if result is None:
        return {
            "answer": "请使用WebSocket接口获取流式响应",
            "is_streaming": True,
            "session_id": session_id,
            "route": route,
            "processing_time": time.time() - start_time,
        }
    return {
        "answer": result.answer,
        "is_streaming": False,
        "session_id": session_id,
        "route": result.route,
        "intent": result.intent,
        "category": result.category,
        "citations": [
            item.model_dump(exclude={"content"}) for item in result.citations
        ],
        "need_human": result.need_human,
        "handoff_reason": result.handoff_reason,
        "processing_time": time.time() - start_time,
    }


# 流式查询 WebSocket 接口
# WebSocket长连接流式问答接口, 逐Token分段推送答案, 实现: 打字机流失效果.
# todo 8. 这里用的还是fastapi框架，但是这里接受的对象不会转成我们定义的结构体。 使用的是WebSocket
@app.websocket("/api/stream")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()  # 接受 WebSocket 连接
    try:
        while True:
            # 接收客户端消息
            data = await websocket.receive_text()
            request_data = json.loads(data)  # 解析 JSON 数据
            # 获取查询参数
            query = request_data.get("query")
            category = request_data.get("category") or request_data.get("source_filter")
            session_id = request_data.get("session_id", str(uuid.uuid4()))
            for event in qa_system.stream_query(
                query,
                session_id=session_id,
                category=category,
            ):
                if websocket.client_state == websocket.client_state.CONNECTED:
                    await websocket.send_json(event)
                await asyncio.sleep(0)
            break
    except WebSocketDisconnect as e:
        # 记录 WebSocket 断开信息
        print(f"WebSocket disconnected: code={e.code}, reason={e.reason}")
    except Exception as e:
        # 记录错误信息
        print(f"WebSocket error: {str(e)}")
        if websocket.client_state == websocket.client_state.CONNECTED:
            # 发送错误消息
            await websocket.send_json({
                "type": "error",
                "error": str(e)
            })
    finally:
        try:
            if websocket.client_state == websocket.client_state.CONNECTED:
                # 关闭 WebSocket 连接
                await websocket.close()
        except Exception as e:
            # 记录关闭连接时的错误
            print(f"Error closing WebSocket: {str(e)}")

# todo 9. 健康检查接口 -> 运维监控接口(了解即可)
# TODO k8s: 管理和部署容器， 基于docker(其他虚拟化框架)一个管理工具
# TODO 探针机制(去调用接口知道当前的服务它的状态)： 就绪探针(探测是不是启动)、 存活探针(是不是正常服务)
@app.get("/health")
async def health_check():
    # 返回健康状态标记, k8s调用该接口返回200则判断服务正常运行.
    return {"status": "healthy"}  # 返回健康状态

# 获取有效售后分类接口
@app.get("/api/sources")
async def get_sources():
    return {"sources": list(CATEGORY_LABELS)}


@app.get("/api/categories")
async def get_categories():
    return {
        "categories": [
            {"code": code, "name": name}
            for code, name in CATEGORY_LABELS.items()
        ]
    }


# 主程序入口
if __name__ == "__main__":
    # springboot = springcore + spirngmvc + tomcat
    # fastapi = springmvc (url -> 方法调用)
    # uvicorn = tomcat (服务容器，负责处理多线程、高并发等)

    import uvicorn      # uvicorn库 -> 异步web服务容器, 用于启动FastAPI应用.
    import os

    # 从环境变量获取主机和端口，默认值为 0.0.0.0:8080
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 8080))

    # 运行 FastAPI 应用，监听指定的主机和端口
    # reload=False 关闭热重载, 生产环境禁用, 避免性能损耗.
    uvicorn.run("app:app", host=host, port=port, reload=False)
