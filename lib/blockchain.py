"""
ForestGuard Blockchain Implementation
=====================================

A simplified blockchain implementation for tracking forest and supply chain data,
following the ForestGuard approach to immutable record-keeping.

This is a SIMULATION, written to learn the mechanics. It is a hash-linked list
with a toy proof-of-work, running inside a single Python process. There is no
network, no peer, no consensus, no signature and no identity, so it provides
tamper *evidence* against a naive edit and nothing more: whoever holds the
object can re-mine the whole chain and it will validate again.

For anything real, use Hyperledger Besu with the NFT-Folder smart contracts
(see: https://github.com/fraunhofer-iml/forestguard, Apache-2.0 - unrelated to
this repository).

Key Components:
- Block: Individual record with hash-linked integrity
- ForestGuardBlockchain: Chain management and validation

Supported Record Types:
- forest_parcel: Register new forest areas
- tree_record: Individual tree planting events
- certification: EUDR compliance, organic, FSC certificates
- co2_snapshot: Carbon absorption records for credits
"""

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Any

from .forest_models import ForestParcel, Tree


@dataclass
class Block:
    """
    A single block in the ForestGuard chain.
    
    Structure:
    ┌──────────────────────────────────────────┐
    │ Block #N                                 │
    ├──────────────────────────────────────────┤
    │ index:         Sequential block number   │
    │ timestamp:     Unix timestamp            │
    │ data:          Transaction payload       │
    │ previous_hash: Link to previous block    │
    │ nonce:         Proof-of-work counter     │
    │ hash:          SHA-256 of this block     │
    └──────────────────────────────────────────┘
    
    The hash ensures data integrity - any modification
    would change the hash, breaking the chain.
    """
    index: int
    timestamp: float
    data: Dict[str, Any]
    previous_hash: str
    nonce: int = 0
    hash: str = ""
    
    def calculate_hash(self) -> str:
        """
        Calculate SHA-256 hash of block contents.
        
        Includes: index, timestamp, data, previous_hash, nonce
        Excludes: current hash (prevents circular dependency)
        """
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def mine_block(self, difficulty: int = 2) -> None:
        """
        Simple proof-of-work mining.
        
        Finds a nonce that produces a hash starting with 'difficulty' zeros.
        This simulates the computational effort in real blockchain mining.
        
        Args:
            difficulty: Number of leading zeros required (higher = slower)
        """
        target = "0" * difficulty
        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.calculate_hash()


class ForestGuardBlockchain:
    """
    ForestGuard blockchain for tracking forest and supply chain data.
    
    This blockchain records:
    ┌─────────────────────────────────────────────────────────────┐
    │ Transaction Type    │ Purpose                              │
    ├─────────────────────┼──────────────────────────────────────┤
    │ forest_parcel       │ Register new forest areas            │
    │ tree_record         │ Individual tree planting events      │
    │ certification       │ EUDR, organic, FSC certifications    │
    │ co2_snapshot        │ Carbon absorption for credits        │
    └─────────────────────────────────────────────────────────────┘
    
    Chain Integrity:
    - Each block contains the hash of the previous block
    - Modifying any block breaks all subsequent hashes
    - is_chain_valid() verifies the entire chain
    
    Production Note:
    This is a simulation, not a distributed ledger: one process, one
    copy, no peers, no consensus, no signatures. See the README section
    "Status and limitations" for what that leaves out.
    """
    
    def __init__(self, difficulty: int = 2):
        """
        Initialize blockchain with genesis block.
        
        Args:
            difficulty: Mining difficulty (number of leading zeros required)
                        Higher values = more secure but slower mining
        """
        self.chain: List[Block] = []
        self.difficulty = difficulty
        self._create_genesis_block()
    
    def _create_genesis_block(self) -> None:
        """Create the first block in the chain (block #0)."""
        genesis = Block(
            index=0,
            timestamp=time.time(),
            data={
                "type": "genesis",
                "message": "ForestGuard Genesis Block",
                "version": "0.1.0"
            },
            previous_hash="0" * 64
        )
        genesis.hash = genesis.calculate_hash()
        self.chain.append(genesis)
    
    @property
    def latest_block(self) -> Block:
        """Get the most recent block in the chain."""
        return self.chain[-1]
    
    @property
    def block_count(self) -> int:
        """Total number of blocks (including genesis)."""
        return len(self.chain)
    
    # =========================================================
    # Transaction Methods (adding records to the blockchain)
    # =========================================================
    
    def add_forest_parcel(self, parcel: ForestParcel) -> Block:
        """
        Register a forest parcel on the blockchain.
        
        This creates an immutable record of parcel ownership and initial state.
        The parcel_id becomes the reference key for all future transactions.
        
        Args:
            parcel: ForestParcel object to register
            
        Returns:
            The newly created block
        """
        return self._add_block({
            "type": "forest_parcel",
            "action": "register",
            "parcel": parcel.to_dict()
        })
    
    def add_tree_record(self, tree: Tree, parcel_id: str) -> Block:
        """
        Record a tree planting event on the blockchain.
        
        Links individual trees to their parent parcel for:
        - Detailed traceability (which tree produced which product)
        - Carbon credit verification
        - EUDR compliance (deforestation-free proof)
        
        Args:
            tree: Tree object to record
            parcel_id: ID of the parcel containing this tree
            
        Returns:
            The newly created block
        """
        return self._add_block({
            "type": "tree_record",
            "action": "plant",
            "parcel_id": parcel_id,
            "tree": tree.to_dict()
        })
    
    def add_certification(self, parcel_id: str, certification: str, issuer_did: str) -> Block:
        """
        Add a certification record (EUDR compliance, organic, etc.).
        
        Certifications are issued by authorized bodies (issuer_did)
        and provide compliance verification for supply chains.
        
        Common certification types:
        - EUDR-COMPLIANT: EU Deforestation Regulation compliance
        - ORGANIC-EU: European organic certification
        - FSC: Forest Stewardship Council
        - RAINFOREST-ALLIANCE: Sustainable agriculture
        
        Args:
            parcel_id: ID of the certified parcel
            certification: Certification type/code
            issuer_did: GAIA-X DID of the issuing authority
            
        Returns:
            The newly created block
        """
        return self._add_block({
            "type": "certification",
            "action": "issue",
            "parcel_id": parcel_id,
            "certification": certification,
            "issuer_did": issuer_did,
            "issued_at": datetime.now(timezone.utc).isoformat()
        })
    
    def add_co2_snapshot(self, parcel_id: str, co2_kg: float) -> Block:
        """
        Record a CO₂ absorption snapshot for carbon credit calculation.
        
        These snapshots provide verifiable records of carbon sequestration
        that can be used for:
        - Carbon credit trading
        - ESG reporting
        - Climate impact assessment
        
        Args:
            parcel_id: ID of the parcel
            co2_kg: Total CO₂ absorbed in kilograms
            
        Returns:
            The newly created block
        """
        return self._add_block({
            "type": "co2_snapshot",
            "action": "record",
            "parcel_id": parcel_id,
            "co2_absorbed_kg": co2_kg,
            "snapshot_time": datetime.now(timezone.utc).isoformat()
        })
    
    def _add_block(self, data: Dict) -> Block:
        """Internal method to create and mine a new block."""
        new_block = Block(
            index=len(self.chain),
            timestamp=time.time(),
            data=data,
            previous_hash=self.latest_block.hash
        )
        new_block.mine_block(self.difficulty)
        self.chain.append(new_block)
        return new_block
    
    # =========================================================
    # Query Methods (reading from the blockchain)
    # =========================================================
    
    def get_parcel_history(self, parcel_id: str) -> List[Block]:
        """
        Get all blocks related to a specific parcel.
        
        Returns blocks where:
        - parcel_id matches directly, OR
        - parcel.parcel_id matches (for registration blocks)
        """
        return [
            block for block in self.chain
            if block.data.get("parcel_id") == parcel_id or
               block.data.get("parcel", {}).get("parcel_id") == parcel_id
        ]
    
    def get_blocks_by_type(self, block_type: str) -> List[Block]:
        """Get all blocks of a specific type."""
        return [b for b in self.chain if b.data.get("type") == block_type]
    
    def is_chain_valid(self) -> bool:
        """
        Validate the integrity of the entire blockchain.
        
        Checks:
        1. Each block's hash matches its calculated hash
        2. Each block's previous_hash matches the prior block's hash
        
        Returns:
            True if chain is valid, False if tampered
        """
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]
            
            # Verify current block's hash
            if current.hash != current.calculate_hash():
                return False
            
            # Verify chain link
            if current.previous_hash != previous.hash:
                return False
        
        return True
    
    # =========================================================
    # Display Methods
    # =========================================================
    
    def summary_table(self) -> str:
        """Generate a compact chain summary table."""
        lines = [
            f"┌{'─'*70}┐",
            f"│ {'FORESTGUARD BLOCKCHAIN':<68} │",
            f"├{'─'*70}┤",
            f"│ Blocks: {self.block_count:<10} Difficulty: {self.difficulty:<10} Valid: {'✓' if self.is_chain_valid() else '✗':<10} │",
            f"├{'─'*4}┬{'─'*17}┬{'─'*18}┬{'─'*26}┤",
            f"│ # │ {'Type':<15} │ {'Timestamp':<16} │ {'Hash':<24} │",
            f"├{'─'*4}┼{'─'*17}┼{'─'*18}┼{'─'*26}┤",
        ]
        
        for block in self.chain[-10:]:  # Show last 10 blocks
            dt = datetime.fromtimestamp(block.timestamp).strftime("%Y-%m-%d %H:%M")
            lines.append(
                f"│{block.index:>3} │ {block.data.get('type', '?'):<15} │ {dt:<16} │ {block.hash[:24]} │"
            )
        
        if self.block_count > 10:
            lines.append(f"│ ... │ ({self.block_count - 10} earlier blocks not shown) {'':<28} │")
        
        lines.append(f"└{'─'*4}┴{'─'*17}┴{'─'*18}┴{'─'*26}┘")
        return "\n".join(lines)
