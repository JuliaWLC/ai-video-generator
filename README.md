# 🎬 AI Video Generator

Generate stunning videos from text prompts or images using state-of-the-art AI models.

## Features

- **Text-to-Video**: Generate videos from text descriptions
- **Image-to-Video**: Animate static images into dynamic videos
- **Cloud & Local**: Use Replicate API (cloud) or local GPU with HuggingFace models
- **Modern UI**: Beautiful Streamlit interface
- **Async Processing**: Background job queue with real-time progress tracking
- **Video Gallery**: Browse, preview, and download generated videos

## Supported Models

| Model | Type | Provider | Min VRAM |
|-------|------|----------|----------|
| Stable Video Diffusion (SVD-XT) | Image-to-Video | Cloud & Local | 12GB |
| ModelScope Text2Video | Text-to-Video | Cloud & Local | 8GB |
| AnimateDiff | Text-to-Video | Local only | 8GB |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose (recommended)
- For cloud: [Replicate API token](https://replicate.com/account/api-tokens)
- For local: NVIDIA GPU with 8GB+ VRAM, CUDA 12.1+

### Option 1: Docker (Recommended)

```bash
# 1. Clone and enter directory
cd ai-video-generator

# 2. Copy environment file
cp env.example .env

# 3. Edit .env and add your API token
# REPLICATE_API_TOKEN=r8_your_token_here

# 4. Start all services
docker compose up -d

# 5. Access the application
# UI: http://localhost:8501
# API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Option 2: Local Development (without Docker)

```bash
# 1. Create virtual environment
cd ai-video-generator
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy and configure environment
cp env.example .env
# Edit .env with your settings

# 4. Start Redis (required for job queue)
# Option A: Docker
docker run -d -p 6379:6379 redis:7-alpine

# Option B: Install locally
# brew install redis && redis-server

# 5. Create data directory
mkdir -p data storage/videos

# 6. Start the API server
uvicorn app.main:app --host 0.0.0.0 --port 8000

# 7. In a new terminal, start the Celery worker
celery -A app.tasks.celery_app worker --loglevel=info

# 8. In another terminal, start the UI
cd ui
pip install -r requirements.txt
streamlit run app.py --server.port 8501
```

---

## 📖 Configuration

### Environment Variables

Create a `.env` file from `env.example`:

```env
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=true

# Database (SQLite for development)
DATABASE_URL=sqlite:///./data/ai_video.db

# Redis (for Celery job queue)
REDIS_URL=redis://localhost:6379/0

# Cloud Provider - Replicate API
REPLICATE_API_TOKEN=r8_your_token_here

# Local Provider - HuggingFace (optional)
HUGGINGFACE_TOKEN=hf_your_token_here
LOCAL_MODEL_PATH=./models

# Default Provider: "cloud" or "local"
DEFAULT_PROVIDER=cloud

# Storage
STORAGE_PATH=./storage/videos

# Video Generation Defaults
DEFAULT_VIDEO_DURATION=4
DEFAULT_VIDEO_WIDTH=1024
DEFAULT_VIDEO_HEIGHT=576
DEFAULT_VIDEO_FPS=8
DEFAULT_NUM_FRAMES=25
```

---

## 🎨 Using the UI

### 1. Access the UI

Open http://localhost:8501 in your browser.

### 2. Generate Text-to-Video

1. Click **📝 Text to Video** in the sidebar
2. Enter your prompt (e.g., "A serene sunset over the ocean with gentle waves")
3. Optionally add a negative prompt (what to avoid)
4. Adjust settings:
   - **Duration**: 2-10 seconds
   - **Resolution**: Width × Height
   - **FPS**: Frames per second
   - **Inference Steps**: Higher = better quality, slower
5. Click **🚀 Generate Video**
6. Check **📋 Job Queue** to monitor progress

### 3. Generate Image-to-Video

1. Click **🖼️ Image to Video** in the sidebar
2. Upload an image (PNG, JPG, WebP)
3. Optionally describe the motion you want
4. Adjust motion settings:
   - **Motion Intensity**: 1-255 (higher = more motion)
   - **Noise Augmentation**: Adds variation
5. Click **🚀 Animate Image**

### 4. Monitor Jobs

1. Click **📋 Job Queue** in the sidebar
2. View all jobs with status (pending, processing, completed, failed)
3. Enable **Auto-refresh** to see real-time updates
4. Click **👁️ View Details** on any job for more info

### 5. Browse Videos

1. Click **🎥 Video Gallery** in the sidebar
2. Browse generated videos in grid or list view
3. Click **▶️ Play** to watch a video
4. Click **⬇️ Download** to save locally

---

## 🔌 Using the API

### API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Common Endpoints

#### Check Health
```bash
curl http://localhost:8000/health
```

#### Get Configuration
```bash
curl http://localhost:8000/api/config
```

#### Generate Text-to-Video
```bash
curl -X POST http://localhost:8000/api/generate/text-to-video \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A beautiful sunset over mountains",
    "negative_prompt": "blurry, low quality",
    "provider": "cloud",
    "model": "stable-video-diffusion",
    "duration": 4,
    "width": 1024,
    "height": 576,
    "fps": 8,
    "num_frames": 25
  }'
```

**Response:**
```json
{
  "job_id": "abc123-def456",
  "status": "pending",
  "provider": "cloud",
  "model": "stable-video-diffusion",
  "generation_type": "text-to-video",
  "message": "Job queued for cloud processing"
}
```

#### Generate Image-to-Video
```bash
curl -X POST http://localhost:8000/api/generate/image-to-video \
  -F "image=@/path/to/image.png" \
  -F "prompt=Gentle camera movement" \
  -F "provider=cloud" \
  -F "model=stable-video-diffusion" \
  -F "fps=8" \
  -F "num_frames=25" \
  -F "motion_bucket_id=127"
```

#### Check Job Status
```bash
curl http://localhost:8000/api/jobs/{job_id}
```

**Response:**
```json
{
  "id": "abc123-def456",
  "status": "completed",
  "progress": 100,
  "prompt": "A beautiful sunset over mountains",
  "video_id": "vid-xyz789",
  "created_at": "2024-01-07T12:00:00Z",
  "completed_at": "2024-01-07T12:02:30Z"
}
```

#### List Jobs
```bash
# All jobs
curl http://localhost:8000/api/jobs

# Filter by status
curl "http://localhost:8000/api/jobs?status=completed"

# Pagination
curl "http://localhost:8000/api/jobs?page=1&limit=20"
```

#### Get Video
```bash
# Download video
curl -o video.mp4 http://localhost:8000/api/videos/{video_id}

# Stream video
curl "http://localhost:8000/api/videos/{video_id}?stream=true"

# Get video metadata
curl http://localhost:8000/api/videos/{video_id}/info
```

#### List Videos
```bash
curl http://localhost:8000/api/videos
```

#### Delete Video
```bash
curl -X DELETE http://localhost:8000/api/videos/{video_id}
```

---

## 🖥️ Local GPU Mode

For local generation without cloud API:

### Requirements
- NVIDIA GPU with 8GB+ VRAM
- CUDA 12.1+
- NVIDIA Docker runtime

### Setup

```bash
# 1. Check GPU
nvidia-smi

# 2. Configure for local mode
# Edit .env:
# DEFAULT_PROVIDER=local
# HUGGINGFACE_TOKEN=hf_your_token  (optional, for gated models)

# 3. Pre-download models (one-time, ~10-20GB)
docker compose --profile download up model-downloader

# 4. Start with GPU support
docker compose -f docker-compose.local.yml up -d
```

### Model Management API

```bash
# List local models
curl http://localhost:8000/api/models/local

# Check GPU info
curl http://localhost:8000/api/models/local/device

# Download models
curl -X POST http://localhost:8000/api/models/local/download \
  -H "Content-Type: application/json" \
  -d '{"models": ["stable-video-diffusion"]}'

# Clear GPU memory
curl -X POST http://localhost:8000/api/models/local/clear-cache
```

---

## 📁 Project Structure

```
ai-video-generator/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Settings management
│   ├── database.py          # Database setup
│   ├── models/              # SQLAlchemy models
│   ├── routers/             # API endpoints
│   ├── schemas/             # Pydantic schemas
│   ├── services/            # Business logic
│   └── tasks/               # Celery tasks
├── ui/
│   ├── app.py               # Streamlit main app
│   ├── pages/               # UI pages
│   ├── components/          # Shared components
│   └── utils/               # API client
├── tests/                   # Unit tests
├── storage/                 # Generated videos
├── models/                  # Cached ML models (local mode)
├── data/                    # SQLite database
├── docker-compose.yml       # Cloud mode deployment
├── docker-compose.local.yml # Local GPU deployment
└── requirements.txt         # Python dependencies
```

---

## 🧪 Running Tests

```bash
# Activate virtual environment
source venv/bin/activate

# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=app --cov-report=html
```

---

## 🔧 Troubleshooting

### "Cannot connect to API"
- Ensure the API is running: `curl http://localhost:8000/health`
- Check if port 8000 is available
- Verify Redis is running: `redis-cli ping`

### "Cloud provider not configured"
- Add `REPLICATE_API_TOKEN` to your `.env` file
- Get a token at https://replicate.com/account/api-tokens

### "Job stuck in pending"
- Check if Celery worker is running
- View worker logs: `docker compose logs worker`
- Ensure Redis is accessible

### "No GPU available" (local mode)
- Install NVIDIA drivers and CUDA
- Verify with: `nvidia-smi`
- Install PyTorch with CUDA: `pip install torch --index-url https://download.pytorch.org/whl/cu121`

### Video generation fails
- Check job details for error message
- Ensure storage directory is writable
- For cloud: verify API token is valid
- For local: ensure sufficient GPU memory

### Database errors
- Create data directory: `mkdir -p data`
- Check file permissions
- Delete `data/ai_video.db` to reset (loses all data)

---

## 📝 License

MIT License - feel free to use for any purpose.

---

## 🙏 Acknowledgments

- [Stability AI](https://stability.ai/) - Stable Video Diffusion
- [ModelScope](https://modelscope.cn/) - Text2Video model
- [HuggingFace](https://huggingface.co/) - Diffusers library
- [Replicate](https://replicate.com/) - Cloud API hosting

