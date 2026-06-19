import uvicorn
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.app.config_manager import ConfigManager

if __name__ == "__main__":
    config_manager = ConfigManager()
    host = config_manager.get("server.host", "0.0.0.0")
    port = config_manager.get("server.port", 8000)
    debug = config_manager.get("server.debug", False)
    
    print(f"启动服务端: http://{host}:{port}")
    uvicorn.run(
        "backend.app.main:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info"
    )