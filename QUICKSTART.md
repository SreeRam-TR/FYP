# CATS Quick Start Guide

## 🚀 5-Minute Setup

### Step 1: Install SUMO
```bash
# macOS (using Homebrew)
brew install sumo

# Ubuntu/Debian
sudo apt-get install sumo sumo-tools sumo-doc

# Windows
# Download installer from: https://sumo.dlr.de/docs/Downloads.php
```

### Step 2: Set Environment Variables
```bash
# macOS/Linux - Add to ~/.bashrc or ~/.zshrc
export SUMO_HOME="/usr/share/sumo"  # or /opt/homebrew/share/sumo on Mac
export PATH="$SUMO_HOME/bin:$PATH"

# Reload shell
source ~/.bashrc  # or source ~/.zshrc
```

### Step 3: Install Python Dependencies
```bash
cd /Users/sreer/fyp1
pip install -r requirements.txt
```

### Step 4: Run Simulation
```bash
# Option 1: Using run script (recommended)
./run_simulation.sh

# Option 2: Direct Python
python src/main.py
```

## 📊 What to Expect

### During Simulation
- **SUMO-GUI** window opens showing 3-lane highway
- **10 vehicles** in platoon (green = honest, red = malicious)
- **Console output** shows reputation updates every second
- **Duration**: 120 seconds (~2 minutes)

### After Simulation
Three files are generated:

1. **logs/simulation_log.csv** - Raw data
2. **plots/reputation_over_time.png** - Main result
3. **plots/vote_distribution.png** - Vote statistics

## 🎯 Key Things to Watch

### In SUMO-GUI
- **veh_9** (red vehicle) is malicious - last in platoon
- Watch it slow down when reputation drops (becomes Banned)
- Other vehicles (green) maintain normal speed

### In Console Output
Look for these events:
```
[15.0s] FALSE_OBSTACLE: veh_9 sent false obstacle
[veh_9] R: 70.0 → 55.0 | Votes: ↑0 ↓5 ⚠5 | -15 (false obstacle)
STATE_CHANGE: veh_9: Trusted → Untrusted
```

### In Plots
- **reputation_over_time.png**: 
  - Red dashed line (veh_9) drops sharply at 15s and 40s
  - Green lines (honest vehicles) stay around 70
  - Horizontal lines show Trusted/Untrusted thresholds

## ⚙️ Quick Customization

### Run Without GUI (Faster)
Edit `src/config.py`:
```python
USE_SUMO_GUI = False
```

### Change Simulation Duration
Edit `src/config.py`:
```python
SIMULATION_DURATION = 60  # Run for 1 minute instead of 2
```

### Make More Vehicles Malicious
Edit `src/config.py`:
```python
MALICIOUS_VEHICLE_ID = "veh_8"  # Change from veh_9 to veh_8
```

### Adjust Attack Timing
Edit `src/config.py`:
```python
FALSE_OBSTACLE_START_TIME = 10.0  # Start earlier
FALSE_OBSTACLE_END_TIME = 20.0    # End earlier
```

## 🐛 Common Issues

### "SUMO not found"
```bash
# Check if SUMO is installed
which sumo
sumo --version

# If not found, check SUMO_HOME
echo $SUMO_HOME
```

### "No module named 'traci'"
TraCI comes with SUMO. Make sure SUMO_HOME is set correctly.

### "Permission denied: ./run_simulation.sh"
```bash
chmod +x run_simulation.sh
```

### Simulation window closes immediately
Check console for errors. Common causes:
- SUMO files not found (check `sumo_files/` directory)
- Python syntax errors (check Python version >= 3.8)

## 📈 Understanding Results

### Reputation Score Interpretation
- **70-100**: Trusted - normal cooperative behavior
- **40-69**: Untrusted - monitored, increased safety gap
- **0-39**: Banned - excluded from platoon, slowed down

### Expected Malicious Vehicle Trajectory
```
Time  | Reputation | State      | Reason
------|------------|------------|---------------------------
0s    | 70         | Trusted    | Initial state
15s   | 55         | Untrusted  | First false obstacle (-15)
17s   | 50         | Untrusted  | More false obstacles (-5)
19s   | 45         | Untrusted  | Continued attacks (-5)
21s   | 40         | Untrusted  | Near banned threshold
40s   | 35         | Banned     | Incorrect beacons (-5)
42s   | 30         | Banned     | More incorrect data (-5)
```

### Vote Counts
- **Honest vehicles**: High upvotes, low downvotes
- **Malicious vehicle**: Low upvotes, high downvotes + severe downvotes

## 🔬 Next Steps

1. **Analyze logs**: Open `logs/simulation_log.csv` in Excel/Python
2. **Modify attacks**: Change timing and types in `config.py`
3. **Add vehicles**: Edit `sumo_files/routes.rou.xml`
4. **Custom verification**: Extend `src/verification.py`
5. **New metrics**: Add to `src/logger.py` and `src/plotter.py`

## 📚 File Reference

| File | Purpose |
|------|---------|
| `src/main.py` | Main simulation loop |
| `src/config.py` | **All parameters** (start here!) |
| `src/messaging.py` | Message types and broadcasting |
| `src/verification.py` | Consistency checks |
| `src/reputation.py` | Reputation scoring |
| `src/sumo_controller.py` | SUMO integration |
| `sumo_files/routes.rou.xml` | Vehicle definitions |
| `sumo_files/network.net.xml` | Road network |

## 💡 Tips

- **Start with GUI enabled** to visualize what's happening
- **Check console output** for real-time reputation updates
- **Plots are auto-generated** after simulation completes
- **Logs are appended** - delete `logs/` to start fresh
- **Modify one thing at a time** to understand effects

---

**Ready to run?** Execute: `./run_simulation.sh` or `python src/main.py`

