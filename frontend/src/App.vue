<template>
  <div class="app">
    <header class="header">
      <h1>💕 Waifu AI</h1>
      <p class="subtitle">你的专属虚拟女友</p>
    </header>
    <main class="main">
      <ChatBox />
    </main>
    <footer class="footer">
      <p>Made with ❤️</p>
    </footer>
  </div>
</template>

<script setup>
import ChatBox from './components/ChatBox.vue'
</script>

<style scoped>
.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  max-width: 800px;
  margin: 0 auto;
  padding: 20px;
}

.header {
  text-align: center;
  color: white;
  margin-bottom: 20px;
}

.header h1 {
  font-size: 2.5rem;
  margin-bottom: 8px;
  text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.2);
}

.subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
}

.main {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.footer {
  text-align: center;
  color: rgba(255, 255, 255, 0.7);
  padding: 20px;
  font-size: 0.9rem;
}
</style>
