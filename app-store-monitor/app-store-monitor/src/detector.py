"""
价格变动检测模块
"""

import logging
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from datetime import datetime
from .fetcher import AppInfo

logger = logging.getLogger(__name__)


@dataclass
class PriceChange:
    """价格变动信息"""
    app_id: str
    app_name: str
    change_type: str  # "price_drop" | "free" | "iap_free" | "sale_end"
    old_price: float
    new_price: float
    message: str
    track_url: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "app_id": self.app_id,
            "app_name": self.app_name,
            "change_type": self.change_type,
            "old_price": self.old_price,
            "new_price": self.new_price,
            "message": self.message,
            "track_url": self.track_url,
            "timestamp": self.timestamp
        }


@dataclass
class HistoricalPrice:
    """历史价格记录"""
    app_id: str
    price: float
    original_price: float
    is_free: bool
    iap_status: Dict[str, bool]  # 内购项目ID -> 是否免费
    timestamp: str


class PriceDetector:
    """价格变动检测器"""
    
    def __init__(self):
        self.changes_detected: List[PriceChange] = []
    
    def detect_changes(
        self, 
        current_info: AppInfo, 
        history: Optional[HistoricalPrice]
    ) -> List[PriceChange]:
        """
        检测价格变动
        
        Args:
            current_info: 当前App信息
            history: 历史价格记录
            
        Returns:
            检测到的价格变动列表
        """
        changes = []
        
        # 首次检测，无历史记录
        if history is None:
            logger.info(f"首次检测到App: {current_info.name}")
            
            # 检查是否是免费App
            if current_info.is_free or current_info.current_price == 0:
                change = PriceChange(
                    app_id=current_info.app_id,
                    app_name=current_info.name,
                    change_type="free",
                    old_price=current_info.original_price,
                    new_price=0.0,
                    message=f"🎉 {current_info.name} 当前免费！",
                    track_url=current_info.track_url
                )
                changes.append(change)
            
            # 检查内购是否免费
            iap_changes = self._detect_iap_free(current_info, None)
            changes.extend(iap_changes)
            
            self.changes_detected.extend(changes)
            return changes
        
        # 价格下降检测
        if current_info.current_price < history.price:
            if current_info.current_price == 0:
                change = PriceChange(
                    app_id=current_info.app_id,
                    app_name=current_info.name,
                    change_type="free",
                    old_price=history.price,
                    new_price=0.0,
                    message=f"🎉 {current_info.name} 限免啦！原价 ${history.price:.2f}，现在免费！",
                    track_url=current_info.track_url
                )
            else:
                discount = round((1 - current_info.current_price / history.original_price) * 100)
                change = PriceChange(
                    app_id=current_info.app_id,
                    app_name=current_info.name,
                    change_type="price_drop",
                    old_price=history.price,
                    new_price=current_info.current_price,
                    message=f"💰 {current_info.name} 降价了！${history.price:.2f} → ${current_info.current_price:.2f} ({discount}% off)",
                    track_url=current_info.track_url
                )
            changes.append(change)
        
        # 内购终身免费检测
        iap_changes = self._detect_iap_free(current_info, history)
        changes.extend(iap_changes)
        
        self.changes_detected.extend(changes)
        return changes
    
    def _detect_iap_free(
        self, 
        current_info: AppInfo, 
        history: Optional[HistoricalPrice]
    ) -> List[PriceChange]:
        """
        检测内购是否变为终身免费
        
        Args:
            current_info: 当前App信息
            history: 历史记录
            
        Returns:
            内购免费变动列表
        """
        changes = []
        
        if not current_info.in_app_purchases:
            return changes
        
        # 获取历史内购状态
        history_iap = history.iap_status if history else {}
        
        for iap in current_info.in_app_purchases:
            iap_id = str(iap.get("id", ""))
            iap_price = iap.get("price", 0)
            iap_name = iap.get("name", "Unknown IAP")
            
            # 检查是否是终身免费订阅或解锁
            is_lifetime = iap.get("is_lifetime", False)
            subscription_duration = iap.get("subscriptionDuration", "")
            
            # 判断是否为终身免费：价格为0或明确标记为lifetime
            is_free_now = (iap_price == 0) or is_lifetime
            
            # 检查历史状态
            was_free_before = history_iap.get(iap_id, False)
            
            # 检测到新的免费项目
            if is_free_now and not was_free_before:
                if subscription_duration == "lifetime" or is_lifetime:
                    change = PriceChange(
                        app_id=current_info.app_id,
                        app_name=current_info.name,
                        change_type="iap_free",
                        old_price=iap.get("price", iap.get("priceString", 0)),
                        new_price=0.0,
                        message=f"🌟 {current_info.name} - {iap_name} 终身免费解锁！",
                        track_url=current_info.track_url
                    )
                    changes.append(change)
        
        return changes
    
    def should_notify(self, change: PriceChange, notify_types: List[str]) -> bool:
        """
        判断是否应该发送通知
        
        Args:
            change: 价格变动
            notify_types: 允许的通知类型列表
            
        Returns:
            是否应该通知
        """
        if not notify_types:
            return True
        
        return change.change_type in notify_types
    
    def get_notifiable_changes(
        self, 
        changes: List[PriceChange], 
        notify_types: List[str]
    ) -> List[PriceChange]:
        """获取需要通知的变动"""
        return [
            c for c in changes 
            if self.should_notify(c, notify_types)
        ]


class PromotionDetector:
    """促销活动检测器 - 用于检测限免促销"""
    
    def __init__(self):
        self.promotion_keywords = [
            "free", "freebie", "promo", "sale", 
            "discount", "limited time", "free today"
        ]
    
    def is_promotion_active(self, app_info: AppInfo) -> bool:
        """检测App是否正在进行促销"""
        # App免费本身就是促销
        if app_info.is_free or app_info.current_price == 0:
            return True
        
        # 价格低于原价
        if app_info.current_price < app_info.original_price:
            return True
        
        return False
    
    def get_promotion_info(self, app_info: AppInfo) -> Dict[str, Any]:
        """获取促销信息"""
        return {
            "is_promotion": self.is_promotion_active(app_info),
            "original_price": app_info.original_price,
            "current_price": app_info.current_price,
            "discount_percentage": self._calc_discount(
                app_info.current_price, 
                app_info.original_price
            )
        }
    
    def _calc_discount(self, current: float, original: float) -> float:
        """计算折扣"""
        if original <= 0:
            return 0.0
        return round((1 - current / original) * 100, 1)
