# 🚀 快速部署指南

## 5分钟快速部署

### 第一步：Fork这个仓库

点击右上角的 **Fork** 按钮，复制仓库到你的GitHub账号。

### 第二步：创建企业微信机器人

1. 打开企业微信，创建或进入一个群聊
2. 点击右上角 **...** → **群机器人** → **添加机器人**
3. 给机器人起个名字（如"App Store Monitor"）
4. 复制生成的 **Webhook地址**

### 第三步：配置GitHub Secrets

1. 进入你的Fork仓库
2. 点击 **Settings** → **Secrets and variables** → **Actions**
3. 点击 **New repository secret**
4. Name: `WECOM_WEBHOOK_URL`
5. Secret: 粘贴第二步复制的Webhook地址
6. 点击 **Add secret**

### 第四步：配置要监控的App

编辑 `apps/apps.yml` 文件，取消注释或添加你想监控的App：

```yaml
apps:
  # 示例：监控GoodNotes
  - id: "1444383602"
    name: "GoodNotes"
    notify_on:
      - price_drop           # 价格下降（包括限免）
      - in_app_purchase_free # 内购终身免费
```

**热门App的ID参考：**
- GoodNotes: 1444383602
- Notability: 1497639846
- Things 3: 904237659
- Pixelmator Pro: 1249580091
- Fantastical: 718894830
- PDF Expert: 1584746091
- Ulysses: 1225570693

### 第五步：推送代码触发Actions

```bash
git add .
git commit -m "Configure apps to monitor"
git push
```

### 第六步：手动触发一次测试

1. 进入仓库的 **Actions** 页面
2. 点击左侧 "App Store Price Monitor"
3. 点击右侧 **Run workflow** → **Run workflow**
4. 查看运行结果

---

## 📱 如何获取App ID

1. 打开 App Store 网页版：`https://apps.apple.com`
2. 搜索你想要的App
3. 看浏览器地址栏，URL类似：
   ```
   https://apps.apple.com/us/app/goodnotes/id1444383602
   ```
4. `id` 后面的数字就是App ID（如1444383602）

---

## ⏰ 修改检查频率

编辑 `.github/workflows/monitor.yml`：

```yaml
schedule:
  - cron: '0 */6 * * *'  # 默认每6小时
```

常用频率：
- 每小时：`'0 * * * *'`
- 每6小时：`'0 */6 * * *'`
- 每12小时：`'0 */12 * * *'`
- 每天凌晨：`'0 0 * * *'`

---

## 🔧 本地调试

```bash
# 克隆仓库
git clone https://github.com/YOUR_USERNAME/app-store-monitor.git
cd app-store-monitor

# 安装依赖
pip install -r requirements.txt

# 配置webhook
export WECOM_WEBHOOK_URL="your-webhook-url"

# 运行测试
python main.py --test

# 运行监控
python main.py
```

---

## ❓ 常见问题

**Q: 为什么没有收到通知？**
- 检查企业微信机器人是否正常工作
- 确认Secrets配置正确
- 查看Actions运行日志是否有错误

**Q: 可以监控多少个App？**
- 理论上无限制，但iTunes API可能有请求限制
- 建议先从3-5个App开始测试

**Q: 如何停止监控某个App？**
- 从 `apps/apps.yml` 中删除对应条目即可

**Q: 价格历史保存在哪里？**
- 保存在 `price_history.json` 文件中
- GitHub Actions会自动提交更新

---

## 🎉 完成！

配置完成后，你将自动收到企业微信通知：
- 🎉 App限免时
- 💰 App降价时  
- 🌟 App内购终身免费时

每次检测都会自动记录历史价格，不会重复通知相同事件。
