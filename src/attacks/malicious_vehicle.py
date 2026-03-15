"""
Malicious vehicle with attack capabilities
Implements false data injection attacks
"""

import time
import random
import logging
from typing import List, Dict

from src.vehicle.vehicle import Vehicle
from src.common.messages import PerceptionMessage, PerceptionData
from src.common.config import get_config


class MaliciousVehicle(Vehicle):
    """
    Malicious vehicle that performs attacks
    Extends normal Vehicle with attack capabilities
    """
    
    def __init__(self, vehicle_id: str, attack_type: str = "false_data"):
        """
        Initialize malicious vehicle
        
        Args:
            vehicle_id: Vehicle identifier
            attack_type: Type of attack to perform
        """
        super().__init__(vehicle_id, is_malicious=True)
        
        self.attack_type = attack_type
        self.attack_active = False
        self.attack_start_time = get_config('attacks.false_data_injection.attack_start_time', 30)
        
        # Attack parameters
        self.phantom_probability = get_config(
            'attacks.false_data_injection.phantom_vehicle_probability', 0.3
        )
        self.false_position_offset = get_config(
            'attacks.false_data_injection.false_position_offset', 50
        )
        
        self.logger = logging.getLogger(f"CATS.Malicious.{vehicle_id}")
        self.logger.warning(f"⚠️  Malicious vehicle initialized: {attack_type} attack")
    
    def update(self, simulation_time: float):
        """
        Update malicious vehicle
        
        Args:
            simulation_time: Current simulation time
        """
        # Activate attack after delay
        if not self.attack_active and simulation_time >= self.attack_start_time:
            self.attack_active = True
            self.logger.warning(f"🔴 Attack activated at t={simulation_time:.1f}s")
    
    def create_perception_message(self) -> PerceptionMessage:
        """
        Create malicious perception message
        Overrides parent method to inject false data
        """
        if not self.attack_active:
            # Before attack starts, behave normally
            return super().create_perception_message()
        
        # Perform attack based on type
        if self.attack_type == "false_data":
            return self._create_false_data_message()
        elif self.attack_type == "phantom_vehicle":
            return self._create_phantom_vehicle_message()
        else:
            return super().create_perception_message()
    
    def _create_false_data_message(self) -> PerceptionMessage:
        """
        Create message with false position data
        """
        # Add random offset to position
        false_x = self.position[0] + random.uniform(-self.false_position_offset, 
                                                     self.false_position_offset)
        false_y = self.position[1] + random.uniform(-10, 10)
        false_position = (false_x, false_y)
        
        # Create false perception data
        perception_data = PerceptionData(
            vehicle_id=self.vehicle_id,
            timestamp=time.time(),
            position=false_position,  # FALSE POSITION
            speed=self.speed,
            lane=self.lane,
            heading=self.heading,
            detected_objects=[]
        )
        
        message = PerceptionMessage(
            msg_type="perception",
            sender_id=self.vehicle_id,
            timestamp=time.time(),
            sequence_num=self.sequence_num,
            data=perception_data
        )
        
        self.sequence_num += 1
        self.logger.debug(f"Sent false position: {false_position} (real: {self.position})")
        
        return message
    
    def _create_phantom_vehicle_message(self) -> PerceptionMessage:
        """
        Create message with phantom (non-existent) vehicles
        """
        # Create phantom vehicles
        phantom_vehicles = []
        
        if random.random() < self.phantom_probability:
            num_phantoms = random.randint(1, 3)
            
            for i in range(num_phantoms):
                phantom = {
                    'id': f'phantom_{self.vehicle_id}_{i}',
                    'position': (
                        self.position[0] + random.uniform(-100, 100),
                        self.position[1] + random.uniform(-10, 10)
                    ),
                    'speed': random.uniform(20, 35),
                    'type': 'vehicle'
                }
                phantom_vehicles.append(phantom)
        
        # Create perception data with phantoms
        perception_data = PerceptionData(
            vehicle_id=self.vehicle_id,
            timestamp=time.time(),
            position=self.position,
            speed=self.speed,
            lane=self.lane,
            heading=self.heading,
            detected_objects=phantom_vehicles  # PHANTOM VEHICLES
        )
        
        message = PerceptionMessage(
            msg_type="perception",
            sender_id=self.vehicle_id,
            timestamp=time.time(),
            sequence_num=self.sequence_num,
            data=perception_data
        )
        
        self.sequence_num += 1
        
        if phantom_vehicles:
            self.logger.debug(f"Sent {len(phantom_vehicles)} phantom vehicles")
        
        return message
    
    def get_attack_status(self) -> Dict:
        """Get attack status"""
        return {
            'vehicle_id': self.vehicle_id,
            'attack_type': self.attack_type,
            'attack_active': self.attack_active,
            'attack_start_time': self.attack_start_time
        }
        


class OnOffAttacker(MaliciousVehicle):
    """
    On-Off attacker that alternates between malicious and normal behavior
    """
    
    def __init__(self, vehicle_id: str):
        """Initialize on-off attacker"""
        super().__init__(vehicle_id, attack_type="on_off")
        
        self.attack_duration = get_config('attacks.on_off_attack.attack_duration', 20)
        self.normal_duration = get_config('attacks.on_off_attack.normal_duration', 40)
        
        self.phase_start_time = 0.0
        self.in_attack_phase = False
        
        self.logger.warning(f"On-Off attacker initialized "
                          f"(attack: {self.attack_duration}s, normal: {self.normal_duration}s)")
    
    def update(self, simulation_time: float):
        """Update on-off attack phase"""
        super().update(simulation_time)
        
        if not self.attack_active:
            return
        
        # Check if phase should switch
        time_in_phase = simulation_time - self.phase_start_time
        
        if self.in_attack_phase and time_in_phase >= self.attack_duration:
            # Switch to normal phase
            self.in_attack_phase = False
            self.phase_start_time = simulation_time
            self.logger.info("Switched to NORMAL phase")
        
        elif not self.in_attack_phase and time_in_phase >= self.normal_duration:
            # Switch to attack phase
            self.in_attack_phase = True
            self.phase_start_time = simulation_time
            self.logger.warning("Switched to ATTACK phase")
    
    def create_perception_message(self) -> PerceptionMessage:
        """Create message based on current phase"""
        if self.in_attack_phase:
            return self._create_false_data_message()
        else:
            # Behave normally
            return Vehicle.create_perception_message(self)

