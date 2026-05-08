"""
企业微信通知模块
使用Webhook发送通知消息
"""

import requests
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from .detector import PriceChange

logger = logging.getLogger(__name__)


class WeComNotifier:
    """企业微信通知器"""
    
    def __init__(self, webhook_url: str):
        """
        初始化通知器
        
        Args:
            webhook_url: 企业微信Webhook地址
        """
        self.webhook_url = webhook_url
        self.session = requests.Session()
        self.enabled = bool(webhook_url and webhook_url != "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_WEBHOOK_KEY")
    
    def send_message(self, content: str, msg_type: str = "text") -> bool:
        """
        发送文本消息
        
        Args:
            content: 消息内容
            msg_type: 消息类型
            
        Returns:
            是否发送成功
        """
        if not self.enabled:
            logger.warning("企业微信通知未启用，跳过发送")
            return False
        
        try:
            payload = {
                "msgtype": msg_type,
                msg_type: {
                    "content": content
                }
            }
            
            response = self.session.post(
                self.webhook_url,
                json=payload,
                timeout=10
            )
            
            result = response.json()
            
            if result.get("errcode") == 0:
                logger.info("企业微信消息发送成功")
                return True
            else:
                logger.error(f"企业微信发送失败: {result}")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"企业微信请求失败: {e}")
            return False
    
    def send_markdown(self, content: str) -> bool:
        """
        发送Markdown格式消息
        
        Args:
            content: Markdown内容
            
        Returns:
            是否发送成功
        """
        if not self.enabled:
            logger.warning("企业微信通知未启用，跳过发送")
            return False
        
        try:
            payload = {
                "msgtype": "markdown",
                "markdown": {
                    "content": content
                }
            }
            
            response = self.session.post(
                self.webhook_url,
                json=payload,
                timeout=10
            )
            
            result = response.json()
            
            if result.get("errcode") == 0:
                logger.info("企业微信Markdown消息发送成功")
                return True
            else:
                logger.error(f"企业微信发送失败: {result}")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"企业微信请求失败: {e}")
            return False
    
    def notify_price_change(self, changes: List[PriceChange]) -> bool:
        """
        发送价格变动通知
        
        Args:
            changes: 价格变动列表
            
        Returns:
            是否发送成功
        """
        if not changes:
            logger.info("没有价格变动需要通知")
            return True
        
        # 构建Markdown消息
        content = self._build_price_change_message(changes)
        
        return self.send_markdown(content)
    
    def _build_price_change_message(self, changes: List[PriceChange]) -> str:
        """构建价格变动消息"""
        
        # 按变动类型分组
        free_apps = [c for c in changes if c.change_type == "free"]
        price_drops = [c for c in changes if c.change_type == "price_drop"]
        iap_free = [c for c in changes if c.change_type == "iap_free"]
        
        lines = [
            "## 🔔 App Store 价格变动提醒",
            f"**检测时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            ""
        ]
        
        # 限免App
        if free_apps:
            lines.append("### 🎉 限免 App")
            lines.append("")
            for change in free_apps:
                lines.append(f"- **{change.app_name}**")
                lines.append(f"  > {change.message}")
                lines.append(f"  > [App Store链接]({change.track_url})")
                lines.append("")
        
        # 降价App
        if price_drops:
            lines.append("### 💰 降价 App")
            lines.append("")
            for change in price_drops:
                lines.append(f"- **{change.app_name}**")
                lines.append(f"  > {change.message}")
                lines.append(f"  > [App Store链接]({change.track_url})")
                lines.append("")
        
        # 内购免费
        if iap_free:
            lines.append("### 🌟 内购终身免费")
            lines.append("")
            for change in iap_free:
                lines.append(f"- **{change.app_name}**")
                lines.append(f"  > {change.message}")
                lines.append(f"  > [App Store链接]({change.track_url})")
                lines.append("")
        
        # 结尾
        lines.append("---")
        lines.append("> 🤖 由 [App Store Monitor](https://github.com/your-repo/app-store-monitor) 自动检测")
        
        return "\n".join(lines)
    
    def send_test_message(self) -> bool:
        """发送测试消息"""
        content = """## ✅ App Store Monitor 测试消息

这是一条来自 App Store Monitor 的测试消息。

如果你收到这条消息，说明企业微信Webhook配置正确！

**检测状态**: 正常运行
"""
        return self.send_markdown(content)
    
    def notify_error(self, error_message: str, context: str = "") -> bool:
        """
        发送错误通知
        
        Args:
            error_message: 错误信息
            context: 上下文信息
        """
        content = f"""## ⚠️ App Store Monitor 错误报告

**错误时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

**错误信息**:
```
{error_message}
```

**上下文**:
{context}

---
> 请检查监控系统状态
"""
        return self.send_markdown(content)


def create_notifier_from_config(config: Dict[str, Any]) -> WeComNotifier:
    """
    从配置创建通知器
    
    Args:
        config: 配置字典
        
    Returns:
        WeComNotifier实例
    """
    webhook_url = config.get("wecom", {}).get("webhook_url", "")
    return WeComNotifier(webhook_url)
