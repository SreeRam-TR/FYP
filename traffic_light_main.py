#!/usr/bin/env python3
"""Entry point for the CATS traffic-light scenario."""

import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).parent))

from colorama import Fore, Style

from src.simulation.traffic_light_simulator import TrafficLightCATSSimulator


def print_banner():
    """Print startup banner for the traffic-light scenario."""
    banner = f"""
{Fore.CYAN}╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   {Fore.GREEN}CATS Traffic-Light Scenario{Fore.CYAN}                         ║
║                                                               ║
║   {Fore.YELLOW}Vehicles vote to stop at a virtual signal{Fore.CYAN}           ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}

{Fore.WHITE}This scenario reuses the full CATS stack (SA, V2X, voting,\n"""  # noqa: E501
    banner += f"visualization) and adds a virtual traffic light on the highway.{Style.RESET_ALL}\n\n"
    banner += f"{Fore.YELLOW}Starting traffic-light simulation...{Style.RESET_ALL}\n"
    print(banner)


def main():
    """Main entry point for the traffic-light scenario."""
    try:
        print_banner()

        simulator = TrafficLightCATSSimulator()
        simulator.initialize()
        simulator.run()

        print(f"\n{Fore.GREEN}✅ Traffic-light simulation completed successfully{Style.RESET_ALL}\n")
        return 0

    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}⚠️  Simulation interrupted by user{Style.RESET_ALL}\n")
        return 1
    except Exception as e:  # pragma: no cover - debug output path
        print(f"\n{Fore.RED}❌ Error: {e}{Style.RESET_ALL}\n")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

