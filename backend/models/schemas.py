from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class Message(BaseModel):
    """单条消息"""
    role: str = Field(..., description="消息角色: user/assistant/system")
    content: str = Field(..., description="消息内容")
    timestamp: Optional[datetime] = Field(default_factory=datetime.now, description="时间戳")


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(..., min_length=1, max_length=2000, description="用户消息")
    conversation_id: Optional[str] = Field(default=None, description="会话ID")
    provider: Optional[str] = Field(default=None, description="AI提供商: openai, zhipuai。不传则使用默认配置")
    api_key: Optional[str] = Field(default=None, description="API Key，不传则使用环境变量配置")
    model: Optional[str] = Field(default=None, description="模型名称，不传则使用默认配置")
    temperature: Optional[float] = Field(default=None, description="温度参数，不传则使用默认配置")
    max_tokens: Optional[int] = Field(default=None, description="最大Token数，不传则使用默认配置")
    

class ChatResponse(BaseModel):
    """聊天响应"""
    reply: str = Field(..., description="AI回复内容")
    conversation_id: str = Field(..., description="会话ID")
    emotion: Optional[str] = Field(default="happy", description="情绪状态")
    provider: str = Field(default="zhipuai", description="当前使用的AI提供商")
    

class Conversation(BaseModel):
    """对话会话"""
    id: str = Field(..., description="会话ID")
    messages: List[Message] = Field(default_factory=list, description="消息列表")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")
