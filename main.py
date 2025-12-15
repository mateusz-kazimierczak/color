#!/usr/bin/env python3
"""
Circle detection using Raspberry Pi camera.
Set SAVE_IMAGES=False for faster processing (only prints coordinates).
"""

import cv2
import numpy as np
from picamera2 import Picamera2
import time
from gpiozero import LED
from signal import pause
import signal
import sys
import os
from pathlib import Path

# Configuration
SAVE_IMAGES = True  # Set to False to skip saving images and only print coordinates
CAPTURE_FREQUENCY = 2  # Seconds between captures (adjust as needed)
LED_PIN = 17  # GPIO pin number for LED (BCM numbering)
LED_BLINK_DURATION = 0.1  # How long LED stays on (seconds)
OUTPUT_DIR = "captures"  # Directory to save all images

target_color = (118, 70, 202)  # Target color in BGR format
tolerance = 50
upper_bound = tuple(min(255, c + tolerance) for c in target_color)
lower_bound = tuple(max(0, c - tolerance) for c in target_color)

# Global flag for graceful shutdown
running = True

def signal_handler(sig, frame):
    """Handle Ctrl+C for graceful shutdown."""
    global running
    print("\n\nShutting down gracefully...")
    running = False

def capture_and_detect_circle(picam2, led, capture_count, session_dir):
    """Capture image from camera and detect circle center."""
    
    # Capture image
    print(f"\n[Capture #{capture_count}] Capturing image at {time.strftime('%H:%M:%S')}...")
    image = picam2.capture_array()
    
    # Blink LED to indicate capture
    led.on()
    
    # Convert from RGB to BGR (picamera2 returns RGB, OpenCV uses BGR)
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    
    if SAVE_IMAGES:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        cv2.imwrite(os.path.join(session_dir, f"01_original_{timestamp}.jpg"), image)
        print(f"  → Original image saved")
    
    # Process image
    # Create mask for colors within range (BGR format)
    mask = cv2.inRange(image, lower_bound, upper_bound)
    
    # Apply mask to keep only colors in range, set others to black
    filtered = cv2.bitwise_and(image, image, mask=mask)
    
    if SAVE_IMAGES:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        cv2.imwrite(os.path.join(session_dir, f"02_filtered_{timestamp}.jpg"), filtered)
    
    # Blur to reduce noise (reduced kernel size for speed)
    blurred = cv2.medianBlur(filtered, 5)  # Changed from 25 to 5 for much faster processing
    
    if SAVE_IMAGES:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        cv2.imwrite(os.path.join(session_dir, f"03_blurred_{timestamp}.jpg"), blurred)
    
    # Convert to grayscale
    gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
    
    if SAVE_IMAGES:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        cv2.imwrite(os.path.join(session_dir, f"04_grayscale_{timestamp}.jpg"), gray)
    
    # Threshold
    _, thresh = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY)
    
    if SAVE_IMAGES:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        cv2.imwrite(os.path.join(session_dir, f"05_threshold_{timestamp}.jpg"), thresh)
    
    # Find contours
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Only create annotated image if saving images
    if SAVE_IMAGES:
        annotated_image = image.copy()
    
    circles_found = []
    
    for c in contours:
        # Filter to remove small noise
        if cv2.contourArea(c) > 100:
            
            # Calculate Moments
            M = cv2.moments(c)
            
            # Avoid division by zero
            if M["m00"] != 0:
                cX = int(M["m10"] / M["m00"])
                cY = int(M["m01"] / M["m00"])
                
                circles_found.append((cX, cY))
                
                # Only draw if saving images
                if SAVE_IMAGES:
                    # Draw contour and cross
                    cv2.drawContours(annotated_image, [c], -1, (0, 255, 0), 2)
                    
                    # Draw a cross at the center
                    cross_size = 20
                    thickness = 3
                    color = (255, 0, 0)  # Blue color in BGR
                    
                    # Draw horizontal line
                    cv2.line(annotated_image, (cX - cross_size, cY), (cX + cross_size, cY), color, thickness)
                    # Draw vertical line
                    cv2.line(annotated_image, (cX, cY - cross_size), (cX, cY + cross_size), color, thickness)
    
    # Save annotated image
    if SAVE_IMAGES:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        cv2.imwrite(os.path.join(session_dir, f"06_detected_{timestamp}.jpg"), annotated_image)
        print(f"  → Annotated image saved")
    
    # Turn off LED after processing
    time.sleep(LED_BLINK_DURATION)
    led.off()
    
    # Print results
    print(f"  → Detection: ", end="")
    
    if circles_found:
        print(f"Found {len(circles_found)} circle(s)")
        for idx, (x, y) in enumerate(circles_found, 1):
            print(f"    • Circle {idx}: Center at (x={x}, y={y})")
    else:
        print("No circles detected.")
    
    return circles_found

def main():
    """Main loop for continuous image capture and detection."""
    global running
    
    # Set up signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create output directory structure
    session_timestamp = time.strftime("%Y%m%d_%H%M%S")
    session_dir = os.path.join(OUTPUT_DIR, f"session_{session_timestamp}")
    
    if SAVE_IMAGES:
        Path(session_dir).mkdir(parents=True, exist_ok=True)
        print(f"Created session directory: {session_dir}\n")
    
    print("="*60)
    print("  RASPBERRY PI CIRCLE DETECTION - CONTINUOUS MODE")
    print("="*60)
    print(f"  Configuration:")
    print(f"    • Capture Frequency: {CAPTURE_FREQUENCY} seconds")
    print(f"    • LED Pin (BCM): GPIO {LED_PIN}")
    print(f"    • Save Images: {SAVE_IMAGES}")
    if SAVE_IMAGES:
        print(f"    • Output Directory: {session_dir}")
    print(f"    • Target Color (BGR): {target_color}")
    print(f"    • Tolerance: ±{tolerance}")
    print("="*60)
    print("\n  Press Ctrl+C to stop\n")
    
    # Initialize LED
    led = LED(LED_PIN)
    
    # Initialize Picamera2
    print("Initializing camera...")
    picam2 = Picamera2()
    
    # Configure camera - optimized for Pi Zero W 2
    # Lower resolution options:
    #   (3280, 2464) - 8MP full resolution (slowest, ~2-3s per image)
    #   (1640, 1232) - 2MP (current, ~1.3s per image)
    #   (1280, 720)  - 720p HD (faster, ~0.5s per image)
    #   (640, 480)   - VGA (fastest, ~0.2s per image)
    config = picam2.create_still_configuration(
        main={"size": (640, 480)},  # VGA resolution for fastest performance
        buffer_count=1
    )
    picam2.configure(config)
    
    # Start camera
    picam2.start()
    print("Camera started. Warming up...")
    time.sleep(2)  # Allow camera to warm up and adjust exposure
    print("Ready!\n")
    
    capture_count = 0
    
    try:
        while running:
            capture_count += 1
            
            # Capture and process
            start_time = time.time()
            coordinates = capture_and_detect_circle(picam2, led, capture_count, session_dir)
            processing_time = time.time() - start_time
            
            print(f"  → Processing time: {processing_time:.2f}s")
            
            # Wait for next capture
            wait_time = max(0, CAPTURE_FREQUENCY - processing_time)
            if wait_time > 0 and running:
                time.sleep(wait_time)
    
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        print("\nCleaning up...")
        led.off()
        picam2.stop()
        picam2.close()
        print("Camera stopped.")
        print(f"Total captures: {capture_count}")
        print("Goodbye!\n")

if __name__ == "__main__":
    main()
