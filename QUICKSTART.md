# CATS Prototype - Quick Start Guide

## 🚀 Quick Start (5 minutes)

### 1. Install SUMO

**macOS:**
```bash
brew install sumo
export SUMO_HOME=/usr/local/opt/sumo/share/sumo
```

**Ubuntu/Debian:**
```bash
sudo add-apt-repository ppa:sumo/stable
sudo apt-get update
sudo apt-get install sumo sumo-tools sumo-doc
export SUMO_HOME=/usr/share/sumo
```

**Add to your shell profile** (`.bashrc`, `.zshrc`, etc.):
```bash
export SUMO_HOME=/usr/share/sumo  # or your SUMO path
```

### 2. Run Setup Script

```bash
chmod +x setup.sh
./setup.sh
```

This will:
- Create virtual environment
- Install all Python dependencies
- Verify installations
- Create data directories

### 3. Run the Simulation

```bash
source venv/bin/activate
python main.py
```

## 🎮 What You'll See

### SUMO Window (if GUI enabled)
- 3-lane highway with 10 vehicles
- Green vehicles = honest
- Red vehicles = malicious (will be detected)

### Pygame Visualization Window
- **Road View**: Top-down highway view
  - 🟢 Green = Trusted vehicles
  - 🟡 Yellow = Untrusted vehicles
  - 🔴 Red = Banned vehicles
  
- **Metrics Panel** (right side):
  - Simulation time
  - Trust state distribution
  - Voting statistics
  
- **Event Log** (bottom):
  - Real-time security events
  - Ban notifications
  - State transitions

## 📊 Expected Results

Based on the CATS paper, you should observe:

1. **Ban Time**: ~58 seconds
   - Malicious vehicles (veh_8, veh_9) should be banned around 58s

2. **Trust States**:
   - Initially: 10 Trusted, 0 Untrusted, 0 Banned
   - After ~60s: 8 Trusted, 0 Untrusted, 2 Banned

3. **Voting Activity**:
   - Downvotes accumulate against malicious vehicles
   - Rate limiting prevents vote spam (TIVE/TIDE)

## ⌨️ Controls

- **V**: Toggle V2X range visualization
- **M**: Toggle metrics panel
- **Q** or **ESC**: Quit simulation

## 🧪 Run Tests

```bash
pytest tests/ -v
```

Expected output:
```
tests/test_basic.py::TestReputation::test_initialization PASSED
tests/test_basic.py::TestReputation::test_upvote PASSED
tests/test_basic.py::TestReputation::test_downvote PASSED
...
```

## 📝 Configuration

Edit `config.yaml` to customize:

```yaml
simulation:
  duration: 300  # Simulation length (seconds)
  num_vehicles: 10
  num_malicious: 2

cats:
  tive: 5.0   # Inter-vote time (seconds)
  tide: 10.0  # Inter-downvote time (seconds)

reputation:
  untrust_threshold: -10
  ban_threshold: -20
```

## 🐛 Troubleshooting

### "SUMO_HOME not set"
```bash
export SUMO_HOME=/usr/share/sumo  # Linux
export SUMO_HOME=/usr/local/opt/sumo/share/sumo  # macOS
```

### "TraCI connection failed"
- Make sure SUMO is installed: `sumo --version`
- Check SUMO_HOME points to correct directory
- Try running with GUI disabled: Set `sumo.gui: false` in config.yaml

### "Pygame not displaying"
- On headless servers, set `SDL_VIDEODRIVER=dummy`
- Or disable visualization in code

### "Port already in use"
- Change ports in config.yaml:
  ```yaml
  communication:
    v2x_port: 5555
    voting_port: 5556
  ```

## 📈 Viewing Results

After simulation, check:

1. **Logs**: `data/logs/cats_*.log`
2. **Metrics**: `data/metrics/` (if enabled)
3. **Database**: `data/reputation.db` (SQLite)

View database:
```bash
sqlite3 data/reputation.db
sqlite> SELECT * FROM reputation;
sqlite> SELECT * FROM votes;
```

## 🎯 Next Steps

1. **Modify attacks**: Edit `src/attacks/malicious_vehicle.py`
2. **Tune parameters**: Edit `config.yaml`
3. **Add metrics**: Extend `src/simulation/simulator.py`
4. **Create scenarios**: Modify `sumo/highway.rou.xml`

## 📚 Key Files

- `main.py` - Entry point
- `config.yaml` - Configuration
- `src/simulation/simulator.py` - Main simulation loop
- `src/security_authority/server.py` - Security Authority
- `src/vehicle/vehicle.py` - Vehicle implementation
- `src/vehicle/cats_module.py` - CATS on-board logic

## 💡 Tips

- Start with GUI enabled to see traffic flow
- Watch the event log for ban notifications
- Monitor trust state transitions in metrics panel
- Check logs for detailed voting activity

## 🆘 Getting Help

If you encounter issues:
1. Check logs in `data/logs/`
2. Run tests: `pytest tests/ -v`
3. Verify SUMO: `sumo --version`
4. Check Python version: `python3 --version` (need 3.8+)

---

**Happy simulating! 🚗💨**

