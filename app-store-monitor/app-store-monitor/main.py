#!/usr/bin/env python3
"""
App Store Price Monitor - 主程序
监控App Store应用价格变动并在限免时发送企业微信通知
"""

import os
import sys
import json
import logging
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional

import yaml

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from src.fetcher import AppStoreFetcher
from src.detector import PriceDetector, PriceChange
from src.notifier import WeComNotifier, create_notifier_from_config
from src.storage import PriceStorage, create_storage_from_config


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class AppStoreMonitor:
    """App Store价格监控主类"""
    
    def __init__(self, config_path: str = "config/config.yml", apps_path: str = "apps/apps.yml"):
        """
        初始化监控器
        
        Args:
            config_path: 配置文件路径
            apps_path: App列表配置文件路径
        """
        self.config = self._load_config(config_path)
        self.apps = self._load_apps(apps_path)
        
        self.fetcher = AppStoreFetcher(country="US")
        self.detector = PriceDetector()
        self.notifier = create_notifier_from_config(self.config)
        self.storage = create_storage_from_config(self.config)
    
    def _load_config(self, path: str) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
                logger.info(f"已加载配置: {path}")
                return config or {}
        except FileNotFoundError:
            logger.warning(f"配置文件未找到: {path}，使用默认配置")
            return {}
        except yaml.YAMLError as e:
            logger.error(f"配置文件解析失败: {e}")
            return {}
    
    def _load_apps(self, path: str) -> List[Dict[str, Any]]:
        """加载监控的App列表"""
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                apps = data.get("apps", []) if data else []
                logger.info(f"已加载 {len(apps)} 个待监控App")
                return apps
        except FileNotFoundError:
            logger.warning(f"App列表文件未找到: {path}")
            return []
        except yaml.YAMLError as e:
            logger.error(f"App列表解析失败: {e}")
            return []
    
    def run(self) -> List[PriceChange]:
        """
        运行监控
        
        Returns:
            检测到的价格变动列表
        """
        logger.info("=" * 50)
        logger.info("开始App Store价格监控...")
        logger.info("=" * 50)
        
        all_changes: List[PriceChange] = []
        
        for app_config in self.apps:
            app_id = app_config.get("id")
            app_name = app_config.get("name", "Unknown")
            notify_types = app_config.get("notify_on", [])
            
            if not app_id:
                logger.warning(f"App配置缺少ID: {app_config}")
                continue
            
            logger.info(f"\n正在检查: {app_name} (ID: {app_id})")
            
            try:
                # 获取App信息
                app_info = self.fetcher.get_app_info(app_id)
                
                if not app_info:
                    logger.error(f"无法获取App信息: {app_name}")
                    continue
                
                # 保存当前价格
                self.storage.save_price(app_info)
                
                # 获取历史价格
                history = self.storage.get_history(app_id)
                
                # 检测价格变动
                changes = self.detector.detect_changes(app_info, history)
                
                # 过滤需要通知的变动
                notifiable = self.detector.get_notifiable_changes(changes, notify_types)
                
                if notifiable:
                    logger.info(f"检测到价格变动: {app_name}")
                    for change in notifiable:
                        logger.info(f"  - {change.change_type}: {change.message}")
                    all_changes.extend(notifiable)
                
            except Exception as e:
                logger.error(f"检查App时出错 [{app_name}]: {e}")
        
        # 发送通知
        if all_changes:
            logger.info(f"\n共检测到 {len(all_changes)} 个价格变动，准备发送通知...")
            success = self.notifier.notify_price_change(all_changes)
            
            if success:
                logger.info("✅ 通知发送成功")
            else:
                logger.error("❌ 通知发送失败")
        
        # 输出结果摘要
        self._print_summary(all_changes)
        
        return all_changes
    
    def _print_summary(self, changes: List[PriceChange]):
        """打印结果摘要"""
        logger.info("\n" + "=" * 50)
        logger.info("📊 监控结果摘要")
        logger.info("=" * 50)
        
        if not changes:
            logger.info("未检测到新的价格变动")
            return
        
        # 统计各类变动
        free_count = len([c for c in changes if c.change_type == "free"])
        price_drop_count = len([c for c in changes if c.change_type == "price_drop"])
        iap_free_count = len([c for c in changes if c.change_type == "iap_free"])
        
        logger.info(f"限免: {free_count} 个App")
        logger.info(f"降价: {price_drop_count} 个App")
        logger.info(f"内购免费: {iap_free_count} 个App")
        
        logger.info("\n变动详情:")
        for change in changes:
            logger.info(f"  [{change.change_type}] {change.app_name}: {change.message}")
    
    def check_single_app(self, app_id: str) -> Dict[str, Any]:
        """检查单个App的状态"""
        logger.info(f"检查单个App: {app_id}")
        
        app_info = self.fetcher.get_app_info(app_id)
        
        if not app_info:
            return {"error": f"无法获取App {app_id} 信息"}
        
        history = self.storage.get_history(app_id)
        changes = self.detector.detect_changes(app_info, history)
        
        result = {
            "app_info": {
                "name": app_info.name,
                "current_price": app_info.current_price,
                "original_price": app_info.original_price,
                "is_free": app_info.is_free,
                "track_url": app_info.track_url
            },
            "changes": [c.to_dict() for c in changes],
            "has_history": history is not None
        }
        
        return result


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description="App Store Price Monitor")
    parser.add_argument(
        "-c", "--config", 
        default="config/config.yml",
        help="配置文件路径"
    )
    parser.add_argument(
        "-a", "--apps",
        default="apps/apps.yml",
        help="App列表文件路径"
    )
    parser.add_argument(
        "--check",
        metavar="APP_ID",
        help="检查单个App状态"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="发送测试通知"
    )
    parser.add_argument(
        "--clear",
        metavar="APP_ID",
        nargs="?",
        const="all",
        help="清除历史数据"
    )
    
    args = parser.parse_args()
    
    # 切换到脚本所在目录
    os.chdir(Path(__file__).parent)
    
    monitor = AppStoreMonitor(args.config, args.apps)
    
    # 处理命令行参数
    if args.test:
        logger.info("发送测试通知...")
        success = monitor.notifier.send_test_message()
        if success:
            print("✅ 测试消息发送成功")
        else:
            print("❌ 测试消息发送失败")
        return
    
    if args.clear:
        if args.clear == "all":
            logger.info("清除所有历史数据...")
        else:
            logger.info(f"清除App {args.clear} 的历史数据...")
        monitor.storage.clear_history(args.clear if args.clear != "all" else None)
        print("✅ 历史数据已清除")
        return
    
    if args.check:
        result = monitor.check_single_app(args.check)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    
    # 默认运行监控
    changes = monitor.run()
    
    # GitHub Actions环境变量
    if os.getenv("GITHUB_ACTIONS"):
        # 输出JSON格式结果供后续步骤使用
        output = {
            "changes_count": len(changes),
            "has_changes": len(changes) > 0,
            "changes": [c.to_dict() for c in changes]
        }
        
        with open(os.getenv("GITHUB_OUTPUT", "output.txt"), "a") as f:
            f.write(f"CHANGES_COUNT={len(changes)}\n")
            f.write(f"HAS_CHANGES={str(len(changes) > 0).lower()}\n")
        
        logger.info(f"\nGitHub Actions输出: {output}")


if __name__ == "__main__":
    main()
