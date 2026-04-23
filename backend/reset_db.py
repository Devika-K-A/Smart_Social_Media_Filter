#!/usr/bin/env python3
"""
Reset database script - removes existing database and recreates it
"""

import os
from database import DATABASE_PATH, init_database, create_seed_data

def reset_database():
    print("🗑️  Resetting database...")
    
    # Remove existing database file
    if os.path.exists(DATABASE_PATH):
        os.remove(DATABASE_PATH)
        print(f"   Removed existing database: {DATABASE_PATH}")
    
    # Initialize fresh database
    print("🏗️  Creating fresh database...")
    init_database()
    
    # Create seed data
    print("🌱 Creating seed data...")
    create_seed_data()
    
    print("✅ Database reset complete!")
    print("\nTest credentials:")
    print("Email: alice@example.com")
    print("Password: password123")

if __name__ == '__main__':
    reset_database()