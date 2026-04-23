import sqlite3
from datetime import datetime
import os
import bcrypt
import json

DATABASE_PATH = 'social_media.db'

def init_database():
    """Initialize the database with required tables"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            avatar_url TEXT,
            bio TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT 1
        )
    ''')
    
    # Create posts table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            image_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            likes INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create comments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            vulgarity_score INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES posts (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Create likes table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(post_id, user_id),
            FOREIGN KEY (post_id) REFERENCES posts (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # This enables column access by name
    return conn

# User management functions
def create_user(email, password, username, full_name):
    """Create a new user"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Hash password
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    try:
        cursor.execute('''
            INSERT INTO users (email, password_hash, username, full_name)
            VALUES (?, ?, ?, ?)
        ''', (email, password_hash, username, full_name))
        
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return user_id
    except sqlite3.IntegrityError as e:
        conn.close()
        if 'email' in str(e):
            raise ValueError("Email already exists")
        elif 'username' in str(e):
            raise ValueError("Username already exists")
        else:
            raise ValueError("User creation failed")

def authenticate_user(email, password):
    """Authenticate user login"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, password_hash, username, full_name FROM users WHERE email = ?', (email,))
    user = cursor.fetchone()
    
    print(f"Debug: Attempting login for email: {email}")
    print(f"Debug: User found: {user is not None}")
    
    if user:
        print(f"Debug: User ID: {user['id']}, Username: {user['username']}")
        password_match = bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8'))
        print(f"Debug: Password match: {password_match}")
        
        if password_match:
            conn.close()
            return {
                'id': user['id'],
                'email': email,
                'username': user['username'],
                'full_name': user['full_name']
            }
    
    conn.close()
    return None

def get_user_by_id(user_id):
    """Get user by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, email, username, full_name, avatar_url, bio FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    
    return dict(user) if user else None

def create_post(user_id, content, image_path=None):
    """Create a new post"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO posts (user_id, content, image_path)
        VALUES (?, ?, ?)
    ''', (user_id, content, image_path))
    
    post_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return post_id

def get_all_posts():
    """Get all posts with their comments and user info"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Get posts with user info and like count
        cursor.execute('''
            SELECT p.id, p.user_id, p.content, p.image_path, p.created_at,
                   u.username, u.full_name, u.avatar_url,
                   COUNT(l.id) as like_count
            FROM posts p
            JOIN users u ON p.user_id = u.id
            LEFT JOIN likes l ON p.id = l.post_id
            GROUP BY p.id, p.user_id, p.content, p.image_path, p.created_at,
                     u.username, u.full_name, u.avatar_url
            ORDER BY p.created_at DESC
        ''')
        posts = cursor.fetchall()
        
        posts_list = []
        for post in posts:
            # Get comments for each post with user info
            cursor.execute('''
                SELECT c.id, c.user_id, c.content, c.vulgarity_score, c.created_at,
                       u.username, u.full_name, u.avatar_url
                FROM comments c
                JOIN users u ON c.user_id = u.id
                WHERE c.post_id = ? 
                ORDER BY c.created_at ASC
            ''', (post['id'],))
            comments = cursor.fetchall()
            
            posts_list.append({
                'id': post['id'],
                'user_id': post['user_id'],
                'username': post['username'],
                'full_name': post['full_name'],
                'avatar_url': post['avatar_url'],
                'content': post['content'],
                'image_path': post['image_path'],
                'created_at': post['created_at'],
                'likes': post['like_count'],
                'comments': [dict(comment) for comment in comments]
            })
        
        conn.close()
        return posts_list
        
    except Exception as e:
        conn.close()
        print(f"Error in get_all_posts: {e}")
        raise e

def add_comment(post_id, user_id, content, vulgarity_score):
    """Add a comment to a post"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO comments (post_id, user_id, content, vulgarity_score)
        VALUES (?, ?, ?, ?)
    ''', (post_id, user_id, content, vulgarity_score))
    
    comment_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return comment_id

def delete_comment(comment_id, user_id):
    """Delete a comment if it belongs to the user"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if comment exists and belongs to user
    cursor.execute('SELECT user_id FROM comments WHERE id = ?', (comment_id,))
    comment = cursor.fetchone()
    
    if not comment:
        conn.close()
        return False, "Comment not found"
    
    if comment['user_id'] != user_id:
        conn.close()
        return False, "Not authorized to delete this comment"
    
    # Delete the comment
    cursor.execute('DELETE FROM comments WHERE id = ?', (comment_id,))
    conn.commit()
    conn.close()
    return True, "Comment deleted successfully"

def toggle_like_post(post_id, user_id):
    """Toggle like for a post"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if user already liked the post
    cursor.execute('SELECT id FROM likes WHERE post_id = ? AND user_id = ?', (post_id, user_id))
    existing_like = cursor.fetchone()
    
    if existing_like:
        # Unlike the post
        cursor.execute('DELETE FROM likes WHERE post_id = ? AND user_id = ?', (post_id, user_id))
        liked = False
    else:
        # Like the post
        cursor.execute('INSERT INTO likes (post_id, user_id) VALUES (?, ?)', (post_id, user_id))
        liked = True
    
    conn.commit()
    conn.close()
    return liked

def create_seed_data():
    """Create sample users, posts, and comments for testing"""
    print("Creating seed data...")
    
    try:
        # Create sample users
        users_data = [
            ("alice@example.com", "password123", "alice_wonder", "Alice Wonderland"),
            ("bob@example.com", "password123", "bob_builder", "Bob Builder"),
            ("charlie@example.com", "password123", "charlie_brown", "Charlie Brown"),
            ("diana@example.com", "password123", "diana_prince", "Diana Prince"),
            ("eve@example.com", "password123", "eve_online", "Eve Online")
        ]
        
        user_ids = []
        for email, password, username, full_name in users_data:
            try:
                user_id = create_user(email, password, username, full_name)
                user_ids.append(user_id)
                print(f"Created user: {username}")
            except ValueError as e:
                print(f"User {username} already exists, skipping...")
                # Get existing user ID
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
                user = cursor.fetchone()
                if user:
                    user_ids.append(user['id'])
                conn.close()
        
        # Create sample posts
        posts_data = [
            (0, "Just discovered this amazing new coffee shop downtown! ☕ The atmosphere is perfect for working and the baristas are super friendly. Highly recommend their signature latte!", '/uploads/1.jpg'),
            (1, "Working on a new project using React and Python. The combination of these technologies never fails to amaze me. Building something cool! 🚀", '/uploads/2.jpg'),
            (2, "Beautiful sunset today! Sometimes we need to pause and appreciate the simple things in life. Nature has a way of putting everything in perspective. 🌅", '/uploads/3.jpg'),
            (3, "Finished reading 'The Pragmatic Programmer' - such an insightful book for anyone in tech. The principles discussed are timeless and applicable to any programming language or framework.", '/uploads/4.jpg'),
            (4, "Trying out a new recipe for homemade pizza tonight! Cooking has become my new hobby during weekends. There's something therapeutic about creating something delicious from scratch. 🍕", '/uploads/5.jpg'),
            (0, "Had an amazing hiking trip this weekend. The trail was challenging but the views were absolutely worth it! Already planning the next adventure.", '/uploads/6.jpg'),
            (1, "Just deployed my first machine learning model to production. The feeling of seeing your code work in the real world is incredible! 🤖", '/uploads/7.jpg'),
            (2, "Attended a great tech meetup today. Met some brilliant minds and learned about the latest trends in AI and web development. Networking is so valuable!", '/uploads/1.jpg')
        ]
        
        post_ids = []
        for user_index, content, image_path in posts_data:
            if user_index < len(user_ids):
                post_id = create_post(user_ids[user_index], content, image_path)
                post_ids.append(post_id)
                print(f"Created post by {users_data[user_index][2]}")
        
        # Create sample comments
        comments_data = [
            (0, 1, "That sounds amazing! What's the name of the coffee shop?"),
            (0, 2, "I love discovering new local spots. Thanks for the recommendation!"),
            (1, 0, "React and Python is such a powerful combination! What kind of project are you building?"),
            (1, 3, "I'm also working with React lately. Would love to hear more about your experience."),
            (2, 4, "Sunsets are the best! Did you take any photos?"),
            (2, 0, "Nature photography is one of my hobbies too. Great observation about perspective."),
            (3, 1, "That book is on my reading list! Would you recommend it for junior developers?"),
            (4, 2, "Homemade pizza is the best! Do you make your own dough too?"),
            (4, 3, "I've been wanting to try cooking more. Any tips for beginners?"),
            (5, 1, "Hiking is such a great way to disconnect and recharge. Which trail did you take?"),
            (6, 0, "Congratulations on the deployment! ML in production is no small feat."),
            (6, 2, "That's awesome! I'm just starting to learn about machine learning."),
            (7, 3, "Tech meetups are great for learning and networking. Which topics were covered?"),
            (7, 4, "I should attend more meetups in my area. Thanks for the inspiration!")
        ]
        
        for post_index, user_index, content in comments_data:
            if post_index < len(post_ids) and user_index < len(user_ids):
                add_comment(post_ids[post_index], user_ids[user_index], content, 1)  # Low vulgarity score
                print(f"Added comment to post {post_index + 1}")
        
        # Add some likes
        import random
        for post_id in post_ids:
            # Randomly like posts
            num_likes = random.randint(1, 4)
            liked_users = random.sample(user_ids, min(num_likes, len(user_ids)))
            for user_id in liked_users:
                toggle_like_post(post_id, user_id)
        
        print("✅ Seed data created successfully!")
        
    except Exception as e:
        print(f"❌ Error creating seed data: {e}")

if __name__ == '__main__':
    print("Initializing database...")
    init_database()
    print("Creating seed data...")
    create_seed_data()
    print("Database setup complete!")