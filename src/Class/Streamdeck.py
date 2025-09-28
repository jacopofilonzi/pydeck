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

        # Clean up any hanging threads
        for t in threading.enumerate():
            if t != threading.current_thread() and hasattr(t, 'name') and 'StreamDeck' in t.name:
                try:
                    t.join(timeout=1.0)
                except (TransportError, RuntimeError):
                    pass


    # Key press callback
    def keyPress(self, deck, key, state):
        # Print new key state
        self.logger.info(f"KeyPress: Deck {self.serial} Key {key} = {state}")

        if (key == 14):
            self.cleanup()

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