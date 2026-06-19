import requests
import aiohttp
import asyncio
import base64
import logging
import time
import os
from PIL import Image
import io
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

class OCRService:
    def __init__(self, config: Dict):
        self.api_key = config.get("ocr", {}).get("paddle_api_key", "")
        self.secret_key = config.get("ocr", {}).get("paddle_secret_key", "")
        self.ppstruct_url = config.get("ocr", {}).get("ppstruct_api_url", "")
        self.ppocr_url = config.get("ocr", {}).get("ppocr_api_url", "")
        self.layout_api_url = config.get("ocr", {}).get("layout_api_url", "")
        self.output_image_path = config.get("output", {}).get("image_path", "./output/images")
        self.access_token = None
        self.session = requests.Session()
        self.session.timeout = 60
        self.poll_interval = 3
        self.max_poll_attempts = 30
        
        os.makedirs(self.output_image_path, exist_ok=True)
    
    def get_access_token(self) -> Optional[str]:
        try:
            if not self.api_key or not self.secret_key:
                logger.error("Paddle API key or secret key not configured")
                return None
            
            url = "https://aip.baidubce.com/oauth/2.0/token"
            params = {
                "grant_type": "client_credentials",
                "client_id": self.api_key,
                "client_secret": self.secret_key
            }
            
            response = self.session.post(url, params=params)
            response.raise_for_status()
            result = response.json()
            
            if "error_code" in result:
                logger.error(f"Access token error: {result.get('error_description', 'Unknown error')}")
                return None
            
            self.access_token = result.get("access_token")
            logger.info("Successfully obtained access token")
            return self.access_token
        
        except Exception as e:
            logger.error(f"Failed to get access token: {str(e)}")
            return None
    
    async def get_access_token_async(self) -> Optional[str]:
        try:
            if not self.api_key or not self.secret_key:
                logger.error("Paddle API key or secret key not configured")
                return None
            
            url = "https://aip.baidubce.com/oauth/2.0/token"
            params = {
                "grant_type": "client_credentials",
                "client_id": self.api_key,
                "client_secret": self.secret_key
            }
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                async with session.post(url, params=params) as response:
                    response.raise_for_status()
                    result = await response.json()
            
            if "error_code" in result:
                logger.error(f"Access token error: {result.get('error_description', 'Unknown error')}")
                return None
            
            self.access_token = result.get("access_token")
            logger.info("Successfully obtained access token (async)")
            return self.access_token
        
        except Exception as e:
            logger.error(f"Failed to get access token (async): {str(e)}")
            return None
    
    def image_to_base64(self, image_path: str) -> Optional[str]:
        try:
            with open(image_path, "rb") as f:
                return base64.b64encode(f.read()).decode("ascii")
        except FileNotFoundError:
            logger.error(f"Image file not found: {image_path}")
            return None
        except Exception as e:
            logger.error(f"Failed to convert image to base64: {str(e)}")
            return None
    
    def submit_layout_task(self, image_path: str) -> Optional[str]:
        try:
            if not self.access_token:
                self.get_access_token()
            
            if not self.access_token:
                logger.error("No access token available")
                return None
            
            image_base64 = self.image_to_base64(image_path)
            if not image_base64:
                return None
            
            headers = {
                "Authorization": f"token {self.access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "file": image_base64,
                "fileType": 1,
                "useDocOrientationClassify": True,
                "useDocUnwarping": True,
                "useTextlineOrientation": True,
                "useChartRecognition": True,
                "returnMarkdown": True,
                "returnImage": True
            }
            
            response = self.session.post(f"{self.layout_api_url}/infer", json=payload, headers=headers)
            response.raise_for_status()
            result = response.json()
            
            if result.get("errorCode") != 0:
                error_msg = result.get("errorMsg", "Unknown error")
                logger.error(f"Submit task error [{result['errorCode']}]: {error_msg}")
                return None
            
            task_id = result.get("result", {}).get("taskId")
            if task_id:
                logger.info(f"Task submitted successfully, task_id: {task_id}")
                return task_id
            
            logger.error("No task_id returned from API")
            return None
        
        except Exception as e:
            logger.error(f"Failed to submit layout task: {str(e)}")
            return None
    
    async def submit_layout_task_async(self, image_path: str) -> Optional[str]:
        try:
            if not self.access_token:
                await self.get_access_token_async()
            
            if not self.access_token:
                logger.error("No access token available")
                return None
            
            image_base64 = self.image_to_base64(image_path)
            if not image_base64:
                return None
            
            headers = {
                "Authorization": f"token {self.access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "file": image_base64,
                "fileType": 1,
                "useDocOrientationClassify": True,
                "useDocUnwarping": True,
                "useTextlineOrientation": True,
                "useChartRecognition": True,
                "returnMarkdown": True,
                "returnImage": True
            }
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                async with session.post(f"{self.layout_api_url}/infer", json=payload, headers=headers) as response:
                    response.raise_for_status()
                    result = await response.json()
            
            if result.get("errorCode") != 0:
                error_msg = result.get("errorMsg", "Unknown error")
                logger.error(f"Submit task error [{result['errorCode']}]: {error_msg}")
                return None
            
            task_id = result.get("result", {}).get("taskId")
            if task_id:
                logger.info(f"Task submitted successfully (async), task_id: {task_id}")
                return task_id
            
            logger.error("No task_id returned from API")
            return None
        
        except Exception as e:
            logger.error(f"Failed to submit layout task (async): {str(e)}")
            return None
    
    def poll_task_status(self, task_id: str) -> Optional[Dict]:
        try:
            if not self.access_token:
                self.get_access_token()
            
            if not self.access_token:
                logger.error("No access token available")
                return None
            
            headers = {
                "Authorization": f"token {self.access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "taskId": task_id
            }
            
            response = self.session.post(f"{self.layout_api_url}/query", json=payload, headers=headers)
            response.raise_for_status()
            result = response.json()
            
            if result.get("errorCode") != 0:
                error_msg = result.get("errorMsg", "Unknown error")
                logger.error(f"Query task error [{result['errorCode']}]: {error_msg}")
                return None
            
            return result
        
        except Exception as e:
            logger.error(f"Failed to poll task status: {str(e)}")
            return None
    
    async def poll_task_status_async(self, task_id: str) -> Optional[Dict]:
        try:
            if not self.access_token:
                await self.get_access_token_async()
            
            if not self.access_token:
                logger.error("No access token available")
                return None
            
            headers = {
                "Authorization": f"token {self.access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "taskId": task_id
            }
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                async with session.post(f"{self.layout_api_url}/query", json=payload, headers=headers) as response:
                    response.raise_for_status()
                    result = await response.json()
            
            if result.get("errorCode") != 0:
                error_msg = result.get("errorMsg", "Unknown error")
                logger.error(f"Query task error [{result['errorCode']}]: {error_msg}")
                return None
            
            return result
        
        except Exception as e:
            logger.error(f"Failed to poll task status (async): {str(e)}")
            return None
    
    def download_image(self, image_url: str, save_name: str) -> Optional[str]:
        try:
            response = self.session.get(image_url)
            response.raise_for_status()
            
            save_path = os.path.join(self.output_image_path, save_name)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            
            with open(save_path, "wb") as f:
                f.write(response.content)
            
            logger.info(f"Image downloaded and saved to: {save_path}")
            return save_path
        except Exception as e:
            logger.error(f"Failed to download image: {str(e)}")
            return None
    
    async def download_image_async(self, image_url: str, save_name: str) -> Optional[str]:
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                async with session.get(image_url) as response:
                    response.raise_for_status()
                    content = await response.read()
            
            save_path = os.path.join(self.output_image_path, save_name)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            
            with open(save_path, "wb") as f:
                f.write(content)
            
            logger.info(f"Image downloaded and saved to: {save_path}")
            return save_path
        except Exception as e:
            logger.error(f"Failed to download image (async): {str(e)}")
            return None
    
    def analyze_layout(self, image_path: str) -> Optional[Dict]:
        try:
            task_id = self.submit_layout_task(image_path)
            if not task_id:
                return None
            
            for attempt in range(self.max_poll_attempts):
                logger.info(f"Polling task status, attempt {attempt + 1}/{self.max_poll_attempts}")
                
                result = self.poll_task_status(task_id)
                if not result:
                    time.sleep(self.poll_interval)
                    continue
                
                task_info = result.get("result", {})
                status = task_info.get("status")
                
                if status == "SUCCEEDED":
                    logger.info("Task completed successfully")
                    
                    layout_parsing_results = task_info.get("layoutParsingResults", [])
                    for parsing_result in layout_parsing_results:
                        if "markdown" in parsing_result and "images" in parsing_result["markdown"]:
                            for img_name, img_url in parsing_result["markdown"]["images"].items():
                                self.download_image(img_url, img_name)
                    
                    if "outputImages" in task_info:
                        for img_name, img_url in task_info["outputImages"].items():
                            self.download_image(img_url, f"{img_name}.jpg")
                    
                    return result
                
                elif status == "FAILED":
                    error_msg = task_info.get("errorMsg", "Task failed")
                    logger.error(f"Task failed: {error_msg}")
                    return None
                
                elif status == "RUNNING":
                    logger.info("Task is still running...")
                    time.sleep(self.poll_interval)
                    continue
                
                else:
                    logger.info(f"Unknown task status: {status}")
                    time.sleep(self.poll_interval)
                    continue
            
            logger.error("Task polling timeout")
            return None
        
        except Exception as e:
            logger.error(f"Layout analysis failed: {str(e)}")
            return None
    
    async def analyze_layout_async(self, image_path: str) -> Optional[Dict]:
        try:
            task_id = await self.submit_layout_task_async(image_path)
            if not task_id:
                return None
            
            for attempt in range(self.max_poll_attempts):
                logger.info(f"Polling task status (async), attempt {attempt + 1}/{self.max_poll_attempts}")
                
                result = await self.poll_task_status_async(task_id)
                if not result:
                    await asyncio.sleep(self.poll_interval)
                    continue
                
                task_info = result.get("result", {})
                status = task_info.get("status")
                
                if status == "SUCCEEDED":
                    logger.info("Task completed successfully (async)")
                    
                    layout_parsing_results = task_info.get("layoutParsingResults", [])
                    download_tasks = []
                    for parsing_result in layout_parsing_results:
                        if "markdown" in parsing_result and "images" in parsing_result["markdown"]:
                            for img_name, img_url in parsing_result["markdown"]["images"].items():
                                download_tasks.append(self.download_image_async(img_url, img_name))
                    
                    if "outputImages" in task_info:
                        for img_name, img_url in task_info["outputImages"].items():
                            download_tasks.append(self.download_image_async(img_url, f"{img_name}.jpg"))
                    
                    if download_tasks:
                        await asyncio.gather(*download_tasks)
                    
                    return result
                
                elif status == "FAILED":
                    error_msg = task_info.get("errorMsg", "Task failed")
                    logger.error(f"Task failed: {error_msg}")
                    return None
                
                elif status == "RUNNING":
                    logger.info("Task is still running...")
                    await asyncio.sleep(self.poll_interval)
                    continue
                
                else:
                    logger.info(f"Unknown task status: {status}")
                    await asyncio.sleep(self.poll_interval)
                    continue
            
            logger.error("Task polling timeout")
            return None
        
        except Exception as e:
            logger.error(f"Layout analysis failed (async): {str(e)}")
            return None
    
    def extract_structured_markdown(self, layout_result: Dict) -> str:
        markdown = ""
        try:
            result = layout_result.get("result", {})
            layout_parsing_results = result.get("layoutParsingResults", [])
            
            for parsing_result in layout_parsing_results:
                if "markdown" in parsing_result:
                    if "text" in parsing_result["markdown"]:
                        markdown += parsing_result["markdown"]["text"]
                    elif "markdown" in parsing_result["markdown"]:
                        markdown += parsing_result["markdown"]["markdown"]
                    markdown += "\n\n"
            
            logger.info("Structured markdown extracted successfully")
        except Exception as e:
            logger.error(f"Failed to extract structured markdown: {str(e)}")
        
        return markdown
    
    def generate_report(self, layout_result: Dict, image_path: str) -> str:
        from datetime import datetime
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        lines = []
        lines.append("# 错题识别报告")
        lines.append("")
        lines.append("## 基本信息")
        lines.append(f"- 源文件: `{os.path.basename(image_path)}`")
        lines.append(f"- 生成时间: `{current_time}`")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## 结构化识别结果")
        lines.append("")
        
        markdown_content = self.extract_structured_markdown(layout_result)
        if markdown_content:
            lines.append(markdown_content)
        else:
            lines.append("暂无识别内容")
        
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append(f"*生成时间: {current_time}*")
        
        return "\n".join(lines)
    
    def check_api_status(self) -> Dict:
        try:
            if not self.access_token:
                token_result = self.get_access_token()
                if not token_result:
                    return {"status": "error", "message": "Failed to get access token"}
            
            headers = {
                "Authorization": f"token {self.access_token}",
                "Content-Type": "application/json"
            }
            
            test_payload = {
                "file": base64.b64encode(b"test").decode("ascii"),
                "fileType": 1
            }
            
            response = self.session.post(f"{self.layout_api_url}/infer", json=test_payload, headers=headers)
            result = response.json()
            
            if result.get("errorCode") == 110:
                return {"status": "error", "message": "Access token invalid"}
            elif result.get("errorCode") == 0 or result.get("errorCode") is not None:
                return {"status": "success", "message": "API is working"}
            else:
                return {"status": "success", "message": "API connection test successful"}
        
        except Exception as e:
            return {"status": "error", "message": str(e)}
