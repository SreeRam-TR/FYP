#!/usr/bin/env python3
"""
CATS: Cooperative Autonomy, Trust and Security
Main entry point for the simulation

Based on the paper: "CATS: A Framework for Cooperative Autonomy, Trust and Security"
arXiv: 2503.00659
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.simulation.simulator import CATSSimulator
from colorama import Fore, Style


def print_banner():
    """Print startup banner"""
    banner = f"""
{Fore.CYAN}╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   {Fore.GREEN}CATS: Cooperative Autonomy, Trust and Security{Fore.CYAN}          ║
║                                                               ║
║   {Fore.YELLOW}A Framework for Secure V2X Communication{Fore.CYAN}                ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}

{Fore.WHITE}Features:{Style.RESET_ALL}
  ✓ Three-state trust model (Trusted/Untrusted/Banned)
  ✓ Rate-limited voting (TIVE/TIDE)
  ✓ Reputation-based security
  ✓ Real-time SUMO simulation
  ✓ Pygame visualization
  ✓ Malicious vehicle detection

{Fore.WHITE}Controls:{Style.RESET_ALL}
  SPACE  - Pause/Resume
  V      - Toggle V2X range visualization
  M      - Toggle metrics
  Q/ESC  - Quit

{Fore.YELLOW}Starting simulation...{Style.RESET_ALL}
"""
    print(banner)


def main():
    """Main entry point"""
    try:
        # Print banner
        print_banner()
        
        # Create and initialize simulator
        simulator = CATSSimulator()
        simulator.initialize()
        
        # Run simulation
        simulator.run()
        
        print(f"\n{Fore.GREEN}✅ Simulation completed successfully{Style.RESET_ALL}\n")
        return 0
        
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}⚠️  Simulation interrupted by user{Style.RESET_ALL}\n")
        return 1
    except Exception as e:
        print(f"\n{Fore.RED}❌ Error: {e}{Style.RESET_ALL}\n")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

