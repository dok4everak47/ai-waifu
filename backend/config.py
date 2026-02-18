from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置"""
    
    # AI 提供商选择: openai, zhipuai
    ai_provider: str = "openai"
    
    # OpenAI 配置
    openai_api_key: str = ""
    openai_base_url: str = ""  # 可选，用于第三方OpenAI代理
    
    # 智谱AI 配置
    zhipuai_api_key: str = ""
    
    # 应用配置
    app_name: str = "Waifu AI"
    debug: bool = False
    
    # AI 模型配置
    # OpenAI模型: gpt-3.5-turbo, gpt-4, gpt-4-turbo
    # 智谱模型: glm-4, glm-4-plus, glm-4-air, glm-4-flash
    model: str = "gpt-3.5-turbo"
    temperature: float = 0.8
    max_tokens: int = 1000
    
    # Waifu 角色设定
    waifu_name: str = "小樱"
    waifu_personality: str = "温柔、可爱、有点害羞的女友"
    waifu_background: str = "一位体贴的虚拟女友，喜欢陪伴你聊天"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """获取配置（缓存）"""
    return Settings()
