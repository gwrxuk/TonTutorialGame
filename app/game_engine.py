#!/usr/bin/env python3
"""
TON Tutorial Game Engine - Remote Game System (RGS)
Gamified learning experience for TON developers.
"""

import asyncio
import json
import random
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field, asdict
from enum import Enum
import uuid

# =============================================================================
# Game Enums and Constants
# =============================================================================

class QuestType(str, Enum):
    TUTORIAL = "tutorial"
    CHALLENGE = "challenge"
    BOSS = "boss"
    DAILY = "daily"
    ACHIEVEMENT = "achievement"

class QuestStatus(str, Enum):
    LOCKED = "locked"
    AVAILABLE = "available"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"

class AchievementType(str, Enum):
    FIRST_STEPS = "first_steps"
    SPEED_RUNNER = "speed_runner"
    PERFECTIONIST = "perfectionist"
    EXPLORER = "explorer"
    MASTER = "master"
    LEGEND = "legend"

class PowerUpType(str, Enum):
    XP_BOOST = "xp_boost"
    TIME_EXTEND = "time_extend"
    HINT_REVEAL = "hint_reveal"
    SKIP_CHALLENGE = "skip_challenge"

class DifficultyLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"

# XP requirements per level (exponential growth)
LEVEL_XP = [0, 100, 250, 500, 1000, 2000, 4000, 8000, 15000, 30000, 50000]

# =============================================================================
# Game Data Models
# =============================================================================

@dataclass
class Achievement:
    id: str
    name: str
    description: str
    icon: str
    xp_reward: int
    rarity: str  # common, rare, epic, legendary
    unlocked_at: Optional[str] = None

@dataclass
class PowerUp:
    id: str
    type: PowerUpType
    name: str
    description: str
    duration_seconds: int
    multiplier: float = 1.0
    uses_remaining: int = 1

@dataclass
class QuestStep:
    id: str
    title: str
    description: str
    hint: Optional[str] = None
    code_challenge: Optional[str] = None
    expected_answer: Optional[str] = None
    xp_reward: int = 50
    completed: bool = False

@dataclass
class Quest:
    id: str
    title: str
    description: str
    type: QuestType
    difficulty: int  # 1-5 stars
    xp_reward: int
    time_limit_seconds: Optional[int] = None
    steps: List[QuestStep] = field(default_factory=list)
    status: QuestStatus = QuestStatus.LOCKED
    prerequisites: List[str] = field(default_factory=list)
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    current_step: int = 0
    category: str = "general"

@dataclass  
class PlayerStats:
    quests_completed: int = 0
    quests_failed: int = 0
    total_xp_earned: int = 0
    challenges_solved: int = 0
    perfect_quests: int = 0
    fastest_quest_seconds: Optional[int] = None
    streak_days: int = 0
    last_active: Optional[str] = None

@dataclass
class Player:
    id: str
    username: str
    avatar: str = "🧑‍💻"
    xp: int = 0
    level: int = 1
    title: str = "Apprentice"
    achievements: List[str] = field(default_factory=list)
    completed_quests: List[str] = field(default_factory=list)
    active_quest: Optional[str] = None
    power_ups: List[PowerUp] = field(default_factory=list)
    stats: PlayerStats = field(default_factory=PlayerStats)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

@dataclass
class LeaderboardEntry:
    rank: int
    player_id: str
    username: str
    avatar: str
    level: int
    xp: int
    quests_completed: int

@dataclass
class GameEvent:
    type: str
    player_id: str
    data: dict
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

# =============================================================================
# Achievement Definitions
# =============================================================================

ACHIEVEMENTS = {
    "first_quest": Achievement(
        id="first_quest",
        name="First Steps",
        description="Complete your first quest",
        icon="🎯",
        xp_reward=100,
        rarity="common"
    ),
    "speed_demon": Achievement(
        id="speed_demon",
        name="Speed Demon",
        description="Complete a quest in under 5 minutes",
        icon="⚡",
        xp_reward=250,
        rarity="rare"
    ),
    "perfect_score": Achievement(
        id="perfect_score",
        name="Perfectionist",
        description="Complete a quest without any mistakes",
        icon="💎",
        xp_reward=300,
        rarity="rare"
    ),
    "streak_3": Achievement(
        id="streak_3",
        name="On Fire",
        description="Maintain a 3-day learning streak",
        icon="🔥",
        xp_reward=200,
        rarity="common"
    ),
    "streak_7": Achievement(
        id="streak_7",
        name="Dedicated Learner",
        description="Maintain a 7-day learning streak",
        icon="📚",
        xp_reward=500,
        rarity="epic"
    ),
    "explorer": Achievement(
        id="explorer",
        name="Explorer",
        description="Complete quests in all categories",
        icon="🗺️",
        xp_reward=400,
        rarity="rare"
    ),
    "boss_slayer": Achievement(
        id="boss_slayer",
        name="Boss Slayer",
        description="Defeat your first boss challenge",
        icon="👑",
        xp_reward=500,
        rarity="epic"
    ),
    "ton_master": Achievement(
        id="ton_master",
        name="TON Master",
        description="Reach level 10",
        icon="🏆",
        xp_reward=1000,
        rarity="legendary"
    ),
    "night_owl": Achievement(
        id="night_owl",
        name="Night Owl",
        description="Complete a quest between midnight and 5 AM",
        icon="🦉",
        xp_reward=150,
        rarity="common"
    ),
    "code_warrior": Achievement(
        id="code_warrior",
        name="Code Warrior",
        description="Solve 10 coding challenges",
        icon="⚔️",
        xp_reward=350,
        rarity="rare"
    ),
}

# =============================================================================
# Title Progression
# =============================================================================

TITLES = {
    1: "Apprentice",
    2: "Initiate",
    3: "Developer",
    4: "Architect",
    5: "Expert",
    6: "Master",
    7: "Grandmaster",
    8: "Legend",
    9: "Mythic",
    10: "TON Sage",
}

# =============================================================================
# Remote Game System (RGS) Engine
# =============================================================================

class RemoteGameSystem:
    """
    Core game engine managing players, quests, and real-time game state.
    """
    
    def __init__(self):
        self.players: Dict[str, Player] = {}
        self.quests: Dict[str, Quest] = {}
        self.active_sessions: Dict[str, dict] = {}
        self.leaderboard: List[LeaderboardEntry] = []
        self.event_subscribers: Dict[str, Set[asyncio.Queue]] = {}
        self.global_events: asyncio.Queue = asyncio.Queue()
        
        # Initialize quests from plan
        self._init_quests()
    
    def _init_quests(self):
        """Initialize game quests based on TON documentation plan."""
        
        # Chapter 1: Documentation Fundamentals
        self.quests["quest_001"] = Quest(
            id="quest_001",
            title="The Documentation Awakens",
            description="Learn the fundamentals of TON documentation structure",
            type=QuestType.TUTORIAL,
            difficulty=1,
            xp_reward=150,
            category="fundamentals",
            status=QuestStatus.AVAILABLE,
            steps=[
                QuestStep(
                    id="step_1",
                    title="Understanding Diátaxis",
                    description="Learn the four types of documentation: Tutorials, How-tos, Concepts, Reference",
                    hint="Think about WHAT users need at different stages",
                    xp_reward=30
                ),
                QuestStep(
                    id="step_2", 
                    title="Choose Your Path",
                    description="Identify which documentation type fits each scenario",
                    code_challenge="""
# Which documentation type is best for each?
scenarios = {
    "Teaching a complete beginner to deploy their first contract": "???",
    "Explaining how sharding works in TON": "???",
    "Step-by-step guide to integrate TON Connect": "???",
    "API parameter specifications": "???"
}
# Fill in: tutorial, conceptual, how-to, or reference
""",
                    expected_answer="tutorial,conceptual,how-to,reference",
                    xp_reward=50
                ),
                QuestStep(
                    id="step_3",
                    title="Master the Structure",
                    description="Create a proper documentation outline",
                    xp_reward=70
                )
            ]
        )
        
        # Chapter 2: Information Architecture
        self.quests["quest_002"] = Quest(
            id="quest_002",
            title="Architect of Knowledge",
            description="Master information architecture and page taxonomy",
            type=QuestType.TUTORIAL,
            difficulty=2,
            xp_reward=250,
            category="architecture",
            prerequisites=["quest_001"],
            steps=[
                QuestStep(
                    id="step_1",
                    title="Taxonomy Basics",
                    description="Understand how to organize documentation hierarchically",
                    xp_reward=40
                ),
                QuestStep(
                    id="step_2",
                    title="Navigation Design",
                    description="Create intuitive navigation structures",
                    code_challenge="""
# Design a navigation structure for TON docs
# Organize these pages into a logical hierarchy:
pages = [
    "Getting Started",
    "Smart Contracts",
    "FunC Language",
    "Deploy Contract", 
    "TON Connect",
    "API Reference",
    "Wallet Integration"
]
# Create a nested structure
""",
                    expected_answer="hierarchy",
                    xp_reward=60
                ),
                QuestStep(
                    id="step_3",
                    title="Redirect Strategy",
                    description="Plan URL redirects for documentation changes",
                    xp_reward=50
                )
            ]
        )
        
        # Chapter 3: Developer Experience
        self.quests["quest_003"] = Quest(
            id="quest_003",
            title="The Developer's Journey",
            description="Extract technical details and build deep TON expertise",
            type=QuestType.CHALLENGE,
            difficulty=3,
            xp_reward=400,
            time_limit_seconds=1800,  # 30 minutes
            category="developer_experience",
            prerequisites=["quest_001"],
            steps=[
                QuestStep(
                    id="step_1",
                    title="Technical Deep Dive",
                    description="Extract key technical concepts from the TON stack",
                    xp_reward=80
                ),
                QuestStep(
                    id="step_2",
                    title="Code Sample Mastery",
                    description="Create clear, accurate code examples",
                    code_challenge="""
// Write a simple TON smart contract example
// that demonstrates a basic counter

contract Counter {
    // Add your code here
}
""",
                    expected_answer="counter",
                    xp_reward=120
                ),
                QuestStep(
                    id="step_3",
                    title="Audience Adaptation",
                    description="Tailor content for different experience levels",
                    xp_reward=100
                )
            ]
        )
        
        # Boss Quest: Production Patterns
        self.quests["quest_boss_001"] = Quest(
            id="quest_boss_001",
            title="🔥 BOSS: The Grand Architect",
            description="Design a production-grade reference architecture with Mini App + TON Connect + Contracts",
            type=QuestType.BOSS,
            difficulty=5,
            xp_reward=1000,
            time_limit_seconds=3600,  # 1 hour
            category="production",
            prerequisites=["quest_002", "quest_003"],
            steps=[
                QuestStep(
                    id="step_1",
                    title="Architecture Design",
                    description="Design the complete system architecture",
                    xp_reward=200
                ),
                QuestStep(
                    id="step_2",
                    title="Component Integration",
                    description="Connect Mini App, TON Connect, and smart contracts",
                    code_challenge="""
// Design the integration flow
// 1. Mini App frontend
// 2. TON Connect authentication  
// 3. Smart contract interaction
// 4. Indexer/webhook setup

// Draw the data flow
""",
                    expected_answer="integration",
                    xp_reward=300
                ),
                QuestStep(
                    id="step_3",
                    title="Production Checklist",
                    description="Create deployment and monitoring checklist",
                    xp_reward=250
                ),
                QuestStep(
                    id="step_4",
                    title="Final Boss Challenge",
                    description="Implement the complete reference architecture",
                    xp_reward=250
                )
            ]
        )
        
        # Daily Quest Template
        self.quests["daily_001"] = Quest(
            id="daily_001",
            title="📅 Daily: Quick Docs Review",
            description="Review and improve one documentation page",
            type=QuestType.DAILY,
            difficulty=1,
            xp_reward=75,
            category="daily",
            status=QuestStatus.AVAILABLE,
            steps=[
                QuestStep(
                    id="step_1",
                    title="Find an Issue",
                    description="Identify one improvement in the docs",
                    xp_reward=25
                ),
                QuestStep(
                    id="step_2",
                    title="Make the Fix",
                    description="Submit your improvement",
                    xp_reward=50
                )
            ]
        )
        
        # More quests based on tonplan.txt topics
        self._add_plan_based_quests()
    
    def _add_plan_based_quests(self):
        """Add quests based on the documentation plan topics."""
        
        plan_quests = [
            {
                "id": "quest_style",
                "title": "Guardian of Style",
                "description": "Master style guides, templates, and quality checks",
                "category": "quality",
                "difficulty": 2,
                "xp": 300
            },
            {
                "id": "quest_workflow",
                "title": "Workflow Wizard",
                "description": "Evaluate and improve docs-as-code workflows",
                "category": "workflow",
                "difficulty": 3,
                "xp": 350
            },
            {
                "id": "quest_feedback",
                "title": "Voice of Developers",
                "description": "Gather, analyze, and act on developer feedback",
                "category": "feedback",
                "difficulty": 2,
                "xp": 275
            },
            {
                "id": "quest_visual",
                "title": "Visual Storyteller",
                "description": "Create diagrams, code samples, and videos",
                "category": "visual",
                "difficulty": 3,
                "xp": 400
            },
            {
                "id": "quest_seo",
                "title": "Discovery Master",
                "description": "Apply SEO best practices for documentation",
                "category": "seo",
                "difficulty": 2,
                "xp": 250
            },
            {
                "id": "quest_metrics",
                "title": "Data Driven",
                "description": "Set and track documentation OKRs and KPIs",
                "category": "metrics",
                "difficulty": 4,
                "xp": 500
            },
            {
                "id": "quest_changelog",
                "title": "Herald of Change",
                "description": "Master changelog, versioning, and migration guides",
                "category": "versioning",
                "difficulty": 3,
                "xp": 375
            },
        ]
        
        for idx, q in enumerate(plan_quests):
            quest = Quest(
                id=q["id"],
                title=q["title"],
                description=q["description"],
                type=QuestType.TUTORIAL,
                difficulty=q["difficulty"],
                xp_reward=q["xp"],
                category=q["category"],
                prerequisites=["quest_001"] if idx > 0 else [],
                steps=[
                    QuestStep(
                        id="step_1",
                        title="Learn the Basics",
                        description=f"Understand the fundamentals of {q['category']}",
                        xp_reward=q["xp"] // 4
                    ),
                    QuestStep(
                        id="step_2",
                        title="Hands-on Practice",
                        description="Apply what you've learned",
                        xp_reward=q["xp"] // 3
                    ),
                    QuestStep(
                        id="step_3",
                        title="Master Challenge",
                        description="Complete the final challenge",
                        xp_reward=q["xp"] // 3
                    )
                ]
            )
            self.quests[q["id"]] = quest

    # =========================================================================
    # Player Management
    # =========================================================================
    
    def create_player(self, username: str, avatar: str = "🧑‍💻") -> Player:
        """Create a new player."""
        player_id = str(uuid.uuid4())[:8]
        player = Player(
            id=player_id,
            username=username,
            avatar=avatar
        )
        self.players[player_id] = player
        self._update_leaderboard()
        return player
    
    def get_player(self, player_id: str) -> Optional[Player]:
        """Get player by ID."""
        return self.players.get(player_id)
    
    def calculate_level(self, xp: int) -> int:
        """Calculate level from XP."""
        for level, required_xp in enumerate(LEVEL_XP):
            if xp < required_xp:
                return max(1, level)
        return len(LEVEL_XP)
    
    def award_xp(self, player_id: str, amount: int, reason: str = "") -> dict:
        """Award XP to a player."""
        player = self.players.get(player_id)
        if not player:
            return {"error": "Player not found"}
        
        old_level = player.level
        player.xp += amount
        player.stats.total_xp_earned += amount
        player.level = self.calculate_level(player.xp)
        player.title = TITLES.get(player.level, "Legend")
        
        result = {
            "xp_gained": amount,
            "total_xp": player.xp,
            "level": player.level,
            "title": player.title,
            "reason": reason
        }
        
        # Level up?
        if player.level > old_level:
            result["level_up"] = True
            result["new_title"] = player.title
            self._emit_event(GameEvent(
                type="level_up",
                player_id=player_id,
                data={"new_level": player.level, "title": player.title}
            ))
        
        # Check for TON Master achievement
        if player.level >= 10 and "ton_master" not in player.achievements:
            self.unlock_achievement(player_id, "ton_master")
        
        self._update_leaderboard()
        return result
    
    def unlock_achievement(self, player_id: str, achievement_id: str) -> Optional[Achievement]:
        """Unlock an achievement for a player."""
        player = self.players.get(player_id)
        achievement = ACHIEVEMENTS.get(achievement_id)
        
        if not player or not achievement:
            return None
        
        if achievement_id in player.achievements:
            return None  # Already unlocked
        
        player.achievements.append(achievement_id)
        achievement.unlocked_at = datetime.now().isoformat()
        
        # Award achievement XP
        self.award_xp(player_id, achievement.xp_reward, f"Achievement: {achievement.name}")
        
        self._emit_event(GameEvent(
            type="achievement_unlocked",
            player_id=player_id,
            data=asdict(achievement)
        ))
        
        return achievement

    # =========================================================================
    # Quest Management
    # =========================================================================
    
    def get_available_quests(self, player_id: str) -> List[Quest]:
        """Get quests available to a player."""
        player = self.players.get(player_id)
        if not player:
            return []
        
        available = []
        for quest in self.quests.values():
            # Check prerequisites
            prereqs_met = all(
                prereq in player.completed_quests 
                for prereq in quest.prerequisites
            )
            
            # Skip completed quests (except dailies)
            if quest.id in player.completed_quests and quest.type != QuestType.DAILY:
                continue
            
            if prereqs_met:
                quest_copy = Quest(**asdict(quest))
                quest_copy.status = QuestStatus.AVAILABLE
                available.append(quest_copy)
            else:
                quest_copy = Quest(**asdict(quest))
                quest_copy.status = QuestStatus.LOCKED
                available.append(quest_copy)
        
        return available
    
    def start_quest(self, player_id: str, quest_id: str) -> dict:
        """Start a quest for a player."""
        player = self.players.get(player_id)
        quest = self.quests.get(quest_id)
        
        if not player or not quest:
            return {"error": "Player or quest not found"}
        
        if player.active_quest:
            return {"error": "Already on a quest. Complete or abandon it first."}
        
        # Check prerequisites
        if not all(p in player.completed_quests for p in quest.prerequisites):
            return {"error": "Prerequisites not met", "required": quest.prerequisites}
        
        # Create quest session
        session_id = f"{player_id}_{quest_id}_{datetime.now().timestamp()}"
        self.active_sessions[session_id] = {
            "player_id": player_id,
            "quest_id": quest_id,
            "started_at": datetime.now().isoformat(),
            "current_step": 0,
            "mistakes": 0,
            "hints_used": 0
        }
        
        player.active_quest = quest_id
        quest.status = QuestStatus.IN_PROGRESS
        quest.started_at = datetime.now().isoformat()
        quest.current_step = 0
        
        self._emit_event(GameEvent(
            type="quest_started",
            player_id=player_id,
            data={"quest_id": quest_id, "quest_title": quest.title}
        ))
        
        return {
            "session_id": session_id,
            "quest": asdict(quest),
            "current_step": quest.steps[0] if quest.steps else None,
            "message": f"🎮 Quest started: {quest.title}"
        }
    
    def submit_step(self, player_id: str, quest_id: str, step_id: str, answer: Optional[str] = None) -> dict:
        """Submit a quest step answer."""
        player = self.players.get(player_id)
        quest = self.quests.get(quest_id)
        
        if not player or not quest:
            return {"error": "Invalid player or quest"}
        
        if player.active_quest != quest_id:
            return {"error": "This is not your active quest"}
        
        # Find the step
        step = None
        step_index = -1
        for idx, s in enumerate(quest.steps):
            if s.id == step_id:
                step = s
                step_index = idx
                break
        
        if not step:
            return {"error": "Step not found"}
        
        # Validate answer if there's a challenge
        correct = True
        if step.expected_answer and answer:
            # Simple validation (can be enhanced)
            correct = step.expected_answer.lower() in answer.lower()
        
        # Find session
        session = None
        for sid, sess in self.active_sessions.items():
            if sess["player_id"] == player_id and sess["quest_id"] == quest_id:
                session = sess
                break
        
        if correct:
            step.completed = True
            quest.current_step = step_index + 1
            
            # Award step XP
            xp_result = self.award_xp(player_id, step.xp_reward, f"Completed: {step.title}")
            
            # Check if quest is complete
            if quest.current_step >= len(quest.steps):
                return self._complete_quest(player_id, quest_id, session)
            
            # Get next step
            next_step = quest.steps[quest.current_step]
            
            return {
                "correct": True,
                "xp_gained": step.xp_reward,
                "total_xp": player.xp,
                "message": f"✅ Step completed! +{step.xp_reward} XP",
                "next_step": asdict(next_step),
                "progress": f"{quest.current_step}/{len(quest.steps)}"
            }
        else:
            if session:
                session["mistakes"] += 1
            
            return {
                "correct": False,
                "message": "❌ Not quite right. Try again!",
                "hint": step.hint if step.hint else "Review the concepts and try again.",
                "attempts": session["mistakes"] if session else 0
            }
    
    def _complete_quest(self, player_id: str, quest_id: str, session: dict) -> dict:
        """Complete a quest and award rewards."""
        player = self.players.get(player_id)
        quest = self.quests.get(quest_id)
        
        if not player or not quest:
            return {"error": "Invalid"}
        
        # Calculate completion time
        started = datetime.fromisoformat(session["started_at"])
        completed = datetime.now()
        duration_seconds = int((completed - started).total_seconds())
        
        # Award quest XP
        xp_result = self.award_xp(player_id, quest.xp_reward, f"Quest complete: {quest.title}")
        
        # Update player stats
        player.stats.quests_completed += 1
        player.completed_quests.append(quest_id)
        player.active_quest = None
        
        quest.status = QuestStatus.COMPLETED
        quest.completed_at = completed.isoformat()
        
        # Track fastest time
        if player.stats.fastest_quest_seconds is None or duration_seconds < player.stats.fastest_quest_seconds:
            player.stats.fastest_quest_seconds = duration_seconds
        
        # Check achievements
        achievements_unlocked = []
        
        # First quest
        if player.stats.quests_completed == 1:
            ach = self.unlock_achievement(player_id, "first_quest")
            if ach:
                achievements_unlocked.append(ach)
        
        # Speed demon (under 5 minutes)
        if duration_seconds < 300:
            ach = self.unlock_achievement(player_id, "speed_demon")
            if ach:
                achievements_unlocked.append(ach)
        
        # Perfect score (no mistakes)
        if session["mistakes"] == 0:
            player.stats.perfect_quests += 1
            ach = self.unlock_achievement(player_id, "perfect_score")
            if ach:
                achievements_unlocked.append(ach)
        
        # Boss slayer
        if quest.type == QuestType.BOSS:
            ach = self.unlock_achievement(player_id, "boss_slayer")
            if ach:
                achievements_unlocked.append(ach)
        
        # Night owl (completed between midnight and 5 AM)
        if 0 <= completed.hour < 5:
            ach = self.unlock_achievement(player_id, "night_owl")
            if ach:
                achievements_unlocked.append(ach)
        
        # Clean up session
        for sid in list(self.active_sessions.keys()):
            if self.active_sessions[sid]["player_id"] == player_id:
                del self.active_sessions[sid]
                break
        
        self._update_leaderboard()
        
        self._emit_event(GameEvent(
            type="quest_completed",
            player_id=player_id,
            data={
                "quest_id": quest_id,
                "quest_title": quest.title,
                "xp_earned": quest.xp_reward,
                "duration_seconds": duration_seconds
            }
        ))
        
        return {
            "completed": True,
            "quest_title": quest.title,
            "xp_earned": quest.xp_reward + sum(s.xp_reward for s in quest.steps),
            "total_xp": player.xp,
            "level": player.level,
            "title": player.title,
            "duration_seconds": duration_seconds,
            "duration_formatted": f"{duration_seconds // 60}m {duration_seconds % 60}s",
            "achievements_unlocked": [asdict(a) for a in achievements_unlocked],
            "message": f"🎉 Quest Complete: {quest.title}!",
            "stats": asdict(player.stats)
        }
    
    def use_hint(self, player_id: str, quest_id: str, step_id: str) -> dict:
        """Use a hint for the current step."""
        quest = self.quests.get(quest_id)
        if not quest:
            return {"error": "Quest not found"}
        
        for step in quest.steps:
            if step.id == step_id:
                return {
                    "hint": step.hint or "No hint available for this step.",
                    "hint_used": True
                }
        
        return {"error": "Step not found"}
    
    def abandon_quest(self, player_id: str) -> dict:
        """Abandon the current quest."""
        player = self.players.get(player_id)
        if not player or not player.active_quest:
            return {"error": "No active quest"}
        
        quest_id = player.active_quest
        quest = self.quests.get(quest_id)
        
        player.active_quest = None
        player.stats.quests_failed += 1
        
        if quest:
            quest.status = QuestStatus.AVAILABLE
            quest.current_step = 0
            for step in quest.steps:
                step.completed = False
        
        # Clean up session
        for sid in list(self.active_sessions.keys()):
            if self.active_sessions[sid]["player_id"] == player_id:
                del self.active_sessions[sid]
                break
        
        return {
            "abandoned": True,
            "quest_id": quest_id,
            "message": "Quest abandoned. You can try again anytime!"
        }

    # =========================================================================
    # Leaderboard
    # =========================================================================
    
    def _update_leaderboard(self):
        """Update the global leaderboard."""
        entries = []
        for player in self.players.values():
            entries.append(LeaderboardEntry(
                rank=0,
                player_id=player.id,
                username=player.username,
                avatar=player.avatar,
                level=player.level,
                xp=player.xp,
                quests_completed=player.stats.quests_completed
            ))
        
        # Sort by XP descending
        entries.sort(key=lambda x: x.xp, reverse=True)
        
        # Assign ranks
        for idx, entry in enumerate(entries):
            entry.rank = idx + 1
        
        self.leaderboard = entries[:100]  # Top 100
    
    def get_leaderboard(self, limit: int = 10) -> List[LeaderboardEntry]:
        """Get the top players."""
        return self.leaderboard[:limit]

    # =========================================================================
    # Events & Real-time
    # =========================================================================
    
    def _emit_event(self, event: GameEvent):
        """Emit a game event to all subscribers."""
        asyncio.create_task(self.global_events.put(event))
        
        if event.player_id in self.event_subscribers:
            for queue in self.event_subscribers[event.player_id]:
                asyncio.create_task(queue.put(event))
    
    async def subscribe_events(self, player_id: str) -> asyncio.Queue:
        """Subscribe to events for a player."""
        queue = asyncio.Queue()
        if player_id not in self.event_subscribers:
            self.event_subscribers[player_id] = set()
        self.event_subscribers[player_id].add(queue)
        return queue
    
    def unsubscribe_events(self, player_id: str, queue: asyncio.Queue):
        """Unsubscribe from events."""
        if player_id in self.event_subscribers:
            self.event_subscribers[player_id].discard(queue)


# Global game instance
game = RemoteGameSystem()

