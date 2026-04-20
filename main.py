import webview
import psutil
import time
import threading
from datetime import datetime
import json
import os

try:
    import GPUtil
    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False


class AppState:
    def __init__(self):
        self.window = None
        self.messages = []
        self.notifications_enabled = True
        self.dark_mode = False
        self.network_stats = None
        self._init_network_stats()

    def _init_network_stats(self):
        self.network_stats = psutil.net_io_counters()


app_state = AppState()


def get_system_info():
    try:
        cpu_usage = psutil.cpu_percent(interval=1)
        
        memory = psutil.virtual_memory()
        memory_used = round(memory.used / (1024**3), 2)
        memory_total = round(memory.total / (1024**3), 2)
        
        current_stats = psutil.net_io_counters()
        upload_speed = (current_stats.bytes_sent - app_state.network_stats.bytes_sent) / 1024
        download_speed = (current_stats.bytes_recv - app_state.network_stats.bytes_recv) / 1024
        app_state.network_stats = current_stats
        
        if GPU_AVAILABLE:
            try:
                gpus = GPUtil.getGPUs()
                if gpus:
                    gpu = gpus[0]
                    gpu_usage = round(gpu.load * 100, 1)
                    gpu_memory_used = round(gpu.memoryUsed / 1024, 2)
                    gpu_memory_total = round(gpu.memoryTotal / 1024, 2)
                    gpu_memory = f"{gpu_memory_used} / {gpu_memory_total} GB"
                else:
                    gpu_usage = "N/A"
                    gpu_memory = "N/A"
            except:
                gpu_usage = "N/A"
                gpu_memory = "N/A"
        else:
            gpu_usage = "N/A"
            gpu_memory = "N/A"
        
        return json.dumps({
            "cpu_usage": cpu_usage,
            "memory_used": memory_used,
            "memory_total": memory_total,
            "upload_speed": round(upload_speed, 2),
            "download_speed": round(download_speed, 2),
            "gpu_usage": gpu_usage,
            "gpu_memory": gpu_memory
        })
    except Exception as e:
        return json.dumps({"error": str(e)})


def send_message(message):
    try:
        if not message.strip():
            return json.dumps({"success": False, "error": "消息不能为空"})
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        user_message = {
            "sender": "user",
            "content": message,
            "timestamp": timestamp
        }
        app_state.messages.append(user_message)
        
        def auto_reply():
            time.sleep(1)
            reply_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            system_message = {
                "sender": "system",
                "content": f"收到：{message}",
                "timestamp": reply_timestamp
            }
            app_state.messages.append(system_message)
            if app_state.window:
                app_state.window.evaluate_js(f'window.addMessage({json.dumps(system_message)})')
                
                if app_state.notifications_enabled:
                    app_state.window.evaluate_js('window.showNotification("新消息", "系统已回复您的消息")')
        
        thread = threading.Thread(target=auto_reply)
        thread.daemon = True
        thread.start()
        
        return json.dumps({
            "success": True,
            "message": user_message
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


def get_messages():
    try:
        return json.dumps({
            "success": True,
            "messages": app_state.messages
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


def toggle_dark_mode(enabled):
    try:
        app_state.dark_mode = enabled
        return json.dumps({"success": True, "dark_mode": app_state.dark_mode})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


def toggle_notifications(enabled):
    try:
        app_state.notifications_enabled = enabled
        return json.dumps({"success": True, "notifications_enabled": app_state.notifications_enabled})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


def get_settings():
    try:
        return json.dumps({
            "dark_mode": app_state.dark_mode,
            "notifications_enabled": app_state.notifications_enabled
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


def main():
    html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "index.html")
    
    window = webview.create_window(
        title="系统监控与聊天应用",
        url=html_path,
        width=1200,
        height=800,
        resizable=True,
        min_size=(800, 600)
    )
    
    app_state.window = window
    
    window.expose(
        get_system_info,
        send_message,
        get_messages,
        toggle_dark_mode,
        toggle_notifications,
        get_settings
    )
    
    webview.start(debug=True)


if __name__ == "__main__":
    main()
