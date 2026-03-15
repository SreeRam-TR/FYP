"""
Vehicle class integrating SUMO, CATS, and communication
"""

import time
import logging
import asyncio
from typing import Optional, Tuple, List

import traci

from src.common.messages import PerceptionMessage, PerceptionData, VoteType, TrustUpdate
from src.common.config import get_config
from src.vehicle.cats_module import CATSModule
from src.communication.v2x import V2XCommunication
from src.communication.voting_channel import VotingClient
from src.crypto.signatures import MessageAuthenticator


class Vehicle:
    """
    Vehicle with CATS capabilities
    Integrates SUMO simulation, CATS module, and communication
    """
    
    def __init__(self, vehicle_id: str, is_malicious: bool = False):
        """
        Initialize vehicle
        
        Args:
            vehicle_id: Unique vehicle identifier
            is_malicious: Whether this is a malicious vehicle
        """
        self.vehicle_id = vehicle_id
        self.is_malicious = is_malicious
        self.logger = logging.getLogger(f"CATS.Vehicle.{vehicle_id}")
        
        # CATS module
        self.cats_module = CATSModule(vehicle_id)
        
        # Cryptography
        self.authenticator = MessageAuthenticator(vehicle_id)
        
        # Communication (will be initialized later)
        self.v2x = None
        self.voting_client = None
        
        # State
        self.position = (0.0, 0.0)
        self.speed = 0.0
        self.lane = 0
        self.heading = 0.0
        self.is_active = False
        
        # Message sequence number
        self.sequence_num = 0
        
        # Broadcast frequency
        self.broadcast_frequency = get_config('v2x.frequency', 10)  # Hz
        self.last_broadcast_time = 0.0
        
        # Statistics
        self.messages_sent = 0
        self.messages_received = 0
        
        self.logger.info(f"Vehicle initialized: {vehicle_id} "
                        f"({'MALICIOUS' if is_malicious else 'HONEST'})")
    
    def initialize_communication(self, v2x_address: str, voting_address: str):
        """
        Initialize communication channels
        
        Args:
            v2x_address: V2X hub address
            voting_address: Voting server address
        """
        # V2X communication
        self.v2x = V2XCommunication(self.vehicle_id)
        self.v2x.start_subscriber([v2x_address])
        
        # Voting client
        self.voting_client = VotingClient(self.vehicle_id, voting_address)
        
        self.logger.info("Communication initialized")
    
    def update_from_sumo(self):
        """Update vehicle state from SUMO"""
        try:
            # Check if vehicle exists in SUMO
            if self.vehicle_id not in traci.vehicle.getIDList():
                self.is_active = False
                return
            
            self.is_active = True
            
            # Get position
            x, y = traci.vehicle.getPosition(self.vehicle_id)
            self.position = (x, y)
            
            # Get speed
            self.speed = traci.vehicle.getSpeed(self.vehicle_id)
            
            # Get lane
            self.lane = traci.vehicle.getLaneIndex(self.vehicle_id)
            
            # Get heading
            self.heading = traci.vehicle.getAngle(self.vehicle_id)
            
        except traci.exceptions.TraCIException as e:
            self.logger.error(f"SUMO error: {e}")
            self.is_active = False
    
    def should_broadcast(self) -> bool:
        """Check if it's time to broadcast"""
        current_time = time.time()
        time_since_last = current_time - self.last_broadcast_time
        broadcast_interval = 1.0 / self.broadcast_frequency
        
        return time_since_last >= broadcast_interval
    
    def create_perception_message(self) -> PerceptionMessage:
        """Create perception message from current state"""
        # Detected objects (simplified - would come from sensors)
        detected_objects = []
        
        perception_data = PerceptionData(
            vehicle_id=self.vehicle_id,
            timestamp=time.time(),
            position=self.position,
            speed=self.speed,
            lane=self.lane,
            heading=self.heading,
            detected_objects=detected_objects
        )
        
        message = PerceptionMessage(
            msg_type="perception",
            sender_id=self.vehicle_id,
            timestamp=time.time(),
            sequence_num=self.sequence_num,
            data=perception_data
        )
        
        self.sequence_num += 1
        return message
    
    def broadcast_perception(self) -> Optional[PerceptionMessage]:
        """Create and sign a perception message for broadcast.

        The actual network broadcast is performed by the central
        :class:`V2XBroadcastHub` in the simulator. This method
        returns the prepared :class:`PerceptionMessage` so the
        simulator can relay it and optionally store it in the DB.
        """
        if not self.is_active or not self.v2x:
            return None

        if not self.should_broadcast():
            return None

        # Create message from current state
        message = self.create_perception_message()

        # Sign message
        message_str = message.to_json()
        signature, _ = self.authenticator.sign(message_str)
        message.signature = signature

        # Update local statistics; network broadcast happens in simulator
        self.messages_sent += 1
        self.last_broadcast_time = time.time()

        return message

    def process_incoming_messages(self):
        """Process any incoming V2X messages (non-blocking)."""
        if not self.v2x:
            return

        def message_handler(message: PerceptionMessage):
            self.messages_received += 1

            # Process with CATS module
            result = self.cats_module.process_message(message, self.position)

            if not result['accepted']:
                self.logger.debug(
                    f"Rejected message from {message.sender_id}: {result['reason']}"
                )

        # Drain any pending messages from the subscriber socket
        self.v2x.poll_messages(message_handler)
    
    def send_pending_votes(self):
        """Send any pending votes to SA"""
        if not self.voting_client:
            return
        
        pending_votes = self.cats_module.get_pending_votes()
        
        for vote_decision in pending_votes:
            response = self.voting_client.send_vote(
                target_id=vote_decision['target_id'],
                vote_type=vote_decision['vote_type'],
                reason=vote_decision['reason']
            )
            
            if response.get('success'):
                self.cats_module.votes_cast += 1
    
    def handle_trust_update(self, update: TrustUpdate):
        """Handle trust state update from SA"""
        self.cats_module.update_peer_trust_state(
            update.vehicle_id,
            update.trust_state
        )
    
    def get_status(self) -> dict:
        """Get vehicle status"""
        return {
            'vehicle_id': self.vehicle_id,
            'is_malicious': self.is_malicious,
            'is_active': self.is_active,
            'position': self.position,
            'speed': self.speed,
            'lane': self.lane,
            'messages_sent': self.messages_sent,
            'messages_received': self.messages_received,
            'cats_stats': self.cats_module.get_statistics()
        }

