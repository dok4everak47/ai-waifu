from fastapi import APIRouter, HTTPException
from typing import List
import uuid

from backend.models.schemas import ChatRequest, ChatResponse, Message, Conversation
from backend.models.database import db
from backend.services.ai_service import ai_service, DynamicProvider

router = APIRouter(prefix="/api", tags=["chat"])


def db_conversation_to_schema(db_conv) -> Conversation:
    """将数据库会话转换为Pydantic模型"""
    messages_data = db_conv.get_messages()
    messages = [
        Message(role=msg["role"], content=msg["content"], timestamp=msg.get("timestamp"))
        for msg in messages_data
    ]
    return Conversation(
        id=db_conv.id,
        messages=messages,
        created_at=db_conv.created_at,
        updated_at=db_conv.updated_at
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    聊天接口
    
    - **message**: 用户发送的消息
    - **conversation_id**: 可选，会话ID（不传则创建新会话）
    """
    try:
        # 获取或创建会话
        if request.conversation_id:
            db_conv = db.get_conversation(request.conversation_id)
            if db_conv:
                conversation = db_conversation_to_schema(db_conv)
            else:
                conversation_id = str(uuid.uuid4())
                db.create_conversation(conversation_id)
                conversation = Conversation(id=conversation_id)
        else:
            conversation_id = str(uuid.uuid4())
            db.create_conversation(conversation_id)
            conversation = Conversation(id=conversation_id)
        
        # 添加用户消息到数据库
        db.add_message(conversation.id, "user", request.message)
        
        # 获取历史消息用于AI调用
        db_conv = db.get_conversation(conversation.id)
        history_messages = db_conv.get_messages()[:-1] if db_conv else []
        history = [
            Message(role=msg["role"], content=msg["content"])
            for msg in history_messages
        ]
        
        # 调用AI服务，传入动态配置
        reply, emotion, used_provider = await ai_service.chat(
            user_message=request.message,
            history=history,
            provider=request.provider,
            api_key=request.api_key,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens
        )
        
        # 添加AI回复到数据库
        db.add_message(conversation.id, "assistant", reply)
        
        return ChatResponse(
            reply=reply,
            conversation_id=conversation.id,
            emotion=emotion,
            provider=used_provider
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"聊天服务出错: {str(e)}")


@router.get("/chat/{conversation_id}/history")
async def get_history(conversation_id: str):
    """获取会话历史"""
    db_conv = db.get_conversation(conversation_id)
    if not db_conv:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return db_conversation_to_schema(db_conv)


@router.get("/conversations")
async def get_all_conversations():
    """获取所有会话列表"""
    return db.get_all_conversations()


@router.delete("/chat/{conversation_id}")
async def clear_conversation(conversation_id: str):
    """清除会话"""
    success = db.delete_conversation(conversation_id)
    if success:
        return {"message": "会话已清除"}
    return {"message": "会话不存在或已清除"}


@router.get("/providers")
async def get_providers():
    """获取可用的AI提供商列表"""
    return {
        "providers": ai_service.get_available_providers(),
        "default": ai_service.default_provider
    }


@router.post("/config/test")
async def test_config(config: dict):
    """测试API配置"""
    try:
        provider = config.get("provider", "zhipuai")
        api_key = config.get("api_key")
        model = config.get("model", "glm-4")
        
        if not api_key:
            return {"success": False, "error": "API Key不能为空"}
        
        # 创建动态provider并测试
        dynamic_provider = DynamicProvider(
            provider_type=provider,
            api_key=api_key,
            model=model
        )
        
        # 发送测试消息
        reply, emotion = await dynamic_provider.chat("你好，这是一个测试消息")
        
        return {
            "success": True,
            "provider": provider,
            "model": model,
            "reply_preview": reply[:100] + "..." if len(reply) > 100 else reply
        }
        
    except Exception as e:
        return {"success": False, "error": str(e)}
