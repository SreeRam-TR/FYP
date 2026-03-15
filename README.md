# CATS: Cooperative Autonomy Trust and Security System

A reputation-based trust management system for vehicular networks using SUMO (Simulation of Urban MObility) and Python.

## 🎯 Overview

CATS implements a distributed reputation system where vehicles:
- Exchange beacon messages (50 Hz) and obstacle alerts
- Verify message consistency using kinematic checks and ground truth
- Vote on each other's trustworthiness
- Adjust cooperative behavior based on reputation scores

### Key Features
- **Reputation Management**: 0-100 score with three trust states (Trusted/Untrusted/Banned)
- **Eligibility-Based Voting**: Only nearby vehicles can verify claims
- **Kinematic Verification**: Physics-based consistency checks
- **Malicious Detection**: Identifies false obstacle claims and incorrect beacons
- **SUMO Integration**: Real-time vehicle control based on trust state

## 📁 Project Structure

```
fyp1/
├── src/
│   ├── main.py              # Main simulation loop
│   ├── config.py            # All configuration parameters
│   ├── messaging.py         # V2V message handling
│   ├── verification.py      # Consistency checks and voting
│   ├── reputation.py        # Reputation management
│   ├── sumo_controller.py   # SUMO/TraCI interface
│   ├── logger.py            # Data logging
│   └── plotter.py           # Visualization
├── sumo_files/
│   ├── network.net.xml      # Road network (3-lane highway)
│   ├── routes.rou.xml       # Vehicle routes (10-vehicle platoon)
│   └── simulation.sumocfg   # SUMO configuration
├── logs/                    # Generated CSV logs
├── plots/                   # Generated plots
└── README.md
```

## 🔧 Requirements

### Software
- **Python**: 3.8 or higher
- **SUMO**: 1.15 or higher ([Download](https://sumo.dlr.de/docs/Downloads.php))
- **Python Packages**:
  ```bash
  pip install pandas matplotlib
  ```

### Environment Setup
Ensure SUMO is in your PATH:
```bash
# Linux/Mac
export SUMO_HOME="/usr/share/sumo"
export PATH="$SUMO_HOME/bin:$PATH"

# Windows
set SUMO_HOME=C:\Program Files (x86)\Eclipse\Sumo
set PATH=%SUMO_HOME%\bin;%PATH%
```

Verify installation:
```bash
sumo --version
sumo-gui --version
```

## 🚀 Quick Start

### 1. Clone/Navigate to Project
```bash
cd /Users/sreer/fyp1
```

### 2. Run Simulation
```bash
python src/main.py
```

This will:
- Launch SUMO-GUI with the platoon simulation
- Run for 120 seconds
- Generate logs in `logs/simulation_log.csv`
- Create plots in `plots/` directory

### 3. View Results
- **Logs**: `logs/simulation_log.csv`
- **Plots**:
  - `plots/reputation_over_time.png` - Reputation evolution
  - `plots/trust_state_timeline.png` - State transitions
  - `plots/vote_distribution.png` - Vote statistics

## ⚙️ Configuration

Edit `src/config.py` to customize:

### Simulation Parameters
```python
SIMULATION_DURATION = 120  # seconds
BEACON_FREQUENCY = 50      # Hz
COMM_RANGE = 300.0         # meters
```

### Reputation Parameters
```python
INITIAL_REPUTATION = 70.0
TRUSTED_THRESHOLD = 70.0   # R >= 70 → Trusted
UNTRUSTED_THRESHOLD = 40.0 # 40 <= R < 70 → Untrusted
                           # R < 40 → Banned
```

### Malicious Behavior
```python
MALICIOUS_VEHICLE_ID = "veh_9"  # Last vehicle in platoon

# False obstacle attack (15s - 25s)
FALSE_OBSTACLE_START_TIME = 15.0
FALSE_OBSTACLE_END_TIME = 25.0

# Incorrect beacon attack (40s - 50s)
INCORRECT_BEACON_START_TIME = 40.0
INCORRECT_BEACON_END_TIME = 50.0
```

### Ground Truth Obstacles
```python
OBSTACLES = [
    {
        'lane': 'highway_0',
        'pos_start': 800.0,
        'pos_end': 810.0,
        't_start': 30.0,
        't_end': 120.0
    }
]
```

## 📊 How It Works

### 1. Message Exchange
- **Beacons** (50 Hz): Position, speed, acceleration, lane
- **Obstacle Alerts** (on-demand): Obstacle location and lane

### 2. Verification Process
Each receiver checks:
- **Eligibility**: Am I close enough to verify? (50m for beacons, 70m for obstacles)
- **Kinematic Consistency**: Are speed/acceleration/position physically valid?
- **Obstacle Truth**: Does the obstacle actually exist?

### 3. Voting
- **UPVOTE**: Consistent message
- **DOWNVOTE**: Inconsistent message
- **SEVERE_DOWNVOTE**: False obstacle claim
- **NO_VOTE**: Not eligible to verify

### 4. Reputation Update (Every 1 Second)
```
If upvote_ratio >= 70%:  R += 1
If downvote_ratio >= 30%: R -= 5
If severe_downvotes >= 1: R -= 15 (additional)
If first correct obstacle report: R += 2
```

### 5. Trust-Based Actions
- **Trusted** (R >= 70): Normal following gap (1.0s)
- **Untrusted** (40 <= R < 70): Increased gap (2.5s), monitoring
- **Banned** (R < 40): Slow down to 5 m/s, excluded from cooperation

## 🎬 Expected Behavior

### Timeline
- **0-15s**: All vehicles Trusted (R = 70)
- **15-25s**: Malicious vehicle sends false obstacles → reputation drops
- **25-40s**: Recovery period (if no more attacks)
- **40-50s**: Malicious vehicle sends incorrect beacons → further drop
- **50-120s**: Malicious vehicle likely Banned (R < 40)

### Malicious Vehicle Detection
The system should detect `veh_9` as malicious:
1. First false obstacle → R drops to ~55 (Untrusted)
2. Continued false obstacles → R drops to ~40 (Untrusted/Banned boundary)
3. Incorrect beacons → R drops below 40 (Banned)

## 🐛 Troubleshooting

### SUMO Not Found
```
Error: Could not connect to TraCI server
```
**Solution**: Ensure SUMO is installed and in PATH (see Environment Setup)

### No GUI Appears
Set in `config.py`:
```python
USE_SUMO_GUI = True
```

### Simulation Runs Too Fast
Increase GUI delay in `config.py`:
```python
SUMO_DELAY = 200  # milliseconds
```

### No Plots Generated
Ensure matplotlib is installed:
```bash
pip install matplotlib pandas
```

## 📈 Analyzing Results

### CSV Log Format
```csv
timestamp,vehicle_id,reputation,trust_state,upvotes,downvotes,severe_downvotes,position,speed,acceleration,lane
```

### Custom Analysis
```python
import pandas as pd
data = pd.read_csv('logs/simulation_log.csv')

# Filter malicious vehicle
malicious = data[data['vehicle_id'] == 'veh_9']
print(malicious[['timestamp', 'reputation', 'trust_state']])
```

## 🔬 Extending the System

### Add More Malicious Vehicles
In `config.py`:
```python
NUM_MALICIOUS = 2
MALICIOUS_VEHICLE_IDS = ["veh_8", "veh_9"]
```

### Change Attack Patterns
Modify `sumo_controller.py` → `get_malicious_behavior()`

### Add New Verification Checks
Extend `verification.py` → `verify_beacon()` or `verify_obstacle()`

## 📝 License

This project is for educational/research purposes.

## 👥 Contact

For questions or issues, please contact the project maintainer.

