"""
Utility functions
"""

import time
import math
import logging
import os
from pathlib import Path
from typing import Tuple
from colorama import Fore, Style, init

# Initialize colorama
init(autoreset=True)


def setup_logging(log_level: str = "INFO", log_to_file: bool = True, 
                 log_directory: str = "data/logs") -> logging.Logger:
    """Setup logging configuration"""
    
    # Create log directory
    if log_to_file:
        Path(log_directory).mkdir(parents=True, exist_ok=True)
        log_file = Path(log_directory) / f"cats_{int(time.time())}.log"
    
    # Configure logging
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    handlers = [logging.StreamHandler()]
    if log_to_file:
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=handlers
    )
    
    logger = logging.getLogger("CATS")
    return logger


def calculate_distance(pos1: Tuple[float, float], pos2: Tuple[float, float]) -> float:
    """Calculate Euclidean distance between two positions"""
    return math.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)


def is_within_range(pos1: Tuple[float, float], pos2: Tuple[float, float], 
                    range_m: float) -> bool:
    """Check if two positions are within communication range"""
    return calculate_distance(pos1, pos2) <= range_m


def get_timestamp() -> float:
    """Get current timestamp"""
    return time.time()


def format_trust_state(state: int) -> str:
    """Format trust state with color"""
    states = {
        0: f"{Fore.GREEN}TRUSTED{Style.RESET_ALL}",
        1: f"{Fore.YELLOW}UNTRUSTED{Style.RESET_ALL}",
        2: f"{Fore.RED}BANNED{Style.RESET_ALL}"
    }
    return states.get(state, "UNKNOWN")


def create_directory(path: str):
    """Create directory if it doesn't exist"""
    Path(path).mkdir(parents=True, exist_ok=True)


def get_project_root() -> Path:
    """Get project root directory"""
    return Path(__file__).parent.parent.parent


def validate_sumo_home() -> bool:
    """Validate SUMO_HOME environment variable"""
    sumo_home = os.environ.get('SUMO_HOME')
    if not sumo_home:
        print(f"{Fore.RED}ERROR: SUMO_HOME environment variable not set{Style.RESET_ALL}")
        print("Please set SUMO_HOME to your SUMO installation directory")
        print("Example: export SUMO_HOME=/usr/share/sumo")
        return False
    
    if not os.path.exists(sumo_home):
        print(f"{Fore.RED}ERROR: SUMO_HOME directory does not exist: {sumo_home}{Style.RESET_ALL}")
        return False
    
    return True


class Timer:
    """Simple timer for performance measurement"""
    
    def __init__(self):
        self.start_time = None
        self.end_time = None
    
    def start(self):
        """Start timer"""
        self.start_time = time.time()
    
    def stop(self) -> float:
        """Stop timer and return elapsed time"""
        self.end_time = time.time()
        return self.elapsed()
    
    def elapsed(self) -> float:
        """Get elapsed time"""
        if self.start_time is None:
            return 0.0
        end = self.end_time if self.end_time else time.time()
        return end - self.start_time
    
    def __enter__(self):
        self.start()
        return self
    
    def __exit__(self, *args):
        self.stop()

