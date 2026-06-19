import yaml
import os
from typing import Dict, Any

class ConfigManager:
    def __init__(self, config_path: str = "./config/config.yaml"):
        self.config_path = config_path
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return self.get_default_config()
    
    def get_default_config(self) -> Dict[str, Any]:
        return {
            "server": {
                "host": "0.0.0.0",
                "port": 8000,
                "debug": False
            },
            "ocr": {
                "paddle_api_key": "",
                "paddle_secret_key": "",
                "ppstruct_api_url": "https://aip.baidubce.com/rest/2.0/solution/v1/form_ocr/request",
                "ppocr_api_url": "https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic",
                "layout_api_url": "https://paddleocr.bj.bcebos.com/layout-parsing"
            },
            "upload": {
                "allowed_extensions": [".jpg", ".jpeg", ".png", ".bmp"],
                "max_size_mb": 10,
                "save_path": "./uploads"
            },
            "output": {
                "markdown_path": "./output/markdown",
                "image_path": "./output/images"
            },
            "logging": {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "file_path": "./logs/app.log"
            }
        }
    
    def save_config(self) -> None:
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
    
    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any) -> None:
        keys = key.split('.')
        config = self.config
        for i, k in enumerate(keys[:-1]):
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
        self.save_config()