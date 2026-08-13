# forestguard-gaiax-lab

*A learning prototype that walks one invented coffee parcel through three layers — forest data, a simulated blockchain, and a simulated Gaia-X data exchange — to work out how deforestation-free supply chain proof, data sovereignty and tamper evidence actually fit together.*

## What this is

The EU Deforestation Regulation asks a company placing coffee (or cocoa, soy, wood, palm oil, rubber, cattle) on the European market to say **where** it was grown, down to the plot of land, and to keep evidence that the land was not deforested. That creates an awkward problem: the farm has to hand over precise geolocation and production data to a buyer it may not fully trust, the buyer has to be able to prove to an auditor that the data was not edited after the fact, and neither party wants to publish any of it. Three different technical answers are usually named in the same breath — blockchain for tamper evidence, Gaia-X and the Eclipse Dataspace Connector for sovereign exchange, and plain domain modelling for the forest data itself — and they are rarely shown working together on one concrete example.

This repository is my attempt to understand that combination by building the smallest version of it that still runs. It models a parcel with its trees, records every event on a hash-linked chain with a toy proof-of-work, publishes the parcel as a Gaia-X style Self-Description, negotiates an ODRL data contract with a consumer, and checks what that consumer is then allowed to do. All of it in about 1,000 physical lines of Python that import nothing but the standard library — `wc -l lib/*.py` currently reports 1,034, of which 152 are blank and roughly 500 are docstring.

**It leans on the name of a real project and is not that project.** [ForestGuard](https://github.com/fraunhofer-iml/forestguard) by Fraunhofer IML is a production-grade Apache-2.0 application — NestJS, Angular, PostgreSQL, Hyperledger Besu, NFT-Folder smart contracts. This repository contains **no Fraunhofer code**, has **no connection to that project or to Fraunhofer**, and reuses the concepts and the name only because that is where the idea came from. Notebook 01 is a set of reading notes on the upstream architecture, written from its public documentation, and nothing more.

The word "blockchain" in this repository means: a Python list of dataclasses whose hashes are chained, mined until the hash starts with two zeros. One process, no network, no peer, no consensus, no signature, no identity. It is a way to *see* why chaining a hash makes an edit visible; it is not a distributed ledger and gives none of the guarantees one does. The same goes for the Gaia-X layer: the documents have the right shape and are neither signed nor validated nor sent anywhere. Everything of substance in this repository is a simulation, and the interesting part is precisely the gap between the simulation and the real thing — which the code and this README try to name explicitly rather than gloss over.

## Quick start

```bash
git clone https://github.com/retteten/forestguard-gaiax-lab.git
cd forestguard-gaiax-lab

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

pytest -q                        # 5 tests, offline, well under a second
jupyter lab                      # then open 02_ForestGuard_GAIAX_Test.ipynb
```

No API keys, no `.env`, no database, no Docker, no network access. If you only want the library, `pip install` nothing at all:

```bash
python -c "
from lib import ForestGuardBlockchain
bc = ForestGuardBlockchain(difficulty=2)
bc.add_certification('PARCEL-1', 'EUDR-COMPLIANT', 'did:web:certifier.example.com')
print(bc.is_chain_valid())          # True
bc.chain[1].data['certification'] = 'tampered'
print(bc.is_chain_valid())          # False
"
```

## How it works

### Layer 1 — forest data (`lib/forest_models.py`)

`ForestParcel` holds `Tree` objects, each with a `TreeSpecies`, a `GeoLocation` and a planting date. `Tree.total_co2_absorbed_kg` is `age_years × species.co2_absorption_kg_year` — a straight line. Real absorption follows a growth curve that is low when the tree is young and peaks in middle age, so this is wrong on purpose and cheap to replace; the per-species rates are round placeholders, not sourced values (see the module docstring). What the layer is actually there for is the shape of the data EUDR cares about: a plot identity, coordinates, an owner, an area, and a list of certifications attached to the plot rather than to a shipment.

The owner is not a name but a `did:web:` identifier, which is what lets the same parcel object be referenced from the blockchain layer and the dataspace layer without a central registry.

### Layer 2 — tamper evidence (`lib/blockchain.py`)

A `Block` hashes `index`, `timestamp`, `data`, `previous_hash` and `nonce` — `json.dumps(..., sort_keys=True)` then SHA-256. Its own `hash` field is excluded, otherwise the hash would depend on itself. `mine_block(difficulty)` increments the nonce until the hash starts with `difficulty` zeros; that is the entire proof-of-work, and it is what makes rewriting history *cost* something.

`is_chain_valid()` walks the chain from index 1 and checks two things per block: that the stored hash still matches a fresh `calculate_hash()`, and that `previous_hash` still equals the predecessor's hash. Those two checks are what the tests pin down. The second one is the interesting one: an attacker who edits a payload and then honestly recomputes that block's own hash passes the first check and fails the second, because the successor still points at the old hash. Repairing that means re-mining every block downstream — which is exactly the property a real chain buys, except that a real chain also has other nodes holding a competing copy, and this one does not.

Records are typed rather than free-form, which is what makes the chain readable as a supply chain rather than as a ledger of bytes: `forest_parcel` (registration), `tree_record` (a planting event linked to a parcel), `certification` (issued by a DID, timestamped) and `co2_snapshot`. `get_parcel_history()` then reconstructs the full event log for one plot — the thing an auditor would ask for.

### Layer 3 — sovereign exchange (`lib/gaiax_integration.py`)

`GaiaXParticipant.to_self_description()` emits JSON-LD with the `@context` and `gx:` vocabulary of Gaia-X Trust Framework 22.06 — `gx:LegalParticipant`, `gx:legalName`, `gx:headquarterAddress`, `gx:legalRegistrationNumber`. `GaiaXServiceOffering` does the same for `gx:ServiceOffering`, pointing back at its provider's DID. This is the discovery half: a machine-readable description of who you are and what you offer.

The control half is `GaiaXDataContract.to_odrl_policy()`, which produces a W3C ODRL `Agreement`: an `assigner`, an `assignee`, a `target` asset, and one `permission` entry per allowed action, each carrying three constraints — valid from, valid until, and `purpose eq "EUDR_COMPLIANCE_VERIFICATION"`. Purpose limitation is the part people usually skip, and it is the part that makes this different from an API key: the consumer is granted `read`, `verify` and `audit` *for a stated reason and a stated period*, and `derive` and `delete` are simply absent, so they are denied.

`GaiaXConnector` then plays the role of an Eclipse Dataspace Connector: register a service in a catalogue, negotiate a contract, verify an action against it. In a real EDC the control plane negotiates and the data plane enforces on every request, with DIDs and Verifiable Credentials underneath. Here `verify_access()` checks a date range and does `action in contract.permissions`. The ODRL document is generated and then never evaluated — the policy language and the enforcement are two separate problems, and this repository only touches the first.

### Putting it together

`02_ForestGuard_GAIAX_Test.ipynb` runs all three layers end to end on one parcel and is the notebook to read first; its outputs are committed so the flow is visible without executing anything. `03_Blockchain_Hyperledger_Besu.ipynb` is the counterweight: a design sketch of the real Besu network — QBFT/IBFT consortium topology, a genesis generator, a docker-compose generator, two Solidity contract sketches (a registry and an ERC-721 tree token; the certificate and ERC-20 credit contracts are named in the architecture but not written out), monitoring and security checklists — written to make the distance between the toy chain and a permissioned network concrete. Nothing in it is deployed, and it says so.

## Repository layout

| Path | Purpose |
|---|---|
| `lib/forest_models.py` | `TreeSpecies`, `GeoLocation`, `Tree`, `ForestParcel` — the domain model and the CO₂ estimate |
| `lib/blockchain.py` | `Block`, `ForestGuardBlockchain` — SHA-256 chaining, proof-of-work, validation, four record types |
| `lib/gaiax_integration.py` | `GaiaXParticipant`, `GaiaXServiceOffering`, `GaiaXDataContract`, `GaiaXConnector` — Self-Descriptions, ODRL policies, connector simulation |
| `lib/__init__.py` | Re-exports the public names; carries the non-affiliation notice |
| `tests/test_blockchain.py` | Five pytest cases for the chain invariants: genesis shape, validity under append, tamper detection, failed repair, difficulty |
| `conftest.py` | Contains only a comment; exists so that pytest puts the repository root on `sys.path` |
| `01_ForestGuard_Overview.ipynb` | Reading notes on the upstream Fraunhofer IML architecture (no outputs; the code cells only print command strings) |
| `02_ForestGuard_GAIAX_Test.ipynb` | The end-to-end demo across all three layers, with committed outputs |
| `03_Blockchain_Hyperledger_Besu.ipynb` | Design sketch for a real Hyperledger Besu deployment, with committed outputs — except the first cell, a prerequisite check, which is deliberately left unexecuted because it inspects the local machine |
| `requirements.txt` | `jupyterlab` and `pytest` only — the library itself needs neither |

## Data sources and licensing

No third-party data files are distributed with this repository. There is nothing to download, and nothing is fetched at runtime.

Every organisation, DID, register number, parcel and coordinate in the notebooks and tests is invented for the demo. Company names are prefixed "Example", register numbers read `HRB 000000 (fictitious)`, and every invented hostname sits under a name reserved for documentation: `example.com` ([RFC 2606](https://www.rfc-editor.org/rfc/rfc2606)) for the DIDs, `.example` ([RFC 6761](https://www.rfc-editor.org/rfc/rfc6761)) for the validator hostnames in notebook 03. `example.com` itself does resolve — IANA serves a placeholder page there — while `.example` is not in the root zone at all; what matters here is that neither is registrable and that none of the subdomains invented for the demo resolve anywhere. The only real hostnames anywhere in the repository — including the notebook outputs — point at upstream projects, specifications, JSON-LD contexts and their documentation. The coordinates sit in the altitude band of Colombian coffee growing and identify no real plot. The two Ethereum addresses in notebook 03 are the well-known deterministic addresses that Hardhat and Anvil assign to the first two contracts deployed from account #0 on a throwaway local chain — public constants, not secrets, and worthless outside a local dev node.

The CO₂ absorption rates in `TreeSpecies` are round placeholders and are not attributable to any publication. They must not be used for carbon accounting.

On EUDR: Regulation (EU) 2023/1115 on deforestation-free products covers cattle, cocoa, coffee, oil palm, rubber, soya and wood (Article 2(1)) plus the derived products listed in Annex I, obliges operators and traders to file a due diligence statement stating "the geolocation of all plots of land where the relevant commodities … were produced, as well as the date or time range of production" (Article 9(1)(d)), defines "deforestation-free" against a cut-off of 31 December 2020 (Article 2(13)), and repeals the earlier EU Timber Regulation (995/2010) (Article 37). Its application dates have been amended more than once since adoption, so this README deliberately states none — read the current consolidated text on EUR-Lex. **Nothing here is legal advice, and passing these notebooks does not make anything compliant with anything.**

Upstream projects referenced throughout, all Apache-2.0 and all unaffiliated with this repository: [fraunhofer-iml/forestguard](https://github.com/fraunhofer-iml/forestguard), [fraunhofer-iml/nft-folder-smart-contracts](https://github.com/fraunhofer-iml/nft-folder-smart-contracts), [eclipse-edc/Connector](https://github.com/eclipse-edc/Connector). Trademarks and project names belong to their owners; they are used here to point at the originals, not as branding for this repository.

## Status and limitations

Prototype. It runs, it is tested, and it is deliberately small. What it is not:

**The chain is not a blockchain.** One process, one copy, no peers, no consensus, no signatures, no identity. It detects a naive edit. It does not survive an attacker who simply re-mines every block from the edit onwards, because there is no second copy anywhere to disagree with the result. Difficulty 2 makes that take milliseconds.

**`is_chain_valid()` never checks block 0.** The loop starts at index 1, so editing the genesis payload *without* touching its `hash` field goes undetected — the link check still passes because `previous_hash` in block 1 matches the untouched hash field. `tests/test_blockchain.py` verifies the genesis hash explicitly for that reason. The genesis block is also not mined at all: its nonce is 0 and its hash is never *required* to satisfy the difficulty condition. It is unconstrained, so at difficulty 2 it happens to start with `00` in roughly one construction out of 256; the tests assert `nonce == 0`, not the leading digits.

**`negotiate_contract()` computes `valid_until` as `now.replace(year=now.year + duration_days // 365)`.** Any duration under 365 days therefore yields a contract that expires the moment it starts, and calling it on 29 February raises `ValueError`. It is left as-is and documented rather than quietly patched, because it is a good illustration of what "simplified" costs.

**The Gaia-X layer produces documents, not credentials.** Nothing is signed as a Verifiable Credential, validated against the Gaia-X SHACL shapes, submitted to a Compliance Service, or registered in a Federated Catalogue. `verify_access()` is `action in permissions` plus a date range; the generated ODRL policy is never evaluated by anything. No EDC is involved at any point.

**The CO₂ figures are decorative.** Linear age × a flat per-species rate, with placeholder rates. No growth curve, no allometry, no site index, no uncertainty. `Tree.age_years` measures against `Tree.reference_date` when one is set and against `datetime.now()` otherwise; notebook 02 pins a reference date so its committed CO₂ figures reproduce, but a `Tree` constructed without one still drifts with the calendar. The contract validity dates in notebook 02 come from the wall clock either way, so they still show the day that run happened.

**Time handling is sloppy in two places.** `Tree.age_years` does `planted_date.replace(tzinfo=timezone.utc)`, which stamps UTC over a non-UTC `tzinfo` instead of converting it, so a planting date supplied in another zone is silently misread. `ForestGuardBlockchain.summary_table()` renders stored UTC timestamps through local-time `datetime.fromtimestamp()`, so the block timestamps in the committed outputs carry the timezone of the machine that produced them. Separately, the fixed-width padding in all three `summary_table()` helpers ignores double-width emoji and variable-length numbers, which is why some box rows in those outputs stop short of the right border.

**Nothing persists.** Everything lives in memory; there is no storage layer, no API, no auth, and no concurrency.

**Notebook 01 describes someone else's system.** Its claims about the upstream architecture come from reading that project's public documentation and are not verified here; the upstream repository supersedes them and may have moved on. Notebook 03 generates configuration text that has never been fed to a Besu node — and its `_generate_extra_data()` is *not* valid IBFT 2.0 extra data, since real extra data is RLP-encoded and real validator addresses derive from secp256k1 keys, whereas the notebook fakes an address by truncating a SHA-256 hash of the node name.

The obvious next steps, in rough order of value: run the ODRL policy through a real policy engine instead of a membership test; sign the Self-Descriptions as Verifiable Credentials; replace the toy chain with a local Besu QBFT network and the same four record types as contract calls; and put a sourced growth model behind the CO₂ estimate. None of that is done.

## Deutsch

**Was das ist.** Ein Lern-Prototyp, kein Produkt. Er führt eine erfundene Kaffee-Parzelle in Kolumbien durch drei Schichten: Waldbestandsdaten, eine **simulierte** Blockchain und einen **simulierten** Gaia-X-Datenaustausch. Die fachliche Frage dahinter: Wie greifen EUDR-Lieferkettennachweis, Datensouveränität und Manipulationssicherheit ineinander, wenn man sie an einem konkreten Beispiel durchspielt, statt sie nur nebeneinander zu nennen?

**Abgrenzung.** Das Repository lehnt sich an das echte Projekt [ForestGuard](https://github.com/fraunhofer-iml/forestguard) des Fraunhofer IML an (Apache-2.0), ist aber ein **eigenständiger Nachbau ohne jede Verbindung dorthin**: kein Fraunhofer-Code, keine Kooperation, keine Freigabe, keine Produktionsreife. Der Name wird verwendet, weil die Idee von dort stammt — nicht als eigene Marke. Notebook 01 sind Lesenotizen zur dortigen Architektur, mehr nicht.

**Die "Blockchain" ist eine Lernsimulation.** Eine hash-verkettete Liste mit Spielzeug-Proof-of-Work in einem einzigen Python-Prozess: kein Netzwerk, keine Knoten, kein Konsensverfahren, keine Signaturen, keine Identitäten. Sie zeigt anschaulich, warum eine nachträgliche Änderung sichtbar wird — und sie liefert keine einzige der Garantien eines verteilten Ledgers. Ebenso im Gaia-X-Teil: Self-Descriptions (JSON-LD nach Trust Framework 22.06) und ODRL-Policies werden in der richtigen *Form* erzeugt, aber nichts wird signiert, validiert, in einen Föderierten Katalog eingetragen oder von einer Policy Engine durchgesetzt. Der Eclipse Dataspace Connector ist als Python-Klasse skizziert, nicht eingebunden.

**Was fachlich interessant bleibt.** Die vier Datensatztypen (Parzellenregistrierung, Pflanzung, Zertifizierung, CO₂-Snapshot) machen die Kette als Lieferkette lesbar und nicht nur als Byte-Journal; `get_parcel_history()` rekonstruiert daraus genau das Ereignisprotokoll, nach dem eine Prüfstelle fragen würde. In den ODRL-Policies steckt die Zweckbindung: Zugriff wird für einen *genannten Zweck* und einen *befristeten Zeitraum* erteilt — der Unterschied zwischen Datensouveränität und einem API-Schlüssel. Und Notebook 03 hält dagegen, wie ein echtes permissioned Netz (Hyperledger Besu, QBFT/IBFT-Konsortium, ERC-721/ERC-20) aussehen müsste, damit der Abstand zur Simulation benennbar wird.

**EUDR-Kontext.** Die EU-Entwaldungsverordnung (Verordnung (EU) 2023/1115) verlangt für Rind, Kakao, Kaffee, Ölpalme, Kautschuk, Soja und Holz sowie daraus hergestellte Erzeugnisse eine Sorgfaltserklärung mit Geolokalisierung aller Erzeugungsflächen (Artikel 9 Absatz 1 Buchstabe d); "entwaldungsfrei" bemisst sich am Stichtag 31.12.2020 (Artikel 2 Nummer 13). Die Geltungstermine wurden seit Verabschiedung mehrfach geändert — dieses README nennt daher bewusst keine Fristen; maßgeblich ist der konsolidierte Text auf EUR-Lex. **Das hier ist keine Rechtsberatung und begründet keine Konformität.**

**Grenzen, kurz.** Nichts wird gespeichert; die CO₂-Werte sind Platzhalter ohne Quelle und für keine Bilanzierung geeignet; `is_chain_valid()` prüft den Genesis-Block nicht; die Vertragslaufzeit in `negotiate_contract()` rechnet nur in vollen Jahren und ist damit für Laufzeiten unter einem Jahr faktisch null. Diese Schwächen sind bewusst dokumentiert und nicht stillschweigend repariert; *Status and limitations* oben nennt sie ausführlicher und ergänzt sie um die Zeitzonen- und Anzeigefehler. Vollständig ist auch diese Liste nicht — sie nennt die Punkte, die beim Lesen des Codes aufgefallen sind.

**Bibliothek: reine Standardbibliothek.** `lib/` importiert ausschließlich `dataclasses`, `datetime`, `enum`, `hashlib`, `json`, `time`, `typing` und `uuid`. `requirements.txt` enthält nur, was zum Ausführen der Notebooks (`jupyterlab`) und der Tests (`pytest`) nötig ist. Keine Zugangsdaten, keine Netzwerkzugriffe, kein Docker.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Robert Rettig.

The referenced upstream projects are licensed separately (Apache-2.0) by their respective owners and are not redistributed here.
