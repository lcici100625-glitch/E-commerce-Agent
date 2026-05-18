const { defineConfig } = require('@vue/cli-service');
const path = require('path');
const webpack = require('webpack');

module.exports = defineConfig({
  transpileDependencies: true,
  lintOnSave: false,  // 关闭 eslint 校验
  outputDir: path.resolve(__dirname, 'dist'),
  assetsDir: 'assets',
  devServer: {
    static: {
      directory: path.join(__dirname, 'src'),  // 静态资源路径
    },
    compress: true,
    port: 8080,
    open: true
  },
  configureWebpack: {
    entry: {
      app: path.resolve(__dirname, 'src/main.js')  // 主入口
    },
    module: {
      rules: [
        {
          test: /\.js$/,
          exclude: /node_modules/,
          use: {
            loader: 'babel-loader',
            options: {
              presets: ['@babel/preset-env']
            }
          }
        },
        {
          test: /\.d\.ts$/,
          loader: 'ignore-loader'  // 忽略 TypeScript 的声明文件
        }
      ]
    },
    resolve: {
      alias: {
        '@': path.resolve(__dirname, 'src')  // 简化路径别名
      },
      fallback: {
        path: require.resolve('path-browserify'),
        stream: require.resolve('stream-browserify'),
        zlib: require.resolve('browserify-zlib'),
        crypto: require.resolve('crypto-browserify'),
        http: require.resolve('stream-http'),
        "https": require.resolve('https-browserify'),
        os: require.resolve('os-browserify/browser'),
        buffer: require.resolve('buffer/'),
        process: require.resolve('process/browser'),
        fs: false,  // 禁用不支持的 Node.js 核心模块
        net: false  // 禁用不支持的 Node.js 核心模块
      }
    },
    plugins: [
      new webpack.ProvidePlugin({
        process: 'process/browser',
        Buffer: ['buffer', 'Buffer']
      })
    ]
  },
});
