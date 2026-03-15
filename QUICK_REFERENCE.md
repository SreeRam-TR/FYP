# 📋 CATS Source Code - Quick Reference

## 🗂️ File Organization (18 files)

| File | Lines | Purpose | Key Classes/Functions |
|------|-------|---------|----------------------|
| **ATTACKS** | | | |
| `malicious_vehicle.py` | 216 | Attack scenarios | `MaliciousVehicle`, `OnOffAttacker` |
| **COMMON** | | | |
| `config.py` | 45 | Configuration loader | `load_config()`, `get_config()` |
| `messages.py` | 171 | Message formats | `PerceptionMessage`, `Vote`, `TrustState` |
| `utils.py` | 89 | Utilities | `calculate_distance()`, `is_within_range()` |
| **COMMUNICATION** | | | |
| `v2x.py` | 186 | V2X broadcast | `V2XCommunication`, `V2XHub` |
| `voting_channel.py` | 134 | Voting channel | `VotingClient`, `VotingServer` |
| **CRYPTO** | | | |
| `signatures.py` | 178 | RSA signatures | `SignatureManager`, `MessageAuthenticator` |
| `certificates.py` | 189 | VPC management | `VehiclePseudonymCertificate`, `CertificateAuthority` |
| **SECURITY_AUTHORITY** | | | |
| `server.py` | 245 | SA coordinator | `SecurityAuthority` |
| `database.py` | 198 | SQLite storage | `CATSDatabase` |
| `reputation.py` | 163 | Reputation scoring | `ReputationManager` |
| `trust_state.py` | 142 | State machine | `TrustStateManager` |
| `voting.py` | 156 | Rate limiting | `VotingSystem` |
| `flagging.py` | 128 | Flag system | `FlaggingSystem` |
| **SIMULATION** | | | |
| `simulator.py` | 387 | Main loop | `CATSSimulator` |
| **VEHICLE** | | | |
| `vehicle.py` | 234 | Vehicle class | `Vehicle` |
| `cats_module.py` | 207 | Verification | `CATSModule` |
| **VISUALIZATION** | | | |
| `display.py` | 312 | Pygame display | `CATSDisplay` |

**Total:** ~3,500 lines of Python code

---

## 🔑 Key Concepts by File

### **Trust & Reputation**
- `trust_state.py` - TRUSTED → UNTRUSTED → BANNED
- `reputation.py` - Score calculation (upvote: +1, downvote: -5)
- `voting.py` - TIVE (5s), TIDE (10s) rate limits

### **Security**
- `signatures.py` - RSA-2048 signing/verification
- `certificates.py` - VPC with embedded trust states
- `cats_module.py` - Message plausibility verification

### **Communication**
- `v2x.py` - ZeroMQ Pub/Sub (port 5555)
- `voting_channel.py` - ZeroMQ Req/Rep (port 5556)
- `messages.py` - All message formats

### **Attacks**
- `malicious_vehicle.py` - False data (+50m offset), phantom vehicles

### **Simulation**
- `simulator.py` - Main loop (0.1s timestep, 300s duration)
- `vehicle.py` - SUMO integration, message broadcast (10 Hz)

---

## 🎯 Most Important Files (Top 5)

1. **`simulator.py`** - Orchestrates everything
2. **`cats_module.py`** - Core verification logic
3. **`reputation.py`** - Trust scoring
4. **`signatures.py`** - Security foundation
5. **`messages.py`** - Data structures

---

## 🔄 Typical Message Flow

```
1. Vehicle (vehicle.py)
   └─► Create perception message
   └─► Sign (signatures.py)
   └─► Broadcast (v2x.py)

2. Other Vehicle (vehicle.py)
   └─► Receive message (v2x.py)
   └─► Verify signature (signatures.py)
   └─► CATS verification (cats_module.py)
   └─► If invalid → Create vote
   └─► Send vote (voting_channel.py)

3. Security Authority (server.py)
   └─► Receive vote (voting_channel.py)
   └─► Check rate limits (voting.py)
   └─► Update reputation (reputation.py)
   └─► Check thresholds (trust_state.py)
   └─► Update state → Broadcast to all vehicles
```

---

## 📊 Configuration (config.yaml)

| Parameter | File Using It | Purpose |
|-----------|---------------|---------|
| `cats.tive: 5.0` | `voting.py` | Inter-vote time |
| `cats.tide: 10.0` | `voting.py` | Inter-downvote time |
| `reputation.untrust_threshold: -10` | `reputation.py` | UNTRUSTED threshold |
| `reputation.ban_threshold: -20` | `reputation.py` | BANNED threshold |
| `attacks.attack_start_time: 30` | `malicious_vehicle.py` | When attacks begin |
| `v2x.range: 300` | `cats_module.py` | Communication range |
| `crypto.key_size: 2048` | `signatures.py` | RSA key size |

---

## 🐛 Debugging Guide

**Problem: Vehicles not being banned**
- Check: `reputation.py` - Are scores updating?
- Check: `voting.py` - Are votes being accepted (rate limits)?
- Check: `cats_module.py` - Is verification detecting false data?

**Problem: No messages being sent**
- Check: `v2x.py` - Is hub running?
- Check: `vehicle.py` - Is broadcast frequency correct (10 Hz)?
- Check: `config.yaml` - Is `v2x.frequency` set?

**Problem: Signature verification failing**
- Check: `signatures.py` - Are public keys registered?
- Check: `vehicle.py` - Is message being signed before broadcast?

**Problem: Simulation crashes**
- Check: `simulator.py` - SUMO_HOME set?
- Check: `database.py` - Database file writable?
- Check logs in: `data/logs/cats_*.log`

---

## 🚀 Where to Start

**Understanding the system:**
1. Read `messages.py` - Understand data structures
2. Read `cats_module.py` - Understand verification
3. Read `reputation.py` - Understand scoring
4. Read `simulator.py` - Understand flow

**Making changes:**
- **Tune parameters:** Edit `config.yaml`
- **Add new attack:** Extend `malicious_vehicle.py`
- **Change verification:** Modify `cats_module.py`
- **Add metrics:** Extend `simulator.py`

---

## 📚 Dependencies Between Files

```
simulator.py
├─ Imports: vehicle.py, server.py, display.py
└─ Uses: All modules

vehicle.py
├─ Imports: cats_module.py, signatures.py, v2x.py, voting_channel.py
└─ Uses: messages.py, config.py, utils.py

server.py
├─ Imports: database.py, reputation.py, trust_state.py, voting.py, flagging.py, certificates.py
└─ Uses: messages.py, config.py

cats_module.py
├─ Imports: messages.py, config.py, utils.py
└─ No dependencies on other modules (standalone)
```

---

**For detailed explanations, see `FILE_PURPOSES.md`** 📖


