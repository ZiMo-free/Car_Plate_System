import os
import threading
from app import db
from app.models import SystemConfig
from app.services.plate_recognizer import PlateRecognizer
from app.services.custom_plate_recognizer import CustomPlateRecognizer


class RecognizerManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.recognizers = {}
            self.current_type = 'hyperlpr3'  # 先给默认值，不查数据库
            self.initialized = True

    def _load_config_from_db(self):
        """从数据库加载配置（必须在应用上下文中调用）"""
        model_type = 'hyperlpr3'
        model_path = 'models/my_custom_plate_model.pth'

        config_type = SystemConfig.query.filter_by(config_key='model_type').first()
        if config_type:
            model_type = config_type.config_value

        config_path = SystemConfig.query.filter_by(config_key='model_path').first()
        if config_path:
            model_path = config_path.config_value

        return model_type, model_path

    def reload_config(self):
        """重新加载配置（必须在应用上下文中调用）"""
        model_type, model_path = self._load_config_from_db()
        
        self.current_type = model_type
        if model_type == 'custom' and model_path not in self.recognizers:
            self.recognizers[model_path] = CustomPlateRecognizer(model_path=model_path)
        elif model_type == 'hyperlpr3' and 'hyperlpr3' not in self.recognizers:
            self.recognizers['hyperlpr3'] = PlateRecognizer()

    def get_recognizer(self):
        """获取当前使用的识别器（必须在应用上下文中调用）"""
        model_type, model_path = self._load_config_from_db()
        self.current_type = model_type

        if model_type == 'custom':
            if model_path not in self.recognizers:
                self.recognizers[model_path] = CustomPlateRecognizer(model_path=model_path)
            return self.recognizers[model_path]
        else:
            if 'hyperlpr3' not in self.recognizers:
                self.recognizers['hyperlpr3'] = PlateRecognizer()
            return self.recognizers['hyperlpr3']


# 全局单例
_manager = RecognizerManager()


def get_recognizer():
    return _manager.get_recognizer()


def reload_recognizers():
    _manager.reload_config()
