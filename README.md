# Social Media App with AI Content Moderation

A real-time social media application with transformer-based comment moderation using Python backend and React frontend.

## Features

- **AI-Powered Content Moderation**: Uses Hugging Face transformers for nuanced vulgarity detection
- **Real-time Comments**: Post and comment with instant feedback
- **Image Uploads**: Share images with posts
- **SQLite Database**: Lightweight local storage
- **Scoring System**: 1-10 vulgarity rating with smart filtering

## Project Structure

```
├── backend/
│   ├── app.py              # Main Flask application
│   ├── database.py         # Database operations
│   └── run.py             # Server runner
├── frontend/              # React application
├── uploads/              # Image storage
├── requirements.txt      # Python dependencies
└── README.md
```

## Setup Instructions

### Backend Setup

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Run the backend server:
```bash
cd backend
python run.py
```

The server will start on `http://localhost:5000`

### Frontend Setup

```bash
cd frontend
npm install
npm start
```

The React app will start on `http://localhost:3000`

## API Endpoints

- `GET /posts` - Get all posts with comments
- `POST /posts` - Create a new post (with optional image)
- `POST /comment` - Add a comment (with moderation)
- `POST /like/<post_id>` - Like a post
- `GET /uploads/<filename>` - Serve uploaded images

## Content Moderation

The app uses a transformer model to analyze comments:

- **Score 8-10**: Comment blocked (too vulgar)
- **Score 5-7**: Comment allowed with warning
- **Score 1-4**: Comment allowed normally

## Technologies Used

- **Backend**: Flask, Transformers, PyTorch, SQLite
- **Frontend**: React, Axios
- **AI Model**: Hugging Face transformer for toxicity detection