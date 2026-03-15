"""
Voting channel using ZeroMQ Request/Reply
Implements secure voting communication with SA
"""

import zmq
import logging
import json
from typing import Dict, Optional

from src.common.messages import Vote, VoteType


class VotingClient:
    """
    Voting client for vehicles
    Sends votes to Security Authority using REQ/REP pattern
    """
    
    def __init__(self, vehicle_id: str, sa_address: str = "tcp://localhost:5556"):
        """
        Initialize voting client
        
        Args:
            vehicle_id: Vehicle identifier
            sa_address: Security Authority address
        """
        self.vehicle_id = vehicle_id
        self.sa_address = sa_address
        self.logger = logging.getLogger(f"CATS.VoteClient.{vehicle_id}")
        
        # ZeroMQ context and socket
        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.REQ)
        self.socket.connect(sa_address)
        self.socket.setsockopt(zmq.RCVTIMEO, 5000)  # 5 second timeout
        
        self.votes_sent = 0
        self.votes_accepted = 0
        self.votes_rejected = 0
        
        self.logger.info(f"Voting client connected to {sa_address}")
    
    def send_vote(self, target_id: str, vote_type: VoteType, reason: str = "") -> Dict:
        """
        Send a vote to the Security Authority
        
        Args:
            target_id: Vehicle being voted on
            vote_type: UPVOTE or DOWNVOTE
            reason: Reason for vote
            
        Returns:
            Response from SA
        """
        vote = Vote(
            voter_id=self.vehicle_id,
            target_id=target_id,
            vote_type=vote_type,
            timestamp=0,  # Will be set by SA
            reason=reason
        )
        
        try:
            # Send vote
            self.socket.send_string(vote.to_json())
            self.votes_sent += 1
            
            # Wait for response
            response_json = self.socket.recv_string()
            response = json.loads(response_json)
            
            if response.get('success', False):
                self.votes_accepted += 1
                self.logger.info(f"Vote accepted: {target_id} ({vote_type.value})")
            else:
                self.votes_rejected += 1
                reason = response.get('reason', 'Unknown')
                self.logger.warning(f"Vote rejected: {reason}")
            
            return response
            
        except zmq.Again:
            self.logger.error("Vote timeout - SA not responding")
            self.votes_rejected += 1
            return {'success': False, 'reason': 'Timeout'}
        except Exception as e:
            self.logger.error(f"Error sending vote: {e}")
            self.votes_rejected += 1
            return {'success': False, 'reason': str(e)}
    
    def get_statistics(self) -> Dict:
        """Get voting statistics"""
        return {
            'votes_sent': self.votes_sent,
            'votes_accepted': self.votes_accepted,
            'votes_rejected': self.votes_rejected,
            'acceptance_rate': self.votes_accepted / max(1, self.votes_sent)
        }
    
    def close(self):
        """Close voting client"""
        self.socket.close()
        self.context.term()
        self.logger.info(f"Voting client closed. Stats: {self.get_statistics()}")


class VotingServer:
    """
    Voting server for Security Authority
    Receives votes using REP socket
    """
    
    def __init__(self, port: int = 5556):
        """
        Initialize voting server
        
        Args:
            port: Port to listen on
        """
        self.port = port
        self.logger = logging.getLogger("CATS.VoteServer")
        
        # ZeroMQ context and socket
        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.REP)
        self.socket.bind(f"tcp://*:{port}")
        
        # Vote processing callback
        self.vote_processor = None
        
        self.votes_received = 0
        
        self.logger.info(f"Voting server started on port {port}")
    
    def set_vote_processor(self, processor):
        """
        Set callback for processing votes
        
        Args:
            processor: Function that takes a Vote and returns a response dict
        """
        self.vote_processor = processor
    
    def process_vote_request(self) -> bool:
        """
        Process a single vote request (non-blocking)
        
        Returns:
            True if a vote was processed, False if no vote available
        """
        try:
            # Non-blocking receive
            vote_json = self.socket.recv_string(flags=zmq.NOBLOCK)
            self.votes_received += 1
            
            # Parse vote
            vote = Vote.from_json(vote_json)
            
            # Process vote
            if self.vote_processor:
                response = self.vote_processor(vote)
            else:
                response = {'success': False, 'reason': 'No processor configured'}
            
            # Send response
            self.socket.send_string(json.dumps(response))
            
            return True
            
        except zmq.Again:
            # No message available
            return False
        except Exception as e:
            self.logger.error(f"Error processing vote: {e}")
            # Send error response
            try:
                self.socket.send_string(json.dumps({
                    'success': False,
                    'reason': f'Server error: {str(e)}'
                }))
            except:
                pass
            return False
    
    def close(self):
        """Close voting server"""
        self.socket.close()
        self.context.term()
        self.logger.info(f"Voting server closed. Votes received: {self.votes_received}")

