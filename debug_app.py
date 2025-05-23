"""
A simple script to run the app in debug mode to see the errors
"""
import logging
from app import app

if __name__ == "__main__":
    # Set up detailed logging
    logging.basicConfig(level=logging.DEBUG)
    # Run in debug mode on a different port to avoid conflicts
    app.run(host="0.0.0.0", port=5001, debug=True)