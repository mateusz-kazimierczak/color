#!/usr/bin/env python3
"""
Visualization script to display processing steps from a capture session.
This creates a grid showing all processing steps for easy debugging and analysis.
"""

import cv2
import matplotlib.pyplot as plt
import argparse
import os
import glob
from pathlib import Path
import numpy as np


def load_images_from_session(session_dir):
    """Load all processing step images from a session directory."""
    
    # Define the step patterns in order
    step_info = [
        ("1. Original", "01_original_*.jpg"),
        ("2. Color Filtered", "02_filtered_*.jpg"),
        ("3. Blurred", "03_blurred_*.jpg"),
        ("4. Grayscale", "04_grayscale_*.jpg"),
        ("5. Threshold", "05_threshold_*.jpg"),
        ("6. Detected", "06_detected_*.jpg")
    ]
    
    all_captures = []
    
    # Find all unique timestamps from original files
    original_files = sorted(glob.glob(os.path.join(session_dir, "01_original_*.jpg")))
    
    if not original_files:
        print(f"No images found in {session_dir}")
        return None
    
    print(f"Found {len(original_files)} captures in session")
    
    for orig_file in original_files:
        # Extract timestamp from filename (everything after the prefix)
        base_timestamp = os.path.basename(orig_file).replace("01_original_", "").replace(".jpg", "")
        
        capture_steps = []
        step_names = []
        
        # Try to find images for each step
        # First try exact timestamp match, then find closest timestamp
        for step_name, pattern in step_info:
            prefix = pattern.replace("_*.jpg", "")
            
            # Try exact match first
            exact_file = os.path.join(session_dir, f"{prefix}_{base_timestamp}.jpg")
            
            if os.path.exists(exact_file):
                img = cv2.imread(exact_file)
                if img is not None:
                    capture_steps.append(img)
                    step_names.append(step_name)
            else:
                # Find closest timestamp for this step
                step_files = sorted(glob.glob(os.path.join(session_dir, pattern)))
                if step_files:
                    # Find file with closest timestamp
                    closest_file = None
                    min_diff = float('inf')
                    
                    for step_file in step_files:
                        step_ts = os.path.basename(step_file).replace(prefix + "_", "").replace(".jpg", "")
                        try:
                            diff = abs(int(step_ts) - int(base_timestamp))
                            if diff < min_diff:
                                min_diff = diff
                                closest_file = step_file
                        except ValueError:
                            continue
                    
                    if closest_file and min_diff < 5:  # Within 5 seconds
                        img = cv2.imread(closest_file)
                        if img is not None:
                            capture_steps.append(img)
                            step_names.append(step_name)
        
        if capture_steps:
            all_captures.append({
                'timestamp': base_timestamp,
                'steps': capture_steps,
                'step_names': step_names
            })
    
    return all_captures


def visualize_single_capture(capture_data, output_file=None):
    """Create a visualization for a single capture showing all processing steps."""
    
    steps = capture_data['steps']
    step_names = capture_data['step_names']
    timestamp = capture_data['timestamp']
    
    num_steps = len(steps)
    
    # Create figure with subplots
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    axes = axes.flatten()
    
    for idx, (step_name, img) in enumerate(zip(step_names, steps)):
        if idx < len(axes):
            ax = axes[idx]
            
            # Convert BGR to RGB for color images, handle grayscale
            if len(img.shape) == 3:
                display_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                ax.imshow(display_img)
            else:
                ax.imshow(img, cmap='gray')
            
            ax.set_title(step_name, fontsize=14, fontweight='bold')
            ax.axis('off')
    
    # Hide unused subplots
    for idx in range(len(steps), len(axes)):
        axes[idx].axis('off')
    
    plt.suptitle(f"Processing Steps - Capture at {timestamp}", fontsize=16, fontweight='bold')
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"Saved visualization to {output_file}")
    else:
        plt.show()
    
    plt.close()


def visualize_multiple_captures(all_captures, max_captures=3, output_file=None):
    """Create a visualization comparing multiple captures."""
    
    num_captures = min(len(all_captures), max_captures)
    num_steps = len(all_captures[0]['step_names'])
    
    # Create figure with subplots (rows = steps, columns = captures)
    fig, axes = plt.subplots(num_steps, num_captures, figsize=(5*num_captures, 4*num_steps))
    
    # Handle case where there's only one capture or one step
    if num_captures == 1 and num_steps == 1:
        axes = np.array([[axes]])
    elif num_captures == 1:
        axes = axes.reshape(-1, 1)
    elif num_steps == 1:
        axes = axes.reshape(1, -1)
    
    for col_idx, capture in enumerate(all_captures[:num_captures]):
        for row_idx, (step_name, img) in enumerate(zip(capture['step_names'], capture['steps'])):
            ax = axes[row_idx, col_idx]
            
            # Convert BGR to RGB for color images, handle grayscale
            if len(img.shape) == 3:
                display_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                ax.imshow(display_img)
            else:
                ax.imshow(img, cmap='gray')
            
            # Set labels
            if col_idx == 0:
                ax.set_ylabel(step_name, fontsize=12, fontweight='bold')
            if row_idx == 0:
                ax.set_title(f"Capture {col_idx + 1}\n{capture['timestamp']}", fontsize=10)
            
            ax.axis('off')
    
    plt.suptitle("Processing Steps Comparison", fontsize=16, fontweight='bold')
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"Saved comparison visualization to {output_file}")
    else:
        plt.show()
    
    plt.close()


def main():
    parser = argparse.ArgumentParser(description='Visualize circle detection processing steps')
    parser.add_argument('session_dir', nargs='?', help='Path to session directory (e.g., captures/session_20231215_143022)')
    parser.add_argument('--latest', action='store_true', help='Use the latest session automatically')
    parser.add_argument('--capture', type=int, help='Visualize a specific capture number (1-based)')
    parser.add_argument('--compare', type=int, default=3, help='Compare multiple captures (default: 3)')
    parser.add_argument('--output', '-o', help='Save visualization to file instead of displaying')
    parser.add_argument('--list', action='store_true', help='List all available sessions')
    
    args = parser.parse_args()
    
    # List sessions if requested
    if args.list:
        sessions = sorted(glob.glob("captures/session_*"))
        if sessions:
            print("\nAvailable sessions:")
            for idx, session in enumerate(sessions, 1):
                num_images = len(glob.glob(os.path.join(session, "01_original_*.jpg")))
                print(f"  {idx}. {os.path.basename(session)} ({num_images} captures)")
        else:
            print("No sessions found in captures/ directory")
        return
    
    # Determine which session to use
    if args.latest:
        sessions = sorted(glob.glob("captures/session_*"))
        if not sessions:
            print("Error: No sessions found in captures/ directory")
            return
        session_dir = sessions[-1]
        print(f"Using latest session: {session_dir}")
    elif args.session_dir:
        session_dir = args.session_dir
    else:
        print("Error: Please specify a session directory or use --latest")
        print("Usage: python visualize_steps.py <session_dir>")
        print("   or: python visualize_steps.py --latest")
        print("   or: python visualize_steps.py --list")
        return
    
    if not os.path.exists(session_dir):
        print(f"Error: Directory not found: {session_dir}")
        return
    
    # Load images
    all_captures = load_images_from_session(session_dir)
    
    if not all_captures:
        return
    
    # Visualize based on options
    if args.capture:
        # Show specific capture
        if 1 <= args.capture <= len(all_captures):
            print(f"Visualizing capture #{args.capture}")
            visualize_single_capture(all_captures[args.capture - 1], args.output)
        else:
            print(f"Error: Capture {args.capture} not found. Available: 1-{len(all_captures)}")
    else:
        # Show comparison of multiple captures
        if len(all_captures) == 1:
            print("Only one capture found, showing single view")
            visualize_single_capture(all_captures[0], args.output)
        else:
            print(f"Comparing up to {args.compare} captures")
            visualize_multiple_captures(all_captures, args.compare, args.output)


if __name__ == "__main__":
    main()
