"""
Reputation management system
Based on CATS paper specifications
"""

import time
import logging
from typing import Dict, Optional

from src.common.messages import VoteType, TrustState
from src.common.config import get_config


class ReputationManager:
    """
    Manages vehicle reputation scores
    Implements reputation updates based on votes
    """
    
    def __init__(self):
        """Initialize reputation manager"""
        self.logger = logging.getLogger("CATS.Reputation")
        
        # Load configuration
        self.upvote_weight = get_config('reputation.upvote_weight', 1)
        self.downvote_weight = get_config('reputation.downvote_weight', -5)
        self.untrust_threshold = get_config('reputation.untrust_threshold', -10)
        self.ban_threshold = get_config('reputation.ban_threshold', -20)
        self.decay_rate = get_config('reputation.decay_rate', 0.1)
        self.recovery_enabled = get_config('reputation.recovery_enabled', True)
        
        # In-memory reputation cache
        self.reputations = {}  # vehicle_id -> {'score': int, 'last_update': float}
        
        self.logger.info(f"Reputation Manager initialized")
        self.logger.info(f"Upvote weight: {self.upvote_weight}, Downvote weight: {self.downvote_weight}")
        self.logger.info(f"Untrust threshold: {self.untrust_threshold}, Ban threshold: {self.ban_threshold}")
    
    def initialize_vehicle(self, vehicle_id: str, initial_score: int = 0):
        """
        Initialize reputation for a new vehicle
        
        Args:
            vehicle_id: Vehicle identifier
            initial_score: Starting reputation score
        """
        self.reputations[vehicle_id] = {
            'score': initial_score,
            'last_update': time.time()
        }
        self.logger.debug(f"Initialized reputation for {vehicle_id}: {initial_score}")
    
    def process_vote(self, target_id: str, vote_type: VoteType) -> int:
        """
        Process a vote and update reputation
        
        Args:
            target_id: Vehicle being voted on
            vote_type: UPVOTE or DOWNVOTE
            
        Returns:
            New reputation score
        """
        if target_id not in self.reputations:
            self.initialize_vehicle(target_id)
        
        # Apply decay if recovery is enabled
        if self.recovery_enabled:
            self._apply_decay(target_id)
        
        # Update score based on vote
        if vote_type == VoteType.UPVOTE:
            delta = self.upvote_weight
        else:  # DOWNVOTE
            delta = self.downvote_weight
        
        old_score = self.reputations[target_id]['score']
        new_score = old_score + delta
        
        self.reputations[target_id]['score'] = new_score
        self.reputations[target_id]['last_update'] = time.time()
        
        self.logger.info(f"Vote processed for {target_id}: {vote_type.value} "
                        f"({old_score} -> {new_score})")
        
        return new_score
    
    def get_reputation(self, vehicle_id: str) -> int:
        """
        Get current reputation score
        
        Args:
            vehicle_id: Vehicle identifier
            
        Returns:
            Current reputation score
        """
        if vehicle_id not in self.reputations:
            self.initialize_vehicle(vehicle_id)
        
        # Apply decay before returning
        if self.recovery_enabled:
            self._apply_decay(vehicle_id)
        
        return self.reputations[vehicle_id]['score']
    
    def get_trust_state_from_reputation(self, reputation: int) -> TrustState:
        """
        Determine trust state based on reputation
        
        Args:
            reputation: Reputation score
            
        Returns:
            Corresponding trust state
        """
        if reputation <= self.ban_threshold:
            return TrustState.BANNED
        elif reputation <= self.untrust_threshold:
            return TrustState.UNTRUSTED
        else:
            return TrustState.TRUSTED
    
    def _apply_decay(self, vehicle_id: str):
        """
        Apply reputation decay (recovery mechanism)
        Reputation slowly recovers towards 0 over time
        
        Args:
            vehicle_id: Vehicle identifier
        """
        if vehicle_id not in self.reputations:
            return
        
        current_time = time.time()
        last_update = self.reputations[vehicle_id]['last_update']
        time_elapsed = current_time - last_update
        
        current_score = self.reputations[vehicle_id]['score']
        
        # Only apply decay if score is negative (recovery)
        if current_score < 0:
            decay_amount = self.decay_rate * time_elapsed
            new_score = min(0, current_score + decay_amount)
            
            if new_score != current_score:
                self.reputations[vehicle_id]['score'] = new_score
                self.reputations[vehicle_id]['last_update'] = current_time
                self.logger.debug(f"Applied decay to {vehicle_id}: "
                                f"{current_score:.2f} -> {new_score:.2f}")
    
    def get_all_reputations(self) -> Dict[str, int]:
        """Get all vehicle reputations"""
        return {vid: data['score'] for vid, data in self.reputations.items()}
    
    def reset_reputation(self, vehicle_id: str, new_score: int = 0):
        """Reset a vehicle's reputation"""
        if vehicle_id in self.reputations:
            self.reputations[vehicle_id]['score'] = new_score
            self.reputations[vehicle_id]['last_update'] = time.time()
            self.logger.info(f"Reset reputation for {vehicle_id} to {new_score}")

