<template>
  <div id="app">
    <header class="app-header">
      <h1 @click="$router.push('/')">🎫 演出票选座购票</h1>
    </header>
    <main class="app-main">
      <router-view />
    </main>
  </div>
</template>

<style>
.app-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 16px 24px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.15);
}
.app-header h1 {
  font-size: 20px;
  cursor: pointer;
}
.app-main {
  max-width: 1200px;
  margin: 24px auto;
  padding: 0 16px;
}
</style>
