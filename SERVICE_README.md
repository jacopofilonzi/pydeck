# PyDeck Stream Deck Service

A persistent Python service for monitoring and managing Elgato Stream Deck devices with systemd integration.

## Features

- **Hot-plug support**: Automatically detects newly connected Stream Decks
- **Hot-unplug handling**: Gracefully handles device disconnections  
- **Persistent monitoring**: Runs continuously as a system service
- **Multi-device support**: Handles multiple Stream Decks simultaneously
- **Systemd integration**: Full systemctl support for service management
- **Proper logging**: Uses systemd journal for log management
- **Cross-platform**: Works on Windows, Linux, and macOS

## Installation

### Linux (systemd service)

1. **Clone and prepare**:
   ```bash
   git clone https://github.com/jacopofilonzi/pydeck.git
   cd pydeck
   ```

2. **Run installation script**:
   ```bash
   chmod +x install-service.sh
   ./install-service.sh
   ```

3. **Log out and back in** (for group changes to take effect)

4. **Enable and start the service**:
   ```bash
   systemctl --user enable --now pydeck
   ```

### Manual Installation

1. **Install dependencies**:
   ```bash
   pip install pillow python-dotenv streamdeck
   ```

2. **Copy files to installation directory**:
   ```bash
   sudo mkdir -p /opt/pydeck
   sudo cp -r src/ /opt/pydeck/
   sudo chown -R $USER:$USER /opt/pydeck
   ```

3. **Install service file**:
   ```bash
   mkdir -p ~/.config/systemd/user
   cp pydeck.service ~/.config/systemd/user/
   systemctl --user daemon-reload
   ```

## Service Management

### Start/Stop/Restart
```bash
systemctl --user start pydeck      # Start service
systemctl --user stop pydeck       # Stop service  
systemctl --user restart pydeck    # Restart service
```

### Enable/Disable
```bash
systemctl --user enable pydeck     # Enable auto-start
systemctl --user disable pydeck    # Disable auto-start
```

### Status and Logs
```bash
systemctl --user status pydeck     # Check status
journalctl --user -u pydeck        # View logs
journalctl --user -u pydeck -f     # Follow logs in real-time
```

## Configuration

### Environment Variables

Create a `.env` file in the installation directory:

```bash
# Optional: Custom hidapi library path
LIB_PATH=/usr/local/lib

# Optional: Custom Python path
PYTHONPATH=/opt/pydeck
```

### Key Mappings

Modify `src/Class/createKeyImage.py` to customize key behaviors:

```python
KEY_CONFIGURATIONS = {
    1: {
        "name": "bulb",
        "args": ["192.168.1.39", "toggle"],
        "icon": "desk_lamp.png",
        "font": None,
        "label": ""
    },
    # Add more key configurations...
}
```

## Troubleshooting

### Permission Issues
```bash
# Add user to plugdev group
sudo usermod -a -G plugdev $USER

# Check udev rules
ls -la /etc/udev/rules.d/99-streamdeck.rules

# Reload udev rules
sudo udevadm control --reload-rules
sudo udevadm trigger
```

### Service Not Starting
```bash
# Check service status
systemctl --user status pydeck

# Check logs for errors
journalctl --user -u pydeck --since "5 minutes ago"

# Verify Python environment
/opt/pydeck/venv/bin/python3 /opt/pydeck/src/Main.py
```

### Device Not Detected
```bash
# Check USB devices
lsusb | grep -i elgato

# Check hidraw devices
ls -la /dev/hidraw*

# Test device access
python3 -c "from StreamDeck.DeviceManager import DeviceManager; print(DeviceManager().enumerate())"
```

## Architecture

### Components

- **Main.py**: Service entry point with systemd integration
- **StreamDeckMonitor**: Device monitoring and lifecycle management
- **Streamdeck**: Individual device wrapper with cleanup methods  
- **createKeyImage**: Key rendering and configuration system

### Signal Handling

The service properly handles systemd signals:
- **SIGTERM**: Graceful shutdown (systemctl stop)
- **SIGINT**: Interrupt shutdown (Ctrl+C)
- **SIGHUP**: Configuration reload (Linux only)

### Logging

Uses Python's logging module with systemd journal integration:
- Service logs go to systemd journal
- View with `journalctl --user -u pydeck`
- Structured logging with log levels

## Development

### Running in Development Mode
```bash
cd /opt/pydeck
python3 src/Main.py
```

### Debugging
```bash
# Enable debug logging
export PYTHONPATH=/opt/pydeck
export LOG_LEVEL=DEBUG
python3 src/Main.py
```

## License

[Your License Here]

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with systemd integration
5. Submit a pull request