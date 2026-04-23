 #!/usr/bin/env python3
"""
Social Media App Backend Runner
Run this file to start the Flask server
"""

from app import app
from database import init_database

if __name__ == '__main__':
    print("Starting Social Media App Backend...")
    print("Initializing database...")
    init_database()
    print("Starting Flask server on http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)