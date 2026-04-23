#!/usr/bin/env python3
import sys
sys.path.insert(0, '.')
from app import app

def test_auth():
    with app.test_client() as client:
        # Test login
        print("Testing login...")
        response = client.post('/auth/login', json={
            'email': 'alice@example.com', 
            'password': 'password123'
        })
        
        print(f"Login status: {response.status_code}")
        if response.status_code != 200:
            print(f"Login failed: {response.get_json()}")
            return
            
        data = response.get_json()
        token = data['access_token']
        print("Login successful, token received")
        
        # Test /auth/me
        print("Testing /auth/me...")
        me_response = client.get('/auth/me', headers={
            'Authorization': f'Bearer {token}'
        })
        
        print(f"Auth/me status: {me_response.status_code}")
        print(f"Auth/me response: {me_response.get_json()}")

if __name__ == '__main__':
    test_auth()