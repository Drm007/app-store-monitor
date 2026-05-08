"""
App Store数据获取模块
使用iTunes Search API获取App价格信息
"""

import requests
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class AppInfo:
    """App信息数据结构"""
    app_id: str
    name: str
    bundle_id: str
    current_price: float  # 当前价格（美元）
    original_price: float  # 原价（美元）
    currency: str
    is_free: bool
    release_date: str
    last_updated: str
    version: str
    description: str
    icon_url: str
    track_url: str  # App Store链接
    in_app_purchases: List[Dict[str, Any]]  # 内购项目列表

    def __post_init__(self):
        """确保数据类型正确"""
        # 处理价格（iTunes API可能返回字符串）
        if isinstance(self.current_price, str):
            self.current_price = float(self.current_price) if self.current_price else 0.0
        if isinstance(self.original_price, str):
            self.original_price = float(self.original_price) if self.original_price else 0.0


class AppStoreFetcher:
    """App Store数据获取器"""
    
    BASE_URL = "https://itunes.apple.com"
    
    def __init__(self, country: str = "US", locale: str = "en_US"):
        """
        初始化获取器
        
        Args:
            country: 国家代码（默认美国）
            locale: 语言环境
        """
        self.country = country
        self.locale = locale
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        })
    
    def get_app_info(self, app_id: str) -> Optional[AppInfo]:
        """
        获取单个App的详细信息
        
        Args:
            app_id: App Store App ID
            
        Returns:
            AppInfo对象，失败返回None
        """
        try:
            url = f"{self.BASE_URL}/lookup"
            params = {
                "id": app_id,
                "country": self.country,
                "entity": "software"
            }
            
            logger.info(f"正在获取App信息: {app_id}")
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("resultCount", 0) == 0:
                logger.warning(f"未找到App: {app_id}")
                return None
            
            result = data["results"][0]
            
            # 解析内购项目
            in_app_purchases = self._get_in_app_purchases(app_id)
            
            app_info = AppInfo(
                app_id=str(result.get("trackId", app_id)),
                name=result.get("trackName", "Unknown"),
                bundle_id=result.get("bundleId", ""),
                current_price=self._parse_price(result.get("price", 0)),
                original_price=self._parse_price(result.get("originalPrice", result.get("price", 0))),
                currency=result.get("currency", "USD"),
                is_free=result.get("isFree", False),
                release_date=result.get("releaseDate", ""),
                last_updated=result.get("currentVersionReleaseDate", ""),
                version=result.get("version", ""),
                description=result.get("description", "")[:500],
                icon_url=result.get("artworkUrl512", result.get("artworkUrl100", "")),
                track_url=result.get("trackViewUrl", ""),
                in_app_purchases=in_app_purchases
            )
            
            logger.info(f"成功获取App: {app_info.name} - 价格: ${app_info.current_price}")
            return app_info
            
        except requests.exceptions.RequestException as e:
            logger.error(f"网络请求失败 [{app_id}]: {e}")
            return None
        except (KeyError, ValueError, IndexError) as e:
            logger.error(f"数据解析失败 [{app_id}]: {e}")
            return None
    
    def _get_in_app_purchases(self, app_id: str) -> List[Dict[str, Any]]:
        """
        获取App的内购项目列表
        
        Args:
            app_id: App Store App ID
            
        Returns:
            内购项目列表
        """
        try:
            url = f"{self.BASE_URL}/lookup"
            params = {
                "id": app_id,
                "country": self.country,
                "entity": "software"
            }
            
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("resultCount", 0) == 0:
                return []
            
            result = data["results"]
            if not result:
                return []
            
            # 检查是否有内购字段
            if "inAppPurchases" in result[0]:
                return result[0].get("inAppPurchases", [])
            
            return []
            
        except Exception as e:
            logger.warning(f"获取内购信息失败 [{app_id}]: {e}")
            return []
    
    def _parse_price(self, price) -> float:
        """解析价格数据"""
        if price is None:
            return 0.0
        if isinstance(price, (int, float)):
            return float(price)
        if isinstance(price, str):
            try:
                return float(price)
            except ValueError:
                return 0.0
        return 0.0
    
    def get_multiple_apps(self, app_ids: List[str]) -> Dict[str, Optional[AppInfo]]:
        """
        批量获取多个App信息
        
        Args:
            app_ids: App ID列表
            
        Returns:
            {app_id: AppInfo} 字典
        """
        results = {}
        
        for app_id in app_ids:
            app_info = self.get_app_info(app_id)
            results[app_id] = app_info
            
            # 避免请求过于频繁
            import time
            time.sleep(0.5)
        
        return results
    
    def check_price_status(self, app_id: str) -> Dict[str, Any]:
        """
        检查App价格状态
        
        Returns:
            价格状态信息
        """
        app_info = self.get_app_info(app_id)
        
        if not app_info:
            return {"status": "error", "message": f"无法获取App {app_id} 信息"}
        
        status = {
            "status": "success",
            "app_id": app_id,
            "app_name": app_info.name,
            "current_price": app_info.current_price,
            "original_price": app_info.original_price,
            "is_free": app_info.is_free,
            "is_on_sale": app_info.current_price < app_info.original_price,
            "discount_percentage": self._calculate_discount(
                app_info.current_price, 
                app_info.original_price
            ),
            "in_app_purchases": app_info.in_app_purchases,
            "track_url": app_info.track_url,
            "last_updated": app_info.last_updated
        }
        
        return status
    
    def _calculate_discount(self, current: float, original: float) -> float:
        """计算折扣百分比"""
        if original <= 0:
            return 0.0
        return round((1 - current / original) * 100, 1)
