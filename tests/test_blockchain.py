"""Tests for the simulated ForestGuard chain in ``lib/blockchain.py``.

These cover the five properties the simulation exists to demonstrate:

1. the genesis block is well-formed,
2. appending records leaves the chain valid,
3. editing a block's payload makes ``is_chain_valid()`` return False,
4. re-hashing an edited block does not repair it, because the link to the next
   block is broken,
5. every mined block satisfies the difficulty condition.

They run offline, need no services, and finish in well under a second.
"""

from datetime import datetime, timezone

import pytest

from lib.blockchain import Block, ForestGuardBlockchain
from lib.forest_models import ForestParcel, GeoLocation, Tree, TreeSpecies

DIFFICULTY = 2


@pytest.fixture
def parcel() -> ForestParcel:
    """A small parcel with two trees. Values are arbitrary demo data."""
    p = ForestParcel(
        parcel_id="PARCEL-TEST-001",
        name="Test parcel",
        owner_did="did:web:forest-estate.example.com",
        center_location=GeoLocation(latitude=5.07, longitude=-75.52, altitude_m=1500),
        area_hectares=10.0,
    )
    for tree_id, species in (("TREE-001", TreeSpecies.OAK), ("TREE-002", TreeSpecies.COFFEE)):
        p.add_tree(
            Tree(
                tree_id=tree_id,
                species=species,
                planted_date=datetime(2020, 3, 1, tzinfo=timezone.utc),
                location=p.center_location,
                height_m=5.0,
            )
        )
    return p


@pytest.fixture
def chain(parcel: ForestParcel) -> ForestGuardBlockchain:
    """A chain holding one parcel registration, two trees, a cert and a CO2 snapshot."""
    bc = ForestGuardBlockchain(difficulty=DIFFICULTY)
    bc.add_forest_parcel(parcel)
    for tree in parcel.trees:
        bc.add_tree_record(tree, parcel.parcel_id)
    bc.add_certification(parcel.parcel_id, "EUDR-COMPLIANT", "did:web:certifier.example.com")
    bc.add_co2_snapshot(parcel.parcel_id, parcel.total_co2_absorbed_kg)
    return bc


def test_genesis_block_is_well_formed():
    """Block 0 is created without mining and anchors the chain to an all-zero hash."""
    bc = ForestGuardBlockchain(difficulty=DIFFICULTY)

    assert bc.block_count == 1
    genesis = bc.chain[0]
    assert genesis.index == 0
    assert genesis.previous_hash == "0" * 64
    assert genesis.data["type"] == "genesis"
    assert genesis.nonce == 0  # the genesis block is not mined
    # is_chain_valid() starts at index 1, so verify the genesis hash explicitly.
    assert genesis.hash == genesis.calculate_hash()


def test_chain_stays_valid_while_records_are_appended(chain: ForestGuardBlockchain, parcel):
    """Genesis + parcel + 2 trees + certification + CO2 snapshot = 6 blocks, all linked."""
    assert chain.block_count == 6
    assert chain.is_chain_valid() is True

    assert [b.data["type"] for b in chain.chain] == [
        "genesis",
        "forest_parcel",
        "tree_record",
        "tree_record",
        "certification",
        "co2_snapshot",
    ]
    # Every record after genesis is retrievable through the parcel history.
    assert len(chain.get_parcel_history(parcel.parcel_id)) == 5

    for i in range(1, chain.block_count):
        assert chain.chain[i].previous_hash == chain.chain[i - 1].hash


def test_editing_a_payload_invalidates_the_chain(chain: ForestGuardBlockchain):
    """Rewriting history is detected: the stored hash no longer matches the content."""
    assert chain.is_chain_valid() is True

    certification = chain.get_blocks_by_type("certification")[0]
    certification.data["certification"] = "EUDR-COMPLIANT-BACKDATED"

    assert chain.is_chain_valid() is False


def test_rehashing_an_edited_block_does_not_repair_the_chain(chain: ForestGuardBlockchain):
    """Recomputing the tampered block's own hash breaks the link to its successor instead."""
    target = chain.chain[1]
    target.data["parcel"]["area_hectares"] = 999.0
    target.hash = target.calculate_hash()  # attacker fixes up the block's own hash

    assert target.hash == target.calculate_hash()
    assert chain.chain[2].previous_hash != target.hash
    assert chain.is_chain_valid() is False


def test_mined_blocks_meet_the_difficulty_condition(chain: ForestGuardBlockchain):
    """Proof-of-work: every block except genesis starts with `difficulty` zeros."""
    for block in chain.chain[1:]:
        assert block.hash.startswith("0" * DIFFICULTY)
        assert block.nonce > 0

    # And mining is what produces that property, not the hash function by itself.
    unmined = Block(index=99, timestamp=0.0, data={"type": "test"}, previous_hash="0" * 64)
    unmined.hash = unmined.calculate_hash()
    unmined.mine_block(difficulty=DIFFICULTY)
    assert unmined.hash.startswith("0" * DIFFICULTY)
