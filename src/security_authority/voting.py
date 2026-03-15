"""
Rate-limited voting system
Implements TIVE (Inter-Vote Time) and TIDE (Inter-Downvote Time) from CATS paper
"""

import time
import logging
from typing import Dict, Optional, Tuple
from collections import defaultdict

from src.common.messages import VoteType, Vote
from src.common.config import get_config


class VotingSystem:
    """
    Manages rate-limited voting
    Enforces TIVE and TIDE constraints from CATS paper
    """
    
    def __init__(self):
        """Initialize voting system"""
        self.logger = logging.getLogger("CATS.Voting")
        
        # Load rate limits from config
        self.tive = get_config('cats.tive', 5.0)  # Inter-vote time (seconds)
        self.tide = get_config('cats.tide', 10.0)  # Inter-downvote time (seconds)
        
        # Track last vote times
        # voter_id -> {'last_vote': timestamp, 'last_downvote': timestamp}
        self.vote_history = defaultdict(lambda: {'last_vote': 0.0, 'last_downvote': 0.0})
        
        # Vote statistics
        self.vote_counts = defaultdict(lambda: {'upvotes': 0, 'downvotes': 0})
        self.rejected_votes = 0
        
        self.logger.info(f"Voting System initialized")
        self.logger.info(f"TIVE: {self.tive}s, TIDE: {self.tide}s")
    
    def can_vote(self, voter_id: str, vote_type: VoteType) -> Tuple[bool, Optional[str]]:
        """
        Check if a voter can cast a vote (rate limit check)
        
        Args:
            voter_id: ID of voting vehicle
            vote_type: Type of vote (UPVOTE or DOWNVOTE)
            
        Returns:
            Tuple of (can_vote, reason_if_not)
        """
        current_time = time.time()
        history = self.vote_history[voter_id]
        
        # Check TIVE (general inter-vote time)
        time_since_last_vote = current_time - history['last_vote']
        if time_since_last_vote < self.tive:
            remaining = self.tive - time_since_last_vote
            reason = f"TIVE violation: {remaining:.1f}s remaining"
            return False, reason
        
        # Check TIDE (inter-downvote time) for downvotes
        if vote_type == VoteType.DOWNVOTE:
            time_since_last_downvote = current_time - history['last_downvote']
            if time_since_last_downvote < self.tide:
                remaining = self.tide - time_since_last_downvote
                reason = f"TIDE violation: {remaining:.1f}s remaining"
                return False, reason
        
        return True, None
    
    def record_vote(self, voter_id: str, target_id: str, vote_type: VoteType) -> bool:
        """
        Record a vote if rate limits allow
        
        Args:
            voter_id: ID of voting vehicle
            target_id: ID of target vehicle
            vote_type: Type of vote
            
        Returns:
            True if vote was recorded, False if rejected
        """
        # Check rate limits
        can_vote, reason = self.can_vote(voter_id, vote_type)
        
        if not can_vote:
            self.rejected_votes += 1
            self.logger.debug(f"Vote rejected from {voter_id}: {reason}")
            return False
        
        # Record vote
        current_time = time.time()
        self.vote_history[voter_id]['last_vote'] = current_time
        
        if vote_type == VoteType.DOWNVOTE:
            self.vote_history[voter_id]['last_downvote'] = current_time
            self.vote_counts[target_id]['downvotes'] += 1
        else:
            self.vote_counts[target_id]['upvotes'] += 1
        
        self.logger.info(f"Vote recorded: {voter_id} -> {target_id} ({vote_type.value})")
        return True
    
    def get_vote_counts(self, vehicle_id: str) -> Dict[str, int]:
        """Get vote counts for a vehicle"""
        return self.vote_counts[vehicle_id].copy()
    
    def get_time_until_next_vote(self, voter_id: str) -> float:
        """Get time until voter can vote again (TIVE)"""
        current_time = time.time()
        last_vote = self.vote_history[voter_id]['last_vote']
        time_since = current_time - last_vote
        
        if time_since >= self.tive:
            return 0.0
        
        return self.tive - time_since
    
    def get_time_until_next_downvote(self, voter_id: str) -> float:
        """Get time until voter can downvote again (TIDE)"""
        current_time = time.time()
        last_downvote = self.vote_history[voter_id]['last_downvote']
        time_since = current_time - last_downvote
        
        if time_since >= self.tide:
            return 0.0
        
        return self.tide - time_since
    
    def get_statistics(self) -> Dict:
        """Get voting statistics"""
        total_upvotes = sum(counts['upvotes'] for counts in self.vote_counts.values())
        total_downvotes = sum(counts['downvotes'] for counts in self.vote_counts.values())
        
        return {
            'total_upvotes': total_upvotes,
            'total_downvotes': total_downvotes,
            'total_votes': total_upvotes + total_downvotes,
            'rejected_votes': self.rejected_votes,
            'unique_voters': len(self.vote_history),
            'unique_targets': len(self.vote_counts)
        }
    
    def reset_voter_history(self, voter_id: str):
        """Reset vote history for a voter"""
        if voter_id in self.vote_history:
            del self.vote_history[voter_id]
            self.logger.info(f"Reset vote history for {voter_id}")

