"""
Message formats for V2X communication and voting
Based on CATS paper specifications
"""

import time
import json
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional
from enum import Enum


class MessageType(Enum):
    """Message types in CATS system"""
    PERCEPTION = "perception"
    VOTE = "vote"
    TRUST_UPDATE = "trust_update"
    CERTIFICATE = "certificate"


class VoteType(Enum):
    """Vote types"""
    UPVOTE = "UP"
    DOWNVOTE = "DOWN"


class TrustState(Enum):
    """Trust states from CATS paper"""
    TRUSTED = 0
    UNTRUSTED = 1
    BANNED = 2


@dataclass
class PerceptionData:
    """Perception data shared via V2X"""
    vehicle_id: str
    timestamp: float
    position: tuple  # (x, y)
    speed: float
    lane: int
    heading: float
    detected_objects: List[Dict[str, Any]]  # Other vehicles/objects seen
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict):
        return cls(**data)


@dataclass
class PerceptionMessage:
    """V2X perception message with signature"""
    msg_type: str
    sender_id: str
    timestamp: float
    sequence_num: int
    data: PerceptionData
    signature: Optional[bytes] = None
    
    def to_json(self) -> str:
        msg_dict = {
            'msg_type': self.msg_type,
            'sender_id': self.sender_id,
            'timestamp': self.timestamp,
            'sequence_num': self.sequence_num,
            'data': self.data.to_dict(),
            'signature': self.signature.hex() if self.signature else None
        }
        return json.dumps(msg_dict)
    
    @classmethod
    def from_json(cls, json_str: str):
        data = json.loads(json_str)
        perception_data = PerceptionData.from_dict(data['data'])
        signature = bytes.fromhex(data['signature']) if data['signature'] else None
        return cls(
            msg_type=data['msg_type'],
            sender_id=data['sender_id'],
            timestamp=data['timestamp'],
            sequence_num=data['sequence_num'],
            data=perception_data,
            signature=signature
        )


@dataclass
class Vote:
    """Vote message sent to Security Authority"""
    voter_id: str
    target_id: str
    vote_type: VoteType
    timestamp: float
    reason: str  # Why this vote was cast
    signature: Optional[bytes] = None
    
    def to_json(self) -> str:
        return json.dumps({
            'voter_id': self.voter_id,
            'target_id': self.target_id,
            'vote_type': self.vote_type.value,
            'timestamp': self.timestamp,
            'reason': self.reason,
            'signature': self.signature.hex() if self.signature else None
        })
    
    @classmethod
    def from_json(cls, json_str: str):
        data = json.loads(json_str)
        signature = bytes.fromhex(data['signature']) if data['signature'] else None
        return cls(
            voter_id=data['voter_id'],
            target_id=data['target_id'],
            vote_type=VoteType(data['vote_type']),
            timestamp=data['timestamp'],
            reason=data['reason'],
            signature=signature
        )


@dataclass
class TrustUpdate:
    """Trust state update from SA to vehicles"""
    vehicle_id: str
    trust_state: TrustState
    reputation_score: int
    timestamp: float
    
    def to_json(self) -> str:
        return json.dumps({
            'vehicle_id': self.vehicle_id,
            'trust_state': self.trust_state.value,
            'reputation_score': self.reputation_score,
            'timestamp': self.timestamp
        })
    
    @classmethod
    def from_json(cls, json_str: str):
        data = json.loads(json_str)
        return cls(
            vehicle_id=data['vehicle_id'],
            trust_state=TrustState(data['trust_state']),
            reputation_score=data['reputation_score'],
            timestamp=data['timestamp']
        )


def create_perception_message(vehicle_id: str, position: tuple, speed: float, 
                              lane: int, heading: float, 
                              detected_objects: List[Dict]) -> PerceptionMessage:
    """Helper to create perception message"""
    perception_data = PerceptionData(
        vehicle_id=vehicle_id,
        timestamp=time.time(),
        position=position,
        speed=speed,
        lane=lane,
        heading=heading,
        detected_objects=detected_objects
    )
    
    return PerceptionMessage(
        msg_type=MessageType.PERCEPTION.value,
        sender_id=vehicle_id,
        timestamp=time.time(),
        sequence_num=0,  # Will be set by sender
        data=perception_data
    )

