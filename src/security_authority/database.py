"""
SQLite database for reputation and vote storage
"""

import sqlite3
import time
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from contextlib import contextmanager

from src.common.messages import TrustState, VoteType, PerceptionMessage


class ReputationDatabase:
    """SQLite database for CATS reputation system"""
    
    def __init__(self, db_path: str = "data/reputation.db"):
        """
        Initialize database
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def _init_database(self):
        """Create database tables"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Reputation table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS reputation (
                    vehicle_id TEXT PRIMARY KEY,
                    score INTEGER DEFAULT 0,
                    trust_state INTEGER DEFAULT 0,
                    last_updated REAL,
                    created_at REAL
                )
            ''')
            
            # Votes table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    voter_id TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    vote_type TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    reason TEXT,
                    processed BOOLEAN DEFAULT 0
                )
            ''')
            
            # Flags table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS flags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vehicle_id TEXT NOT NULL,
                    flag_type TEXT NOT NULL,
                    window_id INTEGER NOT NULL,
                    timestamp REAL NOT NULL,
                    expired BOOLEAN DEFAULT 0
                )
            ''')
            
            # Vote history for rate limiting
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS vote_history (
                    voter_id TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    vote_type TEXT NOT NULL,
                    timestamp REAL NOT NULL
                )
            ''')
            
            # Broadcast perception messages
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS broadcast_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender_id TEXT NOT NULL,
                    msg_type TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    sequence_num INTEGER,
                    raw_json TEXT NOT NULL
                )
            ''')
            
            # Create indices
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_votes_target ON votes(target_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_votes_timestamp ON votes(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_flags_vehicle ON flags(vehicle_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_vote_history ON vote_history(voter_id, timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_broadcast_sender ON broadcast_messages(sender_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_broadcast_timestamp ON broadcast_messages(timestamp)')
    
    def init_vehicle(self, vehicle_id: str, initial_score: int = 0):
        """Initialize a vehicle in the database"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            current_time = time.time()
            cursor.execute('''
                INSERT OR IGNORE INTO reputation 
                (vehicle_id, score, trust_state, last_updated, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (vehicle_id, initial_score, TrustState.TRUSTED.value, 
                  current_time, current_time))
    
    def get_reputation(self, vehicle_id: str) -> Optional[Dict]:
        """Get vehicle reputation"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM reputation WHERE vehicle_id = ?
            ''', (vehicle_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def update_reputation(self, vehicle_id: str, new_score: int, 
                         new_trust_state: TrustState):
        """Update vehicle reputation and trust state"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE reputation 
                SET score = ?, trust_state = ?, last_updated = ?
                WHERE vehicle_id = ?
            ''', (new_score, new_trust_state.value, time.time(), vehicle_id))

    def record_vote(self, voter_id: str, target_id: str, vote_type: VoteType, 
                   reason: str = ""):
        """Record a vote"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            timestamp = time.time()
            
            # Record in votes table
            cursor.execute('''
                INSERT INTO votes (voter_id, target_id, vote_type, timestamp, reason)
                VALUES (?, ?, ?, ?, ?)
            ''', (voter_id, target_id, vote_type.value, timestamp, reason))
            
            # Record in vote history for rate limiting
            cursor.execute('''
                INSERT INTO vote_history (voter_id, target_id, vote_type, timestamp)
                VALUES (?, ?, ?, ?)
            ''', (voter_id, target_id, vote_type.value, timestamp))

    def record_broadcast_message(self, message: PerceptionMessage):
        """Record a broadcast V2X perception message.

        Stores both structured fields and the raw JSON payload for
        later offline analysis or visualization.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO broadcast_messages
                (sender_id, msg_type, timestamp, sequence_num, raw_json)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                message.sender_id,
                message.msg_type,
                message.timestamp,
                message.sequence_num,
                message.to_json(),
            ))

    def get_recent_votes(self, voter_id: str, time_window: float) -> List[Dict]:
        """Get recent votes by a voter within time window"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cutoff_time = time.time() - time_window
            cursor.execute('''
                SELECT * FROM vote_history 
                WHERE voter_id = ? AND timestamp > ?
                ORDER BY timestamp DESC
            ''', (voter_id, cutoff_time))
            return [dict(row) for row in cursor.fetchall()]
    
    def add_flag(self, vehicle_id: str, flag_type: str, window_id: int):
        """Add a flag to a vehicle"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO flags (vehicle_id, flag_type, window_id, timestamp)
                VALUES (?, ?, ?, ?)
            ''', (vehicle_id, flag_type, window_id, time.time()))
    
    def get_active_flags(self, vehicle_id: str) -> List[Dict]:
        """Get active flags for a vehicle"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM flags 
                WHERE vehicle_id = ? AND expired = 0
                ORDER BY timestamp DESC
            ''', (vehicle_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_all_reputations(self) -> List[Dict]:
        """Get all vehicle reputations"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM reputation ORDER BY score DESC')
            return [dict(row) for row in cursor.fetchall()]

