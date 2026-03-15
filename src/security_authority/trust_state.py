"""
Trust state management
Handles transitions between TRUSTED, UNTRUSTED, and BANNED states
"""

import time
import logging
from typing import Dict, Optional, Tuple
from enum import Enum

from src.common.messages import TrustState
from src.common.config import get_config


class TrustStateManager:
    """
    Manages trust state transitions for vehicles
    Based on CATS paper three-state model
    """
    
    def __init__(self):
        """Initialize trust state manager"""
        self.logger = logging.getLogger("CATS.TrustState")
        
        # Load thresholds from config
        self.untrust_threshold = get_config('reputation.untrust_threshold', -10)
        self.ban_threshold = get_config('reputation.ban_threshold', -20)
        
        # Track trust states
        self.trust_states = {}  # vehicle_id -> TrustState
        self.state_transitions = {}  # vehicle_id -> list of (timestamp, old_state, new_state)
        self.ban_times = {}  # vehicle_id -> timestamp when banned
        
        self.logger.info("Trust State Manager initialized")
    
    def initialize_vehicle(self, vehicle_id: str, initial_state: TrustState = TrustState.TRUSTED):
        """
        Initialize trust state for a vehicle
        
        Args:
            vehicle_id: Vehicle identifier
            initial_state: Starting trust state (default TRUSTED)
        """
        self.trust_states[vehicle_id] = initial_state
        self.state_transitions[vehicle_id] = [(time.time(), None, initial_state)]
        self.logger.debug(f"Initialized trust state for {vehicle_id}: {initial_state.name}")
    
    def update_trust_state(self, vehicle_id: str, reputation: int) -> Tuple[TrustState, bool]:
        """
        Update trust state based on reputation
        
        Args:
            vehicle_id: Vehicle identifier
            reputation: Current reputation score
            
        Returns:
            Tuple of (new_trust_state, state_changed)
        """
        if vehicle_id not in self.trust_states:
            self.initialize_vehicle(vehicle_id)
        
        old_state = self.trust_states[vehicle_id]
        new_state = self._determine_state(reputation)
        
        state_changed = old_state != new_state
        
        if state_changed:
            self._transition_state(vehicle_id, old_state, new_state)
        
        return new_state, state_changed
    
    def _determine_state(self, reputation: int) -> TrustState:
        """
        Determine trust state from reputation score
        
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
    
    def _transition_state(self, vehicle_id: str, old_state: TrustState, new_state: TrustState):
        """
        Perform state transition
        
        Args:
            vehicle_id: Vehicle identifier
            old_state: Previous trust state
            new_state: New trust state
        """
        current_time = time.time()
        
        self.trust_states[vehicle_id] = new_state
        self.state_transitions[vehicle_id].append((current_time, old_state, new_state))
        
        # Record ban time
        if new_state == TrustState.BANNED and old_state != TrustState.BANNED:
            self.ban_times[vehicle_id] = current_time
            self.logger.warning(f"🚫 Vehicle {vehicle_id} BANNED "
                              f"(transition: {old_state.name} -> {new_state.name})")
        elif new_state == TrustState.UNTRUSTED and old_state == TrustState.TRUSTED:
            self.logger.warning(f"⚠️  Vehicle {vehicle_id} UNTRUSTED "
                              f"(transition: {old_state.name} -> {new_state.name})")
        elif new_state == TrustState.TRUSTED and old_state != TrustState.TRUSTED:
            self.logger.info(f"✅ Vehicle {vehicle_id} TRUSTED "
                           f"(transition: {old_state.name} -> {new_state.name})")
    
    def get_trust_state(self, vehicle_id: str) -> TrustState:
        """Get current trust state"""
        if vehicle_id not in self.trust_states:
            self.initialize_vehicle(vehicle_id)
        return self.trust_states[vehicle_id]
    
    def is_trusted(self, vehicle_id: str) -> bool:
        """Check if vehicle is in TRUSTED state"""
        return self.get_trust_state(vehicle_id) == TrustState.TRUSTED
    
    def is_banned(self, vehicle_id: str) -> bool:
        """Check if vehicle is BANNED"""
        return self.get_trust_state(vehicle_id) == TrustState.BANNED
    
    def get_ban_time(self, vehicle_id: str) -> Optional[float]:
        """Get time when vehicle was banned"""
        return self.ban_times.get(vehicle_id)
    
    def get_time_since_ban(self, vehicle_id: str) -> Optional[float]:
        """Get time elapsed since ban"""
        ban_time = self.get_ban_time(vehicle_id)
        if ban_time:
            return time.time() - ban_time
        return None
    
    def get_state_transitions(self, vehicle_id: str) -> list:
        """Get history of state transitions"""
        return self.state_transitions.get(vehicle_id, [])
    
    def get_all_states(self) -> Dict[str, TrustState]:
        """Get all vehicle trust states"""
        return self.trust_states.copy()
    
    def get_state_distribution(self) -> Dict[str, int]:
        """Get distribution of trust states"""
        distribution = {
            'TRUSTED': 0,
            'UNTRUSTED': 0,
            'BANNED': 0
        }
        
        for state in self.trust_states.values():
            distribution[state.name] += 1
        
        return distribution

