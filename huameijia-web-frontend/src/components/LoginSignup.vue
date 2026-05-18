<template>
    <div v-if="showLoginSignup" class="login-modal-overlay">
        <div class="login-modal-content">
            <form @submit.prevent="login">
                <div class="form-group">
                    <input type="tel" id="phone" v-model="phoneNumber" placeholder="手机号码" required pattern="\d{11}" />
                </div>
                <div class="form-group">
                    <div class="code-input-group">
                        <input type="text" id="code" v-model="verificationCode" placeholder="验证码" required />
                        <button type="button" @click="sendVerificationCode" :disabled="isSendingCode || countdown > 0"
                            class="send-code-button">
                            {{ countdown > 0 ? `${countdown}s 后重发` : '获取验证码' }}
                        </button>
                    </div>
                </div>
                <button type="submit" class="login-button" :disabled="isLoading">
                    {{ isLoading ? '登录中...' : '登录/注册' }}
                </button>
            </form>
        </div>
    </div>
</template>

<script>
export default {
    name: 'LoginSignup',
    props: {
        showLoginSignup: {
            type: Boolean,
            required: true,
        },
    },
    data() {
        return {
            phoneNumber: '',
            verificationCode: '',
            isLoading: false,
            isSendingCode: false,
            countdown: 0,
            countdownTimer: null,
            base_url: "http://localhost:8000",
            // base_url: "http://houduan.xiangbinmeigui.com",
        };
    },
    methods: {
        closeModal() {
            // 关闭登录注册弹窗
            this.$emit('update:showLoginSignup', false);

            // 重置表单数据
            this.phoneNumber = '';
            this.verificationCode = '';
            this.isLoading = false;
            this.isSendingCode = false;

            // 清除倒计时
            if (this.countdownTimer) {
                clearInterval(this.countdownTimer);
                this.countdownTimer = null;
            }
            this.countdown = 0;
        },

        // 发送验证码
        async sendVerificationCode() {
            if (!/^\d{11}$/.test(this.phoneNumber)) {
                this.$message.warning('请输入11位手机号码');
                return;
            }
            this.isSendingCode = true;
            try {
                await fetch(`${this.base_url}/send-sms`, {
                    method: 'POST',
                    body: JSON.stringify({ phone_number: this.phoneNumber })
                });

                this.startCountdown();

            } catch (error) {
                this.$message.error('发送验证码失败，请稍后再试');
            } finally {
                this.isSendingCode = false;
            }
        },

        // 启动倒计时，限制验证码发送频率
        startCountdown() {
            this.countdown = 60;
            this.countdownTimer = setInterval(() => {
                if (this.countdown > 0) {
                    this.countdown--;
                } else {
                    clearInterval(this.countdownTimer);
                    this.countdownTimer = null;
                }
            }, 1000);
        },

        // 登录
        async login() {
            if (!this.countdownTimer) {
                this.$message.warning('请先获取验证码');
                return;
            }

            if (!/^\d{11}$/.test(this.phoneNumber) || !this.verificationCode) {
                this.$message.warning('请输入手机号码和验证码');
                return;
            }
            this.isLoading = true;
            const response = await fetch(`${this.base_url}/validate-sms`, {
                method: 'POST',
                body: JSON.stringify({
                    phone_number: this.phoneNumber,
                    verification_code: this.verificationCode
                })
            });
            const result = await response.json();
            const is_valid = result.is_valid;

            if (is_valid) {
                localStorage.setItem('phoneNumber', this.phoneNumber);
                this.$message.success('登录成功！');
                this.closeModal();
            } else {
                this.$message.warning('验证码错误');
            }

            this.isLoading = false;
        },
    },
    beforeDestroy() {
        // 清除倒计时定时器，避免内存泄漏
        if (this.countdownTimer) {
            clearInterval(this.countdownTimer);
        }
    },
};
</script>

<style scoped>
.login-modal-overlay {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background-color: rgba(0, 0, 0, 0.65);
    display: flex;
    justify-content: center;
    align-items: center;
    z-index: 1000;
    backdrop-filter: blur(3px);
}

.login-modal-content {
    background: rgb(248, 245, 252);
    /* Lighter than main bg rgb(235, 230, 245) for contrast */
    padding: 2rem 2.5rem;
    border-radius: 8px;
    box-shadow: 0 8px 25px rgba(0, 0, 0, 0.2);
    width: 90%;
    max-width: 420px;
    position: relative;
    color: #333;
    text-align: center;
}

.form-group {
    margin-bottom: 1.25rem;
    text-align: left;
}

.form-group input[type="tel"],
.form-group input[type="text"] {
    width: 100%;
    padding: 0.8rem 1rem;
    border: 1px solid rgb(220, 210, 230);
    border-radius: 8px;
    box-sizing: border-box;
    font-size: 1rem;
    transition: border-color 0.3s, box-shadow 0.3s;
}

.form-group input[type="tel"]:focus,
.form-group input[type="text"]:focus {
    outline: none;
    border-color: rgb(139, 92, 246);
    /* Highlight color from chat.vue */
    box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.15);
}

.code-input-group {
    display: flex;
    gap: 0.75rem;
    align-items: center;
}

.code-input-group input[type="text"] {
    flex-grow: 1;
}

.send-code-button,
.login-button {
    padding: 0.8rem 1.2rem;
    border: none;
    border-radius: 8px;
    cursor: pointer;
    font-size: 0.95rem;
    font-weight: 500;
    transition: background-color 0.3s ease, transform 0.2s ease;
    white-space: nowrap;
}

.send-code-button {
    background-color: rgb(160, 100, 200);
    /* A slightly different purple */
    color: white;
}

.send-code-button:disabled {
    background-color: #ccc;
    cursor: not-allowed;
    transform: none;
}

.login-button {
    width: 100%;
    background-color: rgb(139, 92, 246);
    /* Button color from chat.vue */
    color: white;
    font-size: 1.05rem;
    font-weight: bold;
    margin-top: 1.25rem;
    padding: 0.9rem;
}

.login-button:disabled {
    background-color: #b0a0d0;
    /* Lighter purple when disabled */
    cursor: not-allowed;
    transform: none;
}

.login-button:hover:not(:disabled),
.send-code-button:hover:not(:disabled) {
    opacity: 0.85;
    transform: translateY(-2px);
}
</style>