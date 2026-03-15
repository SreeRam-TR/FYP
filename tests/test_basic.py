"""
Basic tests for CATS components
"""

import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.common.messages import VoteType, TrustState, Vote
from src.security_authority.reputation import ReputationManager
from src.security_authority.trust_state import TrustStateManager
from src.security_authority.voting import VotingSystem
from src.crypto.signatures import SignatureManager


class TestReputation:
    """Test reputation management"""
    
    def test_initialization(self):
        """Test reputation manager initialization"""
        manager = ReputationManager()
        manager.initialize_vehicle("veh_0")
        
        reputation = manager.get_reputation("veh_0")
        assert reputation == 0
    
    def test_upvote(self):
        """Test upvote processing"""
        manager = ReputationManager()
        manager.initialize_vehicle("veh_0")
        
        new_score = manager.process_vote("veh_0", VoteType.UPVOTE)
        assert new_score == 1
    
    def test_downvote(self):
        """Test downvote processing"""
        manager = ReputationManager()
        manager.initialize_vehicle("veh_0")
        
        new_score = manager.process_vote("veh_0", VoteType.DOWNVOTE)
        assert new_score == -5
    
    def test_trust_state_from_reputation(self):
        """Test trust state determination"""
        manager = ReputationManager()
        
        assert manager.get_trust_state_from_reputation(0) == TrustState.TRUSTED
        assert manager.get_trust_state_from_reputation(-10) == TrustState.UNTRUSTED
        assert manager.get_trust_state_from_reputation(-20) == TrustState.BANNED


class TestTrustState:
    """Test trust state management"""
    
    def test_initialization(self):
        """Test trust state initialization"""
        manager = TrustStateManager()
        manager.initialize_vehicle("veh_0")
        
        state = manager.get_trust_state("veh_0")
        assert state == TrustState.TRUSTED
    
    def test_state_transition(self):
        """Test state transitions"""
        manager = TrustStateManager()
        manager.initialize_vehicle("veh_0")
        
        # Transition to untrusted
        new_state, changed = manager.update_trust_state("veh_0", -10)
        assert new_state == TrustState.UNTRUSTED
        assert changed == True
        
        # Transition to banned
        new_state, changed = manager.update_trust_state("veh_0", -20)
        assert new_state == TrustState.BANNED
        assert changed == True
    
    def test_is_banned(self):
        """Test banned check"""
        manager = TrustStateManager()
        manager.initialize_vehicle("veh_0")
        
        assert manager.is_banned("veh_0") == False
        
        manager.update_trust_state("veh_0", -20)
        assert manager.is_banned("veh_0") == True


class TestVoting:
    """Test voting system"""
    
    def test_rate_limiting_tive(self):
        """Test TIVE rate limiting"""
        voting = VotingSystem()
        
        # First vote should succeed
        can_vote, reason = voting.can_vote("veh_0", VoteType.UPVOTE)
        assert can_vote == True
        
        voting.record_vote("veh_0", "veh_1", VoteType.UPVOTE)
        
        # Immediate second vote should fail (TIVE)
        can_vote, reason = voting.can_vote("veh_0", VoteType.UPVOTE)
        assert can_vote == False
        assert "TIVE" in reason
    
    def test_rate_limiting_tide(self):
        """Test TIDE rate limiting"""
        voting = VotingSystem()
        
        # First downvote should succeed
        voting.record_vote("veh_0", "veh_1", VoteType.DOWNVOTE)
        
        # Immediate second downvote should fail (TIDE)
        can_vote, reason = voting.can_vote("veh_0", VoteType.DOWNVOTE)
        assert can_vote == False
        assert "TIDE" in reason


class TestCryptography:
    """Test cryptographic operations"""
    
    def test_key_generation(self):
        """Test RSA key generation"""
        sig_manager = SignatureManager(key_size=2048)
        
        assert sig_manager.private_key is not None
        assert sig_manager.public_key is not None
    
    def test_signature_creation(self):
        """Test message signing"""
        sig_manager = SignatureManager()
        message = b"Test message"
        
        signature, time_taken = sig_manager.sign_message(message)
        
        assert signature is not None
        assert len(signature) > 0
        assert time_taken >= 0
    
    def test_signature_verification(self):
        """Test signature verification"""
        sig_manager = SignatureManager()
        message = b"Test message"
        
        signature, _ = sig_manager.sign_message(message)
        is_valid, _ = sig_manager.verify_signature(
            message, signature, sig_manager.public_key
        )
        
        assert is_valid == True
    
    def test_invalid_signature(self):
        """Test invalid signature detection"""
        sig_manager = SignatureManager()
        message = b"Test message"
        wrong_message = b"Wrong message"
        
        signature, _ = sig_manager.sign_message(message)
        is_valid, _ = sig_manager.verify_signature(
            wrong_message, signature, sig_manager.public_key
        )
        
        assert is_valid == False


class TestMessages:
    """Test message formats"""
    
    def test_vote_serialization(self):
        """Test vote JSON serialization"""
        vote = Vote(
            voter_id="veh_0",
            target_id="veh_1",
            vote_type=VoteType.DOWNVOTE,
            timestamp=123.456,
            reason="Test reason"
        )
        
        json_str = vote.to_json()
        reconstructed = Vote.from_json(json_str)
        
        assert reconstructed.voter_id == vote.voter_id
        assert reconstructed.target_id == vote.target_id
        assert reconstructed.vote_type == vote.vote_type
        assert reconstructed.reason == vote.reason


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

