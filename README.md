# Instagram Clone - Mini Social Media App

A full-stack Instagram-style application built with Flask (Python) backend and vanilla HTML/CSS/JavaScript frontend.

## Features

### Backend (Flask + SQLite)
- ✅ User authentication (signup/login with JWT tokens)
- ✅ Password hashing for security
- ✅ Follow/unfollow system
- ✅ Create posts with images and captions
- ✅ Like/unlike posts
- ✅ Comment on posts
- ✅ Personalized feed (posts from followed users)
- ✅ User profiles with stats

### Frontend (HTML/CSS/JavaScript)
- ✅ Login & Signup screens
- ✅ Home feed with posts
- ✅ Create post form
- ✅ Profile pages
- ✅ Post detail view with comments
- ✅ Responsive design
- ✅ Dynamic UI updates

## Installation

1. Install Python dependencies:
\`\`\`bash
pip install -r requirements.txt
\`\`\`

2. Run the application:
\`\`\`bash
python app.py
\`\`\`

3. Open your browser and navigate to:
\`\`\`
http://localhost:5000
\`\`\`

## Usage

1. **Sign Up**: Create a new account with username, email, and password
2. **Login**: Use your credentials to log in
3. **Create Posts**: Share images with captions
4. **Interact**: Like, comment, and view posts
5. **Follow Users**: Build your network and see their posts in your feed
6. **View Profiles**: Check out user profiles with their posts and stats

## API Endpoints

### Authentication
- `POST /api/signup` - Create new user
- `POST /api/login` - Login user

### Follow System
- `POST /api/follow/<user_id>` - Follow a user
- `DELETE /api/unfollow/<user_id>` - Unfollow a user

### Posts
- `POST /api/posts` - Create a new post
- `GET /api/posts/<post_id>` - Get post details
- `GET /api/feed` - Get personalized feed

### Likes
- `POST /api/posts/<post_id>/like` - Like a post
- `DELETE /api/posts/<post_id>/unlike` - Unlike a post

### Comments
- `POST /api/posts/<post_id>/comments` - Add a comment

### Profile
- `GET /api/profile/<user_id>` - Get user profile
- `GET /api/users/search?q=<query>` - Search users

## Tech Stack

- **Backend**: Flask, SQLite, JWT, Werkzeug
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Security**: Password hashing, JWT tokens, CORS protection

## Notes

- The database (instagram.db) is created automatically on first run
- Tokens are stored in localStorage and valid for 7 days
- All API routes (except signup/login) require authentication
- Images are stored as URLs (not uploaded files)
