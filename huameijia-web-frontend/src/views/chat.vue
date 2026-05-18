<template>
  <div class="app-container">
    <div class="main-container" :class="{ expanded: hasGenerated }">
      <!-- 开始对话前的界面 -->
      <div class="before-container" v-if="!hasGenerated">
        花美家
      </div>
      <!-- 开始对话后的界面 -->
      <div v-else class="after-container">
        <!-- 历史记录 -->
        <div v-for="(record, index) in historyRecords" :key="index" class="history-item"
          @click="handleProductInteraction">
          <div class="chat-container" v-if="record.userInput">
            <div class="chat-bubble">
              {{ record.userInput }}
            </div>
          </div>
          <div class="dialog-container">
            <!-- 等待动效 -->
            <div v-if="isLoading && index === historyRecords.length - 1" class="thinking-loader">
              <div class="loader-dots">
                <div class="dot"></div>
                <div class="dot"></div>
                <div class="dot"></div>
              </div>
              <div class="thinking-text">让我想一下</div>
            </div>
            <!-- 回复 -->
            <div class="reply" v-if="record.assistant && record.assistant.length > 0" v-html="record.assistant"></div>
          </div>
        </div>
        <!-- 支付码 -->
        <div v-if="qrCodeImageUrl" class="qr-code-container">
          <img :src="qrCodeImageUrl" alt="支付二维码" class="qr-code-image" />
          <div class="qr-code-amount">{{ amount }}元</div>
          <div class="qr-code-text">长按二维码可进行微信扫码支付</div>
        </div>

        <!-- 确定/取消 按钮 -->
        <div v-if="showConfirmOrder" class="confirmation-buttons">
          <button @click="hindBrain()">确定</button>
          <button @click="cancelOrder()">取消</button>
        </div>

        <!-- <div v-if="showConfirmSong" class="confirmation-buttons">
          <button @click="showSongUrl">确定</button>
          <button @click="showPublic">取消</button>
        </div> -->
      </div>
    </div>
    <div class="search-container">
      <!-- 输入框 -->
      <textarea v-model="userInput" placeholder="想选什么花，可以问我哦" class="search-input" @input="adjustHeight"
        @keydown="handleKeydown" required novalidate :disabled="showConfirmOrder || showConfirmSong">
      </textarea>
      <audio ref="audioPlayer" style="display:none"></audio>
      <!-- 发送按钮 -->
      <button class="send-button" @click="startMaking">
        <svg class="send-icon" viewBox="0 0 1024 1024">
          <path
            d="M512 0C230.4 0 0 230.4 0 512s230.4 512 512 512 512-230.4 512-512-230.4-512-512-512z m224 512c-6.4 6.4-12.8 6.4-19.2 6.4-6.4 0-19.2-6.4-19.2-6.4L544 358.4v371.2c0 19.2-12.8 32-32 32-6.4 0-12.8 0-19.2-6.4-6.4-6.4-6.4-12.8-6.4-19.2V364.8L332.8 505.6c-6.4 6.4-12.8 12.8-19.2 12.8-12.8 0-19.2-6.4-25.6-12.8-12.8-12.8-12.8-32 0-44.8l204.8-192h32l198.4 198.4c19.2 12.8 19.2 32 12.8 44.8z" />
        </svg>
      </button>
      <!-- 备案号 -->
      <div class="beian-link">
        <a href="https://beian.miit.gov.cn/#/Integrated/index" target="_blank" rel="noopener noreferrer">
          粤ICP备2024328690号
        </a>
      </div>
    </div>
    <!-- <section class="gallery-section">
      <div class="gallery-item" v-for="(image, index) in imageLibrary" :key="index">
        <div class="gallery-img-wrapper">
          <img :src="image.path" alt="Gallery Item" class="gallery-img" />
        </div>
      </div>
    </section> -->
  </div>
</template>

<script>
import "highlight.js/styles/vs2015.css";
import "@/assets/css/markdownStyles.css";
import { smoothScrollToBottom } from "@/utils/smoothScrollToBottom";

export default {
  data() {
    return {
      imageLibrary: [],
      userInput: "",
      initialHeight: 125,
      maxHeight: 187.5,
      activeButton: null,
      historyRecords: [],
      hasGenerated: false,
      isLoading: false, // 是否加载等待动效
      base_url: "http://localhost:8000",
      // base_url: "http://houduan.xiangbinmeigui.com",
      showConfirmOrder: false,
      showConfirmSong: false,
      selectedConfirm: null,
      qrCodeImageUrl: null, // 二维码图片的 URL
      amount: "", // 金额
      guid: "",  // 获取订单接单的请求参数
      songContext: "",
      audioUrl: "",
      phoneNumber: "",
      chatId: "",

      textQueue: [],      // 用于存放待显示文本块的队列
      isTyping: false,     // 一个“锁”，防止多个打字机任务同时运行

      // --- Web Audio API 相关状态 ---
      audioContext: null,       // AudioContext 实例
      isPlaying: false,         // 是否正在播放音频的标志
      nextAudioTime: 0,         // 下一个音频块预定的开始播放时间
      sampleRate: 22050,        // 必须与后端 PCM 的采样率一致
      float32Queue: [], // 存放 Float32Array 数据块
      isPlaybackScheduled: false, // 防止重复调度
    };
  },

  mounted() {
    this.generateChatId();
    // this.loadImage();
  },

  computed: {
    currentPhoneNumber() {
      // return localStorage.getItem('phoneNumber');
      return '123456789';
    }
  },

  beforeDestroy() {
    this.stopPolling();
    this.audioUrl = "";
  },

  methods: {
    // loadImage() {
    //   fetch("/image.json")
    //     .then((response) => response.json())
    //     .then((data) => {
    //       this.imageLibrary = data;
    //     })
    //     .catch((error) => console.error("Error loading imageLibrary:", error));
    // },

    generateChatId() {
      const now = new Date();
      const year = now.getFullYear();
      const month = String(now.getMonth() + 1).padStart(2, '0');
      const day = String(now.getDate()).padStart(2, '0');
      const hours = String(now.getHours()).padStart(2, '0');
      const minutes = String(now.getMinutes()).padStart(2, '0');
      const seconds = String(now.getSeconds()).padStart(2, '0');
      const milliseconds = String(now.getMilliseconds()).padStart(3, '0');

      this.chatId = `${year}-${month}-${day} ${hours}:${minutes}:${seconds}.${milliseconds}`;
    },

    adjustHeight(e) {
      const textarea = e.target;
      // 重置高度，以便正确计算 scrollHeight
      textarea.style.height = `${this.initialHeight}px`;

      // 计算新的高度
      const newHeight = Math.min(textarea.scrollHeight, this.maxHeight);
      textarea.style.height = `${newHeight}px`;
    },

    handleKeydown(event) {
      // 按下 Enter 键同时伴随 Shift 或 Alt (Windows) / Option (macOS)
      if (
        event.key === "Enter" &&
        (event.shiftKey || event.altKey || event.metaKey)
      ) {
        event.preventDefault(); // 阻止默认事件，比如提交表单
        this.userInput += "\n"; // 在文本中添加换行符
      } else if (event.key === "Enter") {
        event.preventDefault(); // 阻止默认的换行行为
        this.startMaking(); // 发送消息
      }
    },

    async callApi(endpoint, data) {
      try {
        const headers = {
          'Authorization': 'Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui'
        };
        const response = await fetch(`${this.base_url}/${endpoint}`, {
          method: "POST",
          body: JSON.stringify(data),
          headers
        });

        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);

        return response;

      } catch (error) {
        this.$message.error(`API请求失败: ${error.message}`);
        throw error;
      }
    },

    // 以打字机效果展示流式文本块、播放流式音频块
    async handleStreamResponse(response) {
      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const parts = chunk.split('\n\n');

        this.isLoading = false;  // 隐藏等待动效

        for (const part of parts) {
          if (part.startsWith('data:')) {
            const jsonString = part.substring(5).trim();
            if (!jsonString) continue;

            try {
              const data = JSON.parse(jsonString);
              if (data.type === 'text') {
                this.textQueue.push(data.content);
                this.processTextQueue();
              } else if (data.type === 'audio') {
                // 1. Base64 解码为二进制字符串
                const binaryString = atob(data.content);
                const len = binaryString.length;
                const bytes = new Uint8Array(len);
                for (let i = 0; i < len; i++) {
                  bytes[i] = binaryString.charCodeAt(i);
                }

                // 2. 将16-bit PCM (Int16Array) 转换为 Web Audio API 需要的 Float32Array
                // 每个采样点的值从 [-32768, 32767] 映射到 [-1.0, 1.0]
                const pcmData = new Int16Array(bytes.buffer);
                const float32Data = new Float32Array(pcmData.length);
                for (let i = 0; i < pcmData.length; i++) {
                  float32Data[i] = pcmData[i] / 32768.0;
                }

                this.float32Queue.push(float32Data);
                this.schedulePlayback(); // 每次收到数据都尝试调度播放

              } else if (data.type === 'end') {
                return;
              }
            } catch (error) {
              console.error(`解析流式数据出错: - jsonString: ${jsonString}, - error: ${error}`);
            }
          }
        }
      }
    },

    async processTextQueue() {
      if (this.textQueue.length === 0 || this.isTyping) {
        return;
      }

      // “上锁”，表示我们开始打字了
      this.isTyping = true;

      // 只要队列里还有任务，就一直处理
      while (this.textQueue.length > 0) {
        // 取出队列中的第一个文本块
        const textToType = this.textQueue.shift();
        // 【关键】在这里使用 await 来确保这个文本块被完整地打印完
        // 因为这个 await 只在队列处理器内部，不会阻塞主的数据流接收
        await this.typeWriter(textToType);
      }

      // 所有任务完成，“解锁”
      this.isTyping = false;
    },

    async typeWriter(text) {
      const getPauseTime = (char) => {
        if (",.!?;:，。！？；：".includes(char)) return 90;
        return 30;
      };
      for (const char of text) {
        this.historyRecords[this.currentRecordIndex].assistant += char;
        await new Promise(resolve => setTimeout(resolve, getPauseTime(char)));
        this.$nextTick(() => {
          const mainContent = document.querySelector(".after-container");
          mainContent && smoothScrollToBottom(mainContent);
        });
      }
    },

    schedulePlayback() {
      // 如果正在播放，或者队列中没有数据，则不执行任何操作
      if (this.isPlaying || this.float32Queue.length === 0) {
        return;
      }

      this.isPlaying = true;

      // 1. 合并所有在队列中的音频数据
      let totalLength = 0;
      for (const chunk of this.float32Queue) {
        totalLength += chunk.length;
      }

      const mergedData = new Float32Array(totalLength);
      let offset = 0;
      // 从队列中取出所有数据块并合并
      while (this.float32Queue.length > 0) {
        const chunk = this.float32Queue.shift();
        mergedData.set(chunk, offset);
        offset += chunk.length;
      }

      // 2. 创建一个大的 AudioBuffer
      // 【重要 Bug 修复】createBuffer 的参数是 (numOfChannels, length, sampleRate)
      // 你的原始代码中参数可能不正确
      const audioBuffer = this.audioContext.createBuffer(
        1, // numOfChannels: 单声道
        mergedData.length, // length: 采样点数量
        this.sampleRate // sampleRate
      );

      // 将合并后的数据复制到 AudioBuffer 的第一个通道
      audioBuffer.copyToChannel(mergedData, 0);

      // 3. 准备播放
      const source = this.audioContext.createBufferSource();
      source.buffer = audioBuffer;
      source.connect(this.audioContext.destination);

      // 4. 精确安排播放时间
      const currentTime = this.audioContext.currentTime;
      // 如果预定的下一个播放时间已经过去，就从现在开始播放
      if (this.nextAudioTime < currentTime) {
        this.nextAudioTime = currentTime;
      }

      source.start(this.nextAudioTime);

      // 5. 更新下一次播放的预定时间
      this.nextAudioTime += audioBuffer.duration;

      // 6. 播放结束后，重置 isPlaying 状态并再次尝试调度
      //    这可以处理流结束后的最后剩余数据块
      source.onended = () => {
        this.isPlaying = false;
        this.schedulePlayback(); // 递归调用，以播放后续到达的音频
      };
    },

    formatFlowerInfo(flower_info_list) {
      let productHtml = '';

      if (!flower_info_list || flower_info_list.length === 0) {
        return '<p style="text-align:center; color:#666;">没有找到相关的花束信息。</p>';
      }

      productHtml = flower_info_list.map((item, index) => {
        const productNumber = index + 1; // 商品标号，从1开始

        const imageUrl = item.image || 'default-image-placeholder.png';
        const commodityName = item.commodity_name || '未知商品';
        const flowerName = item.flower_name || '暂无描述';
        const price = item.price || '价格未知';

        return `
          <div class="flower-item-card">
            <img src="${imageUrl}" alt="${flowerName.substring(0, 30)}" class="flower-image-display" onerror="this.src='default-image-placeholder.png'; this.alt='图片加载失败';">
            <div class="flower-details-wrapper">
              <span class="label">${commodityName}</span>
              <span class="label">${flowerName}</span>
              <span class="label">${price}元</span>
            </div>
            <button class="product-select-button" data-product-index="${productNumber}">
              ${productNumber}
            </button>
          </div>
        `;
      }).join('');

      // 使用一个容器来包裹所有的商品卡片，以便应用flex/grid布局
      return `<div class="flower-grid-container">${productHtml}</div>`;
    },

    async handleProductInteraction(event) {
      // 使用事件委托，检查点击的是否是商品选择按钮
      const button = event.target.closest('.product-select-button');

      if (button && button.dataset.productIndex) {
        const productIndex = button.dataset.productIndex;
        const selectionText = `我选择第${productIndex}个`;

        this.userInput = selectionText;
        await this.startMaking();
      }
    },

    async agent(user_input) {
      const data = {
        user_input: user_input,
        phone_number: this.currentPhoneNumber,
        chat_id: this.chatId
      };
      const response = await this.callApi('agent', data);

      // 流式
      if (response.headers.get('content-type').includes('text/event-stream')) {
        await this.handleStreamResponse(response);
        console.log('response: ', response);
        return
      }

      // 非流式
      const result = await response.json();

      this.isLoading = false;

      if (result.flower_info_list) {
        console.log('result.flower_info_list: ', result.flower_info_list);
        const formattedContent = this.formatFlowerInfo(result.flower_info_list);
        this.historyRecords.push({ assistant: `<div class="flower-list">${formattedContent}</div>` });
        this.historyRecords.push({ assistant: result.answer });
        this.currentRecordIndex = this.historyRecords.length - 1;

        this.$nextTick(() => {
          const mainContent = document.querySelector(".after-container");
          mainContent && smoothScrollToBottom(mainContent);
        });
      } else {
        if (result.confirm_message) {
          this.historyRecords.push({ assistant: result.confirm_message });
          this.currentRecordIndex = this.historyRecords.length - 1;
          this.showConfirmOrder = true;
        } else {
          this.historyRecords.push({ assistant: result.answer });
          this.currentRecordIndex = this.historyRecords.length - 1;
        }
      }
    },

    async getSongUrl() {
      const url = "https://api.coze.cn/v3/chat";
      const headers = {
        "Authorization": "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui",
        "Content-Type": "application/json"
      };

      const data = {
        "bot_id": "7502378371624779785",
        "user_id": this.currentPhoneNumber,
        "stream": true,
        "additional_messages": [{
          "role": "user",
          "content": `送给${this.songContext}的歌`
        }]
      };

      try {
        const response = await fetch(url, {
          method: "POST",
          headers,
          body: JSON.stringify(data)
        });

        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        this.songContext = '';

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || ''; // 处理不完整行

          for (const line of lines) {
            if (!line.startsWith('data:')) continue;

            try {
              const jsonData = JSON.parse(line.slice(5).trim());
              if (jsonData.type !== 'tool_response') continue;

              const contentJson = JSON.parse(jsonData.content);
              this.audioUrl = contentJson.data.SongDetail.AudioUrl;
              return;
            } catch (e) {
              console.error('Parse error:', e);
            }
          }
        }
      } catch (e) {
        console.error('Request failed:', e);
        throw e;
      }
    },

    async cancelOrder() {
      const data = {
        phone_number: this.currentPhoneNumber,
        chat_id: this.chatId
      }
      try {
        const response = await fetch(`${this.base_url}/cancel-order`, {
          method: "POST",
          body: JSON.stringify(data),
        })

        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);

        const result = await response.json();
        if (result.answer) {
          this.historyRecords[this.currentRecordIndex].assistant = "已删除订单<br>请问您希望鲜花哪一天送达、收货地址填什么、收花人的称谓是什么、收花人的手机号码填什么、需要留言贺卡吗？";
          this.currentRecordIndex = this.historyRecords.length - 1;

          this.$nextTick(() => {
            const mainContent = document.querySelector(".after-container");
            mainContent && smoothScrollToBottom(mainContent);
          });

          this.showConfirmOrder = false;  // 隐藏确认框
        }
      } catch (error) {
        this.$message.error("请再次点击 取消 按钮");
        throw error;
      }
    },

    async hindBrain() {
      this.showConfirmOrder = false;  // 隐藏确认框

      this.historyRecords.push({ userInput: "确认" });
      this.currentRecordIndex = this.historyRecords.length - 1;

      this.stopPolling();
      this.qrCodeImageUrl = null;

      const data = {
        phone_number: this.currentPhoneNumber,
        chat_id: this.chatId
      };
      const response = await this.callApi('hind-brain', data);
      const result = await response.json();

      const qr_code_base64 = result.qr_code_base64;
      this.guid = result.guid;
      this.amount = result.amount;

      // 将 base64 数据转换为图片 URL
      this.qrCodeImageUrl = `data:image/png;base64,${qr_code_base64}`;

      this.$nextTick(() => {
        const mainContent = document.querySelector(".after-container");
        if (mainContent) {
          smoothScrollToBottom(mainContent);
        }
      });

      // 轮询是否支付成功
      this.startPolling();
    },

    async getOrder() {
      const headers = { "key": "asdfkhRhldf567457Gfkl94jskle9ekddd" };
      const data = { "guid": this.guid };

      try {
        const response = await fetch("https://xcx.xiangbinmeigui.com/api/coze/GetTrade2", {
          method: "POST",
          headers,
          body: JSON.stringify(data),
        });

        if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);

        const result = await response.json();
        const payStatus = result.data.payStatus;

        if (payStatus === 1) {
          this.qrCodeImageUrl = null;  // 清空二维码图片
          this.stopPolling();          // 停止轮询
          this.historyRecords.push({ assistant: '支付成功，我们会保证将鲜花尽快送达' });
          this.historyRecords[this.currentRecordIndex].isComplete = true;
          this.currentRecordIndex = this.historyRecords.length - 1;

          // this.historyRecords.push({ assistant: '我们根据您的情况，为您精心制作了一首音乐，您需要接收吗？（等待时间在50秒左右）' });
          // this.historyRecords[this.currentRecordIndex].isComplete = true;
          // this.currentRecordIndex = this.historyRecords.length - 1;
          // this.showConfirmSong = true;
          this.historyRecords.push({ assistant: '订单完成，您可以关注我们的公众号：花美家<br>方便您查询订单进度' });
          this.historyRecords[this.currentRecordIndex].isComplete = true;
          this.currentRecordIndex = this.historyRecords.length - 1;
        }
      } catch (error) {
        this.stopPolling();
        this.$message.error(`API请求失败: ${error.message}`);
        throw error;
      }
    },

    startPolling() {
      // 每隔2秒调用一次 支付轮询 函数
      this.pollingInterval = setInterval(() => {
        this.getOrder();
      }, 2000);
    },

    stopPolling() {
      // 清除轮询定时器
      if (this.pollingInterval) {
        clearInterval(this.pollingInterval);
        this.pollingInterval = null;
        this.guid = "";
        this.amount = null;
      }
    },

    async forceAudioDownload(event, audioUrl, desiredFilename) {
      event.preventDefault();
      const linkElement = event.currentTarget;

      const originalText = linkElement.textContent;
      linkElement.textContent = '下载中...';
      linkElement.style.pointerEvents = 'none';

      try {
        const response = await fetch(audioUrl);
        if (!response.ok) {
          throw new Error(`下载文件失败，服务器响应: ${response.status} ${response.statusText}`);
        }
        const blob = await response.blob();
        const blobUrl = URL.createObjectURL(blob);

        const tempLink = document.createElement('a');
        tempLink.href = blobUrl;
        tempLink.download = desiredFilename || 'audio.wav';
        document.body.appendChild(tempLink);
        tempLink.click();
        document.body.removeChild(tempLink);
        URL.revokeObjectURL(blobUrl);

        linkElement.textContent = originalText;
      } catch (error) {
        console.error('下载音频时出错:', error);
        alert('下载失败: ' + error.message);
        linkElement.textContent = originalText;
      } finally {
        linkElement.style.pointerEvents = 'auto';
      }
    },

    // showSongUrl() {
    //   if (this.audioUrl) {
    //     this.historyRecords.push({ userInput: "确认" });
    //     this.currentRecordIndex = this.historyRecords.length - 1;

    //     this.isLoading = false;
    //     this.showConfirmSong = false;

    //     this.getSongUrl();

    //     const audioFilename = this.audioUrl.substring(this.audioUrl.lastIndexOf('/') + 1) || 'generated_music.wav';
    //     const escapedAudioUrl = this.audioUrl.replace(/'/g, "\\'");
    //     const escapedAudioFilename = audioFilename.replace(/'/g, "\\'");

    //     if (!window.forceAudioDownloadDefined) {
    //       window.forceAudioDownload = async function (event, audioUrl, desiredFilename) {
    //         event.preventDefault();
    //         const linkElement = event.currentTarget;

    //         const originalText = linkElement.textContent;
    //         linkElement.textContent = '正在下载...';
    //         linkElement.style.pointerEvents = 'none';

    //         try {
    //           const response = await fetch(audioUrl);
    //           if (!response.ok) {
    //             throw new Error(`下载文件失败，服务器响应: ${response.status} ${response.statusText}`);
    //           }
    //           const blob = await response.blob();
    //           const blobUrl = URL.createObjectURL(blob);

    //           const tempLink = document.createElement('a');
    //           tempLink.href = blobUrl;
    //           tempLink.download = desiredFilename || 'audio.wav';
    //           document.body.appendChild(tempLink);
    //           tempLink.click();
    //           document.body.removeChild(tempLink);
    //           URL.revokeObjectURL(blobUrl);

    //           linkElement.textContent = originalText;
    //         } catch (error) {
    //           console.error('下载音频时出错:', error);
    //           alert('下载失败: ' + error.message);
    //           linkElement.textContent = originalText;
    //         } finally {
    //           linkElement.style.pointerEvents = 'auto';
    //         }
    //       };
    //       window.forceAudioDownloadDefined = true;
    //     }

    //     this.historyRecords[this.currentRecordIndex].assistant = `
    //       <div style="margin-top: 10px; padding: 10px; border: 1px solid #eee; border-radius: 8px; background-color: #f9f9f9;">
    //         <p style="margin-bottom: 5px;">请欣赏为您生成的音乐：</p>
    //         <audio controls src="${this.audioUrl}" style="width: 100%;">
    //           您的浏览器不支持音频播放。
    //         </audio>
    //         <div style="margin-top: 5px;">
    //           <a href="${this.audioUrl}" 
    //              onclick="window.forceAudioDownload(event, '${escapedAudioUrl}', '${escapedAudioFilename}')"
    //              style="text-decoration: none; padding: 6px 9px; background-color: rgb(139, 92, 246);; color: white; border-radius: 8px; font-size: 14px;">
    //             下载音频
    //           </a>
    //         </div>
    //       </div>
    //     `;
    //     this.historyRecords[this.currentRecordIndex].isComplete = true;
    //     this.currentRecordIndex = this.historyRecords.length - 1;

    //     this.historyRecords.push({ assistant: "请关注我们的公众号：花美家<br>方便您查询订单进度" });
    //     this.currentRecordIndex = this.historyRecords.length - 1;

    //     this.$nextTick(() => {
    //       const mainContent = document.querySelector(".after-container");
    //       if (mainContent) {
    //         smoothScrollToBottom(mainContent);
    //       }
    //     });
    //   } else {
    //     this.$message.warning("正在生成音乐，请稍等...");
    //     this.isLoading = true;
    //   }
    // },

    showPublic() {
      this.showConfirmSong = false
      this.historyRecords.push({ assistant: "订单完成，您可以关注我们的公众号：花美家<br>方便您查询订单进度" });
      this.currentRecordIndex = this.historyRecords.length - 1;

      this.$nextTick(() => {
        const mainContent = document.querySelector(".after-container");
        if (mainContent) {
          smoothScrollToBottom(mainContent);
        }
      });
    },

    async startMaking() {
      this.isLoading = true;  // 显示等待动效
      try {
        // if (!localStorage.getItem('phoneNumber')) {
        //   this.$store.commit('showLoginSignup');
        //   this.$message.warning('请先登录');
        //   return;
        // }

        const userInputSnapshot = this.userInput.trim();
        this.userInput = "";

        if (!userInputSnapshot.trim()) {
          this.$message.warning("请输入您的问题");
          return;
        }

        if (!this.audioContext) {
          try {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
              sampleRate: this.sampleRate
            });
          } catch (e) {
            console.error("Web Audio API is not supported in this browser.", e);
            return;
          }
        } else if (this.audioContext.state === 'suspended') {
          this.audioContext.resume();
        }

        // 清空新的队列
        this.float32Queue = [];
        this.isPlaying = false;
        this.nextAudioTime = 0;

        this.historyRecords.push({
          userInput: userInputSnapshot,
          assistant: []
        });
        this.hasGenerated = true;
        this.currentRecordIndex = this.historyRecords.length - 1;

        // 平滑滚动到底部的等待动画
        this.$nextTick(() => {
          const mainContent = document.querySelector(".after-container");
          if (mainContent) {
            smoothScrollToBottom(mainContent);
          }
        });

        await this.agent(userInputSnapshot);

      } catch (error) {
        this.historyRecords.pop();
        this.$message.error(`错误: ${error.message}`);
      } finally {
        this.userInput = "";
      }
    },
  },
};
</script>

<style scoped>
:root {
  font-size: 16px;
}

@media screen and (max-width: 768px) {
  :root {
    font-size: 14px;
  }
}

@media screen and (max-width: 768px) {
  .main-container {
    height: 50vh;
  }

  .main-container.expanded {
    height: 65vh;
  }
}

@media screen and (max-width: 480px) {
  .chat-bubble::after {
    right: -0.3rem;
    /* 缩小三角尺寸 */
    border-width: 0.3rem 0 0.3rem 0.3rem;
  }

  .reply::before {
    left: -0.3rem;
    border-width: 0.3rem 0.3rem 0.3rem 0;
  }

  .chat-bubble,
  .reply {
    max-width: 85%;
    font-size: 0.9rem;
  }
}

@media screen and (min-width: 1920px) {
  :root {
    font-size: 18px;
  }

  .main-container {
    height: 65vh;
  }

  .main-container.expanded {
    height: 80vh;
  }
}

::-webkit-scrollbar {
  display: none;
}

html {
  scrollbar-width: none;
}

body {
  -ms-overflow-style: none;
}

html,
body {
  background: rgb(248, 251, 255);
}

.app-container {
  font-family: Arial, sans-serif;
  background: rgb(248, 251, 255);
  min-height: 100vh;
  width: 100%;
  display: flex;
  flex-direction: column;
}

.main-container {
  margin: 0 auto;
  width: 90%;
  height: 34vh;
  transition: height 0.3s ease;
  position: relative;
  display: flex;
  flex-direction: column;
}

.main-container.expanded {
  height: 72vh;
}

@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@700&display=swap');

.before-container {
  font-family: 'Inter', 'Helvetica Neue', Arial, sans-serif;
  text-align: center;
  color: rgb(68, 79, 93);
  font-size: 3rem;
  font-weight: 700;
  margin-top: auto;
  margin-bottom: 1vh;
  letter-spacing: 0.5rem;
  display: flex;
  justify-content: center;
}

.after-container {
  background: transparent;
  display: flex;
  flex-direction: column;
  height: calc(100% - 5vh);
  overflow-y: auto;
  padding: 1rem;
}

.chat-container {
  width: calc(100% - 0.65rem);
  margin-right: 0.65rem;
  display: flex;
  justify-content: flex-end;
  padding: 0.5rem 1rem;
}

.chat-bubble {
  max-width: 90%;
  width: auto;
  background-color: rgb(139, 92, 246);
  color: white;
  padding: 0.75rem 1rem;
  border-radius: 0.75rem;
  font-size: 1rem;
  font-weight: 400;
  font-style: italic;
  line-height: 1.5;
  word-break: break-word;
  box-shadow: 0 0.1rem 0.2rem rgba(0, 0, 0, 0.1);
  word-break: break-word;
  position: relative;
  text-align: left;
}

.chat-bubble::after {
  content: '';
  position: absolute;
  right: -0.5rem;
  top: 0.625rem;
  border-width: 0.5rem 0 0.5rem 0.5rem;
  border-style: solid;
  border-color: transparent transparent transparent rgb(139, 92, 246);
}

.history-item {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  margin-bottom: 2.5rem;
  align-items: flex-start;
}

.history-item:last-child {
  margin-bottom: 0;
}

.reply {
  max-width: 90%;
  width: min(100%, 600px) !important;
  background-color: rgb(252, 219, 239);
  padding: 0.75rem 1rem;
  border-radius: 0.5rem;
  font-size: 1.25rem;
  font-weight: 400;
  font-style: italic;
  color: #333333;
  line-height: 1.5;
  margin: 0.5rem 0;
  position: relative;
  min-height: 2.5rem;
  height: auto;
  word-break: break-word;

  @media (max-width: 480px) {
    max-width: 85%;
    width: auto !important;
    min-width: 120px;
  }
}

.reply ::v-deep .flower-image-display {
  display: block;
  width: 100%;
  height: auto;
  max-width: 100%;
  object-fit: contain;
  object-position: center;
  background-color: rgb(252, 219, 239);
  border-radius: 0.5rem;
}

.reply::before {
  content: '';
  position: absolute;
  left: -0.5rem;
  top: 0.625rem;
  border-width: 0.5rem 0.5rem 0.5rem 0;
  border-style: solid;
  border-color: transparent rgb(252, 219, 239) transparent transparent;
}

.dialog-container {
  width: 100%;
  max-width: 100vw;
  position: relative;
  text-align: left;
  align-items: flex-start;
}

.search-container {
  position: relative;
  margin-left: 10%;
  margin-top: 0;
  display: flex;
  width: 80%;
}

.search-input {
  background: rgb(248, 251, 255);
  outline: none;
  padding: 0.75rem 1.25rem 2.5rem 1.25rem;
  margin-top: 2.1875rem;
  margin-bottom: 0;
  margin-right: 0.625rem;
  border: 2.5px solid rgb(230, 240, 254);
  border-radius: 0.5rem;
  box-sizing: border-box;
  width: 100%;
  min-height: 7.8125rem;
  max-height: 11.71875rem;
  resize: none;
  overflow-y: auto;
  line-height: 1.5;
  font-family: Arial, sans-serif;
  font-size: 1rem;
  scrollbar-width: none;
  -ms-overflow-style: none;
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1),
    0 1px 3px rgba(0, 0, 0, 0.08);
}

.search-input:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
}

.search-input::placeholder {
  color: rgb(183, 193, 204);
  font-size: 1rem;
  line-height: 1.5;
  top: 0.3125rem;
}

.send-button {
  position: absolute;
  right: 1.4rem;
  bottom: 0.4rem;
  background-color: transparent;
  border: none;
  padding: 0;
  transition: transform 0.3s ease;
}

.send-button:hover {
  transform: scale(1.05);
}

.send-icon {
  width: 2.375rem;
  height: 2.375rem;
  fill: rgb(200, 200, 200);
  cursor: pointer;
  transition: fill 0.3s ease;
}

.search-input:not(:placeholder-shown)~.send-button .send-icon {
  fill: rgb(139, 92, 246);
}

.beian-link {
  position: absolute;
  bottom: -2rem;
  /* 调整与输入框的间距 */
  width: 100%;
  text-align: center;
  font-size: 0.8rem;
  color: #666;
  margin-top: 0.5rem;
}

.beian-link a {
  color: inherit;
  text-decoration: none;
  transition: color 0.3s;
}

.beian-link a:hover {
  color: #7c3aed;
  /* 使用与主题色一致的紫色 */
}

.confirmation-buttons {
  display: flex;
  gap: 1.2rem;
  justify-content: center;
  margin-top: 1.25rem;
}

.confirmation-buttons button {
  padding: 0.55rem 0.75rem;
  border: none;
  border-radius: 0.66rem;
  font-size: 1rem;
  font-weight: 400;
  color: white;
  cursor: pointer;
  transition: background-color 0.3s ease, transform 0.2s ease;
  background-color: rgb(139, 92, 246);
}

.confirmation-buttons button:hover {
  background-color: rgb(118, 78, 210);
  transform: scale(1.05);
}

.confirmation-buttons button:active {
  transform: scale(0.95);
}

.flower-image {
  flex: 0 0 200px;
  border-radius: 8px;
  overflow: hidden;
}

.flower-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.flower-description {
  font-size: 1.1rem;
  color: #333;
  margin-bottom: 0.8rem;
}

.flower-price {
  font-size: 1.2rem;
  color: #e4393c;
  font-weight: 500;
}

.label {
  color: #666;
  margin-right: 0.5rem;
}

.reply ::v-deep .flower-grid-container {
  display: flex;
  flex-wrap: wrap;
  gap: 4.5rem;
  padding: 0.625rem;
  justify-content: flex-start;
}

.flower-item-card {
  background-color: #ffffff;
  border: 1px solid #eeeeee;
  border-radius: 0.5rem;
  padding: 0.75rem;
  box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.05);
  display: flex;
  flex-direction: column;
  width: calc(50% - 0.5rem);
  box-sizing: border-box;
  margin-bottom: 1rem;
  transition: transform 0.2s ease-in-out, box-shadow 0.2s ease-in-out;
}

.flower-item-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 0.25rem 0.5rem rgba(0, 0, 0, 0.1);
}

.flower-image-display {
  display: block;
  /* position: absolute; */
  /* top: 0; */
  /* left: 0; */
  width: 100%;
  height: auto;
  max-width: 100%;
  /* max-height: 100%; */
  /* object-fit: contain; */
  /* object-position: center; */
  background-color: #f8f8f8;
  border-radius: 0.5rem;
  margin-bottom: 0.625rem;
}

.reply ::v-deep .flower-details-wrapper {
  flex-grow: 1;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  margin-bottom: 0.625rem;
  min-height: 60px;
}

.reply ::v-deep .flower-details-wrapper .reply ::v-deep .label {
  font-size: 0.85rem;
  color: #777777;
  margin-right: 0.25rem;
}

.flower-description-text {
  font-size: 0.9rem;
  color: #333333;
  line-height: 1.4;
  margin-bottom: 6px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
  min-height: calc(0.9rem * 1.4 * 2);
}

.flower-price-text {
  font-size: 1rem;
  color: #ff4d4f;
  font-weight: 600;
  margin-top: auto;
}

.reply ::v-deep .product-select-button {
  padding: 0.55rem 0.75rem;
  border: none;
  border-radius: 0.66rem;
  font-size: 1rem;
  font-weight: 400;
  color: white;
  cursor: pointer;
  transition: background-color 0.3s ease, transform 0.2s ease;
  background-color: rgb(139, 92, 246);
}

.reply ::v-deep .product-select-button:hover {
  background-color: rgb(118, 78, 210);
  transform: scale(1.05);
}

.qr-code-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-top: 20px;
}

.qr-code-image {
  width: 200px;
  height: 200px;
  object-fit: cover;
  border: 1px solid #ddd;
  border-radius: 8px;
}

.qr-code-amount {
  margin-top: 10px;
  font-size: 1.2rem;
  font-weight: bold;
  color: #333;
}

.thinking-loader {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 1rem;
  margin: 1rem 0;
  opacity: 1;
  /* 强制显示 */
  transition: opacity 0.3s;
}

.loader-dots {
  display: flex;
  gap: 8px;
}

.dot {
  width: 8px;
  height: 8px;
  background: #999;
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out;
}

.dot:nth-child(2) {
  animation-delay: 0.2s;
}

.dot:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes bounce {

  0%,
  80%,
  100% {
    transform: translateY(0);
  }

  40% {
    transform: translateY(-10px);
  }
}

.thinking-text {
  color: #666;
  font-size: 0.9rem;
  margin-top: 8px;
}

.gallery-section {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 0.9375rem;
  padding: 0;
  margin-left: 10%;
  width: 80%;
  margin-top: 8rem;
}

.gallery-item {
  position: relative;
  overflow: hidden;
}

.gallery-img-wrapper {
  position: relative;
  overflow: hidden;
  width: 100%;
  padding-top: 100%;
  border-radius: 0.5rem;
  box-shadow: 0 0.25rem 0.5rem rgba(0, 0, 0, 0.2);
}

.gallery-img {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  /* 裁剪超出部分 */
  border-radius: 0.5rem;
  box-shadow: 0 0.25rem 0.5rem rgba(0, 0, 0, 0.2);
}

.gallery-item img {
  width: 100%;
  height: auto;
  border-radius: 0.5rem;
  transition: transform 0.3s ease;
}

.gallery-item img:hover {
  transform: scale(1.05);
}
</style>
