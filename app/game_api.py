#!/usr/bin/env python3
"""
TON Tutorial Game API - Interactive Game Endpoints with WebSocket
"""

import asyncio
import json
from datetime import datetime
from typing import List, Optional, Dict
from dataclasses import asdict

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from game_engine import (
    RemoteGameSystem, game, Player, Quest, Achievement,
    QuestType, QuestStatus, DifficultyLevel, ACHIEVEMENTS, TITLES
)

# =============================================================================
# Pydantic Models
# =============================================================================

class CreatePlayerRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=20)
    avatar: str = Field(default="🧑‍💻")

class PlayerResponse(BaseModel):
    id: str
    username: str
    avatar: str
    xp: int
    level: int
    title: str
    achievements: List[str]
    completed_quests: List[str]
    active_quest: Optional[str]
    stats: dict

class QuestResponse(BaseModel):
    id: str
    title: str
    description: str
    type: str
    difficulty: int
    xp_reward: int
    status: str
    category: str
    steps_count: int
    current_step: int
    time_limit_seconds: Optional[int]
    prerequisites: List[str]

class StepSubmitRequest(BaseModel):
    step_id: str
    answer: Optional[str] = None

class LeaderboardEntryResponse(BaseModel):
    rank: int
    player_id: str
    username: str
    avatar: str
    level: int
    xp: int
    quests_completed: int

# =============================================================================
# Game API Application
# =============================================================================

game_app = FastAPI(
    title="🎮 TON Tutorial Game",
    description="""
## Remote Game System (RGS) for Interactive Learning

Transform your TON learning journey into an epic adventure!

### 🎯 Game Features

- **Quests**: Complete learning quests to earn XP
- **Levels**: Progress through 10 levels from Apprentice to TON Sage
- **Achievements**: Unlock special achievements for bonus XP
- **Leaderboard**: Compete with other learners
- **Real-time**: WebSocket updates for live game events

### 🏆 Quest Types

| Type | Description |
|------|-------------|
| 📚 Tutorial | Step-by-step learning paths |
| ⚔️ Challenge | Timed coding challenges |
| 👑 Boss | Epic final challenges |
| 📅 Daily | Daily quick tasks |

### 🎖️ Progression

| Level | Title | XP Required |
|-------|-------|-------------|
| 1 | Apprentice | 0 |
| 2 | Initiate | 100 |
| 3 | Developer | 250 |
| 4 | Architect | 500 |
| 5 | Expert | 1000 |
| 6 | Master | 2000 |
| 7 | Grandmaster | 4000 |
| 8 | Legend | 8000 |
| 9 | Mythic | 15000 |
| 10 | TON Sage | 30000 |

### 🔌 WebSocket

Connect to `/ws/{player_id}` for real-time game events.

Built with ❤️ for TON Developers
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

game_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, player_id: str):
        await websocket.accept()
        if player_id not in self.active_connections:
            self.active_connections[player_id] = []
        self.active_connections[player_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket, player_id: str):
        if player_id in self.active_connections:
            self.active_connections[player_id].remove(websocket)
    
    async def send_personal(self, message: dict, player_id: str):
        if player_id in self.active_connections:
            for connection in self.active_connections[player_id]:
                try:
                    await connection.send_json(message)
                except:
                    pass
    
    async def broadcast(self, message: dict):
        for connections in self.active_connections.values():
            for connection in connections:
                try:
                    await connection.send_json(message)
                except:
                    pass

manager = ConnectionManager()

# =============================================================================
# Game Landing Page
# =============================================================================

@game_app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def game_home():
    """Interactive game landing page."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>TON Tutorial Quest</title>
        <link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&family=Orbitron:wght@400;700;900&display=swap" rel="stylesheet">
        <style>
            :root {
                --neon-blue: #00f3ff;
                --neon-pink: #ff00ff;
                --neon-green: #00ff88;
                --dark-bg: #0a0a1a;
                --card-bg: #12122a;
            }
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: 'Orbitron', sans-serif;
                background: var(--dark-bg);
                min-height: 100vh;
                color: #fff;
                overflow-x: hidden;
            }
            .stars {
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                pointer-events: none;
                background: 
                    radial-gradient(2px 2px at 20px 30px, #fff, transparent),
                    radial-gradient(2px 2px at 40px 70px, rgba(255,255,255,0.8), transparent),
                    radial-gradient(1px 1px at 90px 40px, #fff, transparent),
                    radial-gradient(2px 2px at 160px 120px, rgba(255,255,255,0.9), transparent);
                background-repeat: repeat;
                background-size: 200px 200px;
                animation: twinkle 5s infinite;
            }
            @keyframes twinkle {
                0%, 100% { opacity: 1; }
                50% { opacity: 0.5; }
            }
            .container {
                position: relative;
                z-index: 1;
                max-width: 1200px;
                margin: 0 auto;
                padding: 2rem;
            }
            header {
                text-align: center;
                padding: 3rem 0;
            }
            .logo {
                font-size: 5rem;
                animation: float 3s ease-in-out infinite;
                filter: drop-shadow(0 0 20px var(--neon-blue));
            }
            @keyframes float {
                0%, 100% { transform: translateY(0); }
                50% { transform: translateY(-15px); }
            }
            h1 {
                font-family: 'Press Start 2P', cursive;
                font-size: 2rem;
                margin: 1rem 0;
                background: linear-gradient(90deg, var(--neon-blue), var(--neon-pink));
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                text-shadow: 0 0 30px rgba(0,243,255,0.5);
            }
            .subtitle {
                color: var(--neon-green);
                font-size: 1rem;
                letter-spacing: 3px;
            }
            .game-card {
                background: var(--card-bg);
                border: 2px solid var(--neon-blue);
                border-radius: 15px;
                padding: 2rem;
                margin: 2rem 0;
                box-shadow: 0 0 30px rgba(0,243,255,0.2);
            }
            .stats-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                gap: 1.5rem;
                margin: 2rem 0;
            }
            .stat-box {
                background: rgba(0,243,255,0.1);
                border: 1px solid var(--neon-blue);
                border-radius: 10px;
                padding: 1.5rem;
                text-align: center;
            }
            .stat-value {
                font-size: 2.5rem;
                font-weight: 900;
                color: var(--neon-blue);
            }
            .stat-label {
                font-size: 0.7rem;
                color: #888;
                margin-top: 0.5rem;
                letter-spacing: 2px;
            }
            .btn {
                display: inline-block;
                padding: 1rem 2.5rem;
                font-family: 'Orbitron', sans-serif;
                font-weight: 700;
                text-decoration: none;
                border-radius: 50px;
                margin: 0.5rem;
                transition: all 0.3s;
                cursor: pointer;
                border: none;
                font-size: 1rem;
            }
            .btn-primary {
                background: linear-gradient(90deg, var(--neon-blue), var(--neon-pink));
                color: #000;
                box-shadow: 0 0 20px rgba(0,243,255,0.5);
            }
            .btn-primary:hover {
                transform: scale(1.05);
                box-shadow: 0 0 40px rgba(0,243,255,0.8);
            }
            .btn-secondary {
                background: transparent;
                color: var(--neon-green);
                border: 2px solid var(--neon-green);
            }
            .btn-secondary:hover {
                background: var(--neon-green);
                color: #000;
            }
            .quest-list {
                margin: 2rem 0;
            }
            .quest-item {
                background: rgba(255,255,255,0.05);
                border-left: 4px solid var(--neon-pink);
                padding: 1rem 1.5rem;
                margin: 1rem 0;
                border-radius: 0 10px 10px 0;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            .quest-title {
                font-weight: 700;
            }
            .quest-xp {
                color: var(--neon-green);
                font-family: 'Press Start 2P', cursive;
                font-size: 0.8rem;
            }
            .difficulty {
                color: #ff0;
            }
            .leaderboard {
                margin: 2rem 0;
            }
            .leader-row {
                display: flex;
                align-items: center;
                padding: 1rem;
                background: rgba(255,255,255,0.05);
                margin: 0.5rem 0;
                border-radius: 10px;
            }
            .rank {
                font-size: 1.5rem;
                font-weight: 900;
                width: 50px;
                color: var(--neon-pink);
            }
            .rank-1 { color: gold; }
            .rank-2 { color: silver; }
            .rank-3 { color: #cd7f32; }
            .leader-info {
                flex: 1;
                margin-left: 1rem;
            }
            .leader-name {
                font-weight: 700;
            }
            .leader-xp {
                font-size: 0.8rem;
                color: var(--neon-green);
            }
            #player-section {
                display: none;
            }
            input[type="text"] {
                background: rgba(255,255,255,0.1);
                border: 2px solid var(--neon-blue);
                border-radius: 10px;
                padding: 1rem 1.5rem;
                color: #fff;
                font-family: 'Orbitron', sans-serif;
                font-size: 1rem;
                width: 100%;
                max-width: 300px;
                margin: 0.5rem;
            }
            input::placeholder {
                color: #666;
            }
            .avatar-select {
                display: flex;
                gap: 1rem;
                justify-content: center;
                margin: 1rem 0;
            }
            .avatar-option {
                font-size: 2rem;
                cursor: pointer;
                padding: 0.5rem;
                border-radius: 50%;
                border: 2px solid transparent;
                transition: all 0.2s;
            }
            .avatar-option:hover, .avatar-option.selected {
                border-color: var(--neon-blue);
                box-shadow: 0 0 15px var(--neon-blue);
            }
            .player-hud {
                position: fixed;
                top: 1rem;
                right: 1rem;
                background: var(--card-bg);
                border: 2px solid var(--neon-green);
                border-radius: 15px;
                padding: 1rem 1.5rem;
                z-index: 100;
            }
            .xp-bar {
                height: 10px;
                background: rgba(255,255,255,0.1);
                border-radius: 5px;
                overflow: hidden;
                margin-top: 0.5rem;
            }
            .xp-fill {
                height: 100%;
                background: linear-gradient(90deg, var(--neon-green), var(--neon-blue));
                border-radius: 5px;
                transition: width 0.5s;
            }
            .notification {
                position: fixed;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                background: var(--card-bg);
                border: 3px solid var(--neon-green);
                border-radius: 20px;
                padding: 2rem 3rem;
                text-align: center;
                z-index: 200;
                display: none;
                animation: pop 0.3s ease-out;
            }
            @keyframes pop {
                0% { transform: translate(-50%, -50%) scale(0); }
                100% { transform: translate(-50%, -50%) scale(1); }
            }
            .achievement-icon {
                font-size: 4rem;
                margin-bottom: 1rem;
            }
        </style>
    </head>
    <body>
        <div class="stars"></div>
        
        <div class="container">
            <header>
                <div class="logo">🎮</div>
                <h1>TON TUTORIAL QUEST</h1>
                <p class="subtitle">LEVEL UP YOUR BLOCKCHAIN SKILLS</p>
            </header>
            
            <!-- Login Section -->
            <div id="login-section" class="game-card">
                <h2 style="text-align: center; margin-bottom: 2rem;">⚡ START YOUR JOURNEY</h2>
                <div style="text-align: center;">
                    <input type="text" id="username" placeholder="Enter your name" maxlength="20">
                    <div class="avatar-select">
                        <span class="avatar-option selected" data-avatar="🧑‍💻">🧑‍💻</span>
                        <span class="avatar-option" data-avatar="👨‍🚀">👨‍🚀</span>
                        <span class="avatar-option" data-avatar="🦸">🦸</span>
                        <span class="avatar-option" data-avatar="🧙">🧙</span>
                        <span class="avatar-option" data-avatar="🤖">🤖</span>
                        <span class="avatar-option" data-avatar="👾">👾</span>
                    </div>
                    <button class="btn btn-primary" onclick="createPlayer()">🚀 BEGIN QUEST</button>
                </div>
            </div>
            
            <!-- Player Section (hidden until logged in) -->
            <div id="player-section">
                <div class="player-hud">
                    <div id="hud-avatar" style="font-size: 1.5rem; display: inline;">🧑‍💻</div>
                    <span id="hud-name">Player</span>
                    <div>LVL <span id="hud-level">1</span> • <span id="hud-xp">0</span> XP</div>
                    <div class="xp-bar">
                        <div class="xp-fill" id="xp-fill" style="width: 0%"></div>
                    </div>
                </div>
                
                <div class="stats-grid">
                    <div class="stat-box">
                        <div class="stat-value" id="stat-level">1</div>
                        <div class="stat-label">LEVEL</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value" id="stat-xp">0</div>
                        <div class="stat-label">TOTAL XP</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value" id="stat-quests">0</div>
                        <div class="stat-label">QUESTS DONE</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-value" id="stat-achievements">0</div>
                        <div class="stat-label">ACHIEVEMENTS</div>
                    </div>
                </div>
                
                <div class="game-card">
                    <h2>📋 AVAILABLE QUESTS</h2>
                    <div class="quest-list" id="quest-list">
                        <!-- Quests loaded dynamically -->
                    </div>
                </div>
                
                <div class="game-card">
                    <h2>🏆 LEADERBOARD</h2>
                    <div class="leaderboard" id="leaderboard">
                        <!-- Leaderboard loaded dynamically -->
                    </div>
                </div>
                
                <div style="text-align: center; margin: 2rem 0;">
                    <a href="/docs" class="btn btn-secondary">📚 API DOCS</a>
                    <a href="/game/achievements" class="btn btn-secondary">🎖️ ACHIEVEMENTS</a>
                </div>
            </div>
        </div>
        
        <div class="notification" id="notification">
            <div class="achievement-icon" id="notif-icon">🏆</div>
            <h2 id="notif-title">Achievement Unlocked!</h2>
            <p id="notif-text">First Steps</p>
        </div>
        
        <script>
            let player = null;
            let ws = null;
            let selectedAvatar = '🧑‍💻';
            
            // Avatar selection
            document.querySelectorAll('.avatar-option').forEach(el => {
                el.addEventListener('click', () => {
                    document.querySelectorAll('.avatar-option').forEach(a => a.classList.remove('selected'));
                    el.classList.add('selected');
                    selectedAvatar = el.dataset.avatar;
                });
            });
            
            async function createPlayer() {
                const username = document.getElementById('username').value.trim();
                if (!username) {
                    alert('Please enter a username!');
                    return;
                }
                
                const res = await fetch('/game/players', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, avatar: selectedAvatar })
                });
                
                player = await res.json();
                localStorage.setItem('player_id', player.id);
                
                initGame();
            }
            
            async function initGame() {
                document.getElementById('login-section').style.display = 'none';
                document.getElementById('player-section').style.display = 'block';
                
                updatePlayerUI();
                loadQuests();
                loadLeaderboard();
                connectWebSocket();
            }
            
            function updatePlayerUI() {
                document.getElementById('hud-avatar').textContent = player.avatar;
                document.getElementById('hud-name').textContent = player.username;
                document.getElementById('hud-level').textContent = player.level;
                document.getElementById('hud-xp').textContent = player.xp;
                
                document.getElementById('stat-level').textContent = player.level;
                document.getElementById('stat-xp').textContent = player.xp;
                document.getElementById('stat-quests').textContent = player.stats?.quests_completed || 0;
                document.getElementById('stat-achievements').textContent = player.achievements?.length || 0;
                
                // XP bar
                const xpLevels = [0, 100, 250, 500, 1000, 2000, 4000, 8000, 15000, 30000, 50000];
                const currentLevelXP = xpLevels[player.level - 1] || 0;
                const nextLevelXP = xpLevels[player.level] || xpLevels[xpLevels.length - 1];
                const progress = ((player.xp - currentLevelXP) / (nextLevelXP - currentLevelXP)) * 100;
                document.getElementById('xp-fill').style.width = Math.min(100, progress) + '%';
            }
            
            async function loadQuests() {
                const res = await fetch(`/game/players/${player.id}/quests`);
                const quests = await res.json();
                
                const container = document.getElementById('quest-list');
                container.innerHTML = quests.map(q => `
                    <div class="quest-item" onclick="startQuest('${q.id}')">
                        <div>
                            <div class="quest-title">${getQuestIcon(q.type)} ${q.title}</div>
                            <div style="font-size: 0.8rem; color: #888;">
                                ${q.status === 'locked' ? '🔒 Locked' : getDifficulty(q.difficulty)}
                            </div>
                        </div>
                        <div class="quest-xp">+${q.xp_reward} XP</div>
                    </div>
                `).join('');
            }
            
            function getQuestIcon(type) {
                const icons = {
                    'tutorial': '📚',
                    'challenge': '⚔️',
                    'boss': '👑',
                    'daily': '📅'
                };
                return icons[type] || '📋';
            }
            
            function getDifficulty(level) {
                return '<span class="difficulty">' + '⭐'.repeat(level) + '</span>';
            }
            
            async function loadLeaderboard() {
                const res = await fetch('/game/leaderboard');
                const leaders = await res.json();
                
                const container = document.getElementById('leaderboard');
                container.innerHTML = leaders.map((l, i) => `
                    <div class="leader-row">
                        <div class="rank rank-${l.rank}">#${l.rank}</div>
                        <div style="font-size: 1.5rem;">${l.avatar}</div>
                        <div class="leader-info">
                            <div class="leader-name">${l.username}</div>
                            <div class="leader-xp">Level ${l.level} • ${l.xp} XP • ${l.quests_completed} quests</div>
                        </div>
                    </div>
                `).join('');
            }
            
            async function startQuest(questId) {
                const res = await fetch(`/game/players/${player.id}/quests/${questId}/start`, {
                    method: 'POST'
                });
                const result = await res.json();
                
                if (result.error) {
                    alert(result.error);
                    return;
                }
                
                // Redirect to quest page
                window.location.href = `/game/play/${player.id}/${questId}`;
            }
            
            function connectWebSocket() {
                ws = new WebSocket(`ws://${window.location.host}/game/ws/${player.id}`);
                
                ws.onmessage = (event) => {
                    const data = JSON.parse(event.data);
                    handleGameEvent(data);
                };
                
                ws.onclose = () => {
                    setTimeout(connectWebSocket, 3000);
                };
            }
            
            function handleGameEvent(event) {
                console.log('Game event:', event);
                
                if (event.type === 'achievement_unlocked') {
                    showNotification(event.data.icon, 'Achievement Unlocked!', event.data.name);
                    player.achievements.push(event.data.id);
                    updatePlayerUI();
                } else if (event.type === 'level_up') {
                    showNotification('⬆️', 'Level Up!', `You are now ${event.data.title}`);
                    player.level = event.data.new_level;
                    updatePlayerUI();
                } else if (event.type === 'xp_gained') {
                    player.xp = event.data.total_xp;
                    updatePlayerUI();
                }
            }
            
            function showNotification(icon, title, text) {
                const notif = document.getElementById('notification');
                document.getElementById('notif-icon').textContent = icon;
                document.getElementById('notif-title').textContent = title;
                document.getElementById('notif-text').textContent = text;
                notif.style.display = 'block';
                
                setTimeout(() => {
                    notif.style.display = 'none';
                }, 3000);
            }
            
            // Check for existing player
            const savedPlayerId = localStorage.getItem('player_id');
            if (savedPlayerId) {
                fetch(`/game/players/${savedPlayerId}`)
                    .then(res => res.json())
                    .then(data => {
                        if (data.id) {
                            player = data;
                            initGame();
                        }
                    })
                    .catch(() => {});
            }
        </script>
    </body>
    </html>
    """

# =============================================================================
# Quest Gameplay Page
# =============================================================================

@game_app.get("/play/{player_id}/{quest_id}", response_class=HTMLResponse)
async def quest_play_page(player_id: str, quest_id: str):
    """Interactive quest gameplay page."""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Quest Active - TON Tutorial Game</title>
        <link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&family=Orbitron:wght@400;700;900&family=JetBrains+Mono&display=swap" rel="stylesheet">
        <style>
            :root {{
                --neon-blue: #00f3ff;
                --neon-pink: #ff00ff;
                --neon-green: #00ff88;
                --neon-yellow: #ffff00;
                --dark-bg: #0a0a1a;
                --card-bg: #12122a;
            }}
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                font-family: 'Orbitron', sans-serif;
                background: var(--dark-bg);
                min-height: 100vh;
                color: #fff;
            }}
            .quest-header {{
                background: linear-gradient(180deg, var(--card-bg), transparent);
                padding: 1.5rem 2rem;
                display: flex;
                justify-content: space-between;
                align-items: center;
                border-bottom: 2px solid var(--neon-blue);
            }}
            .quest-title {{
                font-size: 1.5rem;
                color: var(--neon-blue);
            }}
            .timer {{
                font-family: 'Press Start 2P', cursive;
                font-size: 1.2rem;
                color: var(--neon-yellow);
            }}
            .progress-bar {{
                height: 5px;
                background: rgba(255,255,255,0.1);
            }}
            .progress-fill {{
                height: 100%;
                background: linear-gradient(90deg, var(--neon-green), var(--neon-blue));
                transition: width 0.5s;
            }}
            .container {{
                max-width: 900px;
                margin: 0 auto;
                padding: 2rem;
            }}
            .step-card {{
                background: var(--card-bg);
                border: 2px solid var(--neon-pink);
                border-radius: 20px;
                padding: 2rem;
                margin: 2rem 0;
            }}
            .step-number {{
                font-family: 'Press Start 2P', cursive;
                color: var(--neon-pink);
                font-size: 0.8rem;
                margin-bottom: 1rem;
            }}
            .step-title {{
                font-size: 1.5rem;
                margin-bottom: 1rem;
            }}
            .step-description {{
                color: #aaa;
                line-height: 1.8;
                margin-bottom: 2rem;
            }}
            .code-challenge {{
                background: #1a1a2e;
                border: 1px solid var(--neon-blue);
                border-radius: 10px;
                padding: 1.5rem;
                margin: 1.5rem 0;
            }}
            .code-challenge pre {{
                font-family: 'JetBrains Mono', monospace;
                font-size: 0.9rem;
                color: var(--neon-green);
                white-space: pre-wrap;
            }}
            textarea {{
                width: 100%;
                min-height: 150px;
                background: #1a1a2e;
                border: 2px solid var(--neon-blue);
                border-radius: 10px;
                padding: 1rem;
                color: #fff;
                font-family: 'JetBrains Mono', monospace;
                font-size: 1rem;
                resize: vertical;
            }}
            textarea:focus {{
                outline: none;
                border-color: var(--neon-green);
                box-shadow: 0 0 20px rgba(0,255,136,0.3);
            }}
            .btn {{
                display: inline-block;
                padding: 1rem 2.5rem;
                font-family: 'Orbitron', sans-serif;
                font-weight: 700;
                text-decoration: none;
                border-radius: 50px;
                margin: 0.5rem;
                cursor: pointer;
                border: none;
                font-size: 1rem;
                transition: all 0.3s;
            }}
            .btn-submit {{
                background: linear-gradient(90deg, var(--neon-green), var(--neon-blue));
                color: #000;
            }}
            .btn-submit:hover {{
                transform: scale(1.05);
                box-shadow: 0 0 30px rgba(0,255,136,0.5);
            }}
            .btn-hint {{
                background: transparent;
                color: var(--neon-yellow);
                border: 2px solid var(--neon-yellow);
            }}
            .btn-abandon {{
                background: transparent;
                color: #ff4444;
                border: 2px solid #ff4444;
            }}
            .hint-box {{
                background: rgba(255,255,0,0.1);
                border: 1px solid var(--neon-yellow);
                border-radius: 10px;
                padding: 1rem;
                margin: 1rem 0;
                display: none;
            }}
            .feedback {{
                padding: 1.5rem;
                border-radius: 10px;
                margin: 1rem 0;
                text-align: center;
                font-weight: 700;
                display: none;
            }}
            .feedback.success {{
                background: rgba(0,255,136,0.2);
                border: 2px solid var(--neon-green);
                color: var(--neon-green);
            }}
            .feedback.error {{
                background: rgba(255,0,0,0.2);
                border: 2px solid #ff4444;
                color: #ff4444;
            }}
            .xp-popup {{
                position: fixed;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                background: var(--card-bg);
                border: 3px solid var(--neon-green);
                border-radius: 20px;
                padding: 3rem;
                text-align: center;
                z-index: 100;
                display: none;
            }}
            .xp-amount {{
                font-size: 3rem;
                color: var(--neon-green);
                font-family: 'Press Start 2P', cursive;
            }}
            .actions {{
                display: flex;
                gap: 1rem;
                justify-content: center;
                margin-top: 2rem;
            }}
        </style>
    </head>
    <body>
        <div class="quest-header">
            <div class="quest-title" id="quest-title">Loading...</div>
            <div class="timer" id="timer">--:--</div>
        </div>
        <div class="progress-bar">
            <div class="progress-fill" id="progress-fill" style="width: 0%"></div>
        </div>
        
        <div class="container">
            <div class="step-card" id="step-card">
                <div class="step-number" id="step-number">STEP 1</div>
                <h2 class="step-title" id="step-title">Loading...</h2>
                <p class="step-description" id="step-description">Loading step details...</p>
                
                <div class="code-challenge" id="code-challenge" style="display: none;">
                    <pre id="challenge-code"></pre>
                </div>
                
                <textarea id="answer" placeholder="Enter your answer here..."></textarea>
                
                <div class="hint-box" id="hint-box">
                    💡 <span id="hint-text"></span>
                </div>
                
                <div class="feedback" id="feedback"></div>
                
                <div class="actions">
                    <button class="btn btn-hint" onclick="showHint()">💡 HINT</button>
                    <button class="btn btn-submit" onclick="submitAnswer()">✓ SUBMIT</button>
                    <button class="btn btn-abandon" onclick="abandonQuest()">✕ ABANDON</button>
                </div>
            </div>
        </div>
        
        <div class="xp-popup" id="xp-popup">
            <div style="font-size: 4rem; margin-bottom: 1rem;">🎉</div>
            <h2>Quest Complete!</h2>
            <div class="xp-amount" id="xp-earned">+0 XP</div>
            <p id="completion-message"></p>
            <button class="btn btn-submit" onclick="window.location.href='/game'" style="margin-top: 2rem;">
                CONTINUE
            </button>
        </div>
        
        <script>
            const playerId = '{player_id}';
            const questId = '{quest_id}';
            let quest = null;
            let currentStep = null;
            let timeRemaining = null;
            let timerInterval = null;
            
            async function loadQuest() {{
                // Start the quest
                const startRes = await fetch(`/game/players/${{playerId}}/quests/${{questId}}/start`, {{
                    method: 'POST'
                }});
                const startData = await startRes.json();
                
                if (startData.error) {{
                    alert(startData.error);
                    window.location.href = '/game';
                    return;
                }}
                
                quest = startData.quest;
                currentStep = startData.current_step;
                
                document.getElementById('quest-title').textContent = quest.title;
                
                if (quest.time_limit_seconds) {{
                    timeRemaining = quest.time_limit_seconds;
                    startTimer();
                }}
                
                renderStep();
            }}
            
            function renderStep() {{
                const stepIndex = quest.current_step;
                const totalSteps = quest.steps.length;
                
                document.getElementById('step-number').textContent = `STEP ${{stepIndex + 1}} OF ${{totalSteps}}`;
                document.getElementById('step-title').textContent = currentStep.title;
                document.getElementById('step-description').textContent = currentStep.description;
                
                const progress = ((stepIndex) / totalSteps) * 100;
                document.getElementById('progress-fill').style.width = progress + '%';
                
                if (currentStep.code_challenge) {{
                    document.getElementById('code-challenge').style.display = 'block';
                    document.getElementById('challenge-code').textContent = currentStep.code_challenge;
                }} else {{
                    document.getElementById('code-challenge').style.display = 'none';
                }}
                
                document.getElementById('answer').value = '';
                document.getElementById('feedback').style.display = 'none';
                document.getElementById('hint-box').style.display = 'none';
            }}
            
            function startTimer() {{
                timerInterval = setInterval(() => {{
                    timeRemaining--;
                    const mins = Math.floor(timeRemaining / 60);
                    const secs = timeRemaining % 60;
                    document.getElementById('timer').textContent = 
                        `${{mins.toString().padStart(2, '0')}}:${{secs.toString().padStart(2, '0')}}`;
                    
                    if (timeRemaining <= 0) {{
                        clearInterval(timerInterval);
                        alert('Time is up! Quest failed.');
                        window.location.href = '/game';
                    }}
                }}, 1000);
            }}
            
            async function submitAnswer() {{
                const answer = document.getElementById('answer').value;
                
                const res = await fetch(`/game/players/${{playerId}}/quests/${{questId}}/submit`, {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{
                        step_id: currentStep.id,
                        answer: answer
                    }})
                }});
                
                const result = await res.json();
                const feedback = document.getElementById('feedback');
                
                if (result.completed) {{
                    // Quest complete!
                    if (timerInterval) clearInterval(timerInterval);
                    document.getElementById('xp-earned').textContent = `+${{result.xp_earned}} XP`;
                    document.getElementById('completion-message').textContent = result.duration_formatted;
                    document.getElementById('xp-popup').style.display = 'block';
                }} else if (result.correct) {{
                    feedback.textContent = result.message;
                    feedback.className = 'feedback success';
                    feedback.style.display = 'block';
                    
                    // Load next step
                    currentStep = result.next_step;
                    quest.current_step++;
                    
                    setTimeout(renderStep, 1500);
                }} else {{
                    feedback.textContent = result.message;
                    feedback.className = 'feedback error';
                    feedback.style.display = 'block';
                    
                    if (result.hint) {{
                        document.getElementById('hint-text').textContent = result.hint;
                    }}
                }}
            }}
            
            async function showHint() {{
                const res = await fetch(`/game/players/${{playerId}}/quests/${{questId}}/hint?step_id=${{currentStep.id}}`);
                const result = await res.json();
                
                document.getElementById('hint-text').textContent = result.hint;
                document.getElementById('hint-box').style.display = 'block';
            }}
            
            async function abandonQuest() {{
                if (confirm('Are you sure you want to abandon this quest?')) {{
                    await fetch(`/game/players/${{playerId}}/quests/abandon`, {{
                        method: 'POST'
                    }});
                    window.location.href = '/game';
                }}
            }}
            
            loadQuest();
        </script>
    </body>
    </html>
    """

# =============================================================================
# API Endpoints
# =============================================================================

@game_app.post("/players", response_model=PlayerResponse, tags=["Players"])
async def create_player(request: CreatePlayerRequest):
    """Create a new player and start your journey!"""
    player = game.create_player(request.username, request.avatar)
    
    await manager.broadcast({
        "type": "player_joined",
        "data": {"username": player.username, "avatar": player.avatar}
    })
    
    return PlayerResponse(
        id=player.id,
        username=player.username,
        avatar=player.avatar,
        xp=player.xp,
        level=player.level,
        title=player.title,
        achievements=player.achievements,
        completed_quests=player.completed_quests,
        active_quest=player.active_quest,
        stats=asdict(player.stats)
    )

@game_app.get("/players/{player_id}", response_model=PlayerResponse, tags=["Players"])
async def get_player(player_id: str):
    """Get player profile and stats."""
    player = game.get_player(player_id)
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    
    return PlayerResponse(
        id=player.id,
        username=player.username,
        avatar=player.avatar,
        xp=player.xp,
        level=player.level,
        title=player.title,
        achievements=player.achievements,
        completed_quests=player.completed_quests,
        active_quest=player.active_quest,
        stats=asdict(player.stats)
    )

@game_app.get("/players/{player_id}/quests", response_model=List[QuestResponse], tags=["Quests"])
async def get_player_quests(player_id: str):
    """Get all quests available to a player."""
    quests = game.get_available_quests(player_id)
    
    return [
        QuestResponse(
            id=q.id,
            title=q.title,
            description=q.description,
            type=q.type.value if isinstance(q.type, QuestType) else q.type,
            difficulty=q.difficulty,
            xp_reward=q.xp_reward,
            status=q.status.value if isinstance(q.status, QuestStatus) else q.status,
            category=q.category,
            steps_count=len(q.steps),
            current_step=q.current_step,
            time_limit_seconds=q.time_limit_seconds,
            prerequisites=q.prerequisites
        )
        for q in quests
    ]

@game_app.post("/players/{player_id}/quests/{quest_id}/start", tags=["Quests"])
async def start_quest(player_id: str, quest_id: str):
    """Start a quest adventure!"""
    result = game.start_quest(player_id, quest_id)
    
    if "error" not in result:
        await manager.send_personal({
            "type": "quest_started",
            "data": {"quest_id": quest_id, "quest_title": result["quest"]["title"]}
        }, player_id)
    
    return result

@game_app.post("/players/{player_id}/quests/{quest_id}/submit", tags=["Quests"])
async def submit_step(player_id: str, quest_id: str, request: StepSubmitRequest):
    """Submit an answer for the current quest step."""
    result = game.submit_step(player_id, quest_id, request.step_id, request.answer)
    
    if result.get("correct"):
        await manager.send_personal({
            "type": "xp_gained",
            "data": {"amount": result.get("xp_gained", 0), "total_xp": result.get("total_xp", 0)}
        }, player_id)
    
    if result.get("completed"):
        await manager.broadcast({
            "type": "quest_completed",
            "data": {
                "player_id": player_id,
                "quest_title": result.get("quest_title"),
                "xp_earned": result.get("xp_earned")
            }
        })
    
    return result

@game_app.get("/players/{player_id}/quests/{quest_id}/hint", tags=["Quests"])
async def get_hint(player_id: str, quest_id: str, step_id: str):
    """Get a hint for the current step (may cost XP in the future)."""
    return game.use_hint(player_id, quest_id, step_id)

@game_app.post("/players/{player_id}/quests/abandon", tags=["Quests"])
async def abandon_quest(player_id: str):
    """Abandon the current quest."""
    return game.abandon_quest(player_id)

@game_app.get("/leaderboard", response_model=List[LeaderboardEntryResponse], tags=["Leaderboard"])
async def get_leaderboard(limit: int = Query(10, ge=1, le=100)):
    """Get the top players on the leaderboard."""
    entries = game.get_leaderboard(limit)
    return [
        LeaderboardEntryResponse(**asdict(e))
        for e in entries
    ]

@game_app.get("/achievements", tags=["Achievements"])
async def list_achievements():
    """List all available achievements."""
    return {
        "achievements": [
            {
                "id": ach.id,
                "name": ach.name,
                "description": ach.description,
                "icon": ach.icon,
                "xp_reward": ach.xp_reward,
                "rarity": ach.rarity
            }
            for ach in ACHIEVEMENTS.values()
        ]
    }

@game_app.get("/titles", tags=["Progression"])
async def list_titles():
    """List all titles and their requirements."""
    xp_levels = [0, 100, 250, 500, 1000, 2000, 4000, 8000, 15000, 30000]
    return {
        "titles": [
            {"level": level, "title": title, "xp_required": xp_levels[level-1] if level <= len(xp_levels) else "∞"}
            for level, title in TITLES.items()
        ]
    }

# =============================================================================
# WebSocket for Real-time Updates
# =============================================================================

@game_app.websocket("/ws/{player_id}")
async def websocket_endpoint(websocket: WebSocket, player_id: str):
    """WebSocket connection for real-time game events."""
    await manager.connect(websocket, player_id)
    
    try:
        # Send welcome message
        await websocket.send_json({
            "type": "connected",
            "message": "Welcome to TON Tutorial Quest!",
            "player_id": player_id
        })
        
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle client messages
            if message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, player_id)


# Mount the game API to the main app when needed
def get_game_app():
    return game_app

