#!/usr/bin/env python3
"""
Test script to verify authentication setup
"""

from database import init_database, create_seed_data, authenticate_user, get_db_connection

def test_setup():
    print("🧪 Testing Authentication Setup")
    print("=" * 40)
    
    # Initialize database
    print("1. Initializing database...")
    init_database()
    
    # Create seed data
    print("2. Creating seed data...")
    create_seed_data()
    
    # List users
    print("3. Listing users...")
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT email, username, full_name FROM users')
    users = cursor.fetchall()
    conn.close()
    
    print(f"   Found {len(users)} users:")
    for user in users:
        print(f"   - {user['email']} (@{user['username']}) - {user['full_name']}")
    
    # Test authentication
    print("4. Testing authentication...")
    if users:
        test_email = users[0]['email']
        test_password = "password123"  # Default password from seed data
        
        print(f"   Testing login: {test_email} / {test_password}")
        auth_result = authenticate_user(test_email, test_password)
        
        if auth_result:
            print(f"   ✅ Authentication successful: {auth_result['username']}")
        else:
            print("   ❌ Authentication failed")
    
    print("\n🎉 Setup test complete!")
    print("\nYou can now try logging in with:")
    print("Email: alice@example.com")
    print("Password: password123")

if __name__ == '__main__':
    test_setup()