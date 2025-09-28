import os
import ctypes
import time
import signal
import sys
import logging
from pathlib import Path
from dotenv import load_dotenv

from StreamDeck.DeviceManager import DeviceManager
from StreamDeck.ImageHelpers import PILHelper
from StreamDeck.Transport.Transport import TransportError

from Class.Streamdeck import Streamdeck


# Setup logging for systemd compatibility
def setup_logging():
    """Configure logging for both console and systemd journal"""
    logger = logging.getLogger('pydeck')
    logger.setLevel(logging.INFO)
    
    # For systemd, we want to log to stdout/stderr (journal will capture it)
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    return logger

# Initialize logger
logger = setup_logging()

# Load variables from .env file with fallback to system environment
def load_environment():
    """Load environment variables from .env file or system"""
    # Try to load from .env file in the script directory
    script_dir = Path(__file__).parent.absolute()

    env_files = [script_dir / '.env', script_dir.parent / '.env']

    for env_file in env_files:
        if env_file.exists():
            load_dotenv(env_file)
            logger.info(f"Loaded environment from {env_file}")
        else:
            logger.info("No .env file found, using system environment")

load_environment()

#region Manual import of hidapi library
lib_file_path = os.getenv("LIB_PATH")

if lib_file_path is not None:
    # Construct full path to the native library
    if sys.platform.startswith('linux'):
        lib_name = "libhidapi-libusb.so.0"
    elif sys.platform == 'darwin':
        lib_name = "libhidapi.dylib"
    else:  # Windows
        lib_name = "hidapi.dll"
    
    lib_path = os.path.abspath(f"{lib_file_path}/{lib_name}")
    
    try:
        hidapi = ctypes.CDLL(lib_path)
        logger.info(f"Loaded hidapi library from {lib_path}")
    except Exception as e:
        logger.warning(f"Failed to load hidapi library: {e}")

#endregion


class StreamDeckMonitor:
    def __init__(self):
        self.connected_devices = {}  # serial -> Streamdeck instance
        self.running = True
        self.monitor_interval = 2.0  # Check every 2 seconds
        self.logger = logging.getLogger('pydeck.monitor')
        
        # Initialize device manager with error handling
        try:
            self.device_manager = DeviceManager()
            self.logger.info("StreamDeck DeviceManager initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize StreamDeck DeviceManager: {e}")
            self.logger.error("This usually means:")
            self.logger.error("1. hidapi library is not installed or accessible")
            self.logger.error("2. USB permissions are not set correctly")
            self.logger.error("3. StreamDeck drivers are missing")
            raise RuntimeError(f"Cannot initialize StreamDeck DeviceManager: {e}")
        
    def get_current_devices(self):
        """Get all currently connected visual Stream Deck devices"""
        try:
            devices = self.device_manager.enumerate()
            visual_devices = {}
            for device in devices:
                if device.is_visual():
                    try:
                        device.open()
                        serial = device.get_serial_number()
                        visual_devices[serial] = device
                        device.close()
                    except (TransportError, RuntimeError, Exception) as e:
                        self.logger.warning(f"Failed to get device info: {e}")
                        continue
            return visual_devices
        except Exception as e:
            self.logger.error(f"Error enumerating devices: {e}")
            return {}
    
    def handle_new_device(self, serial, device):
        """Handle a newly connected device"""
        try:
            self.logger.info(f"New Stream Deck detected: {serial}")
            sd = Streamdeck(device)
            self.connected_devices[serial] = sd
            self.logger.info(f"Successfully initialized Stream Deck: {serial}")
        except Exception as e:
            self.logger.error(f"Failed to initialize new device {serial}: {e}")
    
    def handle_disconnected_device(self, serial):
        """Handle a disconnected device"""
        self.logger.info(f"Stream Deck disconnected: {serial}")
        if serial in self.connected_devices:
            try:
                self.connected_devices[serial].cleanup()
            except Exception as e:
                self.logger.error(f"Error cleaning up disconnected device {serial}: {e}")
            del self.connected_devices[serial]
    
    def check_connected_devices_health(self):
        """Check if connected devices are still responding"""
        disconnected = []
        for serial, streamdeck in self.connected_devices.items():
            if not streamdeck.is_device_connected():
                disconnected.append(serial)
        
        for serial in disconnected:
            self.handle_disconnected_device(serial)
    
    def monitor_devices(self):
        """Main monitoring loop"""
        self.logger.info("Starting Stream Deck monitor...")
        
        # Log initial status
        status_log_counter = 0
        
        while self.running:
            try:
                # Get currently available devices
                current_devices = self.get_current_devices()
                current_serials = set(current_devices.keys())
                connected_serials = set(self.connected_devices.keys())
                
                # Find new devices
                new_devices = current_serials - connected_serials
                for serial in new_devices:
                    self.handle_new_device(serial, current_devices[serial])
                
                # Find disconnected devices
                disconnected_devices = connected_serials - current_serials
                for serial in disconnected_devices:
                    self.handle_disconnected_device(serial)
                
                # Check health of connected devices
                self.check_connected_devices_health()
                
                # Log status periodically (every 30 seconds) instead of constant printing
                status_log_counter += 1
                if status_log_counter >= 15:  # 15 * 2 seconds = 30 seconds
                    if self.connected_devices:
                        self.logger.info(f"Active Stream Decks: {len(self.connected_devices)} - {list(self.connected_devices.keys())}")
                    else:
                        self.logger.info("No Stream Decks connected. Waiting for devices...")
                    status_log_counter = 0
                
                time.sleep(self.monitor_interval)
                
            except KeyboardInterrupt:
                self.logger.info("Shutdown requested via keyboard interrupt")
                self.stop()
                break
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(self.monitor_interval)
    
    def stop(self):
        """Stop monitoring and cleanup all devices"""
        self.logger.info("Stopping Stream Deck monitor...")
        self.running = False
        
        # Cleanup all connected devices
        for serial, streamdeck in list(self.connected_devices.items()):
            try:
                streamdeck.cleanup()
            except Exception as e:
                self.logger.error(f"Error cleaning up device {serial}: {e}")
        
        self.connected_devices.clear()
        self.logger.info("Stream Deck monitor stopped.")


# Global monitor instance for signal handling
monitor = None

def signal_handler(sig, frame):
    """Handle signals gracefully (SIGTERM, SIGINT, etc.)"""
    signal_names = {
        signal.SIGTERM: 'SIGTERM',
        signal.SIGINT: 'SIGINT'
    }
    
    # Add SIGHUP if available (Unix systems)
    if hasattr(signal, 'SIGHUP'):
        signal_names[getattr(signal, 'SIGHUP')] = 'SIGHUP'
    
    signal_name = signal_names.get(sig, f'Signal {sig}')
    
    logger.info(f'Received {signal_name}. Shutting down gracefully...')
    
    if monitor:
        monitor.stop()
    
    sys.exit(0)


def main():
    """Main entry point"""
    global monitor
    
    # Set up signal handlers for graceful shutdown
    signal.signal(signal.SIGTERM, signal_handler)  # systemd stop
    signal.signal(signal.SIGINT, signal_handler)   # Ctrl+C
    
    # Handle SIGHUP if on Unix systems (reload configuration)
    if hasattr(signal, 'SIGHUP'):
        signal.signal(getattr(signal, 'SIGHUP'), signal_handler)
    
    # Create and start the monitor
    monitor = StreamDeckMonitor()
    
    try:
        monitor.monitor_devices()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        return 1
    finally:
        if monitor:
            monitor.stop()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
        