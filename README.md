# 🎮 TON Tutorial Quest

> **Remote Game System (RGS)** - Transform learning into an epic adventure!

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![WebSocket](https://img.shields.io/badge/WebSocket-010101?style=for-the-badge&logo=socket.io&logoColor=white)
![gRPC](https://img.shields.io/badge/gRPC-4285F4?style=for-the-badge&logo=google&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

## 🎯 What is This?

An interactive, game-based learning platform for TON developers. Complete quests, earn XP, unlock achievements, and climb the leaderboard while mastering TON blockchain development!

## 📸 Screenshots

### 🎮 Game Dashboard
![Game Dashboard](screenshots/game-dashboard.png)

### 📚 Swagger UI
![Swagger UI](screenshots/swagger-ui.png)

## ✨ Features

### 🎮 Game System (RGS)
- **Quests** - Story-driven learning paths with challenges
- **XP & Levels** - Progress from Apprentice to TON Sage
- **Achievements** - Unlock 10+ achievements for bonus rewards
- **Leaderboard** - Compete with other learners
- **Real-time** - WebSocket updates for live game events
- **Boss Battles** - Epic final challenges

### 📚 Tutorial Generator
- **Swagger UI** - Interactive API documentation
- **gRPC Support** - High-performance programmatic access
- **Template Engine** - Jinja2 templates for customizable output
- **Smart Categorization** - Auto-detects tutorial types
- **Batch Processing** - Generate multiple tutorials in parallel

## 🏆 Progression System

| Level | Title | XP Required |
|-------|-------|-------------|
| 1 | Apprentice | 0 |
| 2 | Initiate | 100 |
| 3 | Developer | 250 |
| 4 | Architect | 500 |
| 5 | Expert | 1,000 |
| 6 | Master | 2,000 |
| 7 | Grandmaster | 4,000 |
| 8 | Legend | 8,000 |
| 9 | Mythic | 15,000 |
| 10 | TON Sage | 30,000 |

## 🎖️ Achievements

| Achievement | Description | XP Bonus |
|-------------|-------------|----------|
| 🎯 First Steps | Complete your first quest | +100 |
| ⚡ Speed Demon | Complete a quest in under 5 minutes | +250 |
| 💎 Perfectionist | Complete a quest without mistakes | +300 |
| 🔥 On Fire | 3-day learning streak | +200 |
| 👑 Boss Slayer | Defeat a boss challenge | +500 |
| 🏆 TON Master | Reach level 10 | +1000 |

## 🏁 Quick Start

### 1. Clone and Setup

```bash
cd tutorial-generator

# Copy your plan file
cp ../tonplan.txt input/tonplan.txt
```

### 2. Build and Run

```bash
# Build the Docker image
make build

# Start the services
make up
```

### 3. Play the Game!

```bash
make game
```

### 4. Access Points

| Service | URL | Description |
|---------|-----|-------------|
| **🎮 Game** | http://localhost:3000/game | Interactive tutorial quest |
| **📚 Swagger UI** | http://localhost:3000/docs | API documentation |
| **📖 ReDoc** | http://localhost:3000/redoc | Alternative docs |
| **🔌 gRPC** | localhost:50051 | gRPC endpoint |

## 🎮 Game API Usage

### Player Management

```bash
# Create a player
curl -X POST http://localhost:3000/game/players \
  -H "Content-Type: application/json" \
  -d '{"username": "ton_dev", "avatar": "🧙"}'

# Get player profile
curl http://localhost:3000/game/players/{player_id}

# Get available quests
curl http://localhost:3000/game/players/{player_id}/quests

# Start a quest
curl -X POST http://localhost:3000/game/players/{player_id}/quests/quest_001/start

# Submit quest step answer
curl -X POST http://localhost:3000/game/players/{player_id}/quests/quest_001/submit \
  -H "Content-Type: application/json" \
  -d '{"step_id": "step_1", "answer": "tutorial,conceptual,how-to,reference"}'

# Get leaderboard
curl http://localhost:3000/game/leaderboard

# List achievements
curl http://localhost:3000/game/achievements
```

### WebSocket Real-time Events

```javascript
// Connect to game events
const ws = new WebSocket('ws://localhost:3000/game/ws/{player_id}');

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    switch(data.type) {
        case 'achievement_unlocked':
            console.log('🎖️ Achievement:', data.data.name);
            break;
        case 'level_up':
            console.log('⬆️ Level up! Now:', data.data.title);
            break;
        case 'xp_gained':
            console.log('+' + data.data.amount + ' XP');
            break;
    }
};
```

## 📖 Tutorial API Usage

### REST API (FastAPI)

#### List All Topics

```bash
curl http://localhost:3000/topics
```

#### Filter Topics by Category

```bash
curl "http://localhost:3000/topics?category=tutorial"
```

#### Generate a Single Tutorial

```bash
curl -X POST http://localhost:3000/generate/topic-001
```

#### Generate All Tutorials

```bash
curl -X POST http://localhost:3000/generate \
  -H "Content-Type: application/json" \
  -d '{"categories": ["tutorial", "how-to"]}'
```

#### Download Generated Tutorial

```bash
curl http://localhost:3000/tutorials/topic-001/download -o tutorial.md
```

### gRPC Usage

Using `grpcurl`:

```bash
# List available services
grpcurl -plaintext localhost:50051 list

# Get all topics
grpcurl -plaintext localhost:50051 tutorial.TutorialService/ListTopics

# Generate a tutorial
grpcurl -plaintext -d '{"topic_id": "topic-001"}' \
  localhost:50051 tutorial.TutorialService/GenerateTutorial

# Stream batch generation
grpcurl -plaintext -d '{"categories": ["tutorial"]}' \
  localhost:50051 tutorial.TutorialService/GenerateBatch
```

### CLI Usage

```bash
# Generate all tutorials
make generate

# Analyze the plan
make analyze

# Or run directly
docker-compose run --rm cli generate --plan /app/input/tonplan.txt
```

## 🏗️ Project Structure

```
tutorial-generator/
├── app/
│   ├── main.py           # CLI application
│   ├── api.py            # FastAPI application (main)
│   ├── game_api.py       # 🎮 Game API with WebSocket
│   ├── game_engine.py    # 🎮 Remote Game System (RGS)
│   ├── grpc_server.py    # gRPC server
│   ├── startup.py        # Multi-service launcher
│   └── templates/        # Jinja2 templates
│       ├── tutorial.md.j2
│       ├── how-to.md.j2
│       ├── conceptual.md.j2
│       └── reference.md.j2
├── proto/
│   └── tutorial.proto    # gRPC service definition
├── input/
│   └── tonplan.txt       # Your documentation plan
├── output/               # Generated tutorials
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── Makefile
```

## 🎨 Customizing Templates

Templates are located in `app/templates/`. Each category has its own template:

- `tutorial.md.j2` - Step-by-step tutorials
- `how-to.md.j2` - Task-oriented guides
- `conceptual.md.j2` - Explanatory overviews
- `reference.md.j2` - Technical references

### Template Variables

| Variable | Description |
|----------|-------------|
| `topic.id` | Unique topic identifier |
| `topic.title` | Topic title |
| `topic.description` | Full description |
| `topic.category` | Category type |
| `topic.difficulty` | Difficulty level |
| `topic.tags` | Related tags |
| `topic.prerequisites` | Required prerequisites |
| `topic.estimated_time` | Estimated completion time |
| `generated_at` | Generation timestamp |
| `sections` | Auto-generated sections |

## 🔧 Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PLAN_PATH` | `/app/input/tonplan.txt` | Path to documentation plan |
| `OUTPUT_DIR` | `/app/output` | Output directory |
| `GRPC_PORT` | `50051` | gRPC server port |
| `LOG_LEVEL` | `info` | Logging level |
| `DEV_MODE` | `false` | Enable hot reload |

## 🧪 Development

### Run in Development Mode

```bash
# Start with hot reload
docker-compose up api grpc
```

### Access gRPC UI

```bash
make grpc-ui
# Open http://localhost:8080
```

### Regenerate Protobuf Files

```bash
make proto
```

## 📊 API Endpoints Reference

### Topics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/topics` | List all topics |
| GET | `/topics/{id}` | Get specific topic |
| POST | `/topics` | Create custom topic |

### Generation

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/generate/{id}` | Generate single tutorial |
| POST | `/generate` | Batch generate tutorials |
| GET | `/generate/status/{job_id}` | Check batch status |

### Tutorials

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/tutorials` | List generated tutorials |
| GET | `/tutorials/{id}` | Get tutorial content |
| GET | `/tutorials/{id}/download` | Download as file |

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/stats` | Generation statistics |
| POST | `/plan/reload` | Reload plan file |
| GET | `/plan/export` | Export topics as JSON |

## 📜 License

MIT License - See [LICENSE](LICENSE) for details.

---

Built with ❤️ for the TON Developer Community

