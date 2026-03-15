"""
Vehicle Pseudonym Certificates (VPC) with embedded trust state
Based on CATS paper specifications
"""

import time
from dataclasses import dataclass
from typing import Optional
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from datetime import datetime, timedelta
import uuid

from src.common.messages import TrustState


@dataclass
class VehiclePseudonymCertificate:
    """
    Vehicle Pseudonym Certificate (VPC)
    Contains trust state embedded in certificate
    """
    vehicle_id: str
    pseudonym_id: str
    trust_state: TrustState
    reputation_score: int
    public_key_bytes: bytes
    issued_at: float
    expires_at: float
    certificate_id: str
    revoked: bool = False
    
    def is_valid(self) -> bool:
        """Check if certificate is valid"""
        current_time = time.time()
        return (not self.revoked and 
                self.issued_at <= current_time <= self.expires_at)
    
    def is_expired(self) -> bool:
        """Check if certificate is expired"""
        return time.time() > self.expires_at
    
    def time_until_expiry(self) -> float:
        """Get time until expiry in seconds"""
        return max(0, self.expires_at - time.time())


class CertificateAuthority:
    """
    Certificate Authority for issuing and managing VPCs
    Part of Security Authority
    """
    
    def __init__(self, pseudonym_lifetime: int = 300):
        """
        Initialize Certificate Authority
        
        Args:
            pseudonym_lifetime: Lifetime of pseudonym in seconds (default 300s per paper)
        """
        self.pseudonym_lifetime = pseudonym_lifetime
        self.issued_certificates = {}  # vehicle_id -> list of certificates
        self.active_pseudonyms = {}  # pseudonym_id -> vehicle_id
        self.revoked_certificates = set()
    
    def issue_certificate(self, vehicle_id: str, public_key_bytes: bytes,
                         trust_state: TrustState, 
                         reputation_score: int) -> VehiclePseudonymCertificate:
        """
        Issue a new VPC for a vehicle
        
        Args:
            vehicle_id: Real vehicle ID
            public_key_bytes: Vehicle's public key
            trust_state: Current trust state
            reputation_score: Current reputation
            
        Returns:
            New VPC
        """
        pseudonym_id = self._generate_pseudonym()
        current_time = time.time()
        
        vpc = VehiclePseudonymCertificate(
            vehicle_id=vehicle_id,
            pseudonym_id=pseudonym_id,
            trust_state=trust_state,
            reputation_score=reputation_score,
            public_key_bytes=public_key_bytes,
            issued_at=current_time,
            expires_at=current_time + self.pseudonym_lifetime,
            certificate_id=str(uuid.uuid4())
        )
        
        # Store certificate
        if vehicle_id not in self.issued_certificates:
            self.issued_certificates[vehicle_id] = []
        self.issued_certificates[vehicle_id].append(vpc)
        
        # Map pseudonym to real ID
        self.active_pseudonyms[pseudonym_id] = vehicle_id
        
        return vpc
    
    def revoke_certificate(self, certificate_id: str) -> bool:
        """
        Revoke a certificate (when vehicle is banned)
        
        Args:
            certificate_id: Certificate to revoke
            
        Returns:
            True if revoked successfully
        """
        for vehicle_id, certs in self.issued_certificates.items():
            for cert in certs:
                if cert.certificate_id == certificate_id:
                    cert.revoked = True
                    self.revoked_certificates.add(certificate_id)
                    if cert.pseudonym_id in self.active_pseudonyms:
                        del self.active_pseudonyms[cert.pseudonym_id]
                    return True
        return False
    
    def revoke_all_certificates(self, vehicle_id: str):
        """Revoke all certificates for a vehicle (when banned)"""
        if vehicle_id in self.issued_certificates:
            for cert in self.issued_certificates[vehicle_id]:
                cert.revoked = True
                self.revoked_certificates.add(cert.certificate_id)
                if cert.pseudonym_id in self.active_pseudonyms:
                    del self.active_pseudonyms[cert.pseudonym_id]
    
    def update_certificate_trust_state(self, vehicle_id: str, 
                                      new_trust_state: TrustState,
                                      new_reputation: int):
        """
        Update trust state in certificate
        Issue new certificate with updated state
        """
        # Get current certificate
        if vehicle_id not in self.issued_certificates:
            return None
        
        current_certs = [c for c in self.issued_certificates[vehicle_id] 
                        if c.is_valid()]
        
        if not current_certs:
            return None
        
        current_cert = current_certs[-1]
        
        # Issue new certificate with updated trust state
        return self.issue_certificate(
            vehicle_id=vehicle_id,
            public_key_bytes=current_cert.public_key_bytes,
            trust_state=new_trust_state,
            reputation_score=new_reputation
        )
    
    def get_real_id(self, pseudonym_id: str) -> Optional[str]:
        """Get real vehicle ID from pseudonym"""
        return self.active_pseudonyms.get(pseudonym_id)
    
    def get_active_certificate(self, vehicle_id: str) -> Optional[VehiclePseudonymCertificate]:
        """Get active certificate for a vehicle"""
        if vehicle_id not in self.issued_certificates:
            return None
        
        valid_certs = [c for c in self.issued_certificates[vehicle_id] 
                      if c.is_valid()]
        
        return valid_certs[-1] if valid_certs else None
    
    def _generate_pseudonym(self) -> str:
        """Generate unique pseudonym ID"""
        return f"pseudo_{uuid.uuid4().hex[:12]}"
    
    def cleanup_expired_certificates(self):
        """Remove expired certificates"""
        for vehicle_id in self.issued_certificates:
            self.issued_certificates[vehicle_id] = [
                cert for cert in self.issued_certificates[vehicle_id]
                if not cert.is_expired()
            ]

