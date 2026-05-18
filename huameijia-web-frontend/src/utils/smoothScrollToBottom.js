export const smoothScrollToBottom = (element) => {
    const start = element.scrollTop;
    const end = element.scrollHeight - element.clientHeight;
    const duration = 500;
    const startTime = performance.now();

    const animateScroll = (currentTime) => {
      const elapsedTime = currentTime - startTime;
      const progress = Math.min(elapsedTime / duration, 1);

      // 使用 easeInOutCubic 缓动函数使动画更自然
      const easeProgress =
        progress < 0.5
          ? 4 * progress * progress * progress
          : 1 - Math.pow(-2 * progress + 2, 3) / 2;

      element.scrollTop = start + (end - start) * easeProgress;

      if (progress < 1) {
        requestAnimationFrame(animateScroll);
      }
    };
    requestAnimationFrame(animateScroll);
};