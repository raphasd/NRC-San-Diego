#!/usr/bin/env python3
"""
WhatsApp Bot starter script for Panetteria Basso
This script manages the WhatsApp bot process alongside the main Flask application
"""

import os
import sys
import subprocess
import time
import signal
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('whatsapp_bot.log'),
        logging.StreamHandler()
    ]
)

class WhatsAppBotManager:
    def __init__(self):
        self.bot_process = None
        self.running = False
        
    def start_bot(self):
        """Start the WhatsApp bot process"""
        try:
            logging.info("🚀 Starting WhatsApp Bot for Panetteria Basso...")
            
            # Ensure Node.js is available
            node_check = subprocess.run(['node', '--version'], 
                                      capture_output=True, text=True)
            if node_check.returncode != 0:
                logging.error("❌ Node.js is not available")
                return False
            
            # Start the bot
            self.bot_process = subprocess.Popen(
                ['node', 'whatsapp_bot.js'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            self.running = True
            logging.info(f"✅ WhatsApp Bot started with PID: {self.bot_process.pid}")
            
            return True
            
        except Exception as e:
            logging.error(f"❌ Failed to start WhatsApp bot: {e}")
            return False
    
    def stop_bot(self):
        """Stop the WhatsApp bot process"""
        if self.bot_process and self.running:
            try:
                logging.info("🛑 Stopping WhatsApp Bot...")
                self.bot_process.terminate()
                
                # Wait for graceful shutdown
                try:
                    self.bot_process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    logging.warning("Bot didn't stop gracefully, forcing shutdown...")
                    self.bot_process.kill()
                    self.bot_process.wait()
                
                self.running = False
                logging.info("✅ WhatsApp Bot stopped")
                
            except Exception as e:
                logging.error(f"❌ Error stopping bot: {e}")
    
    def restart_bot(self):
        """Restart the WhatsApp bot"""
        logging.info("🔄 Restarting WhatsApp Bot...")
        self.stop_bot()
        time.sleep(2)
        return self.start_bot()
    
    def monitor_bot(self):
        """Monitor bot process and restart if needed"""
        while self.running:
            try:
                if self.bot_process and self.bot_process.poll() is not None:
                    logging.warning("⚠️ Bot process has stopped, restarting...")
                    self.restart_bot()
                
                time.sleep(30)  # Check every 30 seconds
                
            except KeyboardInterrupt:
                logging.info("📱 Received interrupt signal, stopping bot...")
                self.stop_bot()
                break
            except Exception as e:
                logging.error(f"❌ Error monitoring bot: {e}")
                time.sleep(60)  # Wait longer on errors
    
    def get_status(self):
        """Get bot status"""
        if self.bot_process and self.running:
            if self.bot_process.poll() is None:
                return "running"
            else:
                return "stopped"
        return "not_started"

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logging.info("📱 Received shutdown signal, stopping bot...")
    bot_manager.stop_bot()
    sys.exit(0)

def main():
    global bot_manager
    
    # Check if database is available
    if not os.environ.get('DATABASE_URL'):
        logging.error("❌ DATABASE_URL environment variable is not set")
        sys.exit(1)
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create bot manager
    bot_manager = WhatsAppBotManager()
    
    # Start the bot
    if bot_manager.start_bot():
        logging.info("🤖 WhatsApp Bot is running...")
        logging.info("📱 Scan the QR code with WhatsApp to connect")
        logging.info("💬 Bot will handle customer orders automatically")
        
        # Monitor the bot
        bot_manager.monitor_bot()
    else:
        logging.error("❌ Failed to start WhatsApp Bot")
        sys.exit(1)

if __name__ == "__main__":
    main()