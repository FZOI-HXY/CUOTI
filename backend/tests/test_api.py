import pytest
import requests
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app.config_manager import ConfigManager
from backend.app.ocr_service import OCRService
from backend.app.image_processor import ImageProcessor

def test_health_endpoint():
    try:
        response = requests.get("http://localhost:8000/api/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}
    except requests.exceptions.ConnectionError:
        pytest.skip("服务未启动")

def test_config_endpoint():
    try:
        response = requests.get("http://localhost:8000/api/config")
        assert response.status_code == 200
        data = response.json()
        assert "server" in data
        assert "ocr" in data
        assert "upload" in data
        assert "output" in data
    except requests.exceptions.ConnectionError:
        pytest.skip("服务未启动")

def test_config_manager():
    config_manager = ConfigManager()
    assert config_manager.get("server.host") == "0.0.0.0"
    assert config_manager.get("server.port") == 8000
    assert isinstance(config_manager.get("upload.allowed_extensions"), list)

def test_image_processor():
    config = {
        "upload": {
            "save_path": "./uploads",
            "allowed_extensions": [".jpg", ".jpeg", ".png", ".bmp"],
            "max_size_mb": 10
        },
        "output": {
            "image_path": "./output/images"
        }
    }
    processor = ImageProcessor(config)
    
    error = processor.validate_image("test.jpg", 1024)
    assert error is None
    
    error = processor.validate_image("test.txt", 1024)
    assert error is not None
    
    error = processor.validate_image("test.jpg", 20 * 1024 * 1024)
    assert error is not None

def test_ocr_service_initialization():
    config = {
        "ocr": {
            "paddle_api_key": "test_key",
            "paddle_secret_key": "test_secret",
            "ppstruct_api_url": "https://test.com",
            "ppocr_api_url": "https://test.com"
        }
    }
    ocr_service = OCRService(config)
    assert ocr_service.api_key == "test_key"
    assert ocr_service.secret_key == "test_secret"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])