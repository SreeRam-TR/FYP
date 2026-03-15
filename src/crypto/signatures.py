"""
RSA signature generation and verification
Based on CATS paper cryptographic specifications
"""

import hashlib
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.backends import default_backend
from typing import Tuple, Optional
import time


class SignatureManager:
    """Manages RSA signatures for CATS messages"""
    
    def __init__(self, key_size: int = 2048):
        """
        Initialize signature manager
        
        Args:
            key_size: RSA key size (default 2048 per paper)
        """
        self.key_size = key_size
        self.private_key = None
        self.public_key = None
        self._generate_keys()
    
    def _generate_keys(self):
        """Generate RSA key pair"""
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=self.key_size,
            backend=default_backend()
        )
        self.public_key = self.private_key.public_key()
    
    def sign_message(self, message: bytes) -> Tuple[bytes, float]:
        """
        Sign a message using RSA-PSS
        
        Args:
            message: Message bytes to sign
            
        Returns:
            Tuple of (signature, time_taken_ms)
        """
        start_time = time.time()
        
        signature = self.private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        
        time_taken = (time.time() - start_time) * 1000  # Convert to ms
        return signature, time_taken
    
    def verify_signature(self, message: bytes, signature: bytes, 
                        public_key) -> Tuple[bool, float]:
        """
        Verify a message signature
        
        Args:
            message: Original message bytes
            signature: Signature to verify
            public_key: Public key of signer
            
        Returns:
            Tuple of (is_valid, time_taken_ms)
        """
        start_time = time.time()
        
        try:
            public_key.verify(
                signature,
                message,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            is_valid = True
        except Exception:
            is_valid = False
        
        time_taken = (time.time() - start_time) * 1000  # Convert to ms
        return is_valid, time_taken
    
    def get_public_key_bytes(self) -> bytes:
        """Get public key as bytes"""
        return self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
    
    def load_public_key(self, key_bytes: bytes):
        """Load public key from bytes"""
        return serialization.load_pem_public_key(
            key_bytes,
            backend=default_backend()
        )
    
    @staticmethod
    def hash_message(message: bytes) -> bytes:
        """Hash a message using SHA-256"""
        return hashlib.sha256(message).digest()


class MessageAuthenticator:
    """High-level message authentication"""
    
    def __init__(self, vehicle_id: str):
        """
        Initialize authenticator for a vehicle
        
        Args:
            vehicle_id: Unique vehicle identifier
        """
        self.vehicle_id = vehicle_id
        self.signature_manager = SignatureManager()
        self.public_keys = {}  # Store other vehicles' public keys
        self.crypto_overhead = []  # Track overhead times
    
    def sign(self, message_str: str) -> Tuple[bytes, float]:
        """
        Sign a message string
        
        Args:
            message_str: Message to sign
            
        Returns:
            Tuple of (signature, overhead_ms)
        """
        message_bytes = message_str.encode('utf-8')
        signature, overhead = self.signature_manager.sign_message(message_bytes)
        self.crypto_overhead.append(overhead)
        return signature, overhead
    
    def verify(self, message_str: str, signature: bytes, sender_id: str) -> Tuple[bool, float]:
        """
        Verify a message signature
        
        Args:
            message_str: Original message
            signature: Signature to verify
            sender_id: ID of message sender
            
        Returns:
            Tuple of (is_valid, overhead_ms)
        """
        if sender_id not in self.public_keys:
            return False, 0.0
        
        message_bytes = message_str.encode('utf-8')
        public_key = self.public_keys[sender_id]
        is_valid, overhead = self.signature_manager.verify_signature(
            message_bytes, signature, public_key
        )
        self.crypto_overhead.append(overhead)
        return is_valid, overhead
    
    def register_public_key(self, vehicle_id: str, public_key_bytes: bytes):
        """Register another vehicle's public key"""
        public_key = self.signature_manager.load_public_key(public_key_bytes)
        self.public_keys[vehicle_id] = public_key
    
    def get_average_overhead(self) -> float:
        """Get average cryptographic overhead in ms"""
        if not self.crypto_overhead:
            return 0.0
        return sum(self.crypto_overhead) / len(self.crypto_overhead)

