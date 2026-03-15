"""
Security Authority Server
Main SA component that integrates all CATS security mechanisms
"""

import time
import logging
import asyncio
from typing import Dict, List, Optional

from src.common.messages import Vote, VoteType, TrustState, TrustUpdate
from src.common.config import get_config
from src.security_authority.database import ReputationDatabase
from src.security_authority.reputation import ReputationManager
from src.security_authority.trust_state import TrustStateManager
from src.security_authority.flagging import FlaggingSystem
from src.security_authority.voting import VotingSystem
from src.crypto.certificates import CertificateAuthority


class SecurityAuthority:
    """
    Security Authority Server
    Central authority for CATS framework
    """
    
    def __init__(self):
        """Initialize Security Authority"""
        self.logger = logging.getLogger("CATS.SA")
        
        # Initialize components
        self.database = ReputationDatabase()
        self.reputation_manager = ReputationManager()
        self.trust_state_manager = TrustStateManager()
        self.flagging_system = FlaggingSystem()
        self.voting_system = VotingSystem()
        self.certificate_authority = CertificateAuthority()
        
        # Track registered vehicles
        self.registered_vehicles = set()
        
        # Trust update callbacks
        self.trust_update_callbacks = []
        
        self.logger.info("✅ Security Authority initialized")
    
    def register_vehicle(self, vehicle_id: str, public_key_bytes: bytes):
        """
        Register a new vehicle with the SA
        
        Args:
            vehicle_id: Vehicle identifier
            public_key_bytes: Vehicle's public key
        """
        if vehicle_id in self.registered_vehicles:
            self.logger.warning(f"Vehicle {vehicle_id} already registered")
            return
        
        # Initialize in all systems
        self.database.init_vehicle(vehicle_id)
        self.reputation_manager.initialize_vehicle(vehicle_id)
        self.trust_state_manager.initialize_vehicle(vehicle_id)
        
        # Issue initial certificate
        cert = self.certificate_authority.issue_certificate(
            vehicle_id=vehicle_id,
            public_key_bytes=public_key_bytes,
            trust_state=TrustState.TRUSTED,
            reputation_score=0
        )
        
        self.registered_vehicles.add(vehicle_id)
        self.logger.info(f"✅ Registered vehicle: {vehicle_id}")
    
    def process_vote(self, vote: Vote) -> Dict:
        """
        Process a vote from a vehicle
        
        Args:
            vote: Vote object
            
        Returns:
            Processing result
        """
        voter_id = vote.voter_id
        target_id = vote.target_id
        vote_type = vote.vote_type
        
        # Check if voter is allowed to vote (not banned)
        voter_state = self.trust_state_manager.get_trust_state(voter_id)
        if voter_state == TrustState.BANNED:
            self.logger.warning(f"Vote rejected: {voter_id} is BANNED")
            return {'success': False, 'reason': 'Voter is banned'}
        
        # Check rate limits
        if not self.voting_system.record_vote(voter_id, target_id, vote_type):
            return {'success': False, 'reason': 'Rate limit exceeded'}
        
        # Update reputation
        new_reputation = self.reputation_manager.process_vote(target_id, vote_type)
        
        # Update trust state
        new_trust_state, state_changed = self.trust_state_manager.update_trust_state(
            target_id, new_reputation
        )
        
        # Update database
        self.database.update_reputation(target_id, new_reputation, new_trust_state)
        self.database.record_vote(voter_id, target_id, vote_type, vote.reason)
        
        # Handle state changes
        if state_changed:
            self._handle_trust_state_change(target_id, new_trust_state, new_reputation)
        
        # Check flagging
        if vote_type == VoteType.DOWNVOTE:
            self._check_flagging(target_id)
        
        return {
            'success': True,
            'target_id': target_id,
            'new_reputation': new_reputation,
            'new_trust_state': new_trust_state.name,
            'state_changed': state_changed
        }
    
    def _handle_trust_state_change(self, vehicle_id: str, new_state: TrustState, 
                                   reputation: int):
        """Handle trust state transition"""
        # Update certificate
        cert = self.certificate_authority.get_active_certificate(vehicle_id)
        if cert:
            self.certificate_authority.update_certificate_trust_state(
                vehicle_id, new_state, reputation
            )
        
        # Revoke certificates if banned
        if new_state == TrustState.BANNED:
            self.certificate_authority.revoke_all_certificates(vehicle_id)
            self.logger.critical(f"🚫 BANNED: {vehicle_id} (reputation: {reputation})")
        
        # Notify subscribers
        self._broadcast_trust_update(vehicle_id, new_state, reputation)
    
    def _check_flagging(self, vehicle_id: str):
        """Check and update flags for a vehicle"""
        # Update flagging window
        self.flagging_system.update_window()
        
        # Get current reputation
        reputation = self.reputation_manager.get_reputation(vehicle_id)
        
        # Issue flags based on reputation
        if reputation <= -15:  # Threshold for red flag
            self.flagging_system.add_red_flag(vehicle_id)
            self.database.add_flag(vehicle_id, 'RED', 
                                  self.flagging_system.current_window_id)
        elif reputation <= -5:  # Threshold for yellow flag
            self.flagging_system.add_yellow_flag(vehicle_id)
            self.database.add_flag(vehicle_id, 'YELLOW', 
                                  self.flagging_system.current_window_id)
    
    def _broadcast_trust_update(self, vehicle_id: str, trust_state: TrustState, 
                               reputation: int):
        """Broadcast trust update to all callbacks"""
        update = TrustUpdate(
            vehicle_id=vehicle_id,
            trust_state=trust_state,
            reputation_score=reputation,
            timestamp=time.time()
        )
        
        for callback in self.trust_update_callbacks:
            try:
                callback(update)
            except Exception as e:
                self.logger.error(f"Error in trust update callback: {e}")
    
    def get_vehicle_status(self, vehicle_id: str) -> Dict:
        """Get complete status of a vehicle"""
        reputation = self.reputation_manager.get_reputation(vehicle_id)
        trust_state = self.trust_state_manager.get_trust_state(vehicle_id)
        flags = self.flagging_system.get_flag_summary(vehicle_id)
        vote_counts = self.voting_system.get_vote_counts(vehicle_id)
        
        return {
            'vehicle_id': vehicle_id,
            'reputation': reputation,
            'trust_state': trust_state.name,
            'flags': flags,
            'vote_counts': vote_counts,
            'is_banned': trust_state == TrustState.BANNED
        }
    
    def get_all_statuses(self) -> List[Dict]:
        """Get status of all vehicles"""
        return [self.get_vehicle_status(vid) for vid in self.registered_vehicles]
    
    def get_statistics(self) -> Dict:
        """Get SA statistics"""
        return {
            'registered_vehicles': len(self.registered_vehicles),
            'trust_distribution': self.trust_state_manager.get_state_distribution(),
            'voting_stats': self.voting_system.get_statistics(),
            'total_flags': sum(
                self.flagging_system.get_flag_summary(vid)['total_flags']
                for vid in self.registered_vehicles
            )
        }

