"""
V2X Communication using ZeroMQ Pub/Sub
Implements broadcast communication for perception messages
"""

import zmq
import logging
import asyncio
from typing import Callable, Optional

from src.common.messages import PerceptionMessage
from src.common.config import get_config


class V2XCommunication:
    """
    V2X communication layer using ZeroMQ
    Publisher/Subscriber pattern for broadcast messages
    """
    
    def __init__(self, vehicle_id: str, pub_port: int = 5555, sub_port: int = 5555):
        """
        Initialize V2X communication
        
        Args:
            vehicle_id: Unique vehicle identifier
            pub_port: Port for publishing messages
            sub_port: Port for subscribing to messages
        """
        self.vehicle_id = vehicle_id
        self.pub_port = pub_port
        self.sub_port = sub_port
        self.logger = logging.getLogger(f"CATS.V2X.{vehicle_id}")
        
        # ZeroMQ context and sockets
        self.context = zmq.Context()
        self.publisher = None
        self.subscriber = None
        
        # Message callback
        self.message_callback = None
        
        # Statistics
        self.messages_sent = 0
        self.messages_received = 0
        
        self.logger.debug(f"V2X initialized for {vehicle_id}")
    
    def start_publisher(self, port: Optional[int] = None):
        """
        Start publishing messages
        
        Args:
            port: Port to publish on (default: self.pub_port)
        """
        if port:
            self.pub_port = port
        
        self.publisher = self.context.socket(zmq.PUB)
        self.publisher.bind(f"tcp://*:{self.pub_port}")
        
        self.logger.info(f"Publisher started on port {self.pub_port}")
    
    def start_subscriber(self, addresses: list):
        """
        Start subscribing to messages
        
        Args:
            addresses: List of addresses to subscribe to (e.g., ["tcp://localhost:5555"])
        """
        self.subscriber = self.context.socket(zmq.SUB)
        
        for address in addresses:
            self.subscriber.connect(address)
            self.logger.debug(f"Connected to {address}")
        
        # Subscribe to all messages
        self.subscriber.setsockopt_string(zmq.SUBSCRIBE, "")
        
        self.logger.info(f"Subscriber started, connected to {len(addresses)} publishers")
    
    def broadcast_message(self, message: PerceptionMessage):
        """
        Broadcast a perception message
        
        Args:
            message: PerceptionMessage to broadcast
        """
        if not self.publisher:
            self.logger.error("Publisher not started")
            return
        
        try:
            json_msg = message.to_json()
            self.publisher.send_string(json_msg)
            self.messages_sent += 1
            self.logger.debug(f"Broadcast message #{self.messages_sent}")
        except Exception as e:
            self.logger.error(f"Error broadcasting message: {e}")
    
    async def receive_messages(self, callback: Callable):
        """Receive messages asynchronously using an event loop.

        This is a convenience helper if someone wants to run V2X
        reception in its own asyncio loop. The main simulator uses
        the synchronous :meth:`poll_messages` method instead.

        Args:
            callback: Async callback to invoke for each received message.
        """
        if not self.subscriber:
            self.logger.error("Subscriber not started")
            return

        self.message_callback = callback

        # Set non-blocking mode with timeout for the async loop
        self.subscriber.setsockopt(zmq.RCVTIMEO, 100)  # 100ms timeout

        while True:
            try:
                json_msg = self.subscriber.recv_string()
                message = PerceptionMessage.from_json(json_msg)

                # Don't process own messages
                if message.sender_id != self.vehicle_id:
                    self.messages_received += 1
                    await callback(message)

            except zmq.Again:
                # Timeout, no message received
                await asyncio.sleep(0.01)
            except Exception as e:
                self.logger.error(f"Error receiving message: {e}")
                await asyncio.sleep(0.1)

    def poll_messages(self, callback: Callable):
        """Poll for any available messages (non-blocking).

        This is used by the synchronous simulator loop. It drains the
        subscriber socket using a non-blocking receive and invokes the
        provided callback for each message.

        Args:
            callback: Function to call with each received PerceptionMessage.
        """
        if not self.subscriber:
            # This can happen early in initialization; avoid spamming logs
            self.logger.debug("Subscriber not started; skipping poll")
            return

        while True:
            try:
                json_msg = self.subscriber.recv_string(flags=zmq.NOBLOCK)
                message = PerceptionMessage.from_json(json_msg)

                # Don't process own messages
                if message.sender_id != self.vehicle_id:
                    self.messages_received += 1
                    callback(message)

            except zmq.Again:
                # No more messages in the queue
                break
            except Exception as e:
                self.logger.error(f"Error receiving message: {e}")
                break
    
    def close(self):
        """Close all sockets"""
        if self.publisher:
            self.publisher.close()
        if self.subscriber:
            self.subscriber.close()
        self.context.term()
        
        self.logger.info(f"V2X closed. Sent: {self.messages_sent}, "
                        f"Received: {self.messages_received}")


class V2XBroadcastHub:
    """
    Central hub for V2X communication
    Simplifies multi-vehicle communication
    """
    
    def __init__(self, base_port: int = 5555):
        """
        Initialize broadcast hub
        
        Args:
            base_port: Base port for communication
        """
        self.base_port = base_port
        self.context = zmq.Context()
        self.logger = logging.getLogger("CATS.V2XHub")
        
        # Central publisher for all messages
        self.hub_socket = self.context.socket(zmq.PUB)
        self.hub_socket.bind(f"tcp://*:{base_port}")
        
        self.logger.info(f"V2X Hub started on port {base_port}")
    
    def get_subscriber_address(self) -> str:
        """Get address for vehicles to subscribe to"""
        return f"tcp://localhost:{self.base_port}"
    
    def relay_message(self, message: PerceptionMessage):
        """Relay a message through the hub"""
        try:
            json_msg = message.to_json()
            self.hub_socket.send_string(json_msg)
        except Exception as e:
            self.logger.error(f"Error relaying message: {e}")
    
    def close(self):
        """Close hub"""
        self.hub_socket.close()
        self.context.term()
        self.logger.info("V2X Hub closed")

