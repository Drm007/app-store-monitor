"""
价格历史存储模块
使用JSON文件存储历史价格数据
"""

import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path
from .fetcher import AppInfo
from .detector import HistoricalPrice

logger = logging.getLogger(__name__)


class PriceStorage:
    """价格历史存储"""
    
    def __init__(self, storage_file: str = "price_history.json"):
        """
        初始化存储
        
        Args:
            storage_file: 存储文件路径
        """
        self.storage_file = Path(storage_file)
        self.data: Dict[str, Any] = self._load()
    
    def _load(self) -> Dict[str, Any]:
        """加载历史数据"""
        if not self.storage_file.exists():
            logger.info("未找到历史价格文件，创建新文件")
            return {"apps": {}, "last_updated": None}
        
        try:
            with open(self.storage_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                logger.info(f"已加载历史价格数据，共 {len(data.get('apps', {}))} 个App")
                return data
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"加载历史数据失败: {e}")
            return {"apps": {}, "last_updated": None}
    
    def _save(self) -> bool:
        """保存数据到文件"""
        try:
            self.data["last_updated"] = datetime.now().isoformat()
            
            # 确保目录存在
            self.storage_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.storage_file, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            
            logger.info("历史价格数据已保存")
            return True
        except IOError as e:
            logger.error(f"保存历史数据失败: {e}")
            return False
    
    def get_history(self, app_id: str) -> Optional[HistoricalPrice]:
        """
        获取App的历史价格
        
        Args:
            app_id: App ID
            
        Returns:
            HistoricalPrice对象或None
        """
        app_data = self.data.get("apps", {}).get(app_id)
        
        if not app_data:
            return None
        
        return HistoricalPrice(
            app_id=app_id,
            price=app_data.get("price", 0),
            original_price=app_data.get("original_price", 0),
            is_free=app_data.get("is_free", False),
            iap_status=app_data.get("iap_status", {}),
            timestamp=app_data.get("timestamp", "")
        )
    
    def save_price(self, app_info: AppInfo) -> bool:
        """
        保存App当前价格
        
        Args:
            app_info: App信息
            
        Returns:
            是否保存成功
        """
        # 构建内购状态
        iap_status = {}
        for iap in app_info.in_app_purchases:
            iap_id = str(iap.get("id", ""))
            iap_price = iap.get("price", 0)
            is_lifetime = iap.get("is_lifetime", False)
            # 价格为0或标记为lifetime的都算免费
            iap_status[iap_id] = (iap_price == 0) or is_lifetime
        
        app_data = {
            "price": app_info.current_price,
            "original_price": app_info.original_price,
            "is_free": app_info.is_free,
            "iap_status": iap_status,
            "timestamp": datetime.now().isoformat()
        }
        
        if "apps" not in self.data:
            self.data["apps"] = {}
        
        self.data["apps"][app_info.app_id] = app_data
        
        return self._save()
    
    def get_all_apps(self) -> List[str]:
        """获取所有已监控的App ID"""
        return list(self.data.get("apps", {}).keys())
    
    def get_all_history(self) -> Dict[str, HistoricalPrice]:
        """获取所有历史价格"""
        result = {}
        for app_id, app_data in self.data.get("apps", {}).items():
            result[app_id] = HistoricalPrice(
                app_id=app_id,
                price=app_data.get("price", 0),
                original_price=app_data.get("original_price", 0),
                is_free=app_data.get("is_free", False),
                iap_status=app_data.get("iap_status", {}),
                timestamp=app_data.get("timestamp", "")
            )
        return result
    
    def clear_history(self, app_id: Optional[str] = None) -> bool:
        """
        清除历史数据
        
        Args:
            app_id: App ID，为None则清除所有
            
        Returns:
            是否清除成功
        """
        if app_id is None:
            self.data = {"apps": {}, "last_updated": None}
        else:
            if "apps" in self.data and app_id in self.data["apps"]:
                del self.data["apps"][app_id]
        
        return self._save()
    
    def get_last_updated(self) -> Optional[str]:
        """获取最后更新时间"""
        return self.data.get("last_updated")


class GistStorage:
    """使用GitHub Gist存储历史数据（可选方案）"""
    
    def __init__(self, gist_id: str = "", token: str = ""):
        """
        初始化Gist存储
        
        Args:
            gist_id: Gist ID
            token: GitHub Token
        """
        self.gist_id = gist_id
        self.token = token
        self.storage = PriceStorage()
    
    def sync_to_gist(self) -> bool:
        """同步数据到Gist"""
        # GitHub API调用逻辑
        pass
    
    def sync_from_gist(self) -> bool:
        """从Gist同步数据"""
        pass


def create_storage_from_config(config: Dict[str, Any]) -> PriceStorage:
    """
    从配置创建存储实例
    
    Args:
        config: 配置字典
        
    Returns:
        PriceStorage实例
    """
    storage_type = config.get("storage", {}).get("type", "file")
    storage_file = config.get("storage", {}).get("price_history_file", "price_history.json")
    
    if storage_type == "gists":
        # 可以扩展为Gist存储
        return PriceStorage(storage_file)
    
    return PriceStorage(storage_file)
