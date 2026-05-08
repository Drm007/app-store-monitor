# 🍎 App Store Price Monitor

监控苹果App Store美区应用的限免和内购免费信息，通过企业微信Webhook实时推送通知。

## ✨ 功能特性

- 🔍 **实时监控** - 通过iTunes官方API获取App价格信息
- 🎉 **限免检测** - 自动检测App限免状态
- 🌟 **内购免费** - 检测App内购项目是否变为终身免费
- 💬 **微信通知** - 企业微信Webhook实时推送
- ⏰ **自动运行** - GitHub Actions定时检查，无需服务器
- 📊 **历史记录** - 自动保存价格历史，避免重复通知

## 🚀 快速开始

### 1. 配置企业微信Webhook

1. 在企业微信中创建一个群聊
2. 进入群设置 → 群机器人 → 添加机器人
3. 复制Webhook地址

### 2. 配置监控的App

编辑 `apps/apps.yml` 文件，添加你想监控的App：

```yaml
apps:
  - id: "123456789"           # App Store App ID
    name: "App名称"
    notify_on:
      - price_drop           # 价格下降
      - in_app_purchase_free # 内购终身免费
```

**如何获取App ID？**
- App Store URL中的数字ID：`https://apps.apple.com/app/id123456789`
- 或者通过 [apple.com/itunes/charts](https://www.apple.com/itunes/charts/free-apps/) 查看

### 3. 配置Webhook地址

编辑 `config/config.yml`：

```yaml
wecom:
  webhook_url: "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY"
  enabled: true
```

### 4. Fork并启用GitHub Actions

1. Fork这个仓库
2. 进入 Settings → Secrets → Actions，添加 `WECOM_WEBHOOK_URL` 密钥
3. 在 workflow 文件中使用 `${{ secrets.WECOM_WEBHOOK_URL }}`
4. 启用Actions

## 📁 项目结构

```
app-store-monitor/
├── .github/
│   └── workflows/
│       └── monitor.yml      # GitHub Actions工作流
├── apps/
│   └── apps.yml             # 监控的App列表
├── config/
│   └── config.yml          # 配置文件
├── src/
│   ├── __init__.py
│   ├── fetcher.py           # App Store数据获取
│   ├── detector.py          # 价格检测逻辑
│   ├── notifier.py         # 企业微信通知
│   └── storage.py           # 价格历史存储
├── main.py                  # 主程序入口
├── requirements.txt         # Python依赖
└── README.md
```

## 🔧 本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 运行监控
python main.py

# 检查单个App
python main.py --check 123456789

# 发送测试消息
python main.py --test

# 清除历史数据
python main.py --clear
```

## ⏱️ 执行频率

默认每6小时执行一次。修改 `.github/workflows/monitor.yml` 中的cron表达式：

```yaml
schedule:
  - cron: '0 */6 * * *'  # 每6小时
  # - cron: '0 */12 * * *'  # 每12小时
  # - cron: '0 0 * * *'  # 每天一次
```

## 📱 通知效果

收到通知时，企业微信会显示：

```
🍎 App Store 价格变动提醒

### 🎉 限免 App
- **GoodNotes**
  > GoodNotes 限免啦！原价 $7.99，现在免费！
  > App Store链接

### 💰 降价 App
- **PDF Expert**
  > PDF Expert 降价了！$12.99 → $9.99 (23% off)
  > App Store链接
```

## 🔒 安全说明

- 企业微信Webhook地址已通过GitHub Secrets加密存储
- 价格历史数据存储在仓库中，可追踪历史变化
- 所有API调用使用官方iTunes接口

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 License

MIT License
