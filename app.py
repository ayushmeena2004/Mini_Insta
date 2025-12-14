from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import jwt
import datetime
from functools import wraps
import os
import base64

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

# Secret key for JWT
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database setup
DATABASE = 'instagram.db'

def get_db():
    """Create database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with tables"""
    with app.app_context():
        db = get_db()
        db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS follows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                follower_id INTEGER NOT NULL,
                followed_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (follower_id) REFERENCES users(id),
                FOREIGN KEY (followed_id) REFERENCES users(id),
                UNIQUE(follower_id, followed_id)
            );
            
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                image_url TEXT NOT NULL,
                caption TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
            
            CREATE TABLE IF NOT EXISTS likes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                post_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (post_id) REFERENCES posts(id),
                UNIQUE(user_id, post_id)
            );
            
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                post_id INTEGER NOT NULL,
                comment_text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (post_id) REFERENCES posts(id)
            );
        ''')
        db.commit()

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Token required decorator
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
        
        try:
            if token.startswith('Bearer '):
                token = token[7:]
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user_id = data['user_id']
        except:
            return jsonify({'message': 'Token is invalid!'}), 401
        
        return f(current_user_id, *args, **kwargs)
    
    return decorated

# ============= Authentication Routes =============

@app.route('/api/signup', methods=['POST'])
def signup():
    """User signup endpoint"""
    data = request.get_json()
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    if not username or not email or not password:
        return jsonify({'message': 'Missing required fields'}), 400
    
    hashed_password = generate_password_hash(password)
    
    try:
        db = get_db()
        db.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                   (username, email, hashed_password))
        db.commit()
        
        return jsonify({'message': 'User created successfully'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'message': 'Username or email already exists'}), 400

@app.route('/api/login', methods=['POST'])
def login():
    """User login endpoint"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'message': 'Missing credentials'}), 400
    
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    
    if not user or not check_password_hash(user['password'], password):
        return jsonify({'message': 'Invalid credentials'}), 401
    
    # Generate token
    token = jwt.encode({
        'user_id': user['id'],
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=7)
    }, app.config['SECRET_KEY'], algorithm="HS256")
    
    return jsonify({
        'token': token,
        'user': {
            'id': user['id'],
            'username': user['username'],
            'email': user['email']
        }
    }), 200

# ============= Follow System Routes =============

@app.route('/api/follow/<int:user_id>', methods=['POST'])
@token_required
def follow_user(current_user_id, user_id):
    """Follow a user"""
    if current_user_id == user_id:
        return jsonify({'message': 'Cannot follow yourself'}), 400
    
    try:
        db = get_db()
        db.execute('INSERT INTO follows (follower_id, followed_id) VALUES (?, ?)',
                   (current_user_id, user_id))
        db.commit()
        return jsonify({'message': 'User followed successfully'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'message': 'Already following this user'}), 400

@app.route('/api/unfollow/<int:user_id>', methods=['DELETE'])
@token_required
def unfollow_user(current_user_id, user_id):
    """Unfollow a user"""
    db = get_db()
    db.execute('DELETE FROM follows WHERE follower_id = ? AND followed_id = ?',
               (current_user_id, user_id))
    db.commit()
    return jsonify({'message': 'User unfollowed successfully'}), 200

# ============= Post Routes =============

@app.route('/api/posts', methods=['POST'])
@token_required
def create_post(current_user_id):
    """Create a new post"""
    image_url = None
    
    # Check if this is a file upload
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(f"{current_user_id}_{datetime.datetime.now().timestamp()}_{file.filename}")
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            image_url = f"/uploads/{filename}"
        else:
            return jsonify({'message': 'Invalid file type'}), 400
    else:
        # Traditional JSON request with URL
        data = request.get_json()
        image_url = data.get('image_url')
    
    caption = request.form.get('caption', '') if 'image' in request.files else request.get_json().get('caption', '')
    
    if not image_url:
        return jsonify({'message': 'Image is required'}), 400
    
    db = get_db()
    cursor = db.execute('INSERT INTO posts (user_id, image_url, caption) VALUES (?, ?, ?)',
                        (current_user_id, image_url, caption))
    db.commit()
    
    return jsonify({
        'message': 'Post created successfully',
        'post_id': cursor.lastrowid
    }), 201

@app.route('/api/posts/<int:post_id>', methods=['GET'])
@token_required
def get_post(current_user_id, post_id):
    """Get a single post with details"""
    db = get_db()
    
    post = db.execute('''
        SELECT p.*, u.username,
               (SELECT COUNT(*) FROM likes WHERE post_id = p.id) as like_count,
               (SELECT COUNT(*) FROM likes WHERE post_id = p.id AND user_id = ?) as user_liked
        FROM posts p
        JOIN users u ON p.user_id = u.id
        WHERE p.id = ?
    ''', (current_user_id, post_id)).fetchone()
    
    if not post:
        return jsonify({'message': 'Post not found'}), 404
    
    # Get comments
    comments = db.execute('''
        SELECT c.*, u.username
        FROM comments c
        JOIN users u ON c.user_id = u.id
        WHERE c.post_id = ?
        ORDER BY c.created_at DESC
    ''', (post_id,)).fetchall()
    
    return jsonify({
        'id': post['id'],
        'user_id': post['user_id'],
        'username': post['username'],
        'image_url': post['image_url'],
        'caption': post['caption'],
        'like_count': post['like_count'],
        'user_liked': bool(post['user_liked']),
        'created_at': post['created_at'],
        'comments': [dict(c) for c in comments]
    }), 200

# ============= Like Routes =============

@app.route('/api/posts/<int:post_id>/like', methods=['POST'])
@token_required
def like_post(current_user_id, post_id):
    """Like a post"""
    try:
        db = get_db()
        db.execute('INSERT INTO likes (user_id, post_id) VALUES (?, ?)',
                   (current_user_id, post_id))
        db.commit()
        return jsonify({'message': 'Post liked successfully'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'message': 'Already liked this post'}), 400

@app.route('/api/posts/<int:post_id>/unlike', methods=['DELETE'])
@token_required
def unlike_post(current_user_id, post_id):
    """Unlike a post"""
    db = get_db()
    db.execute('DELETE FROM likes WHERE user_id = ? AND post_id = ?',
               (current_user_id, post_id))
    db.commit()
    return jsonify({'message': 'Post unliked successfully'}), 200

# ============= Comment Routes =============

@app.route('/api/posts/<int:post_id>/comments', methods=['POST'])
@token_required
def add_comment(current_user_id, post_id):
    """Add a comment to a post"""
    data = request.get_json()
    comment_text = data.get('comment_text')
    
    if not comment_text:
        return jsonify({'message': 'Comment text is required'}), 400
    
    db = get_db()
    cursor = db.execute('INSERT INTO comments (user_id, post_id, comment_text) VALUES (?, ?, ?)',
                        (current_user_id, post_id, comment_text))
    db.commit()
    
    return jsonify({
        'message': 'Comment added successfully',
        'comment_id': cursor.lastrowid
    }), 201

# ============= Feed Route =============

@app.route('/api/feed', methods=['GET'])
@token_required
def get_feed(current_user_id):
    """Get feed of posts from followed users"""
    db = get_db()
    
    posts = db.execute('''
        SELECT p.*, u.username,
               (SELECT COUNT(*) FROM likes WHERE post_id = p.id) as like_count,
               (SELECT COUNT(*) FROM likes WHERE post_id = p.id AND user_id = ?) as user_liked,
               (SELECT COUNT(*) FROM comments WHERE post_id = p.id) as comment_count
        FROM posts p
        JOIN users u ON p.user_id = u.id
        WHERE p.user_id IN (
            SELECT followed_id FROM follows WHERE follower_id = ?
        ) OR p.user_id = ?
        ORDER BY p.created_at DESC
    ''', (current_user_id, current_user_id, current_user_id)).fetchall()
    
    return jsonify([{
        'id': post['id'],
        'user_id': post['user_id'],
        'username': post['username'],
        'image_url': post['image_url'],
        'caption': post['caption'],
        'like_count': post['like_count'],
        'user_liked': bool(post['user_liked']),
        'comment_count': post['comment_count'],
        'created_at': post['created_at']
    } for post in posts]), 200

# ============= Profile Routes =============

@app.route('/api/profile/<int:user_id>', methods=['GET'])
@token_required
def get_profile(current_user_id, user_id):
    """Get user profile with stats"""
    db = get_db()
    
    user = db.execute('SELECT id, username, email, created_at FROM users WHERE id = ?', (user_id,)).fetchone()
    
    if not user:
        return jsonify({'message': 'User not found'}), 404
    
    # Get follower and following counts
    follower_count = db.execute('SELECT COUNT(*) as count FROM follows WHERE followed_id = ?', (user_id,)).fetchone()['count']
    following_count = db.execute('SELECT COUNT(*) as count FROM follows WHERE follower_id = ?', (user_id,)).fetchone()['count']
    
    # Check if current user is following this user
    is_following = db.execute('SELECT COUNT(*) as count FROM follows WHERE follower_id = ? AND followed_id = ?',
                              (current_user_id, user_id)).fetchone()['count'] > 0
    
    # Get user's posts
    posts = db.execute('''
        SELECT p.*,
               (SELECT COUNT(*) FROM likes WHERE post_id = p.id) as like_count
        FROM posts p
        WHERE p.user_id = ?
        ORDER BY p.created_at DESC
    ''', (user_id,)).fetchall()
    
    return jsonify({
        'id': user['id'],
        'username': user['username'],
        'email': user['email'],
        'follower_count': follower_count,
        'following_count': following_count,
        'is_following': is_following,
        'is_own_profile': current_user_id == user_id,
        'posts': [dict(p) for p in posts]
    }), 200

@app.route('/api/users/search', methods=['GET'])
@token_required
def search_users(current_user_id):
    """Search for users by username"""
    query = request.args.get('q', '')
    
    if not query:
        return jsonify([]), 200
    
    db = get_db()
    users = db.execute('''
        SELECT u.id, u.username, u.email,
               (SELECT COUNT(*) FROM follows WHERE follower_id = ? AND followed_id = u.id) as is_following
        FROM users u
        WHERE u.username LIKE ? AND u.id != ?
        LIMIT 20
    ''', (current_user_id, f'%{query}%', current_user_id)).fetchall()
    
    return jsonify([{
        'id': u['id'],
        'username': u['username'],
        'email': u['email'],
        'is_following': bool(u['is_following'])
    } for u in users]), 200

# Serve frontend
@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
