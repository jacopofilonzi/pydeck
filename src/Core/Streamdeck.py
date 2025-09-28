from time import sleep
from StreamDeck.Transport.Transport import TransportError
import threading
import logging


class Streamdeck:
    def __init__(self, deck):
        # Initialize Streamdeck instance
        self.deck = deck
        self.id = deck.id()
        self.key_count = deck.key_count()
        self.is_connected = True
        
        # Initialize logger first
        try:
            deck.open()
            self.serial = deck.get_serial_number()
            self.logger = logging.getLogger(f'pydeck.streamdeck.{self.serial}')
            deck.close()  # Close temporarily to reopen properly
        except Exception as e:
            # Fallback logger if we can't get serial
            self.logger = logging.getLogger(f'pydeck.streamdeck.unknown')
            self.logger.error(f"Failed to get device serial: {e}")
            self.is_connected = False
            raise

        # Try to open and initialize the deck properly
        try:
            deck.open()
            deck.reset()
            self.logger.info(f"Streamdeck {deck.deck_type()}, serial: {self.serial} connected")
            deck.set_key_callback(self.keyPress)
        except (TransportError, RuntimeError) as e:
            self.logger.error(f"Failed to initialize Streamdeck: {e}")
            self.is_connected = False
            raise

        # Initialize debounce tracking
        self.keys_in_progress = set()  # Track which keys are currently being processed
        self.debounce_lock = threading.Lock()  # Thread-safe access to keys_in_progress

        # Clean up any hanging threads
        for t in threading.enumerate():
            if t != threading.current_thread() and hasattr(t, 'name') and 'StreamDeck' in t.name:
                try:
                    t.join(timeout=1.0)
                except (TransportError, RuntimeError):
                    pass


    # Key press callback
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
        
        # Print new key state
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
            # Handle key actions here
            if key == 14:
                self.cleanup()
            elif key == 0:
                # Example: Long-running action
                self.logger.info(f"Starting long action for key {key}")
                sleep(3)  # Simulate 3-second operation
                self.logger.info(f"Completed long action for key {key}")
            else:
                # Example: Any other action
                self.logger.info(f"Executing action for key {key}")
                sleep(0.2)  # Simulate some work
                self.logger.info(f"Action completed for key {key}")
                
        except Exception as e:
            self.logger.error(f"Error executing action for key {key}: {e}")
        finally:
            # Always release the key when action is complete
            self._release_key(key)
    
    # Helper methods for debounce management
    def _release_key(self, key):
        """Release a key from the in-progress set"""
        with self.debounce_lock:
            self.keys_in_progress.discard(key)
            self.logger.debug(f"Released key {key} from processing")
    
    def _is_key_in_progress(self, key):
        """Check if a key is currently being processed"""
        with self.debounce_lock:
            return key in self.keys_in_progress

    # Check if the device is still connected
    def is_device_connected(self):
        """Check if the device is still connected"""
        try:
            # Try to get serial number as a connectivity test
            if self.deck and self.is_connected:
                self.deck.get_serial_number()
                return True
        except (TransportError, RuntimeError, Exception):
            self.is_connected = False
        return False

    def cleanup(self):
        """Properly cleanup the device connection"""
        if self.deck and self.is_connected:
            try:
                self.logger.info(f"Cleaning up Streamdeck {self.serial}")
                
                # Clear any keys that are in progress
                with self.debounce_lock:
                    if self.keys_in_progress:
                        self.logger.info(f"Clearing {len(self.keys_in_progress)} keys in progress during cleanup")
                        self.keys_in_progress.clear()
                
                self.deck.reset()
                self.deck.close()
                self.is_connected = False
                self.logger.info(f"Closed deck {self.serial}")
            except (TransportError, RuntimeError, Exception) as e:
                self.logger.error(f"Error during cleanup of {self.serial}: {e}")
                self.is_connected = False

    def __del__(self):
        """Destructor to ensure cleanup"""
        self.cleanup()