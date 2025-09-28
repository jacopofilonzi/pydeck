#!/bin/bash

# PyDeck Stream Deck Service Installation Script
# This script sets up the PyDeck service for systemd management

set -e

# Configuration
SERVICE_NAME="pydeck"
INSTALL_DIR="/opt/pydeck"
SERVICE_FILE="pydeck.service"
PYTHON_VENV="$INSTALL_DIR/venv"

echo "=== PyDeck Service Installation ==="

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   echo "This script should not be run as root for security reasons."
   echo "Please run as a regular user with sudo privileges."
   exit 1
fi

# Get the current user
CURRENT_USER=$(whoami)
echo "Installing service for user: $CURRENT_USER"

# Create installation directory
echo "Creating installation directory..."
sudo mkdir -p "$INSTALL_DIR"
sudo chown "$CURRENT_USER:$CURRENT_USER" "$INSTALL_DIR"

# Copy application files
echo "Copying application files..."
cp -r src/ "$INSTALL_DIR/"
cp -r requirements.txt "$INSTALL_DIR/" 2>/dev/null || echo "No requirements.txt found"
cp .env "$INSTALL_DIR/" 2>/dev/null || echo "No .env file found"

# Create Python virtual environment
echo "Setting up Python virtual environment..."
python3 -m venv "$PYTHON_VENV"
source "$PYTHON_VENV/bin/activate"

# Install dependencies 
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install pillow python-dotenv streamdeck

# Install the service file for user service
echo "Installing systemd user service..."
mkdir -p ~/.config/systemd/user
cp "$SERVICE_FILE" ~/.config/systemd/user/

# Update the service file with correct paths
sed -i "s|/usr/bin/python3|$PYTHON_VENV/bin/python3|g" ~/.config/systemd/user/$SERVICE_FILE
sed -i "s|/opt/pydeck|$INSTALL_DIR|g" ~/.config/systemd/user/$SERVICE_FILE
sed -i "s|User=%i|User=$CURRENT_USER|g" ~/.config/systemd/user/$SERVICE_FILE

# Add user to plugdev group for USB access
echo "Adding user to plugdev group..."
sudo usermod -a -G plugdev "$CURRENT_USER"

# Create udev rules for Stream Deck access
echo "Setting up udev rules for Stream Deck access..."
sudo tee /etc/udev/rules.d/99-streamdeck.rules > /dev/null <<EOF
# Stream Deck udev rules
SUBSYSTEM=="usb", ATTR{idVendor}=="0fd9", ATTR{idProduct}=="0060", MODE="0666", GROUP="plugdev"
SUBSYSTEM=="usb", ATTR{idVendor}=="0fd9", ATTR{idProduct}=="0063", MODE="0666", GROUP="plugdev"
SUBSYSTEM=="usb", ATTR{idVendor}=="0fd9", ATTR{idProduct}=="006c", MODE="0666", GROUP="plugdev"
SUBSYSTEM=="usb", ATTR{idVendor}=="0fd9", ATTR{idProduct}=="006d", MODE="0666", GROUP="plugdev"
SUBSYSTEM=="usb", ATTR{idVendor}=="0fd9", ATTR{idProduct}=="0080", MODE="0666", GROUP="plugdev"
SUBSYSTEM=="usb", ATTR{idVendor}=="0fd9", ATTR{idProduct}=="0084", MODE="0666", GROUP="plugdev"
SUBSYSTEM=="usb", ATTR{idVendor}=="0fd9", ATTR{idProduct}=="0090", MODE="0666", GROUP="plugdev"
EOF

# Reload udev rules
sudo udevadm control --reload-rules
sudo udevadm trigger

# Enable lingering for user services
echo "Enabling user service lingering..."
sudo loginctl enable-linger "$CURRENT_USER"

# Reload systemd user daemon
systemctl --user daemon-reload

echo ""
echo "=== Installation Complete ==="
echo "To manage the service:"
echo "  Start:   systemctl --user start $SERVICE_NAME"
echo "  Stop:    systemctl --user stop $SERVICE_NAME"
echo "  Enable:  systemctl --user enable $SERVICE_NAME"
echo "  Status:  systemctl --user status $SERVICE_NAME"
echo "  Logs:    journalctl --user -u $SERVICE_NAME -f"
echo ""
echo "Note: You may need to log out and back in for group changes to take effect."
echo "After logging back in, run: systemctl --user enable --now $SERVICE_NAME"