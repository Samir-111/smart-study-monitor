import sys
import time
import os

# Ensure the root project folder is added to Python path so modules can be imported smoothly
sys.path.insert(0, os.path.dirname(__file__))


def startup_splash():
    """
    Prints a simple splash screen in terminal showing component loading status.
    """
    print("========================================")
    print("       AI SMART STUDY MONITOR        ")
    print("========================================")
    print()
    print("[1/5] Initializing camera stream...")
    time.sleep(0.2)
    print("[2/5] Loading face detection (MediaPipe Face Mesh)...")
    time.sleep(0.2)
    print("[3/5] Loading eye monitoring & EAR calculation...")
    time.sleep(0.2)
    print("[4/5] Loading phone detection model (YOLOv8)...")
    time.sleep(0.2)
    print("[5/5] Connecting to SQLite database...")
    time.sleep(0.2)
    print()
    print("System Ready! Launching Desktop Application Window...")
    print("========================================")
    print()


def main():
    """
    Main entry point for starting the AI Smart Study Monitor application.
    """
    # Show loading splash in terminal
    startup_splash()

    # Launch main CustomTkinter GUI window
    from gui.dashboard import DashboardApp
    app = DashboardApp()
    app.mainloop()


if __name__ == "__main__":
    main()
