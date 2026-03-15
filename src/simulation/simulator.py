"""
Main CATS Simulator
Integrates SUMO, vehicles, SA, and visualization
"""

import os
import sys
import time
import logging
from pathlib import Path
from typing import List, Dict

import traci

from src.common.config import get_config
from src.common.utils import setup_logging, validate_sumo_home, get_project_root
from src.vehicle.vehicle import Vehicle
from src.attacks.malicious_vehicle import MaliciousVehicle
from src.security_authority.server import SecurityAuthority
from src.communication.v2x import V2XBroadcastHub
from src.communication.voting_channel import VotingServer
from src.visualization.display import CATSVisualization


class CATSSimulator:
    """
    Main CATS simulator
    Orchestrates all components
    """
    
    def __init__(self):
        """Initialize simulator"""
        # Setup logging
        log_level = get_config('logging.level', 'INFO')
        log_to_file = get_config('logging.log_to_file', True)
        log_dir = get_config('logging.log_directory', 'data/logs')
        
        self.logger = setup_logging(log_level, log_to_file, log_dir)
        self.logger.info("="*60)
        self.logger.info("CATS Simulator Starting")
        self.logger.info("="*60)
        
        # Validate SUMO
        if not validate_sumo_home():
            raise RuntimeError("SUMO_HOME not configured")
        
        # Configuration
        self.duration = get_config('simulation.duration', 300)
        self.num_vehicles = get_config('simulation.num_vehicles', 10)
        self.num_malicious = get_config('simulation.num_malicious', 2)
        self.use_gui = get_config('sumo.gui', True)
        
        # Components
        self.security_authority = None
        self.v2x_hub = None
        self.voting_server = None
        self.visualization = None
        self.vehicles = []
        
        # SUMO
        self.sumo_cmd = None
        self.sumo_connected = False
        
        # Simulation state
        self.simulation_time = 0.0
        self.running = False
        
        self.logger.info(f"Configuration: {self.num_vehicles} vehicles "
                        f"({self.num_malicious} malicious), {self.duration}s duration")
    
    def initialize(self):
        """Initialize all components"""
        self.logger.info("Initializing components...")
        
        # Initialize Security Authority
        self.security_authority = SecurityAuthority()
        
        # Initialize communication
        self.v2x_hub = V2XBroadcastHub(base_port=5555)
        self.voting_server = VotingServer(port=5556)
        self.voting_server.set_vote_processor(self._process_vote)
        
        # Initialize visualization
        self.visualization = CATSVisualization()
        
        # Initialize SUMO
        self._initialize_sumo()
        
        # Initialize vehicles
        self._initialize_vehicles()
        
        self.logger.info("✅ All components initialized")
    
    def _initialize_sumo(self):
        """Initialize SUMO simulation"""
        sumo_binary = "sumo-gui" if self.use_gui else "sumo"
        sumo_config = get_project_root() / "sumo" / "highway.sumocfg"
        
        self.sumo_cmd = [
            sumo_binary,
            "-c", str(sumo_config),
            "--step-length", "0.1",
            "--no-warnings", "true",
            "--quit-on-end", "false"
        ]
        
        self.logger.info(f"Starting SUMO: {sumo_binary}")
        traci.start(self.sumo_cmd)
        self.sumo_connected = True
        
        self.logger.info("✅ SUMO started")
    
    def _initialize_vehicles(self):
        """Initialize vehicles"""
        # Determine which vehicles are malicious
        malicious_ids = [f"veh_{i}" for i in range(8, 8 + self.num_malicious)]
        
        # Create vehicles
        for i in range(self.num_vehicles):
            vehicle_id = f"veh_{i}"
            
            if vehicle_id in malicious_ids:
                vehicle = MaliciousVehicle(vehicle_id, attack_type="false_data")
            else:
                vehicle = Vehicle(vehicle_id, is_malicious=False)
            
            # Initialize communication
            v2x_address = self.v2x_hub.get_subscriber_address()
            voting_address = "tcp://localhost:5556"
            vehicle.initialize_communication(v2x_address, voting_address)
            
            # Register with SA
            public_key = vehicle.authenticator.signature_manager.get_public_key_bytes()
            self.security_authority.register_vehicle(vehicle_id, public_key)
            
            self.vehicles.append(vehicle)
        
        self.logger.info(f"✅ Initialized {len(self.vehicles)} vehicles "
                        f"({len(malicious_ids)} malicious)")
    
    def _process_vote(self, vote) -> Dict:
        """Process vote from vehicle"""
        return self.security_authority.process_vote(vote)
    
    def run(self):
        """Run simulation"""
        self.logger.info("Starting simulation loop...")
        self.running = True
        
        start_time = time.time()
        
        try:
            while self.running and self.simulation_time < self.duration:
                # SUMO step
                traci.simulationStep()
                self.simulation_time = traci.simulation.getTime()
                
                # Update vehicles from SUMO
                for vehicle in self.vehicles:
                    vehicle.update_from_sumo()
                    
                    # Update malicious vehicles
                    if isinstance(vehicle, MaliciousVehicle):
                        vehicle.update(self.simulation_time)
                
                # Broadcast perception messages via central V2X hub
                for vehicle in self.vehicles:
                    message = vehicle.broadcast_perception()

                    if message is not None:
                        # Relay through hub so all vehicles subscribed
                        # to the hub receive the message
                        self.v2x_hub.relay_message(message)

                        # Persist broadcast in the reputation database
                        # for later analysis/visualization
                        try:
                            self.security_authority.database.record_broadcast_message(message)
                        except Exception as db_err:
                            self.logger.error(f"Error recording broadcast message: {db_err}")

                # Receive and process incoming V2X messages
                for vehicle in self.vehicles:
                    vehicle.process_incoming_messages()
                
                # Process votes
                self.voting_server.process_vote_request()
                
                # Send pending votes
                for vehicle in self.vehicles:
                    vehicle.send_pending_votes()
                
                # Update visualization
                sa_stats = self.security_authority.get_statistics()
                self.visualization.draw_frame(
                    self.vehicles,
                    sa_stats,
                    self.simulation_time
                )
                
                # Handle visualization events
                if not self.visualization.handle_events():
                    self.logger.info("User requested quit")
                    break
                
                # Log progress every 10 seconds
                if int(self.simulation_time) % 10 == 0 and self.simulation_time > 0:
                    self._log_progress()
            
            # Simulation complete
            elapsed = time.time() - start_time
            self.logger.info("="*60)
            self.logger.info(f"Simulation complete: {self.simulation_time:.1f}s simulated "
                           f"in {elapsed:.1f}s real time")
            self._print_final_statistics()
            
        except KeyboardInterrupt:
            self.logger.info("Simulation interrupted by user")
        except Exception as e:
            self.logger.error(f"Simulation error: {e}", exc_info=True)
        finally:
            self.cleanup()
    
    def _log_progress(self):
        """Log simulation progress"""
        stats = self.security_authority.get_statistics()
        self.logger.info(f"t={self.simulation_time:.0f}s | "
                        f"Trust: T={stats['trust_distribution']['TRUSTED']} "
                        f"U={stats['trust_distribution']['UNTRUSTED']} "
                        f"B={stats['trust_distribution']['BANNED']} | "
                        f"Votes: {stats['voting_stats']['total_votes']}")
    
    def _print_final_statistics(self):
        """Print final statistics"""
        stats = self.security_authority.get_statistics()
        
        self.logger.info("="*60)
        self.logger.info("FINAL STATISTICS")
        self.logger.info("="*60)
        self.logger.info(f"Registered vehicles: {stats['registered_vehicles']}")
        self.logger.info(f"Trust distribution: {stats['trust_distribution']}")
        self.logger.info(f"Total votes: {stats['voting_stats']['total_votes']}")
        self.logger.info(f"  Upvotes: {stats['voting_stats']['total_upvotes']}")
        self.logger.info(f"  Downvotes: {stats['voting_stats']['total_downvotes']}")
        self.logger.info(f"  Rejected: {stats['voting_stats']['rejected_votes']}")
        
        # Check ban times for malicious vehicles
        for vehicle in self.vehicles:
            if vehicle.is_malicious:
                status = self.security_authority.get_vehicle_status(vehicle.vehicle_id)
                if status['is_banned']:
                    ban_time = self.security_authority.trust_state_manager.get_time_since_ban(
                        vehicle.vehicle_id
                    )
                    self.logger.info(f"🚫 {vehicle.vehicle_id} banned after {ban_time:.1f}s")
    
    def cleanup(self):
        """Cleanup resources"""
        self.logger.info("Cleaning up...")
        
        if self.sumo_connected:
            traci.close()
        
        if self.visualization:
            self.visualization.close()
        
        if self.v2x_hub:
            self.v2x_hub.close()
        
        if self.voting_server:
            self.voting_server.close()
        
        self.logger.info("✅ Cleanup complete")

