"""
CATS On-Board Module
Implements verification and voting logic for vehicles
"""

import time
import logging
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

from src.common.messages import PerceptionMessage, VoteType, TrustState
from src.common.config import get_config
from src.common.utils import calculate_distance


class CATSModule:
    """
    CATS on-board module for vehicles
    Handles message verification and voting decisions
    """
    
    def __init__(self, vehicle_id: str):
        """
        Initialize CATS module
        
        Args:
            vehicle_id: Vehicle identifier
        """
        self.vehicle_id = vehicle_id
        self.logger = logging.getLogger(f"CATS.Module.{vehicle_id}")
        
        # Configuration
        self.v2x_range = get_config('v2x.range', 300)
        
        # Track received messages
        self.received_messages = {}  # sender_id -> list of messages
        self.message_cache = {}  # message_id -> message
        
        # Track trust states of other vehicles
        self.peer_trust_states = {}  # vehicle_id -> TrustState
        
        # Verification results
        self.verification_results = defaultdict(list)  # sender_id -> list of (timestamp, is_valid)
        
        # Voting decisions
        self.vote_decisions = []  # List of (target_id, vote_type, reason, timestamp)
        
        # Statistics
        self.messages_processed = 0
        self.messages_verified = 0
        self.messages_rejected = 0
        self.votes_cast = 0
        
        self.logger.info(f"CATS module initialized for {vehicle_id}")
    
    def process_message(self, message: PerceptionMessage, 
                       own_position: Tuple[float, float]) -> Dict:
        """
        Process a received V2X message
        
        Args:
            message: Received perception message
            own_position: Own vehicle position for verification
            
        Returns:
            Processing result
        """
        self.messages_processed += 1
        sender_id = message.sender_id
        
        # Check if sender is banned
        if self.is_banned(sender_id):
            self.logger.debug(f"Ignoring message from banned vehicle: {sender_id}")
            self.messages_rejected += 1
            return {'accepted': False, 'reason': 'Sender banned'}
        
        # Verify message
        is_valid, reason = self._verify_message(message, own_position)
        
        # Record verification result
        self.verification_results[sender_id].append((time.time(), is_valid))
        
        if is_valid:
            self.messages_verified += 1
            # Store message
            if sender_id not in self.received_messages:
                self.received_messages[sender_id] = []
            self.received_messages[sender_id].append(message)
            
            return {'accepted': True, 'reason': 'Valid message'}
        else:
            self.messages_rejected += 1
            # Consider voting
            self._consider_voting(sender_id, reason)
            
            return {'accepted': False, 'reason': reason}
    
    def _verify_message(self, message: PerceptionMessage, 
                       own_position: Tuple[float, float]) -> Tuple[bool, str]:
        """
        Verify message plausibility
        
        Args:
            message: Message to verify
            own_position: Own position
            
        Returns:
            Tuple of (is_valid, reason)
        """
        # Check if sender is within communication range
        sender_pos = message.data.position
        distance = calculate_distance(own_position, sender_pos)
        
        if distance > self.v2x_range:
            return False, f"Out of range: {distance:.1f}m > {self.v2x_range}m"
        
        # Check for phantom vehicles (detected objects that don't exist)
        # This is a simplified check - in reality would cross-reference with own sensors
        detected_objects = message.data.detected_objects
        
        if len(detected_objects) > 20:  # Unrealistic number of objects
            return False, "Too many detected objects (possible phantom vehicles)"
        
        # Check speed plausibility
        if message.data.speed < 0 or message.data.speed > 50:  # m/s (180 km/h)
            return False, f"Implausible speed: {message.data.speed} m/s"
        
        # Check lane validity
        if message.data.lane < 0 or message.data.lane > 2:  # 3 lanes (0, 1, 2)
            return False, f"Invalid lane: {message.data.lane}"
        
        # All checks passed
        return True, "Valid"
    
    def _consider_voting(self, target_id: str, reason: str):
        """
        Consider casting a vote based on verification failure
        
        Args:
            target_id: Vehicle that sent invalid message
            reason: Reason for invalidity
        """
        # Check recent verification history
        recent_results = self.verification_results[target_id][-10:]  # Last 10 messages
        
        if len(recent_results) < 3:
            return  # Not enough data
        
        # Calculate failure rate
        failures = sum(1 for _, valid in recent_results if not valid)
        failure_rate = failures / len(recent_results)
        
        # Vote if failure rate is high
        if failure_rate > 0.5:  # More than 50% failures
            vote_type = VoteType.DOWNVOTE
            vote_reason = f"High failure rate: {failure_rate:.1%} ({reason})"
            
            self.vote_decisions.append({
                'target_id': target_id,
                'vote_type': vote_type,
                'reason': vote_reason,
                'timestamp': time.time()
            })
            
            self.logger.info(f"Decided to downvote {target_id}: {vote_reason}")
    
    def get_pending_votes(self) -> List[Dict]:
        """Get votes that need to be sent"""
        pending = self.vote_decisions.copy()
        self.vote_decisions.clear()
        return pending
    
    def update_peer_trust_state(self, vehicle_id: str, trust_state: TrustState):
        """
        Update trust state of a peer vehicle
        
        Args:
            vehicle_id: Peer vehicle ID
            trust_state: New trust state
        """
        old_state = self.peer_trust_states.get(vehicle_id)
        self.peer_trust_states[vehicle_id] = trust_state
        
        if old_state != trust_state:
            self.logger.info(f"Peer {vehicle_id} trust state: "
                           f"{old_state.name if old_state else 'None'} -> {trust_state.name}")
    
    def is_banned(self, vehicle_id: str) -> bool:
        """Check if a vehicle is banned"""
        return self.peer_trust_states.get(vehicle_id) == TrustState.BANNED
    
    def is_untrusted(self, vehicle_id: str) -> bool:
        """Check if a vehicle is untrusted"""
        return self.peer_trust_states.get(vehicle_id) == TrustState.UNTRUSTED
    
    def get_statistics(self) -> Dict:
        """Get CATS module statistics"""
        return {
            'messages_processed': self.messages_processed,
            'messages_verified': self.messages_verified,
            'messages_rejected': self.messages_rejected,
            'verification_rate': self.messages_verified / max(1, self.messages_processed),
            'votes_cast': self.votes_cast,
            'unique_senders': len(self.received_messages)
        }

