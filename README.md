# Waifu Project - 电子女友项目结构

## 项目概述
一个简单的 AI 对话机器人，模拟可爱女友的互动体验。

## 目录结构

```
waifu-project/
├── backend/                 # 后端服务
│   ├── config.py           # 配置文件（API Key 等）
│   ├── main.py            # FastAPI 入口
│   ├── routes/            # 路由模块
│   │   └── chat.py       # 对话接口
│   ├── services/          # 业务逻辑
│   │   └── ai_service.py  # AI 调用封装
│   └── models/            # 数据模型
│       └── schemas.py     # Pydantic 模型
├── frontend/               # 前端应用
│   ├── src/
│   │   ├── components/   # UI 组件
│   │   │   └── ChatBox.vue
│   │   ├── assets/       # 静态资源
│   │   ├── App.vue
│   │   └── main.js
│   └── package.json
├── .env                   # 环境变量（敏感信息）
├── .env.example           # 环境变量模板
└── README.md             # 项目说明
```

## 技术栈

- **后端**：Python + FastAPI
- **AI**：OpenAI GPT-3.5-turbo（或可替换为 Claude/Ollama）
- **前端**：Vue 3 + Vite（可选）

## 快速开始

1. 复制 `.env.example` 为 `.env`，填入 API Key
2. 安装依赖：`pip install -r requirements.txt`
3. 启动后端：`python backend/main.py`
4. 接口：`POST /api/chat`

## 可扩展方向

- Telegram Bot 版
- 桌面客户端（Electron）
- 语音回复（ElevenLabs）
- 头像立绘（AI 生图）
- 多角色性格切换
