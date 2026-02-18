<template>
  <div class="chat-container">
    <div class="chat-header">
      <div class="avatar">
        <span class="avatar-emoji">{{ emotionEmoji }}</span>
      </div>
      <div class="info">
        <h3>{{ waifuName }}</h3>
        <span class="status" :class="{ online: isOnline }">
          {{ isOnline ? '在线' : '离线' }}
        </span>
      </div>
      <div class="provider-selector">
        <select v-model="selectedProvider" @change="onProviderChange" :disabled="isLoading">
          <option v-for="p in availableProviders" :key="p.id" :value="p.id">
            {{ p.name }}
          </option>
        </select>
        <span class="provider-badge" :class="selectedProvider">{{ selectedProvider === 'zhipuai' ? '智谱' : 'OpenAI' }}</span>
      </div>
      <button @click="showSettings = true" class="settings-btn" title="设置">
        ⚙️
      </button>
      <button v-if="conversationId" @click="clearChat" class="clear-btn" title="清空对话">
        🗑️
      </button>
    </div>

    <!-- 设置弹窗 -->
    <div v-if="showSettings" class="settings-modal" @click.self="showSettings = false">
      <div class="settings-content">
        <div class="settings-header">
          <h3>⚙️ API 设置</h3>
          <button @click="showSettings = false" class="close-btn">✕</button>
        </div>
        
        <div class="settings-body">
          <div class="setting-item">
            <label>AI 提供商</label>
            <select v-model="config.provider" @change="onConfigProviderChange">
              <option value="zhipuai">智谱AI</option>
              <option value="openai">OpenAI</option>
            </select>
          </div>

          <div class="setting-item">
            <label>API Key</label>
            <input 
              v-model="config.apiKey" 
              :type="showApiKey ? 'text' : 'password'" 
              placeholder="输入你的API Key"
            />
            <button @click="showApiKey = !showApiKey" class="toggle-btn">
              {{ showApiKey ? '隐藏' : '显示' }}
            </button>
          </div>

          <div class="setting-item">
            <label>模型选择</label>
            <select v-model="config.model">
              <option v-for="model in availableModels" :key="model" :value="model">
                {{ model }}
              </option>
            </select>
          </div>

          <div class="setting-item">
            <label>温度 ({{ config.temperature }})</label>
            <input 
              type="range" 
              v-model="config.temperature" 
              min="0" 
              max="2" 
              step="0.1"
            />
            <small>值越高回复越随机，越低越确定</small>
          </div>

          <div class="setting-item">
            <label>最大Token ({{ config.maxTokens }})</label>
            <input 
              type="range" 
              v-model="config.maxTokens" 
              min="100" 
              max="4000" 
              step="100"
            />
          </div>
        </div>

        <div class="settings-footer">
          <button @click="saveConfig" class="save-btn">💾 保存配置</button>
          <button @click="testConnection" class="test-btn" :disabled="testing">
            {{ testing ? '测试中...' : '🔌 测试连接' }}
          </button>
        </div>
      </div>
    </div>

    <div class="chat-messages" ref="messagesContainer">
      <div v-if="messages.length === 0" class="welcome-message">
        <div class="welcome-avatar">💕</div>
        <div class="welcome-text">
          <p>嗨！我是{{ waifuName }} ✨</p>
          <p>有什么想和我聊的吗？</p>
        </div>
      </div>

      <div
        v-for="(msg, index) in messages"
        :key="index"
        class="message"
        :class="msg.role"
      >
        <div class="message-avatar">
          {{ msg.role === 'user' ? '👤' : emotionEmoji }}
        </div>
        <div class="message-content">
          <div class="message-bubble">
            <p>{{ msg.content }}</p>
          </div>
          <span class="message-time">{{ formatTime(msg.timestamp) }}</span>
        </div>
      </div>

      <div v-if="isLoading" class="message assistant typing">
        <div class="message-avatar">{{ emotionEmoji }}</div>
        <div class="message-content">
          <div class="message-bubble">
            <div class="typing-indicator">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="error" class="error-message">
      {{ error }}
    </div>

    <div class="chat-input">
      <input
        v-model="inputMessage"
        @keyup.enter="sendMessage"
        placeholder="输入消息..."
        :disabled="isLoading"
        ref="inputRef"
      />
      <button
        @click="sendMessage"
        :disabled="!inputMessage.trim() || isLoading"
        class="send-btn"
      >
        {{ isLoading ? '发送中...' : '发送 💌' }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch } from 'vue'
import axios from 'axios'

// API 配置
const API_BASE_URL = 'http://localhost:8000'

// 状态
const messages = ref([])
const inputMessage = ref('')
const isLoading = ref(false)
const isOnline = ref(true)
const error = ref('')
const conversationId = ref('')
const emotion = ref('happy')
const messagesContainer = ref(null)
const inputRef = ref(null)

// API提供商状态
const selectedProvider = ref('zhipuai')
const availableProviders = ref([
  { id: 'zhipuai', name: '智谱AI' },
  { id: 'openai', name: 'OpenAI' }
])

// 设置面板状态
const showSettings = ref(false)
const showApiKey = ref(false)
const testing = ref(false)
const config = ref({
  provider: 'zhipuai',
  apiKey: '',
  model: 'glm-4',
  temperature: 0.8,
  maxTokens: 1000
})

// 可用模型列表
const providerModels = {
  zhipuai: ['glm-4', 'glm-4-plus', 'glm-4-air', 'glm-4-flash'],
  openai: ['gpt-3.5-turbo', 'gpt-4', 'gpt-4-turbo']
}

const availableModels = computed(() => {
  return providerModels[config.value.provider] || providerModels.zhipuai
})

// 计算属性
const waifuName = ref('小樱')

const emotionEmoji = computed(() => {
  const emojis = {
    happy: '💕',
    shy: '💗',
    sad: '💔',
    confused: '💭',
    neutral: '✨'
  }
  return emojis[emotion.value] || '💕'
})

// 导入 computed
import { computed } from 'vue'

// 方法
const sendMessage = async () => {
  const message = inputMessage.value.trim()
  if (!message || isLoading.value) return

  // 添加用户消息
  messages.value.push({
    role: 'user',
    content: message,
    timestamp: new Date()
  })

  inputMessage.value = ''
  isLoading.value = true
  error.value = ''

  // 滚动到底部
  await nextTick()
  scrollToBottom()

  try {
    const response = await axios.post(`${API_BASE_URL}/api/chat`, {
      message: message,
      conversation_id: conversationId.value || undefined,
      provider: config.value.provider || selectedProvider.value,
      api_key: config.value.apiKey || undefined,
      model: config.value.model || undefined,
      temperature: parseFloat(config.value.temperature) || undefined,
      max_tokens: parseInt(config.value.maxTokens) || undefined
    })

    // 保存会话ID
    conversationId.value = response.data.conversation_id
    emotion.value = response.data.emotion || 'happy'

    // 保存到localStorage，刷新页面后恢复
    localStorage.setItem('waifu_conversation_id', conversationId.value)

    // 添加AI回复
    messages.value.push({
      role: 'assistant',
      content: response.data.reply,
      timestamp: new Date()
    })
  } catch (err) {
    error.value = '发送失败，请检查后端服务是否运行 (｡•́︿•̀｡)'
    console.error('Chat error:', err)
  } finally {
    isLoading.value = false
    await nextTick()
    scrollToBottom()
    inputRef.value?.focus()
  }
}

const clearChat = async () => {
  if (!conversationId.value) return

  try {
    await axios.delete(`${API_BASE_URL}/api/chat/${conversationId.value}`)
    messages.value = []
    conversationId.value = ''
    emotion.value = 'happy'
    // 清除localStorage
    localStorage.removeItem('waifu_conversation_id')
  } catch (err) {
    console.error('Clear chat error:', err)
  }
}

const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

const formatTime = (timestamp) => {
  if (!timestamp) return ''
  const date = new Date(timestamp)
  return date.toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 检查后端状态
const checkHealth = async () => {
  try {
    await axios.get(`${API_BASE_URL}/health`)
    isOnline.value = true
  } catch {
    isOnline.value = false
  }
}

// 加载历史记录
const loadHistory = async () => {
  const savedId = localStorage.getItem('waifu_conversation_id')
  if (savedId) {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/chat/${savedId}/history`)
      if (response.data && response.data.messages) {
        conversationId.value = savedId
        messages.value = response.data.messages.map(msg => ({
          role: msg.role,
          content: msg.content,
          timestamp: new Date(msg.timestamp)
        }))
        console.log('✅ 已恢复历史记录，消息数:', messages.value.length)
      }
    } catch (err) {
      console.log('⚠️ 无法加载历史记录，可能是会话已过期')
      localStorage.removeItem('waifu_conversation_id')
    }
  }
}

// 获取可用AI提供商列表
const loadProviders = async () => {
  try {
    const response = await axios.get(`${API_BASE_URL}/api/providers`)
    if (response.data && response.data.providers) {
      availableProviders.value = response.data.providers
      // 恢复用户之前选择的provider
      const savedProvider = localStorage.getItem('waifu_provider')
      if (savedProvider && availableProviders.value.find(p => p.id === savedProvider)) {
        selectedProvider.value = savedProvider
      } else {
        selectedProvider.value = response.data.default
      }
    }
  } catch (err) {
    console.log('⚠️ 无法获取AI提供商列表')
  }
}

// 切换AI提供商
const onProviderChange = () => {
  localStorage.setItem('waifu_provider', selectedProvider.value)
  console.log(`✅ 已切换到: ${selectedProvider.value}`)
}

// 配置相关方法
const loadConfig = () => {
  const saved = localStorage.getItem('waifu_config')
  if (saved) {
    try {
      const parsed = JSON.parse(saved)
      config.value = { ...config.value, ...parsed }
      console.log('✅ 已加载配置')
    } catch (e) {
      console.log('⚠️ 配置加载失败')
    }
  }
}

const onConfigProviderChange = () => {
  // 切换provider时更新默认模型
  if (config.value.provider === 'zhipuai') {
    config.value.model = 'glm-4'
  } else {
    config.value.model = 'gpt-3.5-turbo'
  }
}

const saveConfig = () => {
  localStorage.setItem('waifu_config', JSON.stringify(config.value))
  selectedProvider.value = config.value.provider
  localStorage.setItem('waifu_provider', config.value.provider)
  showSettings.value = false
  alert('✅ 配置已保存！')
  console.log('✅ 配置已保存:', config.value)
}

const testConnection = async () => {
  if (!config.value.apiKey.trim()) {
    alert('⚠️ 请先输入API Key')
    return
  }
  
  testing.value = true
  try {
    const response = await axios.post(`${API_BASE_URL}/api/config/test`, {
      provider: config.value.provider,
      apiKey: config.value.apiKey,
      model: config.value.model
    })
    
    if (response.data.success) {
      alert(`✅ 连接成功！\n模型: ${response.data.model}\n提供商: ${response.data.provider}`)
    } else {
      alert(`❌ 连接失败: ${response.data.error}`)
    }
  } catch (err) {
    alert(`❌ 测试失败: ${err.response?.data?.detail || err.message}`)
  } finally {
    testing.value = false
  }
}

onMounted(() => {
  checkHealth()
  loadConfig() // 加载配置
  loadProviders() // 加载AI提供商列表
  loadHistory() // 加载历史记录
  inputRef.value?.focus()

  // 定期检查后端状态
  setInterval(checkHealth, 30000)
})

// 监听消息变化，自动滚动
watch(messages, () => {
  nextTick(scrollToBottom)
}, { deep: true })
</script>

<style scoped>
.chat-container {
  background: white;
  border-radius: 20px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  display: flex;
  flex-direction: column;
  height: 70vh;
  max-height: 800px;
  overflow: hidden;
}

.chat-header {
  background: linear-gradient(135deg, #ff6b9d 0%, #c44569 100%);
  padding: 16px 20px;
  display: flex;
  align-items: center;
  gap: 12px;
  color: white;
}

.avatar {
  width: 50px;
  height: 50px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.avatar-emoji {
  animation: bounce 2s infinite;
}

@keyframes bounce {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-5px); }
}

.info {
  flex: 1;
}

.info h3 {
  font-size: 1.2rem;
  margin-bottom: 4px;
}

.status {
  font-size: 0.85rem;
  opacity: 0.8;
  position: relative;
  padding-left: 12px;
}

.status::before {
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 8px;
  height: 8px;
  background: #ccc;
  border-radius: 50%;
}

.status.online::before {
  background: #4ade80;
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.clear-btn {
  background: rgba(255, 255, 255, 0.2);
  border: none;
  padding: 8px 12px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 1.1rem;
  transition: background 0.3s;
}

.clear-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: #fafafa;
}

.welcome-message {
  text-align: center;
  padding: 40px 20px;
  color: #666;
}

.welcome-avatar {
  font-size: 60px;
  margin-bottom: 16px;
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

.welcome-text p {
  margin: 8px 0;
  font-size: 1.1rem;
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  width: 40px;
  height: 40px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}

.message.assistant .message-avatar {
  background: linear-gradient(135deg, #ff6b9d 0%, #c44569 100%);
}

.message-content {
  max-width: 70%;
  display: flex;
  flex-direction: column;
}

.message.user .message-content {
  align-items: flex-end;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: 18px;
  word-wrap: break-word;
  line-height: 1.5;
}

.message.assistant .message-bubble {
  background: white;
  color: #333;
  border-bottom-left-radius: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.message.user .message-bubble {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-bottom-right-radius: 4px;
}

.message-time {
  font-size: 0.75rem;
  color: #999;
  margin-top: 4px;
}

.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 8px 4px;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: #ccc;
  border-radius: 50%;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-10px); }
}

.error-message {
  background: #fee;
  color: #c33;
  padding: 12px 20px;
  text-align: center;
  font-size: 0.9rem;
}

.chat-input {
  padding: 16px 20px;
  background: white;
  border-top: 1px solid #eee;
  display: flex;
  gap: 12px;
}

.chat-input input {
  flex: 1;
  padding: 12px 16px;
  border: 2px solid #e0e0e0;
  border-radius: 24px;
  font-size: 1rem;
  outline: none;
  transition: border-color 0.3s;
}

.chat-input input:focus {
  border-color: #ff6b9d;
}

.chat-input input:disabled {
  background: #f5f5f5;
  cursor: not-allowed;
}

.send-btn {
  padding: 12px 24px;
  background: linear-gradient(135deg, #ff6b9d 0%, #c44569 100%);
  color: white;
  border: none;
  border-radius: 24px;
  font-size: 1rem;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  white-space: nowrap;
}

.send-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(196, 69, 105, 0.4);
}

.send-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 滚动条样式 */
.chat-messages::-webkit-scrollbar {
  width: 6px;
}

.chat-messages::-webkit-scrollbar-track {
  background: transparent;
}

.chat-messages::-webkit-scrollbar-thumb {
  background: #ddd;
  border-radius: 3px;
}

.chat-messages::-webkit-scrollbar-thumb:hover {
  background: #ccc;
}

/* API提供商选择器样式 */
.provider-selector {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-right: 12px;
}

.provider-selector select {
  background: rgba(255, 255, 255, 0.2);
  border: 1px solid rgba(255, 255, 255, 0.3);
  color: white;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 0.85rem;
  cursor: pointer;
  outline: none;
  transition: all 0.3s;
}

.provider-selector select:hover {
  background: rgba(255, 255, 255, 0.3);
}

.provider-selector select:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.provider-selector select option {
  background: #333;
  color: white;
}

.provider-badge {
  font-size: 0.75rem;
  padding: 4px 8px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.2);
  font-weight: 500;
}

.provider-badge.zhipuai {
  background: rgba(76, 175, 80, 0.3);
}

.provider-badge.openai {
  background: rgba(33, 150, 243, 0.3);
}

/* 设置按钮样式 */
.settings-btn {
  background: rgba(255, 255, 255, 0.2);
  border: none;
  padding: 8px 12px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 1.1rem;
  transition: background 0.3s;
  margin-right: 8px;
}

.settings-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}

/* 设置弹窗样式 */
.settings-modal {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  backdrop-filter: blur(4px);
}

.settings-content {
  background: white;
  border-radius: 16px;
  width: 90%;
  max-width: 500px;
  max-height: 80vh;
  overflow-y: auto;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.settings-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  border-bottom: 1px solid #eee;
}

.settings-header h3 {
  margin: 0;
  color: #333;
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.2rem;
  cursor: pointer;
  color: #666;
  padding: 4px 8px;
}

.close-btn:hover {
  color: #333;
}

.settings-body {
  padding: 20px;
}

.setting-item {
  margin-bottom: 20px;
}

.setting-item label {
  display: block;
  margin-bottom: 8px;
  font-weight: 500;
  color: #333;
}

.setting-item input[type="text"],
.setting-item input[type="password"],
.setting-item select {
  width: 100%;
  padding: 10px 12px;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 0.95rem;
  outline: none;
  transition: border-color 0.3s;
}

.setting-item input:focus,
.setting-item select:focus {
  border-color: #ff6b9d;
}

.setting-item input[type="range"] {
  width: 100%;
  margin: 8px 0;
}

.setting-item small {
  color: #666;
  font-size: 0.8rem;
}

.toggle-btn {
  margin-top: 8px;
  background: #f0f0f0;
  border: none;
  padding: 6px 12px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 0.85rem;
}

.toggle-btn:hover {
  background: #e0e0e0;
}

.settings-footer {
  display: flex;
  gap: 12px;
  padding: 20px;
  border-top: 1px solid #eee;
  justify-content: flex-end;
}

.save-btn {
  padding: 10px 20px;
  background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.95rem;
  transition: transform 0.2s;
}

.save-btn:hover {
  transform: translateY(-2px);
}

.test-btn {
  padding: 10px 20px;
  background: #f0f0f0;
  color: #333;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.95rem;
  transition: background 0.3s;
}

.test-btn:hover:not(:disabled) {
  background: #e0e0e0;
}

.test-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
