# CATS: Cooperative Autonomy, Trust and Security - Prototype

A complete implementation of the CATS framework for cooperative autonomous vehicles with SUMO simulation.

## 🎯 Features

- ✅ Full CATS implementation (reputation, voting, trust states)
- ✅ SUMO highway simulation with 10 vehicles
- ✅ Real-time Pygame visualization
- ✅ Malicious vehicle attack scenarios
- ✅ Cryptographic signatures (RSA-2048)
- ✅ Comprehensive metrics collection
- ✅ Rate-limited voting (TIVE/TIDE)
- ✅ Three-state trust model (Trusted/Untrusted/Banned)

## 📋 Requirements

- Python 3.8+
- SUMO 1.15+
- 4GB RAM minimum
- Linux/macOS/Windows

## 🚀 Quick Start

### 1. Install SUMO

**Ubuntu/Debian:**
```bash
sudo add-apt-repository ppa:sumo/stable
sudo apt-get update
sudo apt-get install sumo sumo-tools sumo-doc
```

**macOS:**
```bash
brew install sumo
```

**Windows:**
Download from https://sumo.dlr.de/docs/Downloads.php

### 2. Set SUMO_HOME

```bash
export SUMO_HOME=/usr/share/sumo  # Linux
export SUMO_HOME=/usr/local/opt/sumo/share/sumo  # macOS
```

### 3. Install Python Dependencies

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Run the Simulation

```bash
python main.py
```

## 📁 Project Structure

```
FYP cats/
├── main.py                      # Entry point
├── config.yaml                  # Configuration
├── requirements.txt             # Dependencies
├── setup.sh                     # Setup script
├── README.md                    # This file
├── QUICKSTART.md               # Quick start guide
├── PROJECT_SUMMARY.md          # Project summary
│
├── sumo/                        # SUMO scenario
│   ├── highway.net.xml         # Network definition (3-lane highway)
│   ├── highway.rou.xml         # Routes & vehicles (10 vehicles)
│   └── highway.sumocfg         # SUMO configuration
│
├── src/
│   ├── common/                  # Shared utilities
│   │   ├── messages.py         # Message formats (PerceptionMessage, Vote, etc.)
│   │   ├── config.py           # Configuration management
│   │   └── utils.py            # Utility functions
│   │
│   ├── crypto/                  # Cryptography
│   │   ├── signatures.py       # RSA-2048 signing/verification
│   │   └── certificates.py     # Vehicle Pseudonym Certificates (VPC)
│   │
│   ├── security_authority/      # Security Authority components
│   │   ├── server.py           # Main SA server
│   │   ├── database.py         # SQLite database
│   │   ├── reputation.py       # Reputation management
│   │   ├── trust_state.py      # Trust state transitions
│   │   ├── flagging.py         # Yellow/red flag system
│   │   └── voting.py           # Rate-limited voting (TIVE/TIDE)
│   │
│   ├── vehicle/                 # Vehicle components
│   │   ├── vehicle.py          # Main vehicle class
│   │   └── cats_module.py      # CATS on-board verification logic
│   │
│   ├── communication/           # Communication layer
│   │   ├── v2x.py              # V2X broadcast (ZeroMQ Pub/Sub)
│   │   └── voting_channel.py   # Voting channel (ZeroMQ Req/Rep)
│   │
│   ├── attacks/                 # Attack scenarios
│   │   └── malicious_vehicle.py # False data injection, phantom vehicles
│   │
│   ├── simulation/              # Simulation
│   │   └── simulator.py        # Main simulation loop
│   │
│   └── visualization/           # Visualization
│       └── display.py          # Pygame real-time display
│
├── tests/                       # Unit tests
│   ├── __init__.py
│   └── test_basic.py           # Core component tests
│
└── data/                        # Generated data (created on first run)
    ├── logs/                   # Log files
    ├── metrics/                # Metrics output
    └── reputation.db           # SQLite database
```

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     CATS System Architecture                     │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────┐         ┌──────────────────┐
│  SUMO Simulator  │◄────────┤   Visualization  │
│   (TraCI API)    │         │     (Pygame)     │
└────────┬─────────┘         └──────────────────┘
         │
         │ Position/Speed
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                         Vehicles (10)                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │   Vehicle 0  │  │   Vehicle 1  │  │   Vehicle 8  │          │
│  │   (Honest)   │  │   (Honest)   │  │  (Malicious) │  ...     │
│  │              │  │              │  │              │          │
│  │ ┌──────────┐ │  │ ┌──────────┐ │  │ ┌──────────┐ │          │
│  │ │   CATS   │ │  │ │   CATS   │ │  │ │  Attack  │ │          │
│  │ │  Module  │ │  │ │  Module  │ │  │ │  Module  │ │          │
│  │ └──────────┘ │  │ └──────────┘ │  │ └──────────┘ │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
│         │                 │                 │                   │
└─────────┼─────────────────┼─────────────────┼───────────────────┘
          │                 │                 │
          │ V2X Messages    │                 │ False Data
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Communication Layer                           │
│  ┌────────────────────────┐  ┌────────────────────────┐         │
│  │   V2X Broadcast Hub    │  │   Voting Channel       │         │
│  │   (ZeroMQ Pub/Sub)     │  │   (ZeroMQ Req/Rep)     │         │
│  └────────────────────────┘  └────────────────────────┘         │
└─────────────────────────────────────────────────────────────────┘
          │                              │
          │ Perception                   │ Votes
          ▼                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Security Authority (SA)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │  Reputation  │  │ Trust State  │  │   Flagging   │          │
│  │   Manager    │  │   Manager    │  │    System    │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │    Voting    │  │ Certificate  │  │   Database   │          │
│  │    System    │  │  Authority   │  │   (SQLite)   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
          │
          │ Trust Updates
          ▼
    [All Vehicles]
```

## 🎮 Controls

- **SPACE**: Pause/Resume simulation
- **R**: Reset simulation
- **Q/ESC**: Quit
- **+/-**: Speed up/slow down
- **V**: Toggle V2X range visualization
- **M**: Toggle metrics display

## 📊 Metrics

The simulation collects:
- Ban time (target: ~58s per paper)
- False positive rate
- Message reduction (target: 230×)
- Cryptographic overhead (target: <10ms)
- Trust state distribution

Results saved to `data/metrics/`

## 🔬 Attack Scenarios

1. **False Data Injection**: Phantom vehicles
2. **On-Off Attack**: Intermittent misbehavior
3. **Sybil Attack**: Multiple fake identities (optional)

## 📖 Paper Reference

Based on: "CATS: A Framework for Cooperative Autonomy, Trust and Security"
arXiv: 2503.00659

## 🧪 Testing

```bash
pytest tests/ -v --cov=src
```

## 📝 License

MIT License - Academic/Research Use

## 👥 Author

FYP Project - CATS Implementation

