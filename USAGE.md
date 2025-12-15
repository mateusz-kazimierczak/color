# Circle Detection - Usage Guide

## Overview

This project contains two main scripts:
1. **`main.py`** - Continuous circle detection with Raspberry Pi camera
2. **`visualize_steps.py`** - Visualization tool to review processing steps

## Directory Structure

```
color_detect/
├── main.py                    # Main detection script
├── visualize_steps.py         # Visualization script
├── captures/                  # All images stored here
│   ├── session_20231215_143022/
│   │   ├── 01_original_20231215_143025.jpg
│   │   ├── 02_filtered_20231215_143025.jpg
│   │   ├── 03_blurred_20231215_143025.jpg
│   │   ├── 04_grayscale_20231215_143025.jpg
│   │   ├── 05_threshold_20231215_143025.jpg
│   │   └── 06_detected_20231215_143025.jpg
│   └── session_20231215_150000/
│       └── ...
```

## Main Detection Script (`main.py`)

### Configuration Parameters

Edit these at the top of `main.py`:

```python
SAVE_IMAGES = True              # Set to False for faster processing
CAPTURE_FREQUENCY = 3.0         # Seconds between captures
LED_PIN = 17                    # GPIO pin (BCM numbering)
LED_BLINK_DURATION = 0.1        # How long LED stays on
OUTPUT_DIR = "captures"         # Directory for saving images
target_color = (154, 104, 227)  # Target color in BGR format
tolerance = 50                  # Color matching tolerance
```

### Running the Script

```bash
# Start continuous capture
python3 main.py

# Stop with Ctrl+C
```

### Hardware Setup

1. **LED Connection:**
   - Connect LED positive leg → GPIO 17 (or change `LED_PIN`)
   - Connect LED negative leg → GND through 220Ω resistor

2. **Camera:**
   - Connect 8MP camera to CSI port
   - Enable camera: `sudo raspi-config` → Interface Options → Camera

## Visualization Script (`visualize_steps.py`)

### List Available Sessions

```bash
python3 visualize_steps.py --list
```

Output:
```
Available sessions:
  1. session_20231215_143022 (5 captures)
  2. session_20231215_150000 (12 captures)
```

### Visualize Latest Session

```bash
# Compare up to 3 captures from latest session
python3 visualize_steps.py --latest

# Compare up to 5 captures
python3 visualize_steps.py --latest --compare 5

# Save to file instead of displaying
python3 visualize_steps.py --latest --output result.png
```

### Visualize Specific Session

```bash
# Compare multiple captures from specific session
python3 visualize_steps.py captures/session_20231215_143022

# View a single specific capture
python3 visualize_steps.py captures/session_20231215_143022 --capture 3
```

### Visualization Options

```
--latest              Use the latest session automatically
--capture N           Show only capture number N (1-based)
--compare N           Compare N captures (default: 3)
--output FILE         Save to file instead of displaying
--list                List all available sessions
```

## Processing Steps Explained

1. **Original** - Raw camera capture
2. **Color Filtered** - Only pixels matching target color ± tolerance
3. **Blurred** - Median blur to reduce noise
4. **Grayscale** - Convert to single channel
5. **Threshold** - Binary image (black/white)
6. **Detected** - Final result with contours and center marks

## Tips for Raspberry Pi Zero W 2

### For Faster Processing

Set in `main.py`:
```python
SAVE_IMAGES = False  # Skip saving intermediate steps
CAPTURE_FREQUENCY = 1.0  # Capture every second
```

### For Better Quality

```python
SAVE_IMAGES = True
CAPTURE_FREQUENCY = 5.0  # More time between captures
```

### Adjust Camera Resolution

In `main.py`, find this section:
```python
config = picam2.create_still_configuration(
    main={"size": (1640, 1232)},  # Change this
    buffer_count=1
)
```

Common resolutions:
- `(3280, 2464)` - Full 8MP (slower on Pi Zero)
- `(1640, 1232)` - 2MP (good balance)
- `(640, 480)` - VGA (fastest)

## Troubleshooting

### "No circles detected"

1. Check color values match your target:
   - Use visualization to see color filtered step
   - Adjust `target_color` and `tolerance`

2. Adjust threshold value:
   ```python
   _, thresh = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY)
   #                              ^^^ Try different values (0-255)
   ```

### LED not blinking

- Verify GPIO pin number (BCM numbering)
- Check resistor and connections
- Test LED manually: `pinout` command to verify pin

### Camera not working

```bash
# Test camera
libcamera-hello

# Check camera detection
vcgencmd get_camera
```

### Out of memory on Pi Zero

- Reduce resolution
- Set `SAVE_IMAGES = False`
- Increase `CAPTURE_FREQUENCY`

## Example Workflow

```bash
# 1. Start continuous capture (run for a while, then Ctrl+C)
python3 main.py

# 2. List captured sessions
python3 visualize_steps.py --list

# 3. Visualize latest session
python3 visualize_steps.py --latest

# 4. Export a specific capture for analysis
python3 visualize_steps.py --latest --capture 5 --output analysis.png
```
