import time
import logging

import traci

from src.simulation.simulator import CATSSimulator
from src.attacks.malicious_vehicle import MaliciousVehicle
from src.common.config import get_config
from src.common.messages import VoteType


class TrafficLightCATSSimulator(CATSSimulator):
    """Simulator variant with a virtual traffic light on the highway."""

    def __init__(self):
        super().__init__()
        # Position of the virtual traffic light (along the highway x-axis)
        self.light_position_x = float(get_config("traffic_light.position_x", 1000.0))
        # How far before the light vehicles participate in the stop/go vote
        self.decision_zone = float(get_config("traffic_light.decision_zone", 100.0))
        self.light_state = "GREEN"  # "GREEN" until half the fleet passes, then "RED"
        self.vehicles_passed = set()
        self.logger = logging.getLogger("CATS.TrafficLightSim")

    def _update_traffic_light_state(self):
        """Switch from GREEN to RED once half of vehicles have passed the stop line."""
        if self.light_state == "RED":
            return
        for v in self.vehicles:
            if not v.is_active:
                continue
            x, _ = v.position
            if x > self.light_position_x and v.vehicle_id not in self.vehicles_passed:
                self.vehicles_passed.add(v.vehicle_id)
        if len(self.vehicles_passed) >= max(1, self.num_vehicles // 2):
            self.light_state = "RED"
            self.logger.info(
                f"Traffic light turned RED after {len(self.vehicles_passed)} vehicles passed"
            )

    def _apply_collective_stop_decision(self):
        """Vehicles near the stop line vote STOP/GO and majority controls speed."""
        approaching = []
        for v in self.vehicles:
            if not v.is_active:
                continue
            x, _ = v.position
            if self.light_position_x - self.decision_zone <= x <= self.light_position_x:
                approaching.append(v)
        if not approaching:
            return

        stop_votes = 0
        go_votes = 0

        for v in approaching:
            desired_stop = self.light_state == "RED"
            if desired_stop:
                stop_votes += 1
            else:
                go_votes += 1

            # When the light is red, each approaching vehicle sends a vote to SA
            if desired_stop and v.voting_client:
                v.voting_client.send_vote(
                    target_id="traffic_light",
                    vote_type=VoteType.UPVOTE,
                    reason="Stop at virtual red signal",
                )

        decision_stop = stop_votes >= go_votes

        # Enforce the group decision using TraCI speed control
        for v in approaching:
            try:
                if decision_stop:
                    traci.vehicle.setSpeed(v.vehicle_id, 0.0)
                else:
                    # -1 lets SUMO choose speed according to its car-following model
                    traci.vehicle.setSpeed(v.vehicle_id, -1.0)
            except traci.exceptions.TraCIException as e:
                self.logger.error(f"Error setting speed for {v.vehicle_id}: {e}")

    def run(self):
        """Run simulation with virtual traffic light behaviour."""
        self.logger.info("Starting traffic-light simulation loop...")
        self.running = True
        start_time = time.time()

        try:
            while self.running and self.simulation_time < self.duration:
                # Advance SUMO
                traci.simulationStep()
                self.simulation_time = traci.simulation.getTime()

                # Update vehicles from SUMO and malicious behaviour
                for vehicle in self.vehicles:
                    vehicle.update_from_sumo()
                    if isinstance(vehicle, MaliciousVehicle):
                        vehicle.update(self.simulation_time)

                # Update virtual traffic light and let vehicles vote/decide
                self._update_traffic_light_state()
                self._apply_collective_stop_decision()

                # Broadcast perception messages via central V2X hub
                for vehicle in self.vehicles:
                    message = vehicle.broadcast_perception()
                    if message is not None:
                        self.v2x_hub.relay_message(message)
                        try:
                            self.security_authority.database.record_broadcast_message(message)
                        except Exception as db_err:
                            self.logger.error(f"Error recording broadcast message: {db_err}")

                # Receive and process incoming V2X messages
                for vehicle in self.vehicles:
                    vehicle.process_incoming_messages()

                # Process votes from CATS modules
                self.voting_server.process_vote_request()
                for vehicle in self.vehicles:
                    vehicle.send_pending_votes()

                # Update visualization
                sa_stats = self.security_authority.get_statistics()
                self.visualization.draw_frame(self.vehicles, sa_stats, self.simulation_time)

                # Handle visualization events
                if not self.visualization.handle_events():
                    self.logger.info("User requested quit")
                    break

                # Log progress every 10 seconds of simulated time
                if int(self.simulation_time) % 10 == 0 and self.simulation_time > 0:
                    self._log_progress()

            # Simulation complete
            elapsed = time.time() - start_time
            self.logger.info("=" * 60)
            self.logger.info(
                f"Traffic-light simulation complete: {self.simulation_time:.1f}s "
                f"simulated in {elapsed:.1f}s real time"
            )
            self._print_final_statistics()

        except KeyboardInterrupt:
            self.logger.info("Simulation interrupted by user")
        except Exception as e:
            self.logger.error(f"Simulation error: {e}", exc_info=True)
        finally:
            self.cleanup()

