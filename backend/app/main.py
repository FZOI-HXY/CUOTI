from fastapi import FastAPI, File, UploadFile, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import logging
import os
import asyncio
from typing import List

from .config_manager import ConfigManager
from .logging_config import setup_logging
from .ocr_service import OCRService
from .image_processor import ImageProcessor
from .markdown_generator import MarkdownGenerator

config_manager = ConfigManager()
logger = setup_logging(config_manager.config)

ocr_service = OCRService(config_manager.config)
image_processor = ImageProcessor(config_manager.config)
markdown_generator = MarkdownGenerator(config_manager.config)

app = FastAPI(title="错题管理系统服务端", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ProcessResponse(BaseModel):
    success: bool
    message: str
    data: dict = None

class ProcessFolderResponse(BaseModel):
    success: bool
    message: str
    total_count: int
    success_count: int
    failed_count: int
    results: List[dict] = []

class ConfigUpdateRequest(BaseModel):
    server_host: str = None
    server_port: int = None
    paddle_api_key: str = None
    paddle_secret_key: str = None
    max_upload_size: int = None

class FolderPathRequest(BaseModel):
    folder_path: str

@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/api/process-image")
async def process_image(file: UploadFile = File(...)):
    try:
        file_data = await file.read()
        validation_error = image_processor.validate_image(file.filename, len(file_data))
        if validation_error:
            raise HTTPException(status_code=400, detail=validation_error)
        
        upload_path = image_processor.save_uploaded_image(file_data, file.filename)
        if not upload_path:
            raise HTTPException(status_code=500, detail="保存上传文件失败")
        
        layout_result = await ocr_service.analyze_layout_async(upload_path)
        if not layout_result:
            raise HTTPException(status_code=500, detail="版面分析失败")
        
        markdown_content = ocr_service.generate_report(layout_result, upload_path)
        markdown_path = markdown_generator.save(markdown_content, file.filename)
        
        result_data = layout_result.get("result", {})
        layout_parsing_results = result_data.get("layoutParsingResults", [])
        
        extracted_images = []
        for parsing_result in layout_parsing_results:
            if "markdown" in parsing_result and "images" in parsing_result["markdown"]:
                extracted_images.extend(list(parsing_result["markdown"]["images"].keys()))
        
        return ProcessResponse(
            success=True,
            message="处理成功",
            data={
                "original_image": upload_path,
                "markdown_report": markdown_path,
                "extracted_images": extracted_images,
                "layout_result": layout_result
            }
        )
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"处理图片时发生错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"处理图片时发生错误: {str(e)}")

@app.post("/api/process-folder", response_model=ProcessFolderResponse)
async def process_folder(request: FolderPathRequest = Body(...)):
    try:
        folder_path = request.folder_path
        if not os.path.isdir(folder_path):
            raise HTTPException(status_code=400, detail=f"文件夹路径不存在: {folder_path}")
        
        allowed_extensions = image_processor.allowed_extensions
        image_files = []
        
        for filename in os.listdir(folder_path):
            ext = os.path.splitext(filename)[1].lower()
            if ext in allowed_extensions:
                image_files.append(os.path.join(folder_path, filename))
        
        if not image_files:
            raise HTTPException(status_code=400, detail="文件夹中没有找到可处理的图片文件")
        
        results = []
        success_count = 0
        failed_count = 0
        
        async def process_single_image(image_file):
            nonlocal success_count, failed_count
            try:
                with open(image_file, "rb") as f:
                    file_data = f.read()
                
                validation_error = image_processor.validate_image(os.path.basename(image_file), len(file_data))
                if validation_error:
                    results.append({
                        "filename": os.path.basename(image_file),
                        "success": False,
                        "message": validation_error
                    })
                    failed_count += 1
                    return
                
                upload_path = image_processor.save_uploaded_image(file_data, os.path.basename(image_file))
                if not upload_path:
                    results.append({
                        "filename": os.path.basename(image_file),
                        "success": False,
                        "message": "保存上传文件失败"
                    })
                    failed_count += 1
                    return
                
                layout_result = await ocr_service.analyze_layout_async(upload_path)
                if not layout_result:
                    results.append({
                        "filename": os.path.basename(image_file),
                        "success": False,
                        "message": "版面分析失败"
                    })
                    failed_count += 1
                    return
                
                markdown_content = ocr_service.generate_report(layout_result, upload_path)
                markdown_path = markdown_generator.save(markdown_content, os.path.basename(image_file))
                
                result_data = layout_result.get("result", {})
                layout_parsing_results = result_data.get("layoutParsingResults", [])
                
                extracted_images = []
                for parsing_result in layout_parsing_results:
                    if "markdown" in parsing_result and "images" in parsing_result["markdown"]:
                        extracted_images.extend(list(parsing_result["markdown"]["images"].keys()))
                
                results.append({
                    "filename": os.path.basename(image_file),
                    "success": True,
                    "message": "处理成功",
                    "markdown_report": markdown_path,
                    "extracted_images": extracted_images
                })
                success_count += 1
                
            except Exception as e:
                results.append({
                    "filename": os.path.basename(image_file),
                    "success": False,
                    "message": str(e)
                })
                failed_count += 1
        
        tasks = [process_single_image(img_file) for img_file in image_files]
        await asyncio.gather(*tasks)
        
        results.sort(key=lambda x: x["filename"])
        
        return ProcessFolderResponse(
            success=True,
            message=f"批量处理完成，成功 {success_count} 个，失败 {failed_count} 个",
            total_count=len(image_files),
            success_count=success_count,
            failed_count=failed_count,
            results=results
        )
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"处理文件夹时发生错误: {str(e)}")
        raise HTTPException(status_code=500, detail=f"处理文件夹时发生错误: {str(e)}")

@app.get("/api/config")
async def get_config():
    try:
        return {
            "server": {
                "host": config_manager.get("server.host"),
                "port": config_manager.get("server.port"),
                "debug": config_manager.get("server.debug")
            },
            "ocr": {
                "paddle_api_key": config_manager.get("ocr.paddle_api_key"),
                "paddle_secret_key": "******" if config_manager.get("ocr.paddle_secret_key") else "",
                "ppstruct_api_url": config_manager.get("ocr.ppstruct_api_url"),
                "ppocr_api_url": config_manager.get("ocr.ppocr_api_url"),
                "layout_api_url": config_manager.get("ocr.layout_api_url")
            },
            "upload": {
                "allowed_extensions": config_manager.get("upload.allowed_extensions"),
                "max_size_mb": config_manager.get("upload.max_size_mb"),
                "save_path": config_manager.get("upload.save_path")
            },
            "output": {
                "markdown_path": config_manager.get("output.markdown_path"),
                "image_path": config_manager.get("output.image_path")
            }
        }
    except Exception as e:
        logger.error(f"获取配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")

@app.post("/api/config")
async def update_config(request: ConfigUpdateRequest):
    try:
        if request.server_host:
            config_manager.set("server.host", request.server_host)
        if request.server_port:
            config_manager.set("server.port", request.server_port)
        if request.paddle_api_key:
            config_manager.set("ocr.paddle_api_key", request.paddle_api_key)
        if request.paddle_secret_key:
            config_manager.set("ocr.paddle_secret_key", request.paddle_secret_key)
        if request.max_upload_size:
            config_manager.set("upload.max_size_mb", request.max_upload_size)
        
        config_manager.save_config()
        return {"success": True, "message": "配置更新成功"}
    except Exception as e:
        logger.error(f"更新配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"更新配置失败: {str(e)}")

@app.get("/api/logs")
async def get_logs(lines: int = 100):
    try:
        log_path = config_manager.get("logging.file_path")
        if not os.path.exists(log_path):
            return {"logs": [], "message": "日志文件不存在"}
        
        with open(log_path, "r", encoding="utf-8") as f:
            log_lines = f.readlines()[-lines:]
        
        return {"logs": [line.strip() for line in log_lines]}
    except Exception as e:
        logger.error(f"获取日志失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取日志失败: {str(e)}")

@app.get("/api/statistics")
async def get_statistics():
    try:
        upload_count = len([f for f in os.listdir(image_processor.upload_path) if os.path.isfile(os.path.join(image_processor.upload_path, f))])
        output_count = len([f for f in os.listdir(markdown_generator.markdown_path) if os.path.isfile(os.path.join(markdown_generator.markdown_path, f))])
        
        return {
            "uploaded_images": upload_count,
            "generated_reports": output_count,
            "api_key_configured": bool(config_manager.get("ocr.paddle_api_key"))
        }
    except Exception as e:
        logger.error(f"获取统计信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")

@app.get("/api/api-status")
async def check_api_status():
    try:
        status = ocr_service.check_api_status()
        return status
    except Exception as e:
        logger.error(f"检查API状态失败: {str(e)}")
        return {"status": "error", "message": str(e)}

@app.get("/api/reports")
async def get_reports(sort_by_time: bool = True, reverse: bool = True):
    try:
        reports = markdown_generator.list_reports_by_time(reverse=reverse)
        return {
            "success": True,
            "count": len(reports),
            "reports": reports
        }
    except Exception as e:
        logger.error(f"获取报告列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取报告列表失败: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    host = config_manager.get("server.host", "0.0.0.0")
    port = config_manager.get("server.port", 8000)
    uvicorn.run(app, host=host, port=port)
