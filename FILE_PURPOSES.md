# 📁 Complete Guide to `src/` Folder Structure

This document explains the purpose of every file in the CATS prototype source code.

---

## 📂 **Directory Structure Overview**

```
src/
├── __init__.py                    # Package initialization
├── attacks/                       # Attack scenario implementations
│   └── malicious_vehicle.py
├── common/                        # Shared utilities and data structures
│   ├── config.py
│   ├── messages.py
│   └── utils.py
├── communication/                 # V2X and voting communication
│   ├── v2x.py
│   └── voting_channel.py
├── crypto/                        # Cryptographic operations
│   ├── certificates.py
│   └── signatures.py
├── security_authority/            # Security Authority (SA) components
│   ├── database.py
│   ├── flagging.py
│   ├── reputation.py
│   ├── server.py
│   ├── trust_state.py
│   └── voting.py
├── simulation/                    # Main simulation orchestration
│   └── simulator.py
├── vehicle/                       # Vehicle implementation
│   ├── cats_module.py
│   └── vehicle.py
└── visualization/                 # Real-time display
    └── display.py
```

---

## 🔍 **Detailed File Purposes**

### **Root Level**

#### `src/__init__.py`
**Purpose:** Python package initialization
- Marks `src/` as a Python package
- Defines package version and metadata
- Allows imports like `from src.vehicle import Vehicle`

**Key Contents:**
- `__version__ = "1.0.0"`
- Package-level documentation

---

## 🎯 **1. ATTACKS Module** (`src/attacks/`)

### `malicious_vehicle.py`
**Purpose:** Implements malicious vehicle behaviors for testing CATS detection

**What it does:**
- Extends the base `Vehicle` class with attack capabilities
- Implements attack scenarios from the CATS paper
- Activates attacks at configurable times

**Key Classes:**

1. **`MaliciousVehicle`** - Base malicious vehicle
   - **False Data Injection:** Sends position offset by 50m
   - **Phantom Vehicle Attack:** Creates fake vehicle messages (30% probability)
   - **Attack Activation:** Starts at t=30s (configurable)

2. **`OnOffAttacker`** - Advanced attack pattern
   - Alternates between malicious and normal behavior
   - Attack phase: 20s, Normal phase: 40s
   - Harder to detect than constant attacks

**Why it exists:**
- Tests CATS detection capabilities
- Validates that honest vehicles can identify misbehavior
- Demonstrates the ~58 second ban time from the paper

**Used by:** `simulator.py` creates malicious vehicles for veh_8 and veh_9

---

## 🔧 **2. COMMON Module** (`src/common/`)

Shared utilities used across all components.

### `config.py`
**Purpose:** Configuration management system

**What it does:**
- Loads `config.yaml` file
- Provides `get_config()` function for accessing settings
- Handles default values if config missing

**Key Functions:**
- `load_config()` - Reads YAML configuration
- `get_config(key, default)` - Gets config value with dot notation
  - Example: `get_config('cats.tive', 5.0)` → returns 5.0

**Why it exists:**
- Centralized configuration (no hardcoded values)
- Easy parameter tuning without code changes
- Consistent settings across all modules

**Used by:** Every module that needs configuration (vehicles, SA, attacks, etc.)

---

### `messages.py`
**Purpose:** Defines all message formats and data structures

**What it does:**
- Defines message types for V2X communication
- Defines voting messages
- Defines trust state updates
- Provides serialization/deserialization (JSON)

**Key Classes:**

1. **`MessageType`** (Enum)
   - `PERCEPTION` - V2X perception sharing
   - `VOTE` - Voting messages
   - `TRUST_UPDATE` - Trust state changes

2. **`TrustState`** (Enum)
   - `TRUSTED` - Green (reputation ≥ -10)
   - `UNTRUSTED` - Yellow (-20 < reputation < -10)
   - `BANNED` - Red (reputation ≤ -20)

3. **`VoteType`** (Enum)
   - `UPVOTE` - Positive vote (+1)
   - `DOWNVOTE` - Negative vote (-5)

4. **`PerceptionData`** - Vehicle sensor data
   - Position, speed, lane, heading
   - Detected objects
   - Timestamp

5. **`PerceptionMessage`** - Complete V2X message
   - Sender ID, timestamp, sequence number
   - Perception data
   - **Cryptographic signature**

6. **`Vote`** - Voting message
   - Voter ID, target ID
   - Vote type (up/down)
   - Reason, timestamp

7. **`TrustUpdate`** - Trust state change notification
   - Vehicle ID
   - New trust state
   - New reputation score

**Why it exists:**
- Standardized message formats across all components
- Type safety (prevents errors)
- Easy serialization for network transmission
- Clear data contracts between modules

**Used by:** All modules that send/receive messages

---

### `utils.py`
**Purpose:** Utility functions used across the project

**What it does:**
- Mathematical calculations
- Distance computations
- Time formatting
- Logging helpers

**Key Functions:**
- `calculate_distance(pos1, pos2)` - Euclidean distance between positions
- `is_within_range(pos1, pos2, range)` - Check if within V2X range (300m)
- `format_timestamp(time)` - Human-readable time formatting
- `setup_logging()` - Configure logging system

**Why it exists:**
- Avoid code duplication
- Centralized common operations
- Consistent calculations across modules

**Used by:** CATS module (distance checks), visualization (formatting), etc.

---

## 📡 **3. COMMUNICATION Module** (`src/communication/`)

Handles all network communication between vehicles and SA.

### `v2x.py`
**Purpose:** V2X (Vehicle-to-Everything) broadcast communication

**What it does:**
- Implements V2X message broadcasting using ZeroMQ Pub/Sub
- Simulates wireless vehicle communication
- Relays messages between vehicles

**Key Classes:**

1. **`V2XCommunication`** - Vehicle V2X interface
   - **Publisher:** Broadcasts perception messages
   - **Subscriber:** Receives messages from other vehicles
   - **Port:** 5555 (configurable)
   - **Protocol:** ZeroMQ Pub/Sub (fast, lightweight)

2. **`V2XHub`** - Central message relay
   - Receives messages from all vehicles
   - Broadcasts to all subscribers
   - Simulates wireless broadcast medium
   - Tracks message statistics

**How it works:**
```
Vehicle A → Publish → V2X Hub → Broadcast → All Vehicles
Vehicle B → Publish → V2X Hub → Broadcast → All Vehicles
```

**Why ZeroMQ:**
- High-performance messaging (millions of messages/sec)
- Pub/Sub pattern perfect for broadcast
- Asynchronous, non-blocking
- Cross-platform

**Why it exists:**
- Simulates realistic V2X communication
- Decouples vehicles (no direct connections)
- Scalable to many vehicles
- Realistic network simulation

**Used by:** Every vehicle for broadcasting perception data

---

### `voting_channel.py`
**Purpose:** Secure voting communication between vehicles and SA

**What it does:**
- Implements Request/Reply pattern for voting
- Ensures votes reach Security Authority
- Handles vote responses

**Key Classes:**

1. **`VotingClient`** - Vehicle-side voting
   - Sends votes to SA
   - Receives acknowledgments
   - Handles rate limit rejections
   - **Port:** 5556 (configurable)
   - **Protocol:** ZeroMQ Req/Rep

2. **`VotingServer`** - SA-side vote receiver
   - Receives votes from all vehicles
   - Validates votes
   - Sends responses (accepted/rejected)
   - Forwards to reputation manager

**How it works:**
```
Vehicle → Send Vote → Voting Server (SA) → Process → Send Response
```

**Why Request/Reply (not Pub/Sub):**
- Votes need acknowledgment (critical messages)
- Ensures delivery
- Allows SA to reject invalid votes
- Provides feedback to vehicles

**Why it exists:**
- Separate channel from V2X (security)
- Reliable vote delivery
- Rate limiting enforcement
- Direct communication with SA

**Used by:** Vehicles (send votes), Security Authority (receive votes)

---

## 🔐 **4. CRYPTO Module** (`src/crypto/`)

Cryptographic operations for message security.

### `signatures.py`
**Purpose:** RSA digital signatures for message authentication

**What it does:**
- Generates RSA-2048 key pairs
- Signs messages with private key
- Verifies signatures with public key
- Tracks cryptographic overhead

**Key Classes:**

1. **`SignatureManager`** - Low-level RSA operations
   - **Key Generation:** RSA-2048 (2048-bit keys)
   - **Signing Algorithm:** RSA-PSS (Probabilistic Signature Scheme)
   - **Hash Function:** SHA-256
   - **sign_message():** Creates signature, returns (signature, time_ms)
   - **verify_signature():** Checks signature, returns (valid, time_ms)

2. **`MessageAuthenticator`** - High-level authentication
   - Manages keys for a vehicle
   - Stores public keys of other vehicles
   - Tracks average overhead
   - **Target:** < 10ms per operation (paper requirement)

**How it works:**
```
Signing:
Message → Hash (SHA-256) → Sign with Private Key → Signature

Verification:
Message + Signature → Verify with Public Key → Valid/Invalid
```

**Why RSA-2048:**
- Industry standard for V2X (IEEE 1609.2)
- Fast verification (important for receiving many messages)
- Secure against current attacks
- Hardware acceleration available

**Why it exists:**
- **Prevents impersonation:** Only owner of private key can sign
- **Ensures integrity:** Tampering invalidates signature
- **Non-repudiation:** Sender can't deny sending message
- **Critical for security:** Without this, CATS fails completely

**Used by:** Every vehicle for signing/verifying all V2X messages

---

### `certificates.py`
**Purpose:** Vehicle Pseudonym Certificates (VPC) management

**What it does:**
- Issues certificates with embedded trust states
- Manages pseudonyms for privacy
- Revokes certificates when vehicles are banned
- Implements Certificate Authority (CA)

**Key Classes:**

1. **`VehiclePseudonymCertificate`** - Certificate data structure
   - **vehicle_id:** Real ID (private)
   - **pseudonym_id:** Public pseudonym (e.g., "pseudo_a3f8b2c1")
   - **trust_state:** TRUSTED/UNTRUSTED/BANNED
   - **reputation_score:** Current score
   - **public_key_bytes:** For signature verification
   - **issued_at / expires_at:** Validity period (300s)
   - **revoked:** Ban flag

2. **`CertificateAuthority`** - CA managed by SA
   - **issue_certificate():** Creates new VPC
   - **revoke_certificate():** Bans a certificate
   - **update_certificate_trust_state():** Issues new cert with updated state
   - **get_real_id():** Maps pseudonym → real ID

**How it works:**
```
Vehicle registers → CA issues VPC → Vehicle uses pseudonym
Trust state changes → CA issues new VPC with updated state
Vehicle banned → CA revokes all VPCs
```

**Why pseudonyms:**
- **Privacy:** Hides real vehicle identity (license plate)
- **Unlinkability:** Can't track vehicle movements
- **Changes periodically:** New pseudonym every 300s
- **Required by V2X standards:** Privacy protection

**Why it exists:**
- Privacy protection (GDPR compliance)
- Trust state distribution
- Certificate revocation for banned vehicles
- Standard V2X security architecture

**Used by:** Security Authority (issues/revokes), Vehicles (use for identity)

---

## 🏛️ **5. SECURITY_AUTHORITY Module** (`src/security_authority/`)

The brain of the CATS system - manages trust, reputation, and voting.

### `server.py`
**Purpose:** Main Security Authority server - orchestrates all SA components

**What it does:**
- Initializes and coordinates all SA subsystems
- Receives votes from vehicles
- Processes trust state transitions
- Broadcasts trust updates to vehicles
- Manages the overall security infrastructure

**Key Class: `SecurityAuthority`**

**Components it manages:**
1. **Database** - SQLite persistence
2. **Reputation Manager** - Score calculations
3. **Trust State Manager** - State transitions
4. **Voting System** - Rate-limited vote processing
5. **Flagging System** - Yellow/red flags
6. **Certificate Authority** - VPC management

**Main Functions:**
- `initialize()` - Sets up all subsystems
- `register_vehicle()` - Registers new vehicle, issues VPC
- `process_vote()` - Handles incoming votes
- `update_trust_state()` - Transitions between states
- `broadcast_trust_update()` - Notifies all vehicles
- `get_trust_state()` - Query vehicle trust status

**How it works:**
```
Vote arrives → Voting System (rate limit check)
            → Reputation Manager (update score)
            → Trust State Manager (check thresholds)
            → Database (persist)
            → Broadcast update to all vehicles
```

**Why it exists:**
- Central authority for trust management
- Coordinates all security components
- Single source of truth for trust states
- Enforces CATS policies

**Used by:** Main simulator, voting channel, all vehicles (indirectly)

---

### `database.py`
**Purpose:** SQLite database for persistent storage

**What it does:**
- Stores reputation scores
- Stores voting history
- Stores trust state transitions
- Provides query interface

**Key Class: `CATSDatabase`**

**Database Schema:**

1. **`reputation` table:**
   - vehicle_id (PRIMARY KEY)
   - score (INTEGER)
   - trust_state (TEXT)
   - last_updated (REAL)

2. **`votes` table:**
   - id (PRIMARY KEY)
   - voter_id (TEXT)
   - target_id (TEXT)
   - vote_type (TEXT)
   - reason (TEXT)
   - timestamp (REAL)

3. **`trust_transitions` table:**
   - id (PRIMARY KEY)
   - vehicle_id (TEXT)
   - old_state (TEXT)
   - new_state (TEXT)
   - timestamp (REAL)

**Key Functions:**
- `initialize_vehicle()` - Create reputation entry
- `update_reputation()` - Update score
- `record_vote()` - Store vote
- `record_transition()` - Log state change
- `get_reputation()` - Query current score
- `get_vote_history()` - Get all votes for a vehicle

**Why it exists:**
- Persistence (survives crashes)
- Audit trail (who voted when)
- Analytics (can analyze voting patterns)
- Debugging (inspect database to see what happened)

**Used by:** Security Authority server, reputation manager

---

### `reputation.py`
**Purpose:** Reputation score calculation and management

**What it does:**
- Calculates reputation scores based on votes
- Applies vote weights (upvote: +1, downvote: -5)
- Implements reputation decay (optional recovery)
- Determines trust state from score

**Key Class: `ReputationManager`**

**Configuration (from config.yaml):**
- `initial_score: 0` - All vehicles start at 0
- `upvote_weight: +1` - Positive vote value
- `downvote_weight: -5` - Negative vote value (5× stronger!)
- `untrust_threshold: -10` - Below this = UNTRUSTED
- `ban_threshold: -20` - Below this = BANNED
- `decay_rate: 0.1` - Reputation recovery per second

**Key Functions:**
- `initialize_vehicle()` - Set initial score to 0
- `apply_vote()` - Add vote weight to score
- `get_reputation()` - Get current score
- `get_trust_state_from_reputation()` - Map score → state
- `apply_decay()` - Gradual reputation recovery (if enabled)

**Reputation Calculation:**
```
Initial: 0
After 1 downvote: 0 + (-5) = -5 (TRUSTED)
After 2 downvotes: -5 + (-5) = -10 (UNTRUSTED) ← Yellow flag
After 3 downvotes: -10 + (-5) = -15 (UNTRUSTED)
After 4 downvotes: -15 + (-5) = -20 (BANNED) ← Red flag, banned!
```

**Why downvotes are stronger (-5 vs +1):**
- False positives are costly (banning honest vehicle)
- False negatives are less costly (malicious vehicle stays longer)
- Requires consensus to ban (multiple vehicles must downvote)
- Prevents single malicious voter from banning honest vehicle

**Why it exists:**
- Core CATS mechanism
- Quantifies trust
- Enables gradual degradation (TRUSTED → UNTRUSTED → BANNED)
- Balances false positives vs false negatives

**Used by:** Security Authority server, trust state manager

---

### `trust_state.py`
**Purpose:** Manages trust state transitions and state machine logic

**What it does:**
- Implements the three-state trust model
- Handles state transitions
- Enforces transition rules
- Logs state changes

**Key Class: `TrustStateManager`**

**State Machine:**
```
         ┌─────────────┐
         │   TRUSTED   │ (Green, reputation ≥ -10)
         └──────┬──────┘
                │ reputation drops below -10
                ▼
         ┌─────────────┐
         │  UNTRUSTED  │ (Yellow, -20 < reputation < -10)
         └──────┬──────┘
                │ reputation drops below -20
                ▼
         ┌─────────────┐
         │   BANNED    │ (Red, reputation ≤ -20)
         └─────────────┘
```

**Key Functions:**
- `get_state()` - Get current trust state
- `update_state()` - Transition to new state
- `can_transition()` - Check if transition is valid
- `get_transition_history()` - Get all state changes

**Transition Rules:**
- TRUSTED → UNTRUSTED: When reputation ≤ -10
- UNTRUSTED → BANNED: When reputation ≤ -20
- UNTRUSTED → TRUSTED: When reputation > -10 (if recovery enabled)
- BANNED is permanent (no recovery from ban)

**Why it exists:**
- Enforces CATS state machine
- Prevents invalid transitions
- Provides clear trust levels
- Enables gradual response to misbehavior

**Used by:** Security Authority server, reputation manager

---

### `voting.py`
**Purpose:** Rate-limited voting system (TIVE/TIDE enforcement)

**What it does:**
- Enforces TIVE (Inter-Vote Time) = 5 seconds
- Enforces TIDE (Inter-Downvote Time) = 10 seconds
- Prevents vote spam
- Prevents Sybil attacks

**Key Class: `VotingSystem`**

**Rate Limits (from CATS paper):**
1. **TIVE (Time between Inter-Vote Events):** 5 seconds
   - Vehicle can only vote once every 5 seconds (any vote type)
   - Prevents rapid voting spam

2. **TIDE (Time between Inter-Downvote Events):** 10 seconds
   - Vehicle can only downvote once every 10 seconds
   - Stricter limit for negative votes
   - Prevents malicious downvote attacks

**Key Functions:**
- `can_vote()` - Check if vote is allowed (rate limit check)
- `record_vote()` - Store vote and timestamp
- `get_time_until_next_vote()` - When can vehicle vote again?
- `get_vote_statistics()` - Total votes, acceptance rate

**How it works:**
```
Vote arrives at t=10s
├─ Check: Last vote from this vehicle?
│  └─ Last vote at t=6s → 4 seconds ago
├─ TIVE check: 4s < 5s → REJECTED (too soon!)
└─ Response: "Rate limit exceeded, wait 1 more second"

Vote arrives at t=11s
├─ Check: Last vote at t=6s → 5 seconds ago
├─ TIVE check: 5s ≥ 5s → PASS ✓
├─ Vote type: DOWNVOTE
├─ TIDE check: Last downvote at t=0s → 11s ago
├─ TIDE check: 11s ≥ 10s → PASS ✓
└─ Vote ACCEPTED
```

**Why rate limiting:**
- **Prevents spam:** Can't flood SA with votes
- **Prevents Sybil attacks:** Even with multiple IDs, limited voting power
- **Ensures fairness:** All vehicles have equal voting power
- **Reduces overhead:** Fewer messages to process

**Why it exists:**
- Critical security feature
- Prevents voting abuse
- Enforces fair voting
- Required by CATS paper

**Used by:** Security Authority server (validates all votes)

---

### `flagging.py`
**Purpose:** Yellow/red flag system for tracking misbehavior patterns

**What it does:**
- Issues yellow flags for suspicious behavior
- Issues red flags for confirmed misbehavior
- Tracks flag expiry (flags expire after 60s)
- Triggers bans when threshold reached

**Key Class: `FlaggingSystem`**

**Configuration:**
- `window_duration: 30s` - Time window for flag tracking
- `yellow_flag_expiry: 60s` - Flags expire after 60 seconds
- `red_flag_threshold: 2` - 2 red flags → ban

**Flag Types:**
1. **Yellow Flag:** Warning (suspicious behavior)
   - Issued for occasional failures
   - Expires after 60 seconds
   - Multiple yellow flags → red flag

2. **Red Flag:** Confirmed misbehavior
   - Issued for repeated failures
   - 2 red flags → automatic ban
   - More serious than yellow

**Key Functions:**
- `issue_yellow_flag()` - Issue warning
- `issue_red_flag()` - Issue serious flag
- `get_flags()` - Get all active flags
- `cleanup_expired_flags()` - Remove old flags
- `should_ban()` - Check if ban threshold reached

**How it works:**
```
t=30s: Vehicle sends false data → Yellow flag
t=35s: Vehicle sends false data → Yellow flag
t=40s: 2 yellow flags in 30s window → Red flag
t=45s: Vehicle sends false data → Red flag
t=46s: 2 red flags → BAN
```

**Why it exists:**
- Provides intermediate warning level
- Allows temporary issues (sensor glitch)
- Prevents premature bans
- Tracks misbehavior patterns over time

**Used by:** Security Authority server (optional, can use reputation alone)

---

## 🚗 **6. VEHICLE Module** (`src/vehicle/`)

Vehicle implementation with CATS capabilities.

### `vehicle.py`
**Purpose:** Main vehicle class integrating SUMO, CATS, and communication

**What it does:**
- Integrates with SUMO for traffic simulation
- Broadcasts perception messages via V2X
- Receives and processes messages from other vehicles
- Sends votes to Security Authority
- Manages cryptographic operations

**Key Class: `Vehicle`**

**Components:**
1. **SUMO Integration:** Gets position, speed, lane from traffic simulator
2. **CATS Module:** Verifies incoming messages
3. **Cryptography:** Signs outgoing messages, verifies incoming
4. **V2X Communication:** Broadcasts perception data
5. **Voting Client:** Sends votes to SA

**Key Functions:**
- `initialize()` - Set up communication, register with SA
- `update()` - Called every timestep (0.1s)
  - Get position from SUMO
  - Broadcast perception
  - Process incoming messages
  - Send pending votes
- `create_perception_message()` - Create V2X message with current state
- `broadcast_perception()` - Sign and broadcast message (10 Hz)
- `process_incoming_messages()` - Verify and process received messages
- `send_votes()` - Send accumulated votes to SA
- `update_peer_trust_state()` - Update trust state of other vehicles

**Message Flow:**
```
SUMO → Get position/speed
     → Create perception message
     → Sign with private key
     → Broadcast via V2X

V2X → Receive message
    → Verify signature
    → CATS module verification
    → Accept or reject
    → If rejected → decide to vote
    → Send vote to SA
```

**Why it exists:**
- Represents a vehicle in the simulation
- Integrates all vehicle-side components
- Implements honest vehicle behavior
- Foundation for malicious vehicle (inheritance)

**Used by:** Simulator (creates and manages vehicles)

---

### `cats_module.py`
**Purpose:** CATS on-board verification logic - the "brain" of each vehicle

**What it does:**
- Verifies plausibility of received messages
- Detects false data and phantom vehicles
- Decides when to vote (upvote/downvote)
- Tracks verification history
- Manages peer trust states

**Key Class: `CATSModule`**

**Verification Checks:**

1. **Range Check:**
   - Is sender within V2X range (300m)?
   - If distance > 300m → REJECT (out of range)

2. **Speed Plausibility:**
   - Is speed reasonable (0-50 m/s)?
   - If speed > 50 m/s → REJECT (impossible speed)

3. **Position Plausibility:**
   - Does position make sense given last known position?
   - Large jumps → REJECT (teleportation)

4. **Lane Validity:**
   - Is lane number valid (0-2 for 3-lane highway)?
   - If lane > 2 → REJECT (invalid lane)

5. **Phantom Vehicle Detection:**
   - Is this a real vehicle or fake?
   - Cross-check with SUMO vehicle list

**Voting Decision Logic:**
```python
# Track last 10 messages from each sender
recent_results = last_10_messages[sender_id]

# Calculate failure rate
failures = count(invalid_messages)
failure_rate = failures / total_messages

# Vote if failure rate > 50%
if failure_rate > 0.5:
    decision = DOWNVOTE
    reason = f"High failure rate: {failure_rate:.1%}"
```

**Key Functions:**
- `process_message()` - Main entry point for message verification
- `_verify_message()` - Performs all verification checks
- `_consider_voting()` - Decides whether to vote
- `get_pending_votes()` - Returns votes to send to SA
- `update_peer_trust_state()` - Updates trust state of other vehicles
- `is_banned()` - Checks if sender is banned (ignore messages)

**Verification Flow:**
```
Message arrives
├─ Check if sender is BANNED
│  └─ If yes → REJECT immediately (don't even verify)
├─ Verify signature (crypto)
│  └─ If invalid → REJECT
├─ Range check
│  └─ If out of range → REJECT
├─ Speed plausibility
│  └─ If implausible → REJECT
├─ Position plausibility
│  └─ If implausible → REJECT
├─ Lane validity
│  └─ If invalid → REJECT
└─ All checks pass → ACCEPT

If REJECTED:
├─ Record failure
├─ Check failure rate
└─ If failure_rate > 50% → DOWNVOTE
```

**Why it exists:**
- Core CATS detection mechanism
- Implements plausibility verification from paper
- Autonomous decision-making (no human intervention)
- Distributed detection (each vehicle independently verifies)

**Used by:** Vehicle class (processes every received message)

---

## 🎮 **7. SIMULATION Module** (`src/simulation/`)

### `simulator.py`
**Purpose:** Main simulation orchestrator - runs the entire CATS simulation

**What it does:**
- Initializes SUMO traffic simulation
- Creates vehicles (honest and malicious)
- Starts Security Authority
- Runs main simulation loop
- Updates visualization
- Collects metrics

**Key Class: `CATSSimulator`**

**Initialization Steps:**
1. Load configuration from `config.yaml`
2. Start SUMO with highway scenario
3. Initialize Security Authority
4. Create V2X Hub and Voting Server
5. Create 10 vehicles:
   - veh_0 to veh_7: Honest vehicles
   - veh_8, veh_9: Malicious vehicles
6. Initialize Pygame visualization
7. Set up logging

**Main Simulation Loop (runs every 0.1s):**
```python
while simulation_time < 300s:
    # 1. SUMO step (update traffic)
    traci.simulationStep()

    # 2. Update all vehicles
    for vehicle in vehicles:
        vehicle.update(simulation_time)
        # - Get position from SUMO
        # - Broadcast perception
        # - Process incoming messages
        # - Send votes

    # 3. Update Security Authority
    security_authority.update(simulation_time)
    # - Process votes
    # - Update reputation
    # - Check for state transitions
    # - Broadcast trust updates

    # 4. Update visualization (30 FPS)
    if frame_time:
        display.update(vehicles, metrics)

    # 5. Collect metrics
    metrics.record(simulation_time)

    # 6. Increment time
    simulation_time += 0.1
```

**Key Functions:**
- `initialize()` - Set up all components
- `run()` - Main simulation loop
- `step()` - Single simulation step
- `cleanup()` - Shutdown and save results
- `collect_metrics()` - Gather statistics
- `handle_events()` - Process user input (pause, quit, etc.)

**Metrics Collected:**
- Trust state distribution (Trusted/Untrusted/Banned counts)
- Vote statistics (total votes, acceptance rate)
- Ban times (when each malicious vehicle was banned)
- Cryptographic overhead (average signing/verification time)
- Message statistics (sent, received, rejected)

**Why it exists:**
- Orchestrates entire simulation
- Coordinates all components
- Provides main event loop
- Collects results for analysis

**Used by:** `main.py` (entry point)

---

## 🎨 **8. VISUALIZATION Module** (`src/visualization/`)

### `display.py`
**Purpose:** Real-time Pygame visualization of the simulation

**What it does:**
- Displays highway with vehicles
- Colors vehicles by trust state (green/yellow/red)
- Shows metrics panel
- Shows event log
- Handles user input

**Key Class: `CATSDisplay`**

**Display Layout:**
```
┌─────────────────────────────────────────────────────────────┐
│                     CATS Simulation                         │
├─────────────────────────────────────┬───────────────────────┤
│                                     │                       │
│         Highway View                │   Metrics Panel       │
│                                     │                       │
│  ═══════════════════════════════    │  Time: 45.2s         │
│  ═══════════════════════════════    │  Trusted: 8          │
│  ═══════════════════════════════    │  Untrusted: 0        │
│                                     │  Banned: 2           │
│  🟢 🟢 🟢 🔴 🟢 🟢                   │                       │
│                                     │  Votes: 58           │
│                                     │  Upvotes: 0          │
│                                     │  Downvotes: 58       │
│                                     │                       │
├─────────────────────────────────────┴───────────────────────┤
│  Event Log:                                                 │
│  [45.2s] 🚫 Vehicle veh_8 BANNED                           │
│  [45.1s] 🚫 Vehicle veh_9 BANNED                           │
│  [42.3s] ⚠️  Vehicle veh_8 UNTRUSTED                       │
│  [30.0s] 🔴 Attack activated                               │
└─────────────────────────────────────────────────────────────┘
```

**Components:**

1. **Highway View (Left):**
   - 3 lanes drawn as horizontal lines
   - Vehicles as colored circles:
     - 🟢 Green = TRUSTED
     - 🟡 Yellow = UNTRUSTED
     - 🔴 Red = BANNED
   - V2X range circles (optional, toggle with 'V')
   - Vehicle IDs displayed

2. **Metrics Panel (Right):**
   - Simulation time
   - Trust state counts
   - Vote statistics
   - Ban times
   - Cryptographic overhead

3. **Event Log (Bottom):**
   - Scrolling log of events
   - Color-coded by severity
   - Timestamps
   - Recent events visible

**Key Functions:**
- `initialize()` - Set up Pygame window
- `update()` - Redraw display (30 FPS)
- `draw_highway()` - Draw road
- `draw_vehicles()` - Draw vehicles with trust colors
- `draw_metrics()` - Draw statistics panel
- `draw_event_log()` - Draw scrolling log
- `handle_input()` - Process keyboard/mouse
- `add_event()` - Add event to log

**User Controls:**
- **SPACE:** Pause/Resume simulation
- **V:** Toggle V2X range visualization
- **M:** Toggle metrics panel
- **Q / ESC:** Quit simulation

**Why it exists:**
- Visual feedback (see what's happening)
- Debugging (spot issues immediately)
- Demonstration (show CATS working)
- User interaction (pause, inspect)

**Used by:** Simulator (updates display every frame)

---

## 📊 **Summary Table**

| Module | Files | Purpose | Key Responsibility |
|--------|-------|---------|-------------------|
| **attacks** | 1 | Attack scenarios | Malicious vehicle behaviors |
| **common** | 3 | Shared utilities | Messages, config, utilities |
| **communication** | 2 | Networking | V2X broadcast, voting channel |
| **crypto** | 2 | Security | Signatures, certificates |
| **security_authority** | 6 | Trust management | Reputation, voting, trust states |
| **simulation** | 1 | Orchestration | Main simulation loop |
| **vehicle** | 2 | Vehicle logic | Vehicle behavior, CATS verification |
| **visualization** | 1 | Display | Real-time Pygame visualization |

**Total:** 18 Python files implementing the complete CATS framework

---

## 🔄 **How They Work Together**

```
main.py
  └─► simulator.py (orchestrates everything)
       ├─► SUMO (traffic simulation)
       ├─► security_authority/server.py
       │    ├─► database.py (persistence)
       │    ├─► reputation.py (scoring)
       │    ├─► trust_state.py (state machine)
       │    ├─► voting.py (rate limiting)
       │    ├─► flagging.py (flags)
       │    └─► crypto/certificates.py (VPCs)
       ├─► vehicle/vehicle.py (×10 vehicles)
       │    ├─► vehicle/cats_module.py (verification)
       │    ├─► crypto/signatures.py (signing)
       │    ├─► communication/v2x.py (broadcast)
       │    └─► communication/voting_channel.py (voting)
       ├─► attacks/malicious_vehicle.py (×2 malicious)
       └─► visualization/display.py (Pygame)

All modules use:
  ├─► common/messages.py (data structures)
  ├─► common/config.py (configuration)
  └─► common/utils.py (utilities)
```

---

## 🎯 **Key Takeaways**

1. **Modular Design:** Each file has a single, clear responsibility
2. **Separation of Concerns:** Security, communication, simulation are separate
3. **Reusability:** Common utilities shared across modules
4. **Testability:** Each module can be tested independently
5. **Extensibility:** Easy to add new attacks, metrics, or features
6. **Paper Compliance:** Implements all CATS paper specifications

This architecture makes the codebase:
- ✅ Easy to understand
- ✅ Easy to modify
- ✅ Easy to debug
- ✅ Easy to extend
- ✅ Production-quality

---

**Total Lines of Code:** ~3,500 lines implementing a complete, working CATS prototype! 🚀


