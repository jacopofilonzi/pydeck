"""
Example of how to use the debounce functionality in Streamdeck.py

This demonstrates how the debounce mechanism prevents multiple button presses
while an action is in progress.
"""

import time
import logging
import threading
from Core.Streamdeck import Streamdeck

# Setup logging to see the debounce in action
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

class MyStreamdeckHandler(Streamdeck):
    def __init__(self, deck):
        super().__init__(deck)
    
    def keyPress(self, deck, key, state):
        # Only process key press events (state = True), ignore key release events
        if not state:
            return
            
        # Check if this key is already being processed (debounce) - DISCARD if busy
        with self.debounce_lock:
            if key in self.keys_in_progress:
                self.logger.info(f"Key {key} is already being processed, DISCARDING press")
                return  # Simply discard the press, don't queue it
            
            # Mark this key as being processed
            self.keys_in_progress.add(key)
        
        self.logger.info(f"KeyPress: Deck {self.serial} Key {key} = {state}")

        # Start action in a separate thread to avoid blocking the callback
        action_thread = threading.Thread(
            target=self._handle_key_action, 
            args=(key,), 
            name=f'StreamDeck-Key-{key}'
        )
        action_thread.daemon = True
        action_thread.start()
    
    def _handle_key_action(self, key):
        """Handle the actual key action in a separate thread"""
        try:
            # Handle different keys with different actions
            if key == 0:
                # Long running action - send email
                self.send_email("user@example.com", "Hello from StreamDeck!")
                
            elif key == 1:
                # Another long action - file operation
                self.backup_files("/path/to/source", "/path/to/backup")
                
            elif key == 2:
                # Quick action that completes immediately
                self.toggle_lights()
                
            elif key == 14:
                # Cleanup/exit key
                self.cleanup()
                
            else:
                self.logger.info(f"No action defined for key {key}")
                
        except Exception as e:
            self.logger.error(f"Error executing action for key {key}: {e}")
        finally:
            # Always release the key when action is complete
            self._release_key(key)
    
    def send_email(self, recipient, message):
        """Example long-running action: sending an email"""
        self.logger.info(f"Sending email to {recipient}...")
        time.sleep(3)  # Simulate email sending delay
        self.logger.info(f"Email sent to {recipient}: {message}")
    
    def backup_files(self, source, destination):
        """Example long-running action: backing up files"""
        self.logger.info(f"Starting backup from {source} to {destination}...")
        time.sleep(5)  # Simulate file backup delay
        self.logger.info("Backup completed successfully")
    
    def toggle_lights(self):
        """Example quick action: toggle smart lights"""
        self.logger.info("Toggling lights...")
        # This is quick, so no need for threading
        self.logger.info("Lights toggled")

# Example usage:
# 
# from StreamDeck.DeviceManager import DeviceManager
# 
# # Get connected Stream Decks
# streamdecks = DeviceManager().enumerate()
# 
# if streamdecks:
#     deck = streamdecks[0]
#     handler = MyStreamdeckHandler(deck)
#     
#     # Now when you press buttons:
#     # - Key 0: Will send an email (takes 3 seconds) - pressing again during this time will be DISCARDED
#     # - Key 1: Will backup files (takes 5 seconds) - pressing again during this time will be DISCARDED  
#     # - Key 2: Will toggle lights (immediate) - can be pressed repeatedly
#     # - Key 14: Will cleanup and exit
#     #
#     # The key point: while an action is running, additional presses are completely ignored/discarded,
#     # not queued for later execution.
#     
#     print("StreamDeck ready! Press keys to test debounce functionality.")
#     print("Key 0: Send Email (3s delay) - additional presses DISCARDED")
#     print("Key 1: Backup Files (5s delay) - additional presses DISCARDED")  
#     print("Key 2: Toggle Lights (immediate)")
#     print("Key 14: Exit")
#     
#     try:
#         while handler.is_connected:
#             time.sleep(0.1)
#     except KeyboardInterrupt:
#         handler.cleanup()