# 华美家电商智能体平台

华美家是一个集成AI能力的电商智能体平台，包含前端用户界面和后端服务。

## 项目结构

- **huameijia-web-frontend**: Vue.js 前端应用
- **huameijia-backend**: Python 后端服务

## 前端 (huameijia-web-frontend)

基于 Vue 2 和 Element UI 构建的电商平台前端界面。

### 技术栈
- Vue 2
- Vue Router
- Vuex
- Element UI
- Axios

### 安装与运行

```bash
cd huameijia-web-frontend
npm install
npm run serve
```

### 构建生产版本

```bash
npm run build
```

## 后端 (huameijia-backend)

基于 Flask/FastAPI 的后端服务，提供 API 接口和 AI 功能集成。

### 技术栈
- Python 3.x
- Flask/FastAPI
- DashScope (阿里云AI)
- OpenAI API
- MySQL

### 安装依赖

```bash
cd huameijia-backend
pip install -r requirements.txt
```

### 运行服务

```bash
python app.py
```

## 环境配置

1. 在后端目录创建 `.env` 文件，配置必要的环境变量：
   ```
   DATABASE_URL=your_database_connection_string
   API_KEY=your_api_key
   SECRET_KEY=your_secret_key
   ```

2. 前端可能需要配置 API 基础 URL，请参考 `src/config` 目录下的配置文件。

## 功能特性

- 商品展示与管理
- 智能客服对话
- 订单处理
- 支付集成
- 用户认证与授权

## 开发说明

本项目采用前后端分离架构，开发时需同时运行前后端服务。

## 许可证

[MIT](LICENSE)