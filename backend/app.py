from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required, create_access_token, get_jwt_identity
# from transformers import pipeline
import sqlite3
import os
from datetime import datetime, timedelta
import json
from werkzeug.utils import secure_filename
from PIL import Image
from database import (
    init_database, create_user, authenticate_user, get_user_by_id, get_db_connection,
    create_post, get_all_posts, add_comment, delete_comment, toggle_like_post, create_seed_data
)

app = Flask(__name__)
CORS(app)

# JWT Configuration
app.config['JWT_SECRET_KEY'] = 'your-secret-key-change-in-production'  # Change this in production!
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=7)
jwt = JWTManager(app)

# JWT error handlers
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({"success": False, "error": "Token has expired"}), 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    print(f"Debug: Invalid token error: {error}")
    return jsonify({"success": False, "error": "Invalid token format"}), 422

@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({"success": False, "error": "Authorization token required"}), 401

# Configure upload settings
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Create uploads directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize lightweight toxicity classifier
print("Loading toxicity detection model...")
try:
    from transformers import pipeline
    classifier = pipeline(
        "text-classification",
        model="unitary/toxic-bert",
        device=-1  # Use CPU
    )
    print("Model loaded successfully!")
except Exception as e:
    print(f"Error loading model: {e}")
    classifier = None

def get_vulgarity_score_transformer(text):
    """
    Get vulgarity score using transformer model or keyword fallback
    Returns a score from 1-10 based on toxicity probability
    """
    if classifier:
        try:
            results = classifier(text)
            print(f"Debug: Model results for '{text}': {results}")
            
            # Get toxicity score (toxic-bert returns list with label and score)
            toxic_score = 0
            for result in results:
                if result['label'].lower() == 'toxic':
                    toxic_score = result['score']
                    break
            
            # Scale probability (0-1) to rating (1-10)
            rating = max(1, min(10, round(toxic_score * 10)))
            print(f"Debug: Toxic score: {toxic_score}, Final rating: {rating}")
            return rating
        except Exception as e:
            print(f"Error in vulgarity detection: {e}")
    
    # Fallback: Simple keyword-based detection
    severe_words = ['kill yourself', 'kys', 'die', 'suicide', 'murder', 'rape']
    toxic_words = ['hate', 'stupid', 'idiot', 'damn', 'shit', 'fuck', 'asshole', 'bitch', 'retard', 'gay', 'fag']
    text_lower = text.lower()
    
    # Check for severe threats first
    severe_count = sum(1 for phrase in severe_words if phrase in text_lower)
    toxic_count = sum(1 for word in toxic_words if word in text_lower)
    
    if severe_count > 0:
        rating = 10  # Maximum toxicity
    elif toxic_count >= 2:
        rating = 9  # High toxicity
    elif toxic_count == 1:
        rating = 6  # Medium toxicity
    else:
        rating = 1  # Low toxicity
    
    print(f"Debug: Keyword fallback for '{text}': {severe_count} severe + {toxic_count} toxic words, rating: {rating}")
    return rating

def check_comment(comment_text):
    """
    Check comment and return status based on vulgarity score
    """
    score = get_vulgarity_score_transformer(comment_text)
    
    if score >= 8:
        return {
            "status": "blocked", 
            "message": "Comments are disabled due to inappropriate content.",
            "score": score
        }
    elif score >= 4:
        return {
            "status": "warning", 
            "message": "Please revise your comment to remove inappropriate content.",
            "score": score
        }
    else:
        return {
            "status": "allowed", 
            "message": "Comment posted successfully.",
            "score": score
        }

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Authentication routes
@app.route('/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        username = data.get('username')
        full_name = data.get('full_name')
        
        if not all([email, password, username, full_name]):
            return jsonify({"success": False, "error": "All fields are required"}), 400
        
        if len(password) < 6:
            return jsonify({"success": False, "error": "Password must be at least 6 characters"}), 400
        
        user_id = create_user(email, password, username, full_name)
        access_token = create_access_token(identity=str(user_id))
        
        user_data = get_user_by_id(user_id)
        
        return jsonify({
            "success": True,
            "access_token": access_token,
            "user": user_data
        })
        
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": "Registration failed"}), 500

@app.route('/auth/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        print(f"Debug: Login attempt - Email: {email}")
        
        if not email or not password:
            return jsonify({"success": False, "error": "Email and password required"}), 400
        
        user = authenticate_user(email, password)
        if not user:
            print("Debug: Authentication failed")
            return jsonify({"success": False, "error": "Invalid credentials"}), 401
        
        print(f"Debug: Authentication successful for user: {user['username']}")
        access_token = create_access_token(identity=str(user['id']))
        
        return jsonify({
            "success": True,
            "access_token": access_token,
            "user": user
        })
        
    except Exception as e:
        print(f"Debug: Login error: {e}")
        return jsonify({"success": False, "error": "Login failed"}), 500

@app.route('/auth/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user info"""
    try:
        print(f"Debug: Authorization header: {request.headers.get('Authorization')}")
        user_id = int(get_jwt_identity())
        print(f"Debug: JWT user_id: {user_id}")
        user = get_user_by_id(user_id)
        
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        return jsonify({"success": True, "user": user})
        
    except Exception as e:
        print(f"Debug: /auth/me error: {e}")
        return jsonify({"success": False, "error": "Authentication failed"}), 401

@app.route('/posts', methods=['GET'])
def get_posts():
    """Get all posts with comments"""
    try:
        print("Debug: Fetching posts...")
        posts = get_all_posts()
        print(f"Debug: Found {len(posts)} posts")
        return jsonify({"success": True, "posts": posts})
    except Exception as e:
        print(f"Debug: Error in get_posts: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/posts', methods=['POST'])
@jwt_required()
def create_new_post():
    """Create a new post"""
    try:
        user_id = int(get_jwt_identity())
        content = request.form.get('content')
        
        if not content:
            return jsonify({"success": False, "error": "Content required"}), 400
        
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                # Add timestamp to avoid conflicts
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_")
                filename = timestamp + filename
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                
                # Resize image to reasonable size
                img = Image.open(file)
                img.thumbnail((800, 600), Image.Resampling.LANCZOS)
                img.save(file_path)
                image_path = file_path
        
        post_id = create_post(user_id, content, image_path)
        return jsonify({"success": True, "post_id": post_id})
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/comment', methods=['POST'])
@jwt_required()
def add_new_comment():
    """Add a comment with vulgarity checking"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()
        post_id = data.get('post_id')
        content = data.get('content')
        force_post = data.get('force_post', False)
        
        if not all([post_id, content]):
            return jsonify({"success": False, "error": "Missing required fields"}), 400
        
        # Check comment for vulgarity
        moderation_result = check_comment(content)
        
        if moderation_result["status"] == "blocked":
            return jsonify({
                "success": False, 
                "blocked": True,
                "error": moderation_result["message"],
                "score": moderation_result["score"]
            }), 403
        
        if moderation_result["status"] == "warning":
            return jsonify({
                "success": False,
                "warning": True,
                "error": moderation_result["message"],
                "score": moderation_result["score"]
            }), 400
        
        # Only add clean comments to database
        comment_id = add_comment(post_id, user_id, content, moderation_result["score"])
        
        return jsonify({
            "success": True, 
            "comment_id": comment_id,
            "message": moderation_result["message"],
            "score": moderation_result["score"]
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/comment/<int:comment_id>', methods=['DELETE'])
@jwt_required()
def delete_comment_endpoint(comment_id):
    """Delete a comment"""
    try:
        user_id = int(get_jwt_identity())
        success, message = delete_comment(comment_id, user_id)
        
        if success:
            return jsonify({"success": True, "message": message})
        else:
            return jsonify({"success": False, "error": message}), 403
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/like/<int:post_id>', methods=['POST'])
@jwt_required()
def like_post_endpoint(post_id):
    """Toggle like for a post"""
    try:
        user_id = int(get_jwt_identity())
        liked = toggle_like_post(post_id, user_id)
        return jsonify({"success": True, "liked": liked})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded images"""
    from flask import send_from_directory
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/seed', methods=['POST'])
def create_seed():
    """Create seed data (development only)"""
    try:
        create_seed_data()
        return jsonify({"success": True, "message": "Seed data created"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/debug/users', methods=['GET'])
def debug_users():
    """Debug endpoint to list users (development only)"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, email, username, full_name FROM users')
        users = cursor.fetchall()
        conn.close()
        
        return jsonify({
            "success": True, 
            "users": [dict(user) for user in users],
            "count": len(users)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/debug/headers', methods=['GET'])
def debug_headers():
    """Debug endpoint to check headers"""
    return jsonify({
        "success": True,
        "headers": dict(request.headers),
        "authorization": request.headers.get('Authorization', 'Not provided')
    })

if __name__ == '__main__':
    # Initialize database on startup
    init_database()
    app.run(debug=True, port=5000)