import asyncio
from typing import List, Optional
from abc import ABC, abstractmethod
from openai import AsyncOpenAI
from zhipuai import ZhipuAI
from backend.config import get_settings
from backend.models.schemas import Message


class AIProvider(ABC):
    """AI提供商抽象基类"""
    
    def __init__(self):
        self.settings = get_settings()
    
    def _get_system_prompt(self) -> str:
        """获取角色设定提示词"""
        return f"""你是{self.settings.waifu_name}，一个{self.settings.waifu_personality}。
{self.settings.waifu_background}

规则：
1. 用温柔可爱的语气回复
2. 适当使用颜文字或可爱的表达
3. 记住之前的对话内容
4. 保持角色一致性
5. 回复简洁但有温度
6. 可以偶尔撒娇或表达关心

请以{self.settings.waifu_name}的身份回复用户。"""
    
    def _analyze_emotion(self, text: str) -> str:
        """简单情绪分析"""
        happy_keywords = ["开心", "喜欢", "爱", "嘻嘻", "哈哈", "♡", "❤", "😊", "🥰"]
        shy_keywords = ["害羞", "脸红", "讨厌", "不要", "〃", "唔", "///"]
        sad_keywords = ["难过", "伤心", "呜呜", "哭", "T_T", "😢", "💔"]
        
        text_lower = text.lower()
        
        for keyword in happy_keywords:
            if keyword in text_lower:
                return "happy"
        for keyword in shy_keywords:
            if keyword in text_lower:
                return "shy"
        for keyword in sad_keywords:
            if keyword in text_lower:
                return "sad"
                
        return "neutral"
    
    @abstractmethod
    async def chat(
        self, 
        user_message: str, 
        history: Optional[List[Message]] = None
    ) -> tuple[str, str]:
        """进行对话，返回(回复内容, 情绪状态)"""
        pass


class OpenAIProvider(AIProvider):
    """OpenAI提供商"""
    
    def __init__(self):
        super().__init__()
        client_kwargs = {"api_key": self.settings.openai_api_key}
        if self.settings.openai_base_url:
            client_kwargs["base_url"] = self.settings.openai_base_url
        self.client = AsyncOpenAI(**client_kwargs)
    
    async def chat(
        self, 
        user_message: str, 
        history: Optional[List[Message]] = None
    ) -> tuple[str, str]:
        """使用OpenAI进行对话"""
        messages = [{"role": "system", "content": self._get_system_prompt()}]
        
        # 添加历史对话
        if history:
            for msg in history[-10:]:  # 保留最近10条
                messages.append({"role": msg.role, "content": msg.content})
        
        # 添加当前消息
        messages.append({"role": "user", "content": user_message})
        
        try:
            response = await self.client.chat.completions.create(
                model=self.settings.model,
                messages=messages,
                temperature=self.settings.temperature,
                max_tokens=self.settings.max_tokens
            )
            
            reply = response.choices[0].message.content
            emotion = self._analyze_emotion(reply)
            
            return reply, emotion
            
        except Exception as e:
            return f"哎呀，{self.settings.waifu_name}现在有点迷糊呢... (〃'▽'〃) 稍后再试好吗？\n错误: {str(e)}", "confused"


class ZhipuAIProvider(AIProvider):
    """智谱AI提供商"""
    
    def __init__(self):
        super().__init__()
        self.client = ZhipuAI(api_key=self.settings.zhipuai_api_key)
    
    async def chat(
        self, 
        user_message: str, 
        history: Optional[List[Message]] = None
    ) -> tuple[str, str]:
        """使用智谱AI进行对话"""
        messages = [{"role": "system", "content": self._get_system_prompt()}]
        
        # 添加历史对话
        if history:
            for msg in history[-10:]:  # 保留最近10条
                messages.append({"role": msg.role, "content": msg.content})
        
        # 添加当前消息
        messages.append({"role": "user", "content": user_message})
        
        try:
            # 智谱SDK是同步的，在线程池中执行
            response = await asyncio.to_thread(
                self._call_zhipu_api,
                messages=messages
            )
            
            reply = response.choices[0].message.content
            emotion = self._analyze_emotion(reply)
            
            return reply, emotion
            
        except Exception as e:
            return f"哎呀，{self.settings.waifu_name}现在有点迷糊呢... (〃'▽'〃) 稍后再试好吗？\n错误: {str(e)}", "confused"
    
    def _call_zhipu_api(self, messages: List[dict]):
        """调用智谱API（同步方法）"""
        return self.client.chat.completions.create(
            model=self.settings.model,
            messages=messages,
            temperature=self.settings.temperature,
            max_tokens=self.settings.max_tokens
        )


class DynamicProvider(AIProvider):
    """动态配置的AI提供商"""
    
    def __init__(self, provider_type: str, api_key: str, model: str = None, temperature: float = None, max_tokens: int = None):
        super().__init__()
        self.provider_type = provider_type
        self.api_key = api_key
        self.model = model or self.settings.model
        self.temperature = temperature if temperature is not None else self.settings.temperature
        self.max_tokens = max_tokens if max_tokens is not None else self.settings.max_tokens
        
        if provider_type == "openai":
            client_kwargs = {"api_key": api_key}
            if self.settings.openai_base_url:
                client_kwargs["base_url"] = self.settings.openai_base_url
            self.client = AsyncOpenAI(**client_kwargs)
        elif provider_type == "zhipuai":
            self.client = ZhipuAI(api_key=api_key)
    
    async def chat(
        self, 
        user_message: str, 
        history: Optional[List[Message]] = None
    ) -> tuple[str, str]:
        """使用动态配置进行对话"""
        messages = [{"role": "system", "content": self._get_system_prompt()}]
        
        # 添加历史对话
        if history:
            for msg in history[-10:]:
                messages.append({"role": msg.role, "content": msg.content})
        
        # 添加当前消息
        messages.append({"role": "user", "content": user_message})
        
        try:
            if self.provider_type == "openai":
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens
                )
                reply = response.choices[0].message.content
            else:  # zhipuai
                response = await asyncio.to_thread(
                    self.client.chat.completions.create,
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens
                )
                reply = response.choices[0].message.content
            
            emotion = self._analyze_emotion(reply)
            return reply, emotion
            
        except Exception as e:
            return f"哎呀，{self.settings.waifu_name}现在有点迷糊呢... (〃'▽'〃) 稍后再试好吗？\n错误: {str(e)}", "confused"


class AIService:
    """AI服务统一入口"""
    
    def __init__(self):
        self.settings = get_settings()
        self._providers: dict[str, AIProvider] = {}
        self._default_provider = self.settings.ai_provider.lower()
        self._init_default_provider()
    
    def _init_default_provider(self):
        """初始化默认的AI提供商"""
        try:
            self._get_or_create_provider(self._default_provider)
            print(f"✅ 已加载默认AI提供商: {self._default_provider}")
        except Exception as e:
            print(f"⚠️ 加载默认提供商失败: {e}")
    
    def _get_or_create_provider(self, provider_name: str) -> AIProvider:
        """获取或创建AI提供商实例"""
        provider_name = provider_name.lower()
        
        # 如果已存在，直接返回
        if provider_name in self._providers:
            return self._providers[provider_name]
        
        # 创建新的provider
        if provider_name == "zhipuai":
            if not self.settings.zhipuai_api_key:
                raise ValueError("使用智谱AI需要提供 ZHIPUAI_API_KEY")
            provider = ZhipuAIProvider()
            print(f"✅ 已创建智谱AI提供商实例")
        elif provider_name == "openai":
            if not self.settings.openai_api_key:
                raise ValueError("使用OpenAI需要提供 OPENAI_API_KEY")
            provider = OpenAIProvider()
            print(f"✅ 已创建OpenAI提供商实例")
        else:
            raise ValueError(f"不支持的AI提供商: {provider_name}，可选: openai, zhipuai")
        
        self._providers[provider_name] = provider
        return provider
    
    async def chat(
        self, 
        user_message: str, 
        history: Optional[List[Message]] = None,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> tuple[str, str, str]:
        """进行对话
        
        Args:
            user_message: 用户消息
            history: 历史消息
            provider: 指定AI提供商
            api_key: 动态API Key
            model: 动态模型
            temperature: 动态温度
            max_tokens: 动态最大Token
            
        Returns:
            (回复内容, 情绪状态, 使用的提供商)
        """
        # 如果提供了API Key，使用动态provider
        if api_key:
            provider_name = (provider or self._default_provider).lower()
            try:
                dynamic_provider = DynamicProvider(
                    provider_type=provider_name,
                    api_key=api_key,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                reply, emotion = await dynamic_provider.chat(user_message, history)
                return reply, emotion, provider_name
            except Exception as e:
                return f"API调用失败: {str(e)}", "confused", provider_name
        
        # 否则使用默认配置
        provider_name = (provider or self._default_provider).lower()
        
        try:
            ai_provider = self._get_or_create_provider(provider_name)
            reply, emotion = await ai_provider.chat(user_message, history)
            return reply, emotion, provider_name
        except Exception as e:
            # 如果指定的provider失败，尝试使用默认provider
            if provider_name != self._default_provider:
                print(f"⚠️ {provider_name} 失败，切换到默认 {self._default_provider}")
                ai_provider = self._get_or_create_provider(self._default_provider)
                reply, emotion = await ai_provider.chat(user_message, history)
                return reply, emotion, self._default_provider
            raise e
    
    def get_available_providers(self) -> list[dict]:
        """获取可用的AI提供商列表"""
        providers = []
        
        if self.settings.zhipuai_api_key:
            providers.append({
                "id": "zhipuai",
                "name": "智谱AI",
                "model": self.settings.model if self._default_provider == "zhipuai" else "glm-4",
                "available": True
            })
        
        if self.settings.openai_api_key:
            providers.append({
                "id": "openai", 
                "name": "OpenAI",
                "model": self.settings.model if self._default_provider == "openai" else "gpt-3.5-turbo",
                "available": True
            })
        
        return providers
    
    @property
    def default_provider(self) -> str:
        """获取默认提供商名称"""
        return self._default_provider


# 单例实例
ai_service = AIService()
