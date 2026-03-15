"""
Real-time visualization using Pygame
Displays vehicles, trust states, and CATS events
"""

import pygame
import logging
from typing import Dict, List, Tuple, Optional

from src.common.messages import TrustState
from src.common.config import get_config


# Colors
COLORS = {
    'background': (240, 240, 245),
    'road': (60, 60, 65),
    'lane_line': (200, 200, 200),
    'trusted': (46, 204, 113),      # Green
    'untrusted': (241, 196, 15),    # Yellow
    'banned': (231, 76, 60),        # Red
    'text': (40, 40, 40),
    'panel': (255, 255, 255),
    'border': (200, 200, 200)
}


class CATSVisualization:
    """
    Real-time visualization for CATS simulation
    """
    
    def __init__(self):
        """Initialize visualization"""
        self.logger = logging.getLogger("CATS.Visualization")
        
        # Load configuration
        self.width = get_config('visualization.window_width', 1600)
        self.height = get_config('visualization.window_height', 900)
        self.fps = get_config('visualization.fps', 30)
        
        # Initialize Pygame
        pygame.init()
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("CATS: Cooperative Autonomy, Trust and Security")
        self.clock = pygame.time.Clock()
        
        # Fonts
        self.font_large = pygame.font.Font(None, 36)
        self.font_medium = pygame.font.Font(None, 24)
        self.font_small = pygame.font.Font(None, 18)
        
        # Layout
        self.road_area = pygame.Rect(50, 50, self.width - 350, 400)
        self.metrics_area = pygame.Rect(self.width - 280, 50, 260, 800)
        self.events_area = pygame.Rect(50, 470, self.width - 350, 380)
        
        # Visualization state
        self.show_v2x_range = get_config('visualization.show_v2x_range', True)
        self.show_metrics = get_config('visualization.show_metrics', True)
        
        # Event log
        self.events = []
        self.max_events = 20
        
        self.logger.info(f"Visualization initialized: {self.width}x{self.height} @ {self.fps} FPS")
    
    def draw_frame(self, vehicles: List, sa_stats: Dict, simulation_time: float):
        """
        Draw a complete frame
        
        Args:
            vehicles: List of vehicle objects
            sa_stats: Security Authority statistics
            simulation_time: Current simulation time
        """
        # Clear screen
        self.screen.fill(COLORS['background'])
        
        # Draw components
        self._draw_road()
        self._draw_vehicles(vehicles)
        self._draw_metrics_panel(sa_stats, simulation_time)
        self._draw_events_panel()
        
        # Update display
        pygame.display.flip()
        self.clock.tick(self.fps)
    
    def _draw_road(self):
        """Draw highway"""
        # Road background
        pygame.draw.rect(self.screen, COLORS['road'], self.road_area)
        
        # Lane lines
        lane_height = self.road_area.height // 3
        for i in range(1, 3):
            y = self.road_area.top + i * lane_height
            pygame.draw.line(
                self.screen,
                COLORS['lane_line'],
                (self.road_area.left, y),
                (self.road_area.right, y),
                2
            )
    
    def _draw_vehicles(self, vehicles: List):
        """Draw vehicles on road"""
        for vehicle in vehicles:
            if not vehicle.is_active:
                continue
            
            # Map position to screen coordinates
            x, y = self._map_position_to_screen(vehicle.position, vehicle.lane)
            
            # Get color based on trust state (from CATS module)
            color = self._get_vehicle_color(vehicle)
            
            # Draw vehicle rectangle
            vehicle_rect = pygame.Rect(x - 15, y - 8, 30, 16)
            pygame.draw.rect(self.screen, color, vehicle_rect)
            pygame.draw.rect(self.screen, (0, 0, 0), vehicle_rect, 1)
            
            # Draw vehicle ID
            id_text = self.font_small.render(
                vehicle.vehicle_id.replace('veh_', ''),
                True,
                COLORS['text']
            )
            self.screen.blit(id_text, (x - 10, y - 25))
            
            # Draw V2X range if enabled
            if self.show_v2x_range:
                self._draw_v2x_range(x, y)
    
    def _map_position_to_screen(self, position: Tuple[float, float], 
                                lane: int) -> Tuple[int, int]:
        """Map SUMO position to screen coordinates"""
        # X: map 0-2000m to road width
        x_ratio = position[0] / 2000.0
        screen_x = int(self.road_area.left + x_ratio * self.road_area.width)
        
        # Y: map lane to road height
        lane_height = self.road_area.height // 3
        screen_y = int(self.road_area.top + (lane + 0.5) * lane_height)
        
        return screen_x, screen_y
    
    def _get_vehicle_color(self, vehicle) -> Tuple[int, int, int]:
        """Get vehicle color based on trust state"""
        # Check if vehicle has peer trust states (from other vehicles' perspective)
        # For simplicity, use malicious flag
        if vehicle.is_malicious:
            return COLORS['banned']  # Will turn red when detected
        else:
            return COLORS['trusted']
    
    def _draw_v2x_range(self, x: int, y: int):
        """Draw V2X communication range circle"""
        # Scale range to screen (300m -> pixels)
        range_pixels = int((300 / 2000.0) * self.road_area.width)
        pygame.draw.circle(
            self.screen,
            (100, 100, 255, 50),
            (x, y),
            range_pixels,
            1
        )
    
    def _draw_metrics_panel(self, sa_stats: Dict, simulation_time: float):
        """Draw metrics panel"""
        # Panel background
        pygame.draw.rect(self.screen, COLORS['panel'], self.metrics_area)
        pygame.draw.rect(self.screen, COLORS['border'], self.metrics_area, 2)
        
        # Title
        title = self.font_medium.render("CATS Metrics", True, COLORS['text'])
        self.screen.blit(title, (self.metrics_area.left + 10, self.metrics_area.top + 10))
        
        y_offset = 50
        line_height = 25
        
        # Simulation time
        self._draw_metric("Time", f"{simulation_time:.1f}s", y_offset)
        y_offset += line_height
        
        # Trust distribution
        if 'trust_distribution' in sa_stats:
            dist = sa_stats['trust_distribution']
            y_offset += 10
            self._draw_text("Trust States:", y_offset, self.font_small)
            y_offset += line_height
            
            self._draw_colored_metric("  Trusted", str(dist.get('TRUSTED', 0)), 
                                     COLORS['trusted'], y_offset)
            y_offset += line_height
            
            self._draw_colored_metric("  Untrusted", str(dist.get('UNTRUSTED', 0)), 
                                     COLORS['untrusted'], y_offset)
            y_offset += line_height
            
            self._draw_colored_metric("  Banned", str(dist.get('BANNED', 0)), 
                                     COLORS['banned'], y_offset)
            y_offset += line_height
        
        # Voting stats
        if 'voting_stats' in sa_stats:
            vstats = sa_stats['voting_stats']
            y_offset += 10
            self._draw_text("Voting:", y_offset, self.font_small)
            y_offset += line_height
            
            self._draw_metric("  Upvotes", str(vstats.get('total_upvotes', 0)), y_offset)
            y_offset += line_height
            
            self._draw_metric("  Downvotes", str(vstats.get('total_downvotes', 0)), y_offset)
            y_offset += line_height
            
            self._draw_metric("  Rejected", str(vstats.get('rejected_votes', 0)), y_offset)
            y_offset += line_height
    
    def _draw_metric(self, label: str, value: str, y_offset: int):
        """Draw a metric line"""
        text = self.font_small.render(f"{label}: {value}", True, COLORS['text'])
        self.screen.blit(text, (self.metrics_area.left + 15, self.metrics_area.top + y_offset))
    
    def _draw_colored_metric(self, label: str, value: str, color: Tuple, y_offset: int):
        """Draw a colored metric"""
        label_text = self.font_small.render(label + ":", True, COLORS['text'])
        value_text = self.font_small.render(value, True, color)
        
        self.screen.blit(label_text, (self.metrics_area.left + 15, 
                                     self.metrics_area.top + y_offset))
        self.screen.blit(value_text, (self.metrics_area.left + 150, 
                                     self.metrics_area.top + y_offset))
    
    def _draw_text(self, text: str, y_offset: int, font):
        """Draw text"""
        rendered = font.render(text, True, COLORS['text'])
        self.screen.blit(rendered, (self.metrics_area.left + 15, 
                                   self.metrics_area.top + y_offset))
    
    def _draw_events_panel(self):
        """Draw events log panel"""
        # Panel background
        pygame.draw.rect(self.screen, COLORS['panel'], self.events_area)
        pygame.draw.rect(self.screen, COLORS['border'], self.events_area, 2)
        
        # Title
        title = self.font_medium.render("Event Log", True, COLORS['text'])
        self.screen.blit(title, (self.events_area.left + 10, self.events_area.top + 10))
        
        # Draw events
        y_offset = 45
        for event in self.events[-self.max_events:]:
            event_text = self.font_small.render(event, True, COLORS['text'])
            self.screen.blit(event_text, (self.events_area.left + 10, 
                                         self.events_area.top + y_offset))
            y_offset += 18
    
    def add_event(self, event: str):
        """Add event to log"""
        self.events.append(event)
        if len(self.events) > 100:  # Keep last 100 events
            self.events = self.events[-100:]
    
    def handle_events(self) -> bool:
        """
        Handle Pygame events
        
        Returns:
            False if quit requested, True otherwise
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_v:
                    self.show_v2x_range = not self.show_v2x_range
                elif event.key == pygame.K_m:
                    self.show_metrics = not self.show_metrics
        
        return True
    
    def close(self):
        """Close visualization"""
        pygame.quit()
        self.logger.info("Visualization closed")

