import os
import logging
from datetime import datetime
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class MarkdownGenerator:
    def __init__(self, config: dict):
        self.markdown_path = config.get("output", {}).get("markdown_path", "./output/markdown")
        os.makedirs(self.markdown_path, exist_ok=True)
    
    def generate(self, ocr_result: Dict, original_image_path: str, masked_image_path: str = None) -> str:
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        lines = []
        lines.append("# 错题识别报告")
        lines.append("")
        lines.append("## 基本信息")
        lines.append(f"- 源文件: `{os.path.basename(original_image_path)}`")
        if masked_image_path:
            lines.append(f"- 处理后文件: `{os.path.basename(masked_image_path)}`")
        lines.append(f"- 生成时间: `{current_time}`")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## OCR识别结果")
        lines.append("")
        
        if "words_result" in ocr_result:
            for i, word in enumerate(ocr_result["words_result"], 1):
                text = word.get("words", "")
                lines.append(f"{i}. {text}")
        
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append(f"*生成时间: {current_time}*")
        
        return "\n".join(lines)
    
    def save(self, content: str, original_filename: str) -> Optional[str]:
        try:
            base_name = os.path.splitext(os.path.basename(original_filename))[0]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{base_name}_{timestamp}_report.md"
            save_path = os.path.join(self.markdown_path, filename)
            
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            logger.info(f"Markdown report saved to: {save_path}")
            return save_path
        except Exception as e:
            logger.error(f"Failed to save markdown report: {str(e)}")
            return None
    
    def list_reports_by_time(self, reverse: bool = True) -> list:
        try:
            reports = []
            if os.path.exists(self.markdown_path):
                for filename in os.listdir(self.markdown_path):
                    if filename.endswith("_report.md"):
                        filepath = os.path.join(self.markdown_path, filename)
                        if os.path.isfile(filepath):
                            mtime = os.path.getmtime(filepath)
                            reports.append({
                                "filename": filename,
                                "path": filepath,
                                "mtime": mtime,
                                "datetime": datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
                            })
            
            reports.sort(key=lambda x: x["mtime"], reverse=reverse)
            return reports
        except Exception as e:
            logger.error(f"Failed to list reports: {str(e)}")
            return []