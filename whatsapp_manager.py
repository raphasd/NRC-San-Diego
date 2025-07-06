"""
WhatsApp Bot Management Module
Provides functions to control and monitor the WhatsApp bot from the main Flask application
"""

import os
import subprocess
import json
import time
import signal
from datetime import datetime
import logging

class WhatsAppBotController:
    def __init__(self):
        self.bot_process = None
        self.log_file = 'whatsapp_bot.log'
        self.status_file = 'whatsapp_bot_status.json'
        
    def start_bot(self):
        """Start the WhatsApp bot in the background"""
        try:
            if self.is_running():
                return {"status": "already_running", "message": "Bot já está em execução"}
            
            # Start the bot process
            self.bot_process = subprocess.Popen(
                ['python3', 'start_whatsapp_bot.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=os.setsid  # Create new process group
            )
            
            # Save process info
            self._save_status({
                "pid": self.bot_process.pid,
                "status": "starting",
                "started_at": datetime.now().isoformat(),
                "last_check": datetime.now().isoformat()
            })
            
            return {
                "status": "started",
                "message": "Bot iniciado com sucesso",
                "pid": self.bot_process.pid
            }
            
        except Exception as e:
            logging.error(f"Error starting WhatsApp bot: {e}")
            return {
                "status": "error",
                "message": f"Erro ao iniciar bot: {str(e)}"
            }
    
    def stop_bot(self):
        """Stop the WhatsApp bot"""
        try:
            status = self._load_status()
            if not status or not status.get("pid"):
                return {"status": "not_running", "message": "Bot não está em execução"}
            
            pid = status["pid"]
            
            # Try to terminate the process group
            try:
                os.killpg(pid, signal.SIGTERM)
                time.sleep(2)
                
                # Check if still running
                try:
                    os.killpg(pid, 0)  # Check if process exists
                    # Still running, force kill
                    os.killpg(pid, signal.SIGKILL)
                except ProcessLookupError:
                    # Process is gone, good
                    pass
                    
            except ProcessLookupError:
                # Process already gone
                pass
            
            # Clear status
            self._save_status({
                "status": "stopped",
                "stopped_at": datetime.now().isoformat()
            })
            
            return {
                "status": "stopped",
                "message": "Bot parado com sucesso"
            }
            
        except Exception as e:
            logging.error(f"Error stopping WhatsApp bot: {e}")
            return {
                "status": "error",
                "message": f"Erro ao parar bot: {str(e)}"
            }
    
    def restart_bot(self):
        """Restart the WhatsApp bot"""
        stop_result = self.stop_bot()
        time.sleep(3)
        start_result = self.start_bot()
        
        return {
            "status": "restarted",
            "message": "Bot reiniciado",
            "stop_result": stop_result,
            "start_result": start_result
        }
    
    def get_status(self):
        """Get current bot status"""
        try:
            status = self._load_status()
            if not status:
                return {
                    "status": "not_running",
                    "message": "Bot não está em execução",
                    "details": {}
                }
            
            # Check if process is actually running
            if status.get("pid"):
                try:
                    os.kill(status["pid"], 0)  # Check if process exists
                    running = True
                except ProcessLookupError:
                    running = False
            else:
                running = False
            
            return {
                "status": "running" if running else "stopped",
                "message": "Bot em execução" if running else "Bot parado",
                "details": status
            }
            
        except Exception as e:
            logging.error(f"Error getting bot status: {e}")
            return {
                "status": "error",
                "message": f"Erro ao verificar status: {str(e)}",
                "details": {}
            }
    
    def is_running(self):
        """Check if bot is currently running"""
        status = self.get_status()
        return status["status"] == "running"
    
    def get_logs(self, lines=50):
        """Get recent bot logs"""
        try:
            if not os.path.exists(self.log_file):
                return []
            
            with open(self.log_file, 'r', encoding='utf-8') as f:
                all_lines = f.readlines()
                return all_lines[-lines:] if len(all_lines) > lines else all_lines
                
        except Exception as e:
            logging.error(f"Error reading logs: {e}")
            return [f"Erro ao ler logs: {str(e)}"]
    
    def _save_status(self, status):
        """Save bot status to file"""
        try:
            with open(self.status_file, 'w') as f:
                json.dump(status, f, indent=2)
        except Exception as e:
            logging.error(f"Error saving status: {e}")
    
    def _load_status(self):
        """Load bot status from file"""
        try:
            if os.path.exists(self.status_file):
                with open(self.status_file, 'r') as f:
                    return json.load(f)
            return None
        except Exception as e:
            logging.error(f"Error loading status: {e}")
            return None

# Global bot controller instance
bot_controller = WhatsAppBotController()

def start_whatsapp_bot():
    """Start the WhatsApp bot"""
    return bot_controller.start_bot()

def stop_whatsapp_bot():
    """Stop the WhatsApp bot"""
    return bot_controller.stop_bot()

def restart_whatsapp_bot():
    """Restart the WhatsApp bot"""
    return bot_controller.restart_bot()

def get_whatsapp_bot_status():
    """Get WhatsApp bot status"""
    return bot_controller.get_status()

def get_whatsapp_bot_logs(lines=50):
    """Get WhatsApp bot logs"""
    return bot_controller.get_logs(lines)