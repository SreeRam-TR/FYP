"""
Flagging system for CATS
Implements yellow and red flag windows from the paper
"""

import time
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict

from src.common.config import get_config


@dataclass
class Flag:
    """Represents a flag (yellow or red)"""
    vehicle_id: str
    flag_type: str  # 'YELLOW' or 'RED'
    window_id: int
    timestamp: float
    expired: bool = False


class FlaggingSystem:
    """
    Manages yellow and red flag windows
    Based on CATS paper flagging mechanism
    """
    
    def __init__(self):
        """Initialize flagging system"""
        self.logger = logging.getLogger("CATS.Flagging")
        
        # Load configuration
        self.window_duration = get_config('flagging.window_duration', 30)
        self.yellow_flag_expiry = get_config('flagging.yellow_flag_expiry', 60)
        self.red_flag_threshold = get_config('flagging.red_flag_threshold', 2)
        
        # Track flags
        self.flags = defaultdict(list)  # vehicle_id -> list of Flag objects
        self.current_window_id = 0
        self.window_start_time = time.time()
        
        self.logger.info(f"Flagging System initialized")
        self.logger.info(f"Window duration: {self.window_duration}s, "
                        f"Yellow flag expiry: {self.yellow_flag_expiry}s")
    
    def update_window(self):
        """
        Update flagging window if duration has passed
        Returns True if window was updated
        """
        current_time = time.time()
        time_in_window = current_time - self.window_start_time
        
        if time_in_window >= self.window_duration:
            self.current_window_id += 1
            self.window_start_time = current_time
            self.logger.debug(f"New flagging window: {self.current_window_id}")
            
            # Expire old yellow flags
            self._expire_old_flags()
            return True
        
        return False
    
    def add_yellow_flag(self, vehicle_id: str) -> bool:
        """
        Add a yellow flag to a vehicle
        
        Args:
            vehicle_id: Vehicle to flag
            
        Returns:
            True if flag was added
        """
        flag = Flag(
            vehicle_id=vehicle_id,
            flag_type='YELLOW',
            window_id=self.current_window_id,
            timestamp=time.time()
        )
        
        self.flags[vehicle_id].append(flag)
        self.logger.warning(f"🟡 Yellow flag issued to {vehicle_id} "
                          f"(window {self.current_window_id})")
        
        return True
    
    def add_red_flag(self, vehicle_id: str) -> bool:
        """
        Add a red flag to a vehicle
        
        Args:
            vehicle_id: Vehicle to flag
            
        Returns:
            True if flag was added
        """
        flag = Flag(
            vehicle_id=vehicle_id,
            flag_type='RED',
            window_id=self.current_window_id,
            timestamp=time.time()
        )
        
        self.flags[vehicle_id].append(flag)
        self.logger.error(f"🔴 Red flag issued to {vehicle_id} "
                         f"(window {self.current_window_id})")
        
        return True
    
    def get_active_flags(self, vehicle_id: str) -> List[Flag]:
        """
        Get active (non-expired) flags for a vehicle
        
        Args:
            vehicle_id: Vehicle identifier
            
        Returns:
            List of active flags
        """
        if vehicle_id not in self.flags:
            return []
        
        current_time = time.time()
        active_flags = []
        
        for flag in self.flags[vehicle_id]:
            if flag.expired:
                continue
            
            # Check if yellow flag has expired
            if flag.flag_type == 'YELLOW':
                age = current_time - flag.timestamp
                if age > self.yellow_flag_expiry:
                    flag.expired = True
                    continue
            
            active_flags.append(flag)
        
        return active_flags
    
    def count_flags_in_window(self, vehicle_id: str, window_id: int, 
                             flag_type: Optional[str] = None) -> int:
        """
        Count flags in a specific window
        
        Args:
            vehicle_id: Vehicle identifier
            window_id: Window ID to check
            flag_type: Optional filter by flag type
            
        Returns:
            Number of flags
        """
        if vehicle_id not in self.flags:
            return 0
        
        count = 0
        for flag in self.flags[vehicle_id]:
            if flag.window_id == window_id and not flag.expired:
                if flag_type is None or flag.flag_type == flag_type:
                    count += 1
        
        return count
    
    def should_ban(self, vehicle_id: str) -> bool:
        """
        Check if vehicle should be banned based on red flags
        
        Args:
            vehicle_id: Vehicle identifier
            
        Returns:
            True if vehicle should be banned
        """
        active_flags = self.get_active_flags(vehicle_id)
        red_flags = [f for f in active_flags if f.flag_type == 'RED']
        
        should_ban = len(red_flags) >= self.red_flag_threshold
        
        if should_ban:
            self.logger.critical(f"🚫 Vehicle {vehicle_id} should be BANNED "
                               f"({len(red_flags)} red flags)")
        
        return should_ban
    
    def _expire_old_flags(self):
        """Expire old yellow flags"""
        current_time = time.time()
        
        for vehicle_id in self.flags:
            for flag in self.flags[vehicle_id]:
                if flag.flag_type == 'YELLOW' and not flag.expired:
                    age = current_time - flag.timestamp
                    if age > self.yellow_flag_expiry:
                        flag.expired = True
                        self.logger.debug(f"Yellow flag expired for {vehicle_id}")
    
    def get_flag_summary(self, vehicle_id: str) -> Dict:
        """Get summary of flags for a vehicle"""
        active_flags = self.get_active_flags(vehicle_id)
        
        return {
            'total_flags': len(active_flags),
            'yellow_flags': len([f for f in active_flags if f.flag_type == 'YELLOW']),
            'red_flags': len([f for f in active_flags if f.flag_type == 'RED']),
            'should_ban': self.should_ban(vehicle_id)
        }
    
    def clear_flags(self, vehicle_id: str):
        """Clear all flags for a vehicle"""
        if vehicle_id in self.flags:
            self.flags[vehicle_id] = []
            self.logger.info(f"Cleared all flags for {vehicle_id}")

