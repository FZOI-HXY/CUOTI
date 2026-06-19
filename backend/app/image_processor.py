import os
import uuid
import logging
from PIL import Image
from typing import Optional

logger = logging.getLogger(__name__)

class ImageProcessor:
    def __init__(self, config: dict):
        self.upload_path = config.get("upload", {}).get("save_path", "./uploads")
        self.output_image_path = config.get("output", {}).get("image_path", "./output/images")
        self.allowed_extensions = config.get("upload", {}).get("allowed_extensions", [".jpg", ".jpeg", ".png", ".bmp"])
        self.max_size_mb = config.get("upload", {}).get("max_size_mb", 10)
        
        os.makedirs(self.upload_path, exist_ok=True)
        os.makedirs(self.output_image_path, exist_ok=True)
    
    def validate_image(self, filename: str, file_size: int) -> Optional[str]:
        ext = os.path.splitext(filename)[1].lower()
        if ext not in self.allowed_extensions:
            return f"不支持的文件格式: {ext}，仅支持 {', '.join(self.allowed_extensions)}"
        
        max_size_bytes = self.max_size_mb * 1024 * 1024
        if file_size > max_size_bytes:
            return f"文件大小超过限制: {file_size / (1024 * 1024):.2f} MB > {self.max_size_mb} MB"
        
        return None
    
    def save_uploaded_image(self, file_data: bytes, filename: str) -> Optional[str]:
        try:
            ext = os.path.splitext(filename)[1].lower()
            new_filename = f"{uuid.uuid4()}{ext}"
            save_path = os.path.join(self.upload_path, new_filename)
            
            with open(save_path, "wb") as f:
                f.write(file_data)
            
            logger.info(f"Uploaded image saved to: {save_path}")
            return save_path
        except Exception as e:
            logger.error(f"Failed to save uploaded image: {str(e)}")
            return None
    
    def save_masked_image(self, image_bytes: bytes, original_filename: str) -> Optional[str]:
        try:
            ext = ".png"
            base_name = os.path.splitext(os.path.basename(original_filename))[0]
            new_filename = f"{base_name}_masked{ext}"
            save_path = os.path.join(self.output_image_path, new_filename)
            
            with open(save_path, "wb") as f:
                f.write(image_bytes)
            
            logger.info(f"Masked image saved to: {save_path}")
            return save_path
        except Exception as e:
            logger.error(f"Failed to save masked image: {str(e)}")
            return None
    
    def get_image_info(self, image_path: str) -> Optional[dict]:
        try:
            with Image.open(image_path) as img:
                return {
                    "width": img.width,
                    "height": img.height,
                    "format": img.format,
                    "mode": img.mode
                }
        except Exception as e:
            logger.error(f"Failed to get image info: {str(e)}")
            return None